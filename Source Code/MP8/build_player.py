#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Assembles the players MP8.MC (songs with samples) and AMP (original ALF songs) for DOS 3.3 and for ProDOS, with German and
with English texts, to files in ../PC Tools: mp8mc_dos_de.bin and so on.

    python3 build_player.py

mc16werkzeug.py and prodisk.py copy them to the disks. Needs only Python 3.

Documentation: "4 MP8 Manual and Internals.pdf", sections 6 (memory) and 7 (disk);
               "3 Playing Samples on the MC16.pdf", section 5 (engine)
All versions come from the same sources, see quelle(). Order: sample_engine.py generates the engine; its addresses are passed
as symbols to loader.s, menu.s, alf_player.s and controller.s, which are assembled as one source, once for computers with language
card and once for 48K; the differences become a list that setup.s applies. All of this is compressed; setup.s unpacks it. boot.s is the boot sector; with DOS 3.3 only its disk
routine is used."""

import sys
import os

HD = os.path.dirname(os.path.abspath(__file__)) + "/"
TOOLS = HD + "../../PC Tools/"
sys.path[:0] = [HD, TOOLS, HD + "../Common"]
import sample_engine as dk
import asm6502
import mp8song

N = mp8song.TAKTE  # cycles per sample value (Document 2, section 6)
ALF = 0x2500  # AMP: address of the ALF song
UHR = (0x5DC, 0x5DB, 0x5D9)  # places of the clock on the screen: seconds, tens, minutes (ZUHR in menu.s)
HOCH = 0x8000  # setup.s unpacks the parts for the language card to this address
ZEIT = dict(WRAMP=6, WCLAMP=11, WNOTE=14)  # time compensation of the ALF player (Document 4, section 3)


def tabellen(sym):
    """Pages TAB and MAP of the engine: a JMP per state and pointer set for the return after a pointer change, and the table that turns
    level + loudness into a volume byte. The pages behind them are filled by setup.s and by the loader"""
    tab = bytearray(512)
    for h, cp in ((0, "A"), (256, "B")):
        for j, s in enumerate(dk.STATES):
            a = sym[s + cp]
            tab[h + 3 * j : h + 3 * j + 3] = [0x4C, a & 255, a >> 8]
    assert dk.MAP == dk.TAB + 2
    return bytes(tab) + mp8song.lautstaerken()


def quelle(name, system="DOS", player="MP8"):
    """Source text for one system (DOS, PRODOS) and player (MP8, AMP): lines between ;#IF X and ;#ELSE or ;#END only if X is
    one of them, ;#INSERT x: file x_dos.s or x_prodos.s"""
    aus, gilt = [], [True]
    with open(HD + name) as f:
        zeilen = f.read().split("\n")
    for z in zeilen:
        w = z.split()
        if w[:1] == [";#IF"]:
            gilt.append(w[1] in (system, player))
        elif w[:1] == [";#ELSE"]:
            gilt[-1] = not gilt[-1]
        elif w[:1] == [";#END"]:
            gilt.pop()
        elif all(gilt):
            aus.append(quelle(f"{w[1]}_{system.lower()}.s", system, player) if w[:1] == [";#INSERT"] else z)
    assert gilt == [True], name
    return "\n".join(aus)


def engine_fuer_mp8():
    """The engine for the MC16 with default addresses: (first address, code, symbols, table for the returns)"""
    code, kreuz = dk.lege(dk.engine(N, [(0xC090, 0), (0xC0A0, 1)], UHR), 0x965)
    org, c, sym, lst = asm6502.assemble("\n".join(code))
    m = [z.split()[0] for z in code if z[:1].isalpha() and "=" not in z]
    assert len(m) == len(set(m)), ("label defined twice", {x for x in m if m.count(x) > 1})
    assert org >= 0x965 and org + len(c) <= dk.CODEENDE and kreuz == 0 and not [l for l in lst if " 03 4C" in l[:14]]
    # the search pattern used by EINST at run time must match exactly the sample output instructions
    i = n = 0
    e = bytes(c)
    while i < len(e) - 5:
        if e[i] == 0x8E and e[i + 3] == 0x8D:
            assert e[i + 1] == (0x90, 0xA1)[n % 2] and e[i + 4] == (0x97, 0xA7)[n % 2]
            n += 1
            i += 6
        else:
            i += 1
    assert n == sum(" STX $C0" in l for l in code)
    return org, c, sym, tabellen(sym)


