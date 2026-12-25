# (2026) VMM - Vintage Micro Music
"""Builds the two programs of MIDI2ALF from their sources; diskette.py puts them on a disk.

  kern.s             machine-language core, on the disk as MIDIKERN (type B, $2500)
  english.txt        English screen texts
  midi2alf.bas.txt   Applesoft program, on the disk as HELLO; names in braces are addresses in kern.s

Documentation: "5 Converters and Tools.pdf", section 10"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Common"))
import asm6502

H = os.path.dirname(os.path.abspath(__file__)) + "/"


def english(src):
    """Replace the German screen texts by those in english.txt"""
    for l in open(H + "english.txt").read().split("\n"):
        if l and l[0] != "#":
            a, b = l.split("|")
            assert a in src, a
            src = src.replace(a, b)
    return src


def program(p1=0.30, p2=0.007, p3=0.012, lang="de"):
    """Returns (core, BASIC source). p1-p3: seconds per sector, note read and note written, for the time display"""
    org, code, sym, _ = asm6502.assemble(open(H + "kern.s").read())
    src = open(H + "midi2alf.bas.txt").read()
    if lang == "en":
        src = english(src)
    ent = {
        n: org + 3 * i
        for i, n in enumerate(
            "OPENIN PARSE ALLOC OPENOUT PUTS EMIT FINISH CLOSEIN MEMTEST FREESEC PARTGO".split()
        )
    }

    def sub(m):
        n, off = m[1], int(m[2] or 0)
        if n == "OPENIN<":
            return str(sym["OPENIN"] & 255)
        if n in ("P1", "P2", "P3"):
            return ("%.4f" % dict(P1=p1, P2=p2, P3=p3)[n]).lstrip("0").rstrip("0")
        if n == "MAX48":
            return str((0x9600 - sym["TABLE"]) // 10)
        return str((ent[n] if n in ent else sym[n]) + off)

    return code, re.sub(r"\{([A-Z0-9]+<?)\}(\+\d+)?", sub, src)


def boot_message():
    """Boot sector for disks without DOS: prints a message instead of hanging"""
    _, code, _, _ = asm6502.assemble("""
        ORG $0800
        DB 1               ; number of sectors loaded by the ROM
        LDX $2B
        LDA $C088,X        ; motor off
        JSR $FC58          ; HOME
        LDX #0
LOOP    LDA TEXT,X
        BEQ STOP
        ORA #$80
        JSR $FDED          ; COUT
        INX
        BNE LOOP
STOP    JMP STOP
TEXT    DB "NO DOS ON THIS DISK.",13,"BOOT DOS 3.3 FIRST. THEN INSERT THIS",13,"DISK AND TYPE  RUN HELLO",0
""")
    return code.ljust(256, b"\0")
