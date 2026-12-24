#!/usr/bin/env python3
"""Assembles Player 8 and writes the system tracks: ../PC Tools/player_system.bin (tracks 0-3, 16 KB).

    python3 build_player.py

mc16werkzeug.py copies this file to every new player disk. Needs only Python 3.

Documentation: "4 Player 8 Manual and Internals.pdf", sections 6 (memory) and 7 (disk);
               "3 Playing Samples on the MC16.pdf", section 5 (engine)
Order: sample_engine.py generates the engine; its addresses are passed as symbols to loader.s, menu.s and
alf_player.s, which are assembled as one source; boot.s is separate. system() returns the
self-starting version, dos_file() the version for DOS 3.3 (dos_start.s in front of the same program)."""

import sys
import os

HD = os.path.dirname(os.path.abspath(__file__)) + "/"
TOOLS = HD + "../PC Tools/"
sys.path[:0] = [HD, TOOLS, HD + "../Common"]
import sample_engine as dk
import asm6502
import mc16werkzeug as mw

N, K, B = 74, 3, 3  # 74 cycles per value, 3 sample DACs, 3 slots per register write (Document 2, section 5)
STROM = 0x26  # first page of the event stream
ZEIT = dict(WRAMP=6, WCLAMP=11, WNOTE=14)  # time compensation of the ALF player (Document 4, section 3)


def assemble(lang):
    """Assemble all parts with the screen texts of a language ("de" or "en").
    Returns (boot sector, its symbols, memory image $0900-$FDFF, part 2 for $D000, symbols)"""
    code, kreuz = dk.lege(dk.engine(N, K, B, STROM, 0x60, (), [(0xC090, 0), (0xC0A0, 1), (0xC0B0, 2)]), 0x900)
    org, c, sym, lst = asm6502.assemble("\n".join(code))
    assert (
        org >= 0x965
        and org + len(c) <= dk.CODEENDE
        and kreuz < 1000
        and not [l for l in lst if " 03 4C" in l[:14]]
    )
    # jump table: one JMP per state and pointer set, used to return after a pointer change
    tab = [0] * 256
    assert 3 * len(dk.STATES) <= 128
    for h, cp in ((0, "A"), (128, "B")):
        for j, s in enumerate(dk.STATES):
            a = sym[s + cp]
            tab[h + 3 * j : h + 3 * j + 3] = [0x4C, a & 255, a >> 8]
    # the search pattern used by EINST at run time must match exactly the sample output instructions
    i = n = 0
    e = bytes(c)
    while i < len(e) - 5:
        if e[i] == 0x8E and e[i + 3] == 0x8D:
            assert e[i + 1] == (0x90, 0xA1, 0xB2)[n % 3] and e[i + 4] == (0x97, 0xA7, 0xB7)[n % 3]
            n += 1
            i += 6
        else:
            i += 1
    assert n == sum(" STX $C0" in l for l in code)
    q = "".join(
        f"{a} = {x}\n"
        for a, x in dict(
            GO=sym["GO"],
            GMA=sym["GMA"],
            GMB=sym["GMB"],
            STROM=STROM,
            STILLE=dk.SIL,
            NXT=dk.NXP * 256,
            ORD=dk.NXP * 256 + 256,
            CT0=dk.CTP * 256,
            ENG0=org,
            TABX=dk.TAB * 256,
            RDSEC=0x0804,
            **ZEIT,
        ).items()
    )
    bo, b, bs, _ = asm6502.assemble(open(HD + "boot.s").read())
    assert len(b) <= 256 and bs["RDSEC"] == 0x0804
    q += "NEUST = %d\n" % bs["NEUST"]
    o, m, s, _ = asm6502.assemble(
        q
        + "".join(
            open(HD + x).read() + "\n" for x in ("loader.s", "menu.s", f"texts_{lang}.s", "alf_player.s")
        )
        + "ENDEB = *\n"
    )
    l1 = s["ENDEH"] - 0xF100
    t1, t2 = m[:l1], m[l1:]
    assert s["ENDEH"] <= 0xFE00 and s["ENDEB"] <= 0xE000, (hex(s["ENDEH"]), hex(s["ENDEB"]))
    print(
        "Engine $%04X-$%04X, free bytes: part 1 %d, part 2 %d"
        % (org, org + len(c) - 1, 0xFE00 - s["ENDEH"], 0xE000 - s["ENDEB"])
    )
    mem = bytearray(65536)
    mem[org : org + len(c)] = c
    mem[dk.TAB * 256 : dk.TAB * 256 + 256] = bytes(tab)
    mem[0xF100 : 0xF100 + l1] = t1
    return b.ljust(256, b"\0"), bs, mem, t2.ljust(4096, b"\0"), s


def system(lang="de"):
    """Self-starting version: returns the four system tracks 0-3 as bytes, and the symbol table"""
    b, _, mem, t2, s = assemble(lang)
    # memory image -> sectors: boot sector, engine ($0900-$1FFF), part 1 ($F100-$FDFF), track 3 = part 2
    spuren = bytearray(4 * 4096)
    spuren[:256] = b
    for i, pg in enumerate([*range(9, 0x20), *range(0xF1, 0xFE)]):
        t, k = (0, 15 - i) if i < 15 else (1 + (i - 15) // 16, 15 - (i - 15) % 16)
        spuren[(t * 16 + k) * 256 : (t * 16 + k) * 256 + 256] = mem[pg * 256 : pg * 256 + 256]
    for i in range(16):
        k = 15 - i
        spuren[(3 * 16 + k) * 256 : (3 * 16 + k) * 256 + 256] = t2[i * 256 : i * 256 + 256]
    return bytes(spuren), s


def dos_file(lang="en"):
    """Version for DOS 3.3: returns (load address, program) for a binary file that is started with BRUN"""
    b, bs, mem, t2, s = assemble(lang)
    q = f"STARTD = {s['STARTD']}\nENT = {bs['ENT']}\n"
    org, stub, _, _ = asm6502.assemble(q + open(HD + "dos_start.s").read())
    assert len(stub) <= 256
    return org, stub.ljust(256, b"\0") + b + bytes(mem[0x900:0x2000] + mem[0xF100:0xFE00]) + t2


def leer(spuren):
    """Empty bootable disk with the player (tracks 0-3) and a DOS 3.3 directory (Document 4, section 7)"""
    d = bytearray(143360)
    d[: len(spuren)] = spuren
    for i in range(15):
        o = (17 * 16 + 15 - i) * 256
        if i < 14:
            d[o + 1], d[o + 2] = 17, 14 - i
    v = 17 * 4096
    d[v + 1 : v + 4] = bytes([17, 15, 3])
    d[v + 6] = 254
    d[v + 0x27] = 122
    d[v + 0x30] = 18
    d[v + 0x31] = 1
    d[v + 0x34 : v + 0x38] = bytes([35, 16, 0, 1])
    for t in range(4, 35):
        if t != 17:
            d[v + 0x38 + 4 * t : v + 0x3A + 4 * t] = b"\xff\xff"
    return mw.Diskette(d)


if __name__ == "__main__":
    sp, _ = system()
    open(TOOLS + "player_system.bin", "wb").write(sp)
