#!/usr/bin/env python3
"""Copy the bundled Wisp Open golf card to the entry output.

Python 3 standard library only. The card is validated (format magic,
header dimensions, size limits) before a byte-identical copy is made.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CARD = HERE / "wisp-golf-card.png"
MAX_BYTES = 1024 * 1024
MAX_SIDE = 1024


def image_size(data):
    """Return (width, height) from a PNG or JPEG header, else raise."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        if len(data) < 24 or data[12:16] != b"IHDR":
            raise ValueError("truncated PNG header")
        width, height = struct.unpack(">II", data[16:24])
        if not data.rstrip().endswith(b"IEND\xaeB`\x82"):
            raise ValueError("PNG is missing its IEND chunk")
        return width, height
    if data.startswith(b"\xff\xd8"):
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                raise ValueError("corrupt JPEG marker stream")
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                height, width = struct.unpack(">HH", data[i + 5 : i + 9])
                return width, height
            length = struct.unpack(">H", data[i + 2 : i + 4])[0]
            i += 2 + length
        raise ValueError("no JPEG frame header found")
    raise ValueError("bundled card is neither PNG nor JPEG")


def validate(data):
    """Check size and dimensions; return (width, height, sha256 hex)."""
    if not data or len(data) > MAX_BYTES:
        raise SystemExit(f"card size {len(data)} outside 1..{MAX_BYTES} bytes")
    width, height = image_size(data)
    if not (0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE):
        raise SystemExit(f"card dimensions {width}x{height} exceed {MAX_SIDE}px")
    return width, height, hashlib.sha256(data).hexdigest()


def main(argv):
    out_dir = Path(argv[1]) if len(argv) > 1 else Path("/output")
    data = CARD.read_bytes()
    width, height, digest = validate(data)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(data)
    os.chmod(target, 0o644)
    written = target.read_bytes()
    if hashlib.sha256(written).hexdigest() != digest or written != data:
        raise SystemExit("output copy does not match the bundled card")
    print(f"wrote {target} ({width}x{height}, {len(data)} bytes, sha256 {digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
