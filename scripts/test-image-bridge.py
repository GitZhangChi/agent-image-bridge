"""Portable checks for preserving PNG bytes and rejecting damaged transfers."""
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

spec = importlib.util.spec_from_file_location('bridge', Path(__file__).with_name('image-bridge.py'))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


def chunk(kind, payload):
    return (struct.pack('>I', len(payload)) + kind + payload
            + struct.pack('>I', zlib.crc32(kind + payload)))


class PngTransferTest(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(bridge.connection_aliases("studio"), ["studio"])
        for alias in ("-V", "a b", "host;"):
            with self.assertRaises(ValueError):
                bridge.connection_aliases(alias)

    def test_preserves_png_and_rejects_damage(self):
        png = (b'\x89PNG\r\n\x1a\n'
               + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
               + chunk(b'IDAT', zlib.compress(b'\x00\xff\x00\x00'))
               + chunk(b'IEND', b''))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.png'
            path.write_bytes(png)
            self.assertEqual(bridge.png_bytes(path), png)
            for bad in (b'not an image', png[:-1], png + b'extra',
                        png[:45] + bytes([png[45] ^ 1]) + png[46:]):
                with self.subTest(data=bad):
                    path.write_bytes(bad)
                    with self.assertRaises(ValueError):
                        bridge.png_bytes(path)


if __name__ == '__main__':
    unittest.main()
