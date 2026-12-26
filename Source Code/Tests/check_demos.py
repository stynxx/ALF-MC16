# (2026) VMM - Vintage Micro Music
"""Checks the title of the demo disks in the emulator: picture, music, and the change to the player.

    export APPLE2E_ROM=Apple2e.rom DISK2_ROM=DISK2.rom      (your own ROM images)
    python3 check_demos.py ../../Demos/STERNENFLUG.DSK 128      or: ../../Demos/STERNENPLUS.DSK 48 (ROM of the II+)

Needs numpy and a C compiler. The songs of the disks are checked with check_player.py.
Documentation: "4 MP8 Manual and Internals.pdf", sections 7 and 8"""

import os
import sys

sys.dont_write_bytecode = True
import check_player as cp
import mc16werkzeug as mw

sys.path.insert(0, os.path.join(cp.HERE, "..", "Demo Disks"))
import build_demos


def bild(gross):
    """Is the picture on the screen the same as the source?"""
    m = open(cp.S + "mem.bin", "rb").read()
    v = m[131072:]
    soll = build_demos.bild("title_128k.pbm" if gross else "title_48k.pbm", gross)
    ist = [m[65536 + 0x4000 : 65536 + 0x6000], m[0x4000:0x6000]][-len(soll) :]
    schalter = v[8] == 0 and v[9] == 0 and v[10] == 1 and v[11] == 1 and (not gross or v[6] == 1 and v[15] == 0)
    return ("picture ok" if ist == soll else "picture WRONG") + (", switches ok" if schalter else f", switches WRONG {v.hex()}")


def main():
    disk, system = os.path.abspath(sys.argv[1]), int(sys.argv[2])
    os.environ["A2ARGS"] = {48: "48k", 64: "", 128: "aux"}[system]
    D = cp.daten(disk)
    titel = next(n for n in D if n.startswith("SONG"))
    f, S = mw.entpacke_datei(D[titel])
    D.update({titel: f}, **{"SAMPLE " + n: b for n, b in S.items()})
    gross = titel.endswith("(MOD)")  # the disk for 128K
    dauer = list(mw.ablauf(mw.song_lesen(f)))[-1][0] / mw.RATE
    if gross and system < 128:
        _, o = cp.lauf("", 20, d1=disk, KEYAT="999")
        print("without 128K the player starts at once:", cp.schirm(o), sep="\n")
        return
    l, o = cp.lauf("", 20, d1=disk, KEYAT="999")
    print(bild(gross), "| first sound", round(l[0][0] / cp.CPU, 1), "s after switching on")
    l, o = cp.lauf("", 40 + dauer, d1=disk, KEYAT="999")
    ende = next(i for i in range(1, len(l)) if i == len(l) - 1 or l[i + 1][0] - l[i][0] > cp.CPU / 2)
    print(titel, "|", cp.pruefe(l[: ende - 8], f, 3, 2, 0, D)[0])  # without the 9 writes that silence the cards
    print("after the end:", cp.schirm(o), sep="\n")
    for t in (16, 45):  # while loading, during the music
        _, o = cp.lauf("", t, d1=disk, KEYAT=str(t))
        print(f"key after {t} s:", cp.schirm(o), sep="\n")


if __name__ == "__main__":
    main()
