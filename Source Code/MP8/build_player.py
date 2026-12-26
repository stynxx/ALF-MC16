#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Assembles MP8 (Music Player 8) and writes the system tracks (tracks 0-3, 16 KB) with German and with English texts:
../PC Tools/player_system.bin and player_system_en.bin.

    python3 build_player.py

mc16werkzeug.py copies one of them to every new player disk. Needs only Python 3.

Documentation: "4 MP8 Manual and Internals.pdf", sections 6 (memory) and 7 (disk);
               "3 Playing Samples on the MC16.pdf", section 5 (engine)
Order: sample_engine.py generates the engine; its addresses are passed as symbols to loader.s, menu.s,
alf_player.s and clock.s, which are assembled as one source, once for computers with language card and once for 48K; the
differences become a list that setup.s applies. boot.s is the boot sector. system() returns the self-starting
version, dos_file() the version for DOS 3.3."""

import sys
import os

HD = os.path.dirname(os.path.abspath(__file__)) + "/"
TOOLS = HD + "../../PC Tools/"
sys.path[:0] = [HD, TOOLS, HD + "../Common"]
import sample_engine as dk
import asm6502

N, K, B = 74, 3, 3  # 74 cycles per value, 3 sample DACs, 3 slots per register write (Document 2, section 5)
STROM = 0x26  # first page of the event stream
ZEIT = dict(WRAMP=6, WCLAMP=11, WNOTE=14)  # time compensation of the ALF player (Document 4, section 3)


def sprungtabelle(sym):
    """Page TAB of the engine: one JMP per state and pointer set, used to return after a pointer change"""
    tab = [0] * 256
    assert 3 * len(dk.STATES) <= 128
    for h, cp in ((0, "A"), (128, "B")):
        for j, s in enumerate(dk.STATES):
            a = sym[s + cp]
            tab[h + 3 * j : h + 3 * j + 3] = [0x4C, a & 255, a >> 8]
    return bytes(tab)


def quelle(name, system="DOS"):
    """Source text for one system: lines between ;#IF X and ;#ELSE or ;#END only for system X, ;#INSERT x: file x_system.s"""
    aus, gilt = [], [True]
    with open(HD + name) as f:
        zeilen = f.read().split("\n")
    for z in zeilen:
        w = z.split()
        if w[:1] == [";#IF"]:
            gilt.append(w[1] == system)
        elif w[:1] == [";#ELSE"]:
            gilt[-1] = not gilt[-1]
        elif w[:1] == [";#END"]:
            gilt.pop()
        elif all(gilt):
            aus.append(quelle(f"{w[1]}_{system.lower()}.s", system) if w[:1] == [";#INSERT"] and system != "DOS" else z)
    assert gilt == [True], name
    return "\n".join(aus)


