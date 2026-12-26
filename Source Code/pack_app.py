#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Packs VMM Disk Studio and VMM Editor as one ZIP file that can be used without the repository.

    python3 pack_app.py [FILE.zip]        default: "VMM Apps.zip" in the current folder

In the repository the apps use the folder "PC Tools"; the ZIP file gets a copy of it as programm/tools."""

import os
import sys
import zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NAME = "VMM Apps"
SKIP = {"__pycache__", ".umgebung", ".bau", ".DS_Store", "VMM Disk Studio", "VMM Editor"}


def files(folder):
    for d, D, F in os.walk(folder):
        D[:] = sorted(x for x in D if x not in SKIP and not x.endswith(".app"))
        for f in sorted(F):
            if f not in SKIP:
                yield os.path.join(d, f)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else NAME + ".zip"
    app, tools = os.path.join(ROOT, "Apps"), os.path.join(ROOT, "PC Tools")
    L = [(p, os.path.relpath(p, app)) for p in files(app)]
    L += [(p, os.path.join("programm", "tools", os.path.relpath(p, tools))) for p in files(tools)]
    for n in ("ALFMP8.dsk", "MP8.po"):  # DOS 3.3 and ProDOS for new disks
        L.append((os.path.join(ROOT, "Binaries", n), os.path.join("programm", "tools", n)))
    L += [(os.path.join(ROOT, n), n) for n in ("LICENSE", "THIRD_PARTY.md")]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for p, n in L:
            z.write(p, os.path.join(NAME, n))  # keeps the right to run the scripts
    print(f"{target}: {len(L)} files")


if __name__ == "__main__":
    main()
