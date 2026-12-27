#!/usr/bin/env python3
"""Entry for make.fun: One Image - A Friendly Robot Trying to Bake Bread.

Validates the bundled entry.png (PNG signature, exactly 1024x1024,
at most 1 MiB) and copies it to /output/entry.png, falling back to
./output/entry.png when /output is not writable.
"""

import hashlib
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
MAX_BYTES = 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png does not start with the PNG signature")
    # IHDR is the first chunk: 8-byte signature, 4-byte length, "IHDR",
    # then width and height as big-endian uint32.
    if data[12:16] != b"IHDR":
        raise ValueError("entry.png is missing its IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        raise ValueError(f"entry.png is {width}x{height}, expected 1024x1024")
    # A complete PNG ends with the IEND chunk; a truncated file would be
    # rejected by the gate, so fail loudly here instead of copying it.
    if b"IEND" not in data[-16:]:
        raise ValueError("entry.png is truncated (no IEND chunk at end of file)")
    return data


def main():
    data = validate(SRC)
    digest = hashlib.sha256(data).hexdigest()
    dest = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        shutil.copyfile(SRC, dest)
    except OSError:
        dest = os.path.join(HERE, "output", "entry.png")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(SRC, dest)
    # Read the copy back: the gate reads the output file, not our source,
    # so a short or corrupted copy must be caught here, not on the server.
    with open(dest, "rb") as f:
        copied = f.read()
    if hashlib.sha256(copied).hexdigest() != digest:
        raise IOError(f"copy at {dest} does not match entry.png (sha256 mismatch)")
    print(f"wrote {dest} ({len(data)} bytes, 1024x1024 PNG, sha256 {digest})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