def assemble(lang, system="DOS"):
    """Assemble all parts with the screen texts of a language ("de" or "en") for DOS 3.3 or PRODOS (needs 64K).
    Returns (boot sector, image for $4000-$7EFF, symbols of the 64K form, symbols of the 48K form)"""
    code, kreuz = dk.lege(dk.engine(N, K, B, STROM, 0x60, (), [(0xC090, 0), (0xC0A0, 1), (0xC0B0, 2)]), 0x965)
    org, c, sym, lst = asm6502.assemble("\n".join(code))
    m = [z.split()[0] for z in code if z[:1].isalpha() and "=" not in z]
    assert len(m) == len(set(m)), ("label defined twice", {x for x in m if m.count(x) > 1})
    assert (
        org >= 0x965
        and org + len(c) <= dk.CODEENDE
        and kreuz == 0
        and not [l for l in lst if " 03 4C" in l[:14]]
    )
    tab = sprungtabelle(sym)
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
            GBA=sym["GBA"],
            GBB=sym["GBB"],
            **{n: sym[n] for n in ("UEA", "UEB", "TZA", "TZB", "TMA", "TMB")},
            **{f"ZA{i}{c}": sym[f"ZA{i}{c}"] for i in (1, 2, 3) for c in "AB"},
            STROM=STROM,
            STILLE=dk.SIL,
            NXT=dk.NXP * 256,
            ORD=dk.NXP * 256 + 256,
            CT0=dk.CTP * 256,
            ENG0=org,
            TABX=dk.TAB * 256,
            **ZEIT,
        ).items()
    )
    if system == "DOS":
        _, b, bs, _ = asm6502.assemble(quelle("boot.s").replace("WIRD GELADEN", "WIRD GELADEN" if lang == "de" else "IS LOADING  "))
        assert bs["RDSEC"] == 0x0804
        q += f"RDSEC = {bs['RDSEC']}\nNEUST = {bs['NEUST']}\nKO = 4\n"
    else:
        _, b, bs, _ = asm6502.assemble("BUF = $0200\n" + quelle("boot_prodos.s", system))
        q += "".join(f"{x} = {bs[x]}\n" for x in ("RDBLK", "TREIB", "BNKN", "NEUST", "STEU")) + "KO = 0\n"
    assert len(b) <= 256
    text = "".join(quelle(x, system) + "\n" for x in ("loader.s", "menu.s", f"texts_{lang}.s", "alf_player.s")) + "ENDEB = *\n" + quelle("clock.s", system)

    m = [z.split()[0] for z in text.split("\n") if z[:1].isalpha()]
    assert len(m) == len(set(m)), ("label defined twice", {x for x in m if m.count(x) > 1})

    def teile(**k):
        """Parts 1, 2 and 3 for the given addresses"""
        _, m, s, _ = asm6502.assemble(q + "".join(f"{a} = {x}\n" for a, x in k.items()) + text)
        l1 = s["ENDEH"] - k["PROG"]
        l2 = l1 + s["ENDEB"] - k["TEIL2"]
        t = [m[:l1], m[l1:l2]]
        return [x.ljust(-(-len(x) // 256) * 256, b"\0") for x in t], s, m[l2:]

    lage = dict(PROG=0xF100, TEIL2=0xD000, BNKA=0xC08B, BNKB=0xC083, LCANF=0xD0, BUF=0xFE00, UBUF=0xFE00, DIR=0xBA00, DIRG=0xBB, TEIL3=org + len(c))
    if system != "DOS":  # a block of 512 bytes; UBUF is only the table of the clock
        lage["BUF"] = 0x0200
    t64, s, uhr = teile(**lage)
    n1, n2 = (len(x) // 256 for x in t64)
    assert n1 <= 13 and n2 <= 16, (hex(s["ENDEH"]), hex(s["ENDEB"]))
    x = b"".join(t64)
    o, p, s48, liste = 0xC0, len(x) - 1, s, b""
    if system == "DOS":
        # 48K: directory (6 pages), disk buffer, part 1, part 2 up to $BFFF. BNKA/BNKB: a harmless address
        o = 0xC0 - n1 - n2
        t48, s48, uhr48 = teile(
            PROG=o * 256, TEIL2=(o + n1) * 256, BNKA=0x100, BNKB=0x100, LCANF=0xF2, BUF=(o - 1) * 256, UBUF=(o - 1) * 256, DIR=(o - 7) * 256, DIRG=o - 6, TEIL3=org + len(c)
        )
        assert uhr == uhr48 and org + len(c) + len(uhr) <= dk.TAB * 256, (len(uhr), hex(org + len(c)))
        y = b"".join(t48)
        assert len(x) == len(y)
        # list of changes: (number of bytes since the last change, new value); 255: 254 bytes without change
        liste = bytearray()
        p = 0
        for i in range(len(x)):
            if x[i] != y[i]:
                while i - p > 253:
                    liste.append(255)
                    p += 254
                liste += bytes([i - p, y[i]])
                p = i
    else:
        assert org + len(c) + len(uhr) <= dk.TAB * 256
    engine = bytes(c.rjust(len(c) + org - 0x900, b"\0") + uhr).ljust(dk.TAB * 256 - 0x900, b"\0") + bytes(tab)
    k = dict(P64=0xF100, P48=o * 256, N1=n1, N2=n2, ENT=bs.get("ENT", 0))
    ns = 2
    k.update(IMAGE=0x4000 + ns * 256, LASTB=0x4000 + ns * 256 + len(engine) + p)
    k["LIST"] = k["IMAGE"] + len(engine) + len(x)
    _, st, ss, _ = asm6502.assemble("".join(f"{a} = {v}\n" for a, v in k.items()) + quelle("setup.s", system))
    if system != "DOS":
        n = ss["UMZE"] - 0x2000
        b, st = b.ljust(256, b"\0") + st[:n].ljust(256, b"\0"), st[n:]  # prodos_file() puts it in front
    assert len(st) <= ns * 256, len(st)
    bild = st.ljust(ns * 256, b"\0") + engine + x + liste
    print(
        "%s: engine $%04X-$%04X, part 1 %d of %d bytes, part 2 %d of 4096, list %d, free in the image: %d bytes, 48K: %d pages"
        % (system, org, org + len(c) - 1, s["ENDEH"] - 0xF100, n1 * 256, s["ENDEB"] - 0xD000, len(liste), 63 * 256 - len(bild), o - 7 - 0x25)
    )
    assert len(bild) <= 63 * 256
    return b.ljust(256, b"\0"), bild.ljust(63 * 256, b"\0"), s, s48


def system(lang="de"):
    """Self-starting version: returns the four system tracks 0-3 as bytes, and the symbol table"""
    b, bild, s, _ = assemble(lang)
    spuren = bytearray(4 * 4096)
    spuren[:256] = b
    for i in range(63):
        t, k = (0, 15 - i) if i < 15 else (1 + (i - 15) // 16, 15 - (i - 15) % 16)
        spuren[(t * 16 + k) * 256 : (t * 16 + k) * 256 + 256] = bild[i * 256 : i * 256 + 256]
    return bytes(spuren), s


def dos_file(lang="en"):
    """Version for DOS 3.3: returns (load address, program) for a binary file that is started with BRUN"""
    b, bild, _, _ = assemble(lang)
    return 0x4000, bild + b


def prodos_file(lang="en"):
    """Version for ProDOS: content of a file of type SYS, which is loaded to $2000"""
    b, bild, _, _ = assemble(lang, "PRODOS")
    return b[256:] + bild + b[:256]


if __name__ == "__main__":
    for lang, n in (("de", ""), ("en", "_en")):
        sp, _ = system(lang)
        open(TOOLS + f"player_system{n}.bin", "wb").write(sp)
