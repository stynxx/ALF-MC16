#!/usr/bin/env python3
# Creates a MIDI2ALF disk with your own MIDI files, which are slimmed down to what the converter needs.
#
#     python3 diskette.py target.dsk song1.mid song2.mid ... [--dos your_dos33_disk.dsk] [--original]
#
# With --dos the result is bootable: DOS 3.3 (and PLAY, if present) is copied from your own disk.
# Without it the result is a data disk; boot DOS 3.3 first, then RUN HELLO from this disk.
# Documentation: "5 Converters and Tools.pdf", section 10
"""Baut eine MIDI2ALF-Diskette (.dsk, DOS 3.3) mit eigenen MIDI-Dateien.
  python3 diskette.py ziel.dsk lied1.mid lied2.mid ...   [--dos vorlage.dsk] [--original]
DOS und (falls vorhanden) das Programm PLAY kommen aus der Vorlage. Ohne --dos entsteht eine Datendiskette:
zuerst DOS 3.3 booten, dann diese Diskette einlegen und RUN HELLO eingeben.
MIDI-Dateien werden verschlankt (nur was der Konverter braucht); --original laesst sie, wie sie sind."""

import sys
import os
import re
import struct
import argparse
import build_midi2alf as build
import basictok
import dos33


def vlq(v):
    b = [v & 127]
    while v > 127:
        v >>= 7
        b.append(v & 127 | 128)
    return bytes(reversed(b))


def slim(d):
    """One track, running status; CC11 curves are reduced to the loudest level in the velocity."""
    hl, fmt, ntr, div = struct.unpack(">IHHH", d[4:14])
    pos = 8 + hl
    ev = []
    order = 0
    assert d[:4] == b"MThd" and fmt < 2 and not div & 0x8000, "kein brauchbares MIDI (Format 0/1)"
    for tr in range(ntr):
        n = struct.unpack(">I", d[pos + 4 : pos + 8])[0]
        i = pos + 8
        end = i + n
        pos = end
        t = 0
        st = 0

        def var():
            nonlocal i
            v = 0
            while True:
                b = d[i]
                i += 1
                v = v << 7 | b & 127
                if not b & 128:
                    return v

        while i < end:
            t += var()
            if d[i] & 128:
                st = d[i]
                i += 1
            if st == 0xFF:
                k = d[i]
                i += 1
                n = var()
                x = d[i : i + n]
                i += n
                if k in (0x51, 0x58, 1) or k == 3 and tr == 0:
                    ev.append([t, 0, order, bytes([0xFF, k]) + vlq(n) + x])
            elif st in (0xF0, 0xF7):
                n = var()
                i += n
            else:
                k = 1 if st & 0xF0 in (0xC0, 0xD0) else 2
                ev.append([t, 1, order, bytes([st]) + d[i : i + k]])
                i += k
            order += 1
    by = {}  # double format (Microsoft 1992): channels 11-16 are a copy of 1-10
    for e in ev:
        m = e[3]
        if m[0] & 0xF0 == 0x90 and m[2]:
            by.setdefault(m[0] & 15, set()).add((e[0], m[1]))
    dop = {
        c
        for c in range(10, 16)
        if c in by
        and len(by[c]) >= 8
        and any(o in by and len(by[c] & by[o]) >= 0.9 * len(by[c]) for o in range(10))
    }
    if dop:
        print(
            "  Doppelformat: Kanal", ", ".join(str(c + 1) for c in sorted(dop)), "sind Kopien und entfallen"
        )
    ev = [e for e in ev if e[3][0] == 0xFF or e[3][0] & 15 not in dop]
    ev.sort(key=lambda e: (e[0], e[2]))
    expr = [127] * 16
    on = {}
    out = []
    for e in ev:
        m = e[3]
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
            e[3] = bytes([0x90 | c, m[1], 0])
        out.append(e)
    b = bytearray()
    last = 0
    st = 0
    for e in out:
        m = e[3]
        if len(e) > 4:
            m = m[:2] + bytes([max(1, round(m[2] * e[4][1] / 127))])
        b += vlq(e[0] - last)
        last = e[0]
        if m[0] == 0xFF:
            st = 0
            b += m
        else:
            b += m[1:] if m[0] == st else m
            st = m[0]
    b += b"\0\xff\x2f\0"
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, div) + b"MTrk" + struct.pack(">I", len(b)) + bytes(b)


def files(img):
    at = lambda t, s: img[(t * 16 + s) * 256 : (t * 16 + s) * 256 + 256]
    v = at(17, 0)
    t, s = v[1], v[2]
    while t:
        c = at(t, s)
        for i in range(11, 256, 35):
            e = c[i : i + 35]
            if e[0] in (0, 255):
                continue
            a, b = e[0], e[1]
            r = b""
            while a:
                l = at(a, b)
                for j in range(12, 256, 2):
                    if l[j] or l[j + 1]:
                        r += at(l[j], l[j + 1])
                a, b = l[1], l[2]
            yield bytes(x & 127 for x in e[3:33]).decode("latin1").rstrip(), e[2] & 127, r
        t, s = c[1], c[2]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("ziel")
    a.add_argument("midi", nargs="+")
    a.add_argument("--dos", help="eigene DOS-3.3-Diskette als Vorlage")
    a.add_argument("--original", action="store_true")
    o = a.parse_args()
    boot = open(o.dos, "rb").read() if o.dos else None
    code, src = build.program()
    d = dos33.Disk(boot)
    if not boot:
        d.d[:256] = build.boot_message()
    d.basic("HELLO", basictok.tokenize(re.sub(r"(?m)^(\d+\s+REM).*$", r"\1", src)))
    d.binary("MIDIKERN", 0x2500, code)
    for n, t, r in files(boot) if boot else ():
        if n == "PLAY":
            d.add("PLAY", t, r)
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
        if need + 20 > d.free():
            sys.exit(f"{f}: passt nicht mehr auf die Diskette")
        d.binary(m + ".MID", 0x2000, x)
        print(f"{m}.MID: {len(raw)} -> {len(x)} Bytes")
    open(o.ziel, "wb").write(d.image())
    print(f"{o.ziel}: noch {d.free()} Sektoren ({d.free()//4} KB) frei")


if __name__ == "__main__":
    main()
