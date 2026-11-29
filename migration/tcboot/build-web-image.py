#!/usr/bin/env python3
"""Add the LuCI migration tools to the verified r0-1b5709c transition image."""

import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
import tempfile

BASE_SHA = "1a51d7e5c4859ac3c0ddbd23a0fbb0b7bafa681db20522c097bfb34dcfcace59"
BOARD_DIR = "sysupgrade-nokia_xg-040g-md-tcboot"
OVERLAY = Path(__file__).resolve().parent / "overlay"
WRITER_PATH = "pbs05-migration/stock2ubi"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("writer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fwtool", default="fwtool")
    args = parser.parse_args()
    args.fwtool = str(Path(args.fwtool).resolve()) if "/" in args.fwtool else args.fwtool

    if hashlib.sha256(args.base.read_bytes()).hexdigest() != BASE_SHA:
        parser.error("base SHA-256 does not match the verified transition image")
    if args.output.exists():
        parser.error("output already exists")

    with tempfile.TemporaryDirectory(prefix="xg-tcboot-web-") as temp:
        work = Path(temp)
        tree = work / BOARD_DIR
        tree.mkdir()
        with tarfile.open(args.base) as archive:
            for name in ("CONTROL", "kernel", "root"):
                (tree / name).write_bytes(archive.extractfile(f"{BOARD_DIR}/{name}").read())
        metadata = work / "metadata.json"
        subprocess.run([args.fwtool, "-i", str(metadata), str(args.base)], check=True)
        image_metadata = json.loads(metadata.read_text())
        image_metadata["supported_devices"].append("bell,xg-040g-md")
        metadata.write_text(json.dumps(image_metadata) + "\n")

        pseudo = work / "base.pseudo"
        subprocess.run(["unsquashfs", "-no-progress", "-pf", str(pseudo), str(tree / "root")], check=True)
        with pseudo.open("rb") as input_file:
            directories = set()
            for line in input_file:
                if line.startswith(b"#"):
                    break
                name, kind, *_ = shlex.split(line.decode())
                if kind in ("D", "d"):
                    directories.add(name)

        files = {p.relative_to(OVERLAY).as_posix(): p for p in OVERLAY.rglob("*") if p.is_file()}
        files[WRITER_PATH] = args.writer.resolve()
        empty = work / "empty"
        empty.mkdir()
        new_root = work / "root.new"
        command = [
            "mksquashfs", str(empty), str(new_root), "-pf", str(pseudo), "-comp", "xz",
            "-b", "262144", "-no-xattrs", "-all-root", "-no-progress", "-processors", "4",
        ]
        for name, source in sorted(files.items()):
            for parent in reversed(Path(name).parents):
                if parent == Path(".") or parent.as_posix() in directories:
                    continue
                command.extend(("-p", f"{parent.as_posix()} d 0755 0 0"))
                directories.add(parent.as_posix())
            mode = "0755" if name == WRITER_PATH or name.startswith("usr/libexec/") else "0644"
            command.extend(("-p", f"{name} f {mode} 0 0 cat {shlex.quote(str(source))}"))
        subprocess.run(command, check=True)
        with new_root.open("ab") as output:
            output.write(b"\0" * (-new_root.stat().st_size % 1024))
        new_root.replace(tree / "root")

        packed = work / "upgrade.bin"
        with tarfile.open(packed, "w", format=tarfile.USTAR_FORMAT) as archive:
            for name in ("", "CONTROL", "kernel", "root"):
                path = tree / name
                info = archive.gettarinfo(path, arcname=f"{BOARD_DIR}/{name}".rstrip("/"))
                info.uid = info.gid = 0
                info.uname = info.gname = "root"
                info.mtime = 1795508259
                if info.isreg():
                    with path.open("rb") as data:
                        archive.addfile(info, data)
                else:
                    archive.addfile(info)
        subprocess.run([args.fwtool, "-I", str(metadata), str(packed)], check=True)
        args.output.write_bytes(packed.read_bytes())


if __name__ == "__main__":
    main()
