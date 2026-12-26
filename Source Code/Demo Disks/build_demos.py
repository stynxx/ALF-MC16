#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Builds the demo disks ../../Demos/STERNENFLUG.DSK (IIe with 128 KB) and STERNENPLUS.DSK (II+ with 48 KB): DOS 3.3 with
start menu, title picture with title music (INTRO), the player MP8 and songs.

    python3 build_demos.py

The songs are in ../Demo Songs (demo_songs.py), the ALF songs are taken over from the existing disks; pictures: title_128k.pbm and title_48k.pbm.
Documentation: "4 MP8 Manual and Internals.pdf", section 7."""

import os
import struct
import sys

HD = os.path.dirname(os.path.abspath(__file__)) + "/"
MP8 = HD + "../MP8/"
DEMOS = HD + "../../Demos/"
sys.path[:0] = [MP8, HD + "../Common", HD + "../../PC Tools", HD + "../DOS 3.3 Disk", HD + "../Demo Songs"]
import asm6502
import build_dos_disk
import build_player as bp
import demo_songs
import mc16werkzeug as mw
import mp8song
import sample_engine as dk

BUF = 0x3F00  # disk buffer of the intro
ZPB = 0x3E  # page with the zero page of the sample engine
# Pages of the engine: behind the picture ($4000-$5FFF). The player itself has them in front of its songs
LAGE = dict(TAB=0x60, MAP=0x62, CTP=0x63, SIL=0x66, NXP=0x67, SONG=0x68, CODEENDE=ZPB << 8)
SLOT = 2  # first card
SONGS = {True: "sternenflug", False: "sternenflug 8 voices"}
# Left out, no room: these ALF songs are on STERNENPLUS.DSK
WEG = {False: [], True: ["M:MARCH OF THE ALFWUMPS", "M:SANDRA'S EXOTIC DANCE!"]}


def zwischen(text, a, b):
    """Part of a source from the line that begins with a up to the line that begins with b"""
    i = text.index("\n" + a) + 1
    return text[i : text.index("\n" + b, i) + 1]


def bild(datei, doppelt):
    """Picture (PBM, 1 = black) as memory of hi-res page 2: [bytes of the auxiliary memory,] bytes of the main memory"""
    b = open(HD + datei, "rb").read()
    breite = 560 if doppelt else 280
    b = b[-(breite // 8 * 192) :]
    s = [bytearray(8192), bytearray(8192)]
    for y in range(192):
        a = (y & 7) * 1024 + (y >> 3 & 7) * 128 + (y >> 6) * 40
        z = [1 - (b[y * breite // 8 + (x >> 3)] >> (7 - (x & 7)) & 1) for x in range(breite)]
        for i in range(breite // 7):
            v = sum(p << k for k, p in enumerate(z[7 * i : 7 * i + 7]))
            if doppelt:
                s[i & 1][a + i // 2] = v
            else:
                s[1][a + i] = v
    return [bytes(x) for x in s] if doppelt else [bytes(s[1])]


def speicher(song, doppelt):
    """The memory when the title music starts: ({page: 256 bytes}, address of GO). It does what the loader of the player does.
    Three cards, and every voice has its own channel, so the ports are fixed (Document 4, section 5)"""
    s = mp8song.lies(song)
    benutzt = [0, 0, 0]
    smp = []
    for x in s.spuren:
        k = "LMR".index(x)
        smp.append((0xC080 + 16 * (SLOT + k), benutzt[k]))
        benutzt[k] += 1
    smp += [(0x02F0, 0)] * (3 - len(smp))
    kanal = [(k, c) for k in range(3) for c in range(benutzt[k], 3)]
    port = []
    for x in s.stereo:
        i = next(i for i, (k, _) in enumerate(kanal) if k == "LMR".index(x))
        k, c = kanal.pop(i)
        port.append(0x80 + 16 * (SLOT + k) + c)
    alt = {n: getattr(dk, n) for n in LAGE}
    try:
        for n, w in LAGE.items():
            setattr(dk, n, w)
        code, _ = dk.lege(dk.engine(bp.N, smp), 0x965)
        org, c, sym, _ = asm6502.assemble("\n".join(code))
        tab = bp.tabellen(sym)
    finally:
        for n, w in alt.items():
            setattr(dk, n, w)
    H = {}

    def setze(seite, b):
        for i in range(0, len(b), 256):
            assert seite + i // 256 not in H
            H[seite + i // 256] = bytearray(b[i : i + 256].ljust(256, b"\0"))

    setze(9, bytes(org - 0x900) + bytes(c))
    setze(LAGE["TAB"], tab)
    for i, (a, k) in enumerate(smp):
        w = (0x36, 0x76, 0xB6)[k]
        setze(LAGE["CTP"] + i, bytes([w, w - 6]) * 128)
    setze(LAGE["SIL"], bytes(256))

    def poke(a, v):
        H[a >> 8][a & 255] = v

    for x in "AB":
        poke(sym["QN" + x] + 1, 2 * (3 + len(port)))
        if len(port) > 6:
            poke(sym["EV" + x] + 1, sym["HF" + x] & 255)
            poke(sym["EV" + x] + 2, sym["HF" + x] >> 8)
    for v, p in enumerate(port):
        poke(sym[f"PV{v}"] + 1, p)
        poke(sym[f"PV{v}"] + 2, 0xC0)
        poke(dk.PRV + 2 * v, p)
        poke(dk.PRT + 2 * v, p + 4)
    for v in range(9):
        poke(dk.TIM + 2 * v, 1)
    for n in range(3):
        poke(dk.DACT + 2 * n, 2 * n)
    for n, x in enumerate((108, 108, 107, 108, 108, 107, 108, 108, 107, 108)):
        poke(dk.SEK + n, x)
    # song data: addresses count from their start
    D = bytearray(s.daten)
    n = D[0x500] | D[0x501] << 8
    for a in range(0x503, 0x502 + 2 * n, 2):
        D[a] += LAGE["SONG"] if D[a] else 0
    setze(LAGE["SONG"], D)
    # zero page of the engine from ORDL on
    zp = bytearray(90)
    zp[: 2 * (3 + len(port))] = D[0x502 : 0x502 + 2 * (3 + len(port))]
    for n in range(12):
        zp[dk.PTL - dk.ORDL + 2 * n + 1] = LAGE["SIL"]
        zp[dk.CNT - dk.ORDL + 2 * n] = 1
    setze(ZPB, zp)
    # samples: free pages below $C000 or in the language card
    nxt = bytearray(range(256))
    frei = [*range(LAGE["SONG"] + s.seiten, 0xC0)] + [*range(0xD0, 0xF0)] * doppelt
    for j, b in enumerate(s.samples):
        P = frei[: len(b) // 256]
        del frei[: len(P)]
        nxt[9 + j] = P[0]
        for i, p in enumerate(P):
            setze(p, b[256 * i : 256 * i + 256])
            nxt[p] = P[i + 1] if i + 1 < len(P) else LAGE["SIL"]
    setze(LAGE["NXP"], nxt)
    assert max(H) < 0xF0 and (doppelt or max(H) < 0xC0)
    return {p: bytes(b) for p, b in H.items()}, sym["GO"]


def stuecke(H, bilder):
    """Content of INTRO DATA (see intro2.s)"""
    aus = bytearray()

    def stueck(seite, b):
        aus.extend([seite, len(b) // 256, 0])
        aus.extend(mp8song.druecke(b"", b))

    for i, b in enumerate(bilder):
        stueck(0x40, b)
        if i + 1 < len(bilder):  # the half of the picture for the auxiliary memory comes first
            aus.extend([0x40, 0x20, 2])

    def bereiche(P):
        """Consecutive pages, at most 32 together, so that a key is noticed soon"""
        L = []
        for p in sorted(P):
            if L and L[-1][-1] == p - 1 and len(L[-1]) < 32:
                L[-1].append(p)
            else:
                L.append([p])
        return L

    for r in bereiche(H):
        stueck(r[0], b"".join(H[p] for p in r))
    aus.append(0)
    return bytes(aus)


def programm(doppelt, go):
    """The file INTRO for $2000"""
    lies = lambda f: open(f).read()
    loader, setup, wechsel = (bp.quelle(x) + "\n" for x in ("loader.s", "setup.s", "wechsel_dos.s"))
    _, boot, bs, _ = asm6502.assemble(bp.quelle("boot.s"))
    namen = loader[loader.index("LT     = $F0") : loader.index("; Directory DIR:")]
    q = lambda **k: "".join(f"{a} = {v}\n" for a, v in k.items())
    fest = q(ZPB=ZPB, DATEN=LAGE["SONG"] * 256, KO=4, BUF=BUF, RDSEC=bs["RDSEC"], NEUST=bs["NEUST"], GO=go, IOBSL=0xB7E9, STILLE=LAGE["SIL"])
    routinen = (
        zwischen(loader, "; Read the next data sector to (SQ)", "; Four lines of 40 characters")
        + zwischen(loader, "; Copy A bytes (1-255, 0 = 256)", "; ---- Load song DI")
        + wechsel[wechsel.index("; Find the file with the name at NAMEN+X") :]
    )
    _, t2, s2, _ = asm6502.assemble(fest + namen + lies(HD + "intro2.s") + routinen)
    assert len(t2) <= 1024, len(t2)
    kopf = zwischen(setup, "MEM    = $98", "       ORG $4000") + "PTR = $E0\n" + "       ORG $2000\n"
    start = zwischen(setup, "DOS    SEI", "; ---- How much memory?")
    assert start.count("BOOTQ") == 1
    pruefung = setup[setup.index("; Write Y to $2000") :]
    platz = 0x2300
    text = kopf + start.replace("BOOTQ", "BOOTS") + lies(HD + "intro.s") + pruefung
    # the memory test uses $2000 and $2400 of the auxiliary memory only; this program lies in main memory
    _, t1, _, _ = asm6502.assemble(
        q(LT=0xF0, LS=0xF1, BUF=BUF, RDSEC=bs["RDSEC"], BOOTS=platz, PROGL=platz + 256, DHGR=int(doppelt), ENT=bs["ENT"], TITEL=s2["TITEL"], WEG=s2["WEG"]) + text
    )
    assert len(t1) <= platz - 0x2000, len(t1)
    print(f"  INTRO: {len(t1)} + {len(t2)} of 1024 bytes")
    b = bytes(t1).ljust(platz - 0x2000, b"\0") + bytes(boot).ljust(256, b"\0") + bytes(t2).ljust(1024, b"\0")
    return struct.pack("<HH", 0x2000, len(b)) + b


def demo(name, doppelt):
    alt = mw.Diskette(open(DEMOS + name, "rb").read())
    titel, f = demo_songs.lied(SONGS[doppelt])
    H, go = speicher(f, doppelt)
    daten = stuecke(H, bild("title_128k.pbm" if doppelt else "title_48k.pbm", doppelt))
    D = mw.neue_diskette("en")
    D.loesche("HELLO")
    D.schreibe("HELLO", build_dos_disk.hello_demo(doppelt), 2)
    D.schreibe("INTRO", programm(doppelt, go))
    D.schreibe("INTRO DATA", struct.pack("<HH", 0x2000, len(daten)) + daten, schritt=mw.SCHRITT)
    D.schreibe(titel, f, schritt=mw.SCHRITT)
    for e in alt.dateien():
        n = alt.name(e)
        if n.startswith("M:") and n not in WEG[doppelt]:
            D.schreibe(n, alt.lies(n), 1)
    print(f"  {name}: INTRO DATA {len(daten)} bytes, {len(D.freie())} sectors free")
    return bytes(D.d)


def bauen():
    """{name: content} of both disks"""
    return {n: demo(n, g) for n, g in (("STERNENFLUG.DSK", True), ("STERNENPLUS.DSK", False))}


if __name__ == "__main__":
    for name, b in bauen().items():
        open(DEMOS + name, "wb").write(b)
