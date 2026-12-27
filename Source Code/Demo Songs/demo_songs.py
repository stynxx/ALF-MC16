# (2026) VMM - Vintage Micro Music
"""The demo songs of the player disks. They are files of VMM Editor in this folder and can be changed with it.

  sternenflug.vme              "star flight", original piece in the style of an Amiga MOD: 7 voices, 2 sample tracks
  sternenflug 8 voices.vme     the same for 48K: 8 voices, one sample track
  zwei samples.vme             "two samples": drums and piano chords on two DACs, bass as square wave; needs only one card

Documentation: "2 MC16 Song and Sample Format.pdf"; "5 Converters and Tools.pdf", section 13
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "PC Tools")]
import vme


def lied(name, system=64):
    """(name on the disk, content)"""
    s = vme.Song.lies(os.path.join(HERE, name + ".vme"))
    f, r = s.packe(system)
    return s.dateiname(r["laeuft"]), f


def all_files():
    """{name on the disk: content} of the songs on MP8.dsk"""
    return dict(lied(n) for n in ("sternenflug", "zwei samples"))


if __name__ == "__main__":
    for name, content in all_files().items():
        print(f"{len(content):6d} bytes  {name}")
