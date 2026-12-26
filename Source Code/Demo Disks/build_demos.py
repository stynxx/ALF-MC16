#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Builds the demo disks ../../Demos/STERNENFLUG.DSK (IIe with 128 KB) and STERNENPLUS.DSK (II+ with 48 KB): DOS 3.3 with
start menu, title picture with title music (INTRO), the player MP8 and songs.

    python3 build_demos.py

Songs, samples and ALF songs are taken over from the existing disks; pictures: title_128k.pbm and title_48k.pbm.
Documentation: "4 MP8 Manual and Internals.pdf", section 7."""

import os
import struct
import sys

HD = os.path.dirname(os.path.abspath(__file__)) + "/"
MP8 = HD + "../MP8/"
DEMOS = HD + "../../Demos/"
sys.path[:0] = [MP8, HD + "../Common", HD + "../../PC Tools", HD + "../DOS 3.3 Disk"]
import asm6502
import build_dos_disk
import build_player as bp
import mc16werkzeug as mw
import sample_engine as dk

BUF = 0x3F00  # disk buffer of the intro
STROM = 0x60  # first page of the event stream
SLOT = 2  # first card
# Left out, no room: the test song is on Binaries/MP8.dsk, the ALF songs on STERNENPLUS.DSK
WEG = {False: ["SONG DREI SAMPLES"], True: ["SONG DREI SAMPLES", "M:MARCH OF THE ALFWUMPS", "M:SANDRA'S EXOTIC DANCE!"]}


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


def speicher(song, samples, doppelt):
    """The memory when the title music starts: ({page: 256 bytes} main memory, the same for auxiliary memory, address of GO).
    Three cards, and every voice has its own channel, so the ports are fixed (Document 4, section 5)"""
    s = mw.song_lesen(song)
    m = s["seiten"]
    halb = (m + 1) // 2 if doppelt else m
    benutzt = [0, 0, 0]
    smp = []
    for x in s["spuren"]:
        k = "LMR".index(x)
        smp.append((0xC080 + 16 * (SLOT + k), benutzt[k]))
        benutzt[k] += 1
    smp += [(0x02F0, 0)] * (3 - len(smp))
    kanal = [(k, c) for k in range(3) for c in range(benutzt[k], 3)]
    port = []
    for x in s["stereo"]:
        i = next(i for i, (k, _) in enumerate(kanal) if k == "LMR".index(x))
        k, c = kanal.pop(i)
        port.append(0x80 + 16 * (SLOT + k) + c)
    # sample engine for these addresses
    karten = [16 * (SLOT + k) for k in range(3)]
    code, _ = dk.lege(dk.engine(bp.N, bp.K, bp.B, STROM, STROM + halb, karten, smp), 0x900)
    org, c, sym, _ = asm6502.assemble("\n".join(code))
    assert org + len(c) <= dk.CODEENDE
    H = {}

    def setze(seite, b):
        for i in range(0, len(b), 256):
            assert seite + i // 256 not in H
            H[seite + i // 256] = bytearray(b[i : i + 256].ljust(256, b"\0"))

    setze(org >> 8, bytes(org & 255) + bytes(c))
    for p in range((org + len(c) + 255) >> 8, dk.TAB):
        setze(p, bytes(256))

    def poke(a, v):
        H[a >> 8][a & 255] = v

    poke(sym["GMA"] + 1, halb)
    poke(sym["GMB"] + 1, halb)
    setze(dk.TAB, bp.sprungtabelle(sym))
    for i, (a, k) in enumerate(smp):
        w = (0x36, 0x76, 0xB6)[k]
        setze(dk.CTP + i, bytes([w, w - 6]) * 128)
    setze(dk.SIL, bytes(256))
    nxt = bytearray(range(256))
    # samples: free pages, all of them in main memory below $C000 or in the language card
    frei = [*range(0x26, BUF >> 8), *range(STROM + 2 * halb + doppelt, 0xC0)] + [*range(0xD0, 0xF0)] * doppelt
    erste = []
    for n in s["samples"]:
        b = mw.sample_lesen(samples[n])
        P = frei[: -(-len(b) // 256)]
        del frei[: len(P)]
        erste.append(P[0])
        for i, p in enumerate(P):
            setze(p, b[256 * i : 256 * i + 256])
            nxt[p] = P[i + 1] if i + 1 < len(P) else dk.SIL
    setze(dk.NXP, nxt)
    # event stream: logical voices and tracks -> ports and first pages
    C, W = bytearray(s["codes"]), bytearray(s["werte"])
    i = 0
    while i < len(C):
        p = C[i]
        if p & 128:
            C[i] = port[p & 15]
        elif p == 0x40:
            C[i + 1] = port[C[i + 1] & 15] + 4
            i += 1
        elif p == 3:  # start of a section: wait of the same length
            C[i], W[i] = 0, 1
        elif p == 1 or p == 2:  # nothing behind it in this page
            i |= 255
        elif p >= 0x10:
            W[i] = erste[W[i]]
        i += 1
    C, W = C.ljust(512 * halb, b"\0"), W.ljust(512 * halb, b"\0")
    folge = s["folge"]
    A = {}
    if doppelt:
        setze(dk.NXP + 1, bytes(p % halb + STROM for p in folge))
        tab = STROM + 2 * halb
        setze(tab, bytes(p // halb for p in folge))
        poke(sym["GBA"] + 2, tab)
        poke(sym["GBB"] + 2, tab)
        A = {p: bytes(b) for p, b in H.items() if p < 0xC0}
        for x, basis in ((C, STROM), (W, STROM + halb)):
            for j in range(halb):
                H[basis + j] = x[256 * j : 256 * j + 256]
                A[basis + j] = bytes(x[256 * (halb + j) : 256 * (halb + j) + 256])
    else:
        setze(dk.NXP + 1, bytes(min(255, p + STROM) for p in folge))
        setze(STROM, C[: 256 * m])
        setze(STROM + m, W[: 256 * m])
    assert max(H) < 0xF0 and (doppelt or max(H) < 0xC0)
    return {p: bytes(b) for p, b in H.items()}, A, sym["GO"]


def stuecke(H, A, bilder):
    """Content of INTRO DATA (see intro2.s)"""
    aus = bytearray([4, 4, 2] if A else [])  # first the program itself: it must be visible in both banks

    def stueck(seite, b, art):
        aus.extend([seite, len(b) // 256, art])
        aus.extend(mw.druecke(b"", b))

    for art, b in zip((1, 0) if len(bilder) == 2 else (0,), bilder):
        stueck(0x40, b, art)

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
        stueck(r[0], b"".join(H[p] for p in r), 0)
    gleich = [p for p in A if A[p] == H[p]]
    for r in bereiche(gleich):
        aus.extend([r[0], len(r), 2])
    for r in bereiche(set(A) - set(gleich)):
        stueck(r[0], b"".join(A[p] for p in r), 1)
    aus.append(0)
    return bytes(aus)


def programm(doppelt, go):
    """The file INTRO for $2000"""
    lies = lambda f: open(f).read()
    loader, setup, wechsel = (bp.quelle(x) + "\n" for x in ("loader.s", "setup.s", "wechsel_dos.s"))
    _, boot, bs, _ = asm6502.assemble(bp.quelle("boot.s"))
    namen = loader[loader.index("LT     = $F0") : loader.index("; Directory DIR:")]
    q = lambda **k: "".join(f"{a} = {v}\n" for a, v in k.items())
    fest = q(BUF=BUF, RDSEC=bs["RDSEC"], NEUST=bs["NEUST"], GO=go, IOBSL=0xB7E9, STILLE=dk.SIL)
    routinen = (
        zwischen(loader, "KOPB   STA PTR+1", "; Is a readable disk")
        + zwischen(loader, "; Read the next data sector to (SQ)", "; Four lines of 40 characters")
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
    N = [alt.name(e) for e in alt.dateien()]
    songs = {}
    for n in N:
        if n.startswith(("SONG", "TEST")):
            f, S = mw.entpacke_datei(alt.lies(n))
            songs[n] = f, S or {x: alt.lies("SAMPLE " + x) for x in mw.song_lesen(f)["samples"]}
    titel = next(iter(songs))
    f, S = songs[titel]
    H, A, go = speicher(f, S, doppelt)
    daten = stuecke(H, A, bild("title_128k.pbm" if doppelt else "title_48k.pbm", doppelt))
    D = mw.neue_diskette("en")
    D.loesche("HELLO")
    D.schreibe("HELLO", build_dos_disk.hello_demo(doppelt), 2)
    D.schreibe("INTRO", programm(doppelt, go))
    D.schreibe("INTRO DATA", struct.pack("<HH", 0x2000, len(daten)) + daten, schritt=mw.SCHRITT_GEPACKT)
    for n, (f, S) in songs.items():
        if n.startswith("SONG") and n not in WEG[doppelt]:
            D.schreibe(n, mw.packe_datei(f, S), schritt=mw.SCHRITT_GEPACKT)
    for n in N:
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