def aenderungen(x, y):
    """List of changes from x to y for setup.s, and the place of the last one. (Number of bytes since the last change, new
    value); 255: 254 bytes without change"""
    assert len(x) == len(y)
    liste = bytearray()
    p = 0
    for i in range(len(x)):
        if x[i] != y[i]:
            while i - p > 253:
                liste.append(255)
                p += 254
            liste += bytes([i - p, y[i]])
            p = i
    return bytes(liste), p


def assemble(lang, system="DOS", player="MP8"):
    """Assemble all parts with the screen texts of a language ("de" or "en") for DOS 3.3 or PRODOS (needs 64K); player: MP8
    (songs with samples) or AMP (original ALF songs). Returns (page $0800 for the disk, program for $4000 on in whole pages,
    page that moves it there under ProDOS, symbols of the 64K form, symbols of the 48K form)"""
    zeile = lambda d: "".join(f"{a} = {x}\n" for a, x in d.items())
    q = zeile(dict(DATEN=dk.SONG * 256, STILLE=dk.SIL, NXT=dk.NXP * 256, ORD=ALF, CT0=dk.CTP * 256, TABX=dk.TAB * 256, **ZEIT))
    if player == "MP8":
        org, c, sym, tab = engine_fuer_mp8()
        namen = ("GO", "QNA", "QNB", *(f"PV{v}{c}" for c in "AB" for v in range(9)), *(f"SW{i}{c}" for c in "AB" for i in range(4)))
        q += zeile(dict(ENG0=org, **{n: sym[n] for n in namen}))
    else:
        org, c, tab = 0x900, b"", b""
    if system == "DOS":
        laedt = {"de": f"{player} WIRD GELADEN", "en": f"{player} IS LOADING"}[lang]
        _, b, bs, _ = asm6502.assemble(quelle("boot.s").replace("MP8 WIRD GELADEN", laedt.ljust(16)))
        assert bs["RDSEC"] == 0x0804
        q += zeile(dict(RDSEC=bs["RDSEC"], NEUST=bs["NEUST"], KO=4))
    else:
        _, b, bs, _ = asm6502.assemble("BUF = $0200\n" + quelle("boot_prodos.s", system))
        q += zeile({x: bs[x] for x in ("RDBLK", "TREIB", "BNKN", "NEUST", "STEU")}) + "KO = 0\n"
    assert len(b) <= 256
    lies = lambda x: quelle(x, system, player) + "\n"
    # the ALF player comes first: its speed depends on its place in the page, which is now the same everywhere
    teil2 = ([] if player == "MP8" else ["alf_player.s"]) + ["menu.s", f"texts_{lang}.s"]
    text = lies("loader.s") + "       ORG TEIL2\n" + "".join(map(lies, teil2)) + "ENDEB = *\n" + lies("controller.s")
    m = [z.split()[0] for z in text.split("\n") if z[:1].isalpha()]
    assert len(m) == len(set(m)), ("label defined twice", {x for x in m if m.count(x) > 1})

    def teile(**k):
        """Parts 1, 2 and 3 for the given addresses"""
        _, m, s, _ = asm6502.assemble(q + zeile(k) + text)
        l1 = s["ENDEH"] - k["PROG"]
        l2 = l1 + s["ENDEB"] - k["TEIL2"]
        t = [m[:l1], m[l1:l2]]
        return [x.ljust(-(-len(x) // 256) * 256, b"\0") for x in t], s, m[l2:]

    t3 = org + len(c)
    lage = dict(PROG=0xF100, TEIL2=0xD000, BNKA=0xC08B, BNKB=0xC083, LCANF=0xD0, BUF=0xFE00, DIR=0xBA00, DIRG=0xBB, TEIL3=t3)
    if system != "DOS":  # a block of 512 bytes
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
            PROG=o * 256, TEIL2=(o + n1) * 256, BNKA=0x100, BNKB=0x100, LCANF=0xF2, BUF=(o - 1) * 256, DIR=(o - 7) * 256, DIRG=o - 6, TEIL3=t3
        )
        assert uhr == uhr48
        liste, p = aenderungen(x, b"".join(t48))
    unten = bytes(c.rjust(len(c) + org - 0x900, b"\0") + uhr)  # for $0900 on: engine and part 3
    if tab:
        assert t3 + len(uhr) <= dk.TAB * 256, (len(uhr), hex(t3))
        unten = unten.ljust(dk.TAB * 256 - 0x900, b"\0") + tab
    unten = unten.ljust(-(-len(unten) // 256) * 256, b"\0")
    # Both parts are compressed. setup.s unpacks the first one to its place, the second one to HOCH, from where it is copied
    ns = 3  # pages for setup.s
    p1, p2 = mp8song.druecke(b"", unten), mp8song.druecke(b"", x + liste)
    n = ns + (len(p1) + len(p2) + 255) // 256
    k = dict(P64=0xF100, P48=o * 256, N1=n1, N2=n2, ENT=bs.get("ENT", 0), IMAGE=HOCH, LASTB=HOCH + p, LIST=HOCH + len(x))
    k.update(STILLE=dk.SIL, PACK=0x4000 + ns * 256, ENDE1=0x900 + len(unten), ENDE2=HOCH + len(x) + len(liste), BOOTQ=0x4000 + n * 256, ANZ=n + 1)
    assert HOCH + len(x) + len(liste) <= o * 256 and 0x4000 + n * 256 + 256 <= HOCH and len(unten) <= 0x4000 - 0x900
    _, st, ss, _ = asm6502.assemble(zeile(k) + quelle("setup.s", system))
    umzug = b""
    if system != "DOS":
        u = ss["UMZE"] - 0x2000
        umzug, st = st[:u].ljust(256, b"\0"), st[u:]
    assert len(st) <= ns * 256, len(st)
    print(
        "%s %s: %d pages, part 1 %d of %d bytes, part 2 %d of 4096, list %d, %d pages for songs with 48K, %d with 64K"
        % (player, system, n + 1, s["ENDEH"] - 0xF100, n1 * 256, s["ENDEB"] - 0xD000, len(liste), o - 7 - dk.SONG, 0xBA - dk.SONG + 0x21)
    )
    assert n <= 63
    if player == "MP8":
        assert mp8song.SPEICHER == {48: (o - 7 - dk.SONG if system == "DOS" else mp8song.SPEICHER[48][0], 0), 64: (0xBA - dk.SONG, 33), 128: (0xBA - dk.SONG, 33)}
        assert mp8song.HILFS == 0xC0 - dk.SONG - 5
    return b.ljust(256, b"\0"), (st.ljust(ns * 256, b"\0") + p1 + p2).ljust(n * 256, b"\0"), umzug, s, s48


def dos_file(lang="en", player="MP8"):
    """Version for DOS 3.3: program for a binary file that is loaded to $4000 and started with BRUN. Page $0800 comes last"""
    b, bild, *_ = assemble(lang, "DOS", player)
    return bild + b


def prodos_file(lang="en", player="MP8"):
    """Version for ProDOS: content of a file of type SYS, which is loaded to $2000"""
    b, bild, umzug, *_ = assemble(lang, "PRODOS", player)
    return umzug + bild + b


NAMEN = {"MP8": "mp8mc", "AMP": "amp"}  # beginning of the file names in PC Tools


def alle():
    """All files for PC Tools: {name: content}"""
    return {
        f"{NAMEN[p]}_{art}_{lang}.bin": f(lang, p)
        for p in NAMEN
        for art, f in (("dos", dos_file), ("prodos", prodos_file))
        for lang in ("de", "en")
    }


if __name__ == "__main__":
    for name, inhalt in alle().items():
        with open(TOOLS + name, "wb") as f:
            f.write(inhalt)
