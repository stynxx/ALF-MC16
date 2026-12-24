#!/usr/bin/env python3
"""Builds the English DOS 3.3 disk with start menu, MIDI2ALF, Player 8, description and examples.

    python3 build_dos_disk.py ALFMUSIC.dsk --dos your_dos33_disk.dsk      bootable
    python3 build_dos_disk.py ALFMUSIC.dsk                                without DOS

DOS 3.3 belongs to Apple and is not part of this repository. With --dos its three tracks are copied from a
disk image of yours. Without it, boot any DOS 3.3 disk, insert this one and type RUN HELLO.

  HELLO        start menu (hello.bas.txt)          README    description (README.TXT)
  MIDI2ALF     converter, Applesoft part           MIDIKERN  converter, 6502 part
  PLAYER8      player, started with BRUN           *.MID     examples from midi_examples.py
  SONG/SAMPLE/M: files                             music for the player

Documentation: "5 Converters and Tools.pdf", section 10; "4 Player 8 Manual and Internals.pdf", section 7
"""

import argparse
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("Player 8", "PC Tools", "Demo Songs", "MIDI2ALF", "Common"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import basictok
import build_midi2alf
import build_player
import demo_songs
import dos33
import mc16werkzeug as mw
import midi_examples
import modbau

REM = lambda src: basictok.tokenize(re.sub(r"(?m)^(\d+\s+REM).*$", r"\1", src))  # leave out comment texts


def convert(folder, *args):
    """Run mc16konv.py; returns {disk file name: (type, content)} read back from a temporary player disk"""
    disk = os.path.join(folder, "t.dsk")
    open(disk, "wb").write(build_player.leer(build_player.system()[0]).d)
    tool = os.path.join(HERE, "..", "PC Tools", "mc16konv.py")
    subprocess.run(
        [sys.executable, tool, *args, "--disk", disk, "-o", folder], check=True, stdout=subprocess.DEVNULL
    )
    d = mw.Diskette(open(disk, "rb").read())
    return {d.name(e): d.lies(d.name(e)) for e in d.eintraege() if e[0] != 255}


def build(dos=None):
    """Returns the disk image; dos: content of a DOS 3.3 disk image or None"""
    d = dos33.Disk(dos)
    if not dos:
        d.d[:256] = build_midi2alf.boot_message()
    d.basic("HELLO", REM(open(os.path.join(HERE, "hello.bas.txt")).read()))
    text = open(os.path.join(HERE, "README.TXT")).read()
    d.add("README", 0, bytes(ord(c) | 0x80 if c != "\n" else 0x8D for c in text) + b"\0")

    kern, src = build_midi2alf.program(lang="en")
    end = "HIMEM: 38400: END"
    assert end in src
    d.basic("MIDI2ALF", REM(src.replace(end, 'HIMEM: 38400: PRINT D$;"RUN HELLO,D1"')))
    d.binary("MIDIKERN", 0x2500, kern)
    d.binary("PLAYER8", *build_player.dos_file("en"))

    music = {}
    with tempfile.TemporaryDirectory() as tmp:
        midi = {n: os.path.join(tmp, n.lower() + ".mid") for n in midi_examples.all_files()}
        for n, data in midi_examples.all_files().items():
            d.binary(n + ".MID", 0x2000, data)
            open(midi[n], "wb").write(data)
        mod = os.path.join(tmp, "sternenflug.mod")
        open(mod, "wb").write(modbau.bau())
        music.update(convert(tmp, mod))
        music.update(convert(tmp, midi["JINGLE BELLS"]))
        music.update(convert(tmp, midi["SILENT NIGHT"], "--alf"))
    music["TEST SAMPLES"] = demo_songs.test()
    for n in ("BASSDRUM+HIHAT", "SNARE+HIHAT"):  # mixtures for one or two cards (Document 4, section 5)
        music["SAMPLE " + n] = demo_songs.sample(n)
    for name in sorted(music, key=lambda n: (n.startswith(("SAMPLE", "TEST")), n)):
        d.add(name, 1 if name.startswith("M:") else 4, music[name])
    return d.image(), d


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("disk", help="disk image to create")
    a.add_argument("--dos", help="disk image with DOS 3.3")
    o = a.parse_args()
    image, d = build(open(o.dos, "rb").read() if o.dos else None)
    open(o.disk, "wb").write(image)
    for _, typ, name, n in d.ents:
        print(f'{ {0: "T", 1: "I", 2: "A", 4: "B"}[typ]} {n:03d} {name}')
    print(d.free(), "sectors free")


if __name__ == "__main__":
    main()
