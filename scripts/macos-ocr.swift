// macOS Vision framework OCR CLI. Build:
//   swiftc -O scripts/macos-ocr.swift -o scripts/macos-ocr
// Usage: macos-ocr [--json] <image1> [image2 ...]
//   plain: recognized text to stdout
//   --json: [{"path":..,"width":W,"height":H,"lines":[{"text":..,"box":[x,y,w,h],
//            "chars":[{"c":"x","box":[x,y,w,h]},...]}]}]  (pixel coords, origin top-left)
import Foundation
import Vision
import AppKit

var args = Array(CommandLine.arguments.dropFirst())
var jsonMode = false
if let i = args.firstIndex(of: "--json") { jsonMode = true; args.remove(at: i) }
guard !args.isEmpty else {
    FileHandle.standardError.write("usage: macos-ocr [--json] <image> [image ...]\n".data(using: .utf8)!)
    exit(2)
}

func jstr(_ s: String) -> String {
    let d = try! JSONSerialization.data(withJSONObject: [s], options: [])
    var t = String(data: d, encoding: .utf8)!
    t.removeFirst(); t.removeLast()
    return t
}

var failed = false
var jsonDocs: [String] = []
for path in args {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        FileHandle.standardError.write("macos-ocr: cannot read image: \(path)\n".data(using: .utf8)!)
        failed = true
        continue
    }
    let W = CGFloat(cg.width), H = CGFloat(cg.height)
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["zh-Hans", "zh-Hant", "en-US"]
    do {
        try VNImageRequestHandler(cgImage: cg).perform([request])
    } catch {
        FileHandle.standardError.write("macos-ocr: \(path): \(error.localizedDescription)\n".data(using: .utf8)!)
        failed = true
        continue
    }
    func px(_ bb: CGRect) -> String {
        let x = bb.minX * W, w = bb.width * W
        let h = bb.height * H
        let y = (1 - bb.maxY) * H
        return String(format: "[%.1f,%.1f,%.1f,%.1f]", x, y, w, h)
    }
    if !jsonMode {
        if args.count > 1 { print("===== \(path) =====") }
        for obs in request.results ?? [] {
            if let top = obs.topCandidates(1).first { print(top.string) }
        }
        continue
    }
    var lines: [String] = []
    for obs in request.results ?? [] {
        guard let top = obs.topCandidates(1).first else { continue }
        let s = top.string
        var chars: [String] = []
        var idx = s.startIndex
        while idx < s.endIndex {
            let next = s.index(after: idx)
            if let b = try? top.boundingBox(for: idx..<next) {
                chars.append("{\"c\":\(jstr(String(s[idx]))),\"box\":\(px(b.boundingBox))}")
            }
            idx = next
        }
        lines.append("{\"text\":\(jstr(s)),\"box\":\(px(obs.boundingBox)),\"chars\":[\(chars.joined(separator: ","))]}")
    }
    jsonDocs.append("{\"path\":\(jstr(path)),\"width\":\(Int(W)),\"height\":\(Int(H)),\"lines\":[\(lines.joined(separator: ","))]}")
}
if jsonMode { print("[\(jsonDocs.joined(separator: ","))]") }
exit(failed ? 1 : 0)
