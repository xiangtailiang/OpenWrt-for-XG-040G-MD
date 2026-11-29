"""Check the embedded UBI image in an XG-040G-MD tcboot factory binary."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("factory", type=Path)
image = parser.parse_args().factory
peb_size = 128 * 1024
layout = set()
with image.open("rb") as stream:
    stream.seek(8 * 1024 * 1024)  # The factory format reserves 8 MiB for the kernel.
    for index, block in enumerate(iter(lambda: stream.read(peb_size), b"")):
        if len(block) != peb_size or block[:5] != b"UBI#\x01":
            raise SystemExit(f"Invalid UBI eraseblock {index}")
        if block[5:8] == b"EOF":
            raise SystemExit(f"Unexpected UBI EOF marker at embedded eraseblock {index}")
        offset = int.from_bytes(block[16:20], "big")
        vid = block[offset:offset + 16]
        if vid[:4] == b"UBI!" and vid[8:12] == bytes.fromhex("7fffefff"):
            layout.add(int.from_bytes(vid[12:16], "big"))
if layout != {0, 1}:
    raise SystemExit(f"Expected both UBI layout blocks, found {sorted(layout)}")
