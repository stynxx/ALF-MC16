#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
# Creates a MIDI2ALF disk with your own MIDI files, which are slimmed down to what the converter needs.
#
#     python3 diskette.py target.dsk song1.mid song2.mid ... [--dos your_dos33_disk.dsk] [--original]
#
# With --dos the result is bootable: DOS 3.3 (and PLAY, if present) is copied from your own disk.
# Without it the result is a data disk; boot DOS 3.3 first, then RUN HELLO from this disk.
# Documentation: "5 Converters and Tools.pdf", section 10
"""(2026) VMM - Baut eine MIDI2ALF-Diskette (.dsk, DOS 3.3) mit eigenen MIDI-Dateien.
  python3 diskette.py ziel.dsk lied1.mid lied2.mid ...   [--dos vorlage.dsk] [--original]
DOS und (falls vorhanden) das Programm PLAY kommen aus der Vorlage. Ohne --dos entsteht eine Datendiskette:
zuerst DOS 3.3 booten, dann diese Diskette einlegen und RUN HELLO eingeben.
MIDI-Dateien werden verschlankt (nur was der Konverter braucht); --original laesst sie, wie sie sind."""

import sys
import os
import re
import argparse

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "PC Tools"))
import build_midi2alf as build
import basictok
import midifile
from dos33 import Diskette


def slim(d):
    """One track, running status; CC11 curves are reduced to the loudest level in the velocity."""
    div, alle = midifile.lies(d)
    dop = midifile.doppelt((st & 15, t, a) for t, _, _, st, a, b in alle if st & 0xF0 == 0x90 and b)
    if dop:
        print(
            "  Doppelformat: Kanal", ", ".join(str(c + 1) for c in sorted(dop)), "sind Kopien und entfallen"
        )
    ev = []  # [tick, order, message]
    for t, order, tr, st, a, b in alle:
        if st == 0xFF:
            if a in (0x51, 0x58, 1) or a == 3 and tr == 0:
                ev.append([t, order, midifile.meta(a, b)])
        elif st & 15 not in dop:
            ev.append([t, order, bytes([st, a] if st & 0xF0 in (0xC0, 0xD0) else [st, a, b])])
    expr = [127] * 16
    on = {}
    out = []
    for e in ev:
        m = e[2]
        c = m[0] & 15
        k = m[0] & 0xF0
        if m[0] == 0xFF:
            out.append(e)
            continue
        if k == 0xB0 and m[1] == 11:
            expr[c] = m[2]
            for (cc, _), o in on.items():
                if cc == c:
                    o[1] = max(o[1], m[2])
            continue
        if k == 0xB0 and m[1] not in (7, 10, 64) or k in (0xA0, 0xD0, 0xE0):
            continue
        if k == 0x90 and m[2]:
            on[c, m[1]] = [e, expr[c]]
            e.append(on[c, m[1]])
        elif k in (0x80, 0x90):
            on.pop((c, m[1]), None)
            e[2] = bytes([0x90 | c, m[1], 0])
        out.append(e)
    for e in out:
        if len(e) > 3:  # note with the loudest expression value while it sounds
            m = e[2]
            e[2:] = [m[:2] + bytes([max(1, round(m[2] * e[3][1] / 127))])]
    return midifile.datei(div, [out], running=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("ziel")
    a.add_argument("midi", nargs="+")
    a.add_argument("--dos", help="eigene DOS-3.3-Diskette als Vorlage")
    a.add_argument("--original", action="store_true")
    o = a.parse_args()
    boot = open(o.dos, "rb").read() if o.dos else None
    code, src = build.program()
    d = Diskette.neu(boot[: 3 * 4096] if boot else build.boot_message(), ab=3)
    d.basic("HELLO", basictok.tokenize(re.sub(r"(?m)^(\d+\s+REM).*$", r"\1", src)))
    d.binaer("MIDIKERN", 0x2500, code)
    vorlage = Diskette(boot) if boot else None
    for e in vorlage.dateien() if boot else ():
        if vorlage.name(e) == "PLAY":
            d.schreibe("PLAY", vorlage.roh(e), e[2] & 127)
    names = set()
    for f in o.midi:
        raw = open(f, "rb").read()
        x = raw if o.original else slim(raw)
        n = (
            re.sub(r"[^A-Z0-9 ._-]", "", os.path.splitext(os.path.basename(f))[0].upper())[:22].strip()
            or "LIED"
        )
        n = n if n[0].isalpha() else "L" + n
        k = 1
        m = n
        while m in names:
            k += 1
            m = f"{n[:19]} {k}"
        names.add(m)
        need = (len(x) + 4 + 255) // 256 + 1
        if len(x) > 65000:
            sys.exit(f"{f}: {len(x)} Bytes sind zu gross (hoechstens 65000)")
        if need + 20 > len(d.freie()):
            sys.exit(f"{f}: passt nicht mehr auf die Diskette")
        d.binaer(m + ".MID", 0x2000, x)
        print(f"{m}.MID: {len(raw)} -> {len(x)} Bytes")
    open(o.ziel, "wb").write(d.d)
    print(f"{o.ziel}: noch {len(d.freie())} Sektoren ({len(d.freie())//4} KB) frei")


if __name__ == "__main__":
    main()
