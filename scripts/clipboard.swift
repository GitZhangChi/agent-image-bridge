import AppKit
import Foundation

// A one-shot pasteboard read; never changes the user's clipboard.
let board = NSPasteboard.general
guard CommandLine.arguments.count == 2 else {
    fputs("usage: clipboard.swift OUTPUT.png\n", stderr)
    exit(2)
}
let image: NSImage?
if let images = board.readObjects(forClasses: [NSImage.self]) as? [NSImage], let first = images.first {
    image = first
} else if let urls = board.readObjects(forClasses: [NSURL.self]) as? [URL],
          let first = urls.first, first.isFileURL {
    image = NSImage(contentsOf: first)
} else {
    image = nil
}
guard let tiff = image?.tiffRepresentation,
      let bitmap = NSBitmapImageRep(data: tiff),
      let png = bitmap.representation(using: .png, properties: [:]) else {
    fputs("clipboard contains no readable image\n", stderr)
    exit(1)
}
do {
    try png.write(to: URL(fileURLWithPath: CommandLine.arguments[1]), options: .atomic)
} catch {
    fputs("cannot save clipboard image: \(error)\n", stderr)
    exit(1)
}
