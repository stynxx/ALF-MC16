#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
# Disk and file tool for MP8, and the library for the song and sample format.
#
# Documentation: "5 Converters and Tools.pdf", section 8 (commands)
# File formats:  "2 MC16 Song and Sample Format.pdf", sections 3 and 4
# Disk layout:   "4 MP8 Manual and Internals.pdf", section 7
#
# Commands: neu = new disk, liste = list, hole = get, setze = put, loesche = delete,
# text/song = song to text and back, sample/wav = WAV to sample and back.
# The text below is the help shown by the program (German).
"""(2026) VMM - Werkzeug fuer die Song- und Sample-Dateien des MC16-Players (nur Python 3, keine Zusatzpakete).

  neu     DISK.dsk [en] [MP8.MC] [AMP] [ohne-dos]
                                            startfaehige Diskette mit DOS 3.3, Startmenue und Playern anlegen, ohne Songs.
                                            MP8.MC spielt Songs mit Samples, AMP originale ALF-Songs; ohne Angabe beide.
                                            en = englisch; ohne-dos = der Player startet ohne DOS, 52 Sektoren mehr frei
  neu     DISK [en] nur-songs               Diskette nur fuer Songs, ohne Player und Startmenue (DOS 3.3 oder ProDOS), fuer Laufwerk 2
  player  DISK [en] nur-songs               Player und Startmenue entfernen
  player  DISK [en] [MP8.MC] [AMP]          diese Player in neuester Fassung auf die Diskette, andere entfernen; ohne Angabe die,
                                            die ihre Songs brauchen
  neu     DISK.po [en] [1600]               dasselbe mit ProDOS, Zahl der Bloecke (1600 = 800 KB); laeuft ab 64K
  ordner  DISK.po "NAME"                    ProDOS: Ordner anlegen
  uebernimm DISK QUELLE [ORDNER]            alle Songs einer anderen Diskette dazulegen, komprimiert; ORDNER nur bei ProDOS
  dos     DISK.dsk [en]                     Diskette ohne DOS in eine mit DOS 3.3 und Startmenue umwandeln
  liste   DISK.dsk                          Inhaltsverzeichnis zeigen
  hole    DISK.dsk "DATEINAME" ziel.bin     Datei aus der Diskette holen
  verschiebe DISK.po "NAME" [ORDNER]        ProDOS: Datei in einen Ordner legen, ohne ORDNER ins Hauptverzeichnis
  setze   DISK.dsk "DATEINAME" quelle.bin   Datei auf die Diskette schreiben (ersetzt eine gleichnamige)
  loesche DISK.dsk "DATEINAME"              Datei loeschen
  packe   DISK.dsk                          alle Songs komprimieren, jeder mit seinen Samples in einer Datei
  text    song.bin song.txt                 Song in lesbaren Text wandeln
  song    song.txt song.bin                 Text in Song-Datei wandeln
  sample  klang.wav sample.bin              WAV (16 Bit PCM) in Sample-Datei wandeln
  wav     sample.bin klang.wav              Sample-Datei in WAV wandeln

Dateinamen auf der Diskette: Songs "SONG <Titel>" (64K), "SONG48 <Titel>", "SONG128 <Titel>",
Samples "SAMPLE <Name>", originale ALF-Songs "M:<Name>" (Typ I). Auf ProDOS-Disketten (.po, .hdv, .2mg) gelten dieselben Namen,
auf Wunsch mit Ordner davor: "ALF/M:SAINTS". Songs muessen dort komprimiert sein.
"""

import os
import re
import struct
import sys
import wave

from dos33 import Diskette, Fehler

HIER = os.path.dirname(os.path.abspath(__file__))
CPU = 1020484
TAKTE = 74
RATE = CPU / TAKTE
UHR = 1782000
SCHRITT, SCHRITT_GEPACKT = 3, 6  # distance of the sectors on the disk: measured, shortest loading time of the player
PEGEL = [2 ** (v // 32) * (v % 32 + 33) - 33 for v in range(256)]


def dateiname(titel):
    """Title as file name for this computer; Windows does not allow these characters"""
    return re.sub(r'[<>:"/\\|?*]', "-", titel).rstrip(" .") or "SONG"


def teiler(f):
    """Divisor of the timer for a frequency in Hz"""
    return max(1, min(65535, round(UHR / f)))


# ---------- Disk with the players (Document 4, section 7) ----------
# name on the disk: beginning of the files with the program (from Source Code/MP8/build_player.py), beginnings of the files it plays
SPIELER = {"MP8.MC": ("mp8mc", ("SONG ", "SONG48 ", "SONG128 ", "TEST ")), "AMP": ("amp", ("M:",))}
ALT = "MP8"  # up to version 1.5 one program for both kinds of songs


def _lies(name):
    with open(os.path.join(HIER, name), "rb") as f:
        return f.read()


def player_datei(name, sprache="de", system="dos"):
    """Program of a player with German ("de") or English ("en") screen texts for "dos" (DOS 3.3) or "prodos" """
    return _lies(f"{SPIELER[name][0]}_{system}_{sprache}.bin")


def player_dos33(name, sprache="de"):
    """The program as content of a DOS 3.3 file"""
    return dos(player_datei(name, sprache), 0x4000)


def spuren_lesen(d):
    """Tracks 0-3 in the order of the program: the sectors of a track lie on the disk in reverse order"""
    return b"".join(d[(16 * a + 15 - i) * 256 :][:256] for a in range(4) for i in range(16))


def player_spuren(name, sprache="de"):
    """The same program as tracks 0-3 of a disk that starts it without DOS: the last page of the file is the boot sector"""
    p = player_datei(name, sprache)
    b = p[:-256].ljust(63 * 256, b"\0")
    return spuren_lesen(b[: 15 * 256] + p[-256:] + b[15 * 256 :])


def hello(sprache="de", spieler=tuple(SPIELER), system="dos"):
    """Start menu for these players, an Applesoft program (Source Code/DOS 3.3 Disk/hello_mp8.bas.txt). It has a variable for
    every player: 1 = show it"""
    b = _lies(f"{'hello' if system == 'dos' else 'startup'}_{sprache}.bin")
    for v, n in ((b"M1\xd0", "MP8.MC"), (b"A1\xd0", "AMP")):
        assert b.count(v) == 1
        b = b.replace(v + b"1", v + (b"1" if n in spieler else b"0"))
    return b


def dos_spuren():
    """Tracks 0-2 with DOS 3.3. It belongs to Apple; in this project it is only on the disk ALFMP8.dsk"""
    for p in (os.path.join(HIER, "ALFMP8.dsk"), os.path.join(HIER, "..", "Binaries", "ALFMP8.dsk")):
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f.read(3 * 4096)
    raise Fehler("ALFMP8.dsk fehlt (DOS 3.3): bitte aus dem Ordner Binaries neben die Programme legen")


def oeffne(d):
    """Disk image -> Diskette (DOS 3.3) or ProDiskette (ProDOS volume)"""
    import prodisk

    if len(d) != 143360 or prodisk.ist_prodos(d):
        return prodisk.ProDiskette(d)
    return Diskette(d)


def neue_diskette(sprache="de", dos=True, spieler=tuple(SPIELER)):
    """Empty bootable disk: with DOS 3.3, start menu and these players, or without DOS. Then the first player starts from tracks 0-3,
    and the others are files that it can load. Without players: only for songs, booting it shows a message"""
    if not spieler:
        return Diskette.neu(_lies(f"songdisk_{sprache}.bin"), ab=1)
    if dos:
        D = Diskette.neu(dos_spuren(), ab=3)
        D.schreibe("HELLO", hello(sprache, spieler), 2)
    else:
        D = Diskette.neu(player_spuren(spieler[0], sprache))
        spieler = spieler[1:]
    for n in spieler:
        D.schreibe(n, player_dos33(n, sprache))
    return D


def hat_startplayer(D):
    """Does a player of its own start from this disk, without DOS?"""
    if hasattr(D, "player"):  # ProDOS
        return False
    return any(x in bytes(b & 127 for b in D.d[:256]) for x in (b"MP8 ", b"MC16-PLAYER", b"AMP WIRD", b"AMP IS"))


def startmenue(D):
    """The start program HELLO of a DOS 3.3 disk"""
    return next((D.roh(e) for e in D.dateien() if D.name(e) == "HELLO" and e[2] & 127 == 2), b"")


def _unser_menue(H):
    return b"BRUN MP8" in H or b"BRUN AMP" in H


def zu_dos(D, sprache="de", spieler=None):
    """Returns a disk with DOS 3.3, start menu, these players (None: those that its songs need) and the same files.
    spieler=(): a disk for songs only"""
    neu = neue_diskette(sprache, spieler=(noetig(D) or ("MP8.MC",)) if spieler is None else spieler)
    menue = _unser_menue(startmenue(D))
    for e in D.dateien():
        if D.name(e) in (*SPIELER, ALT) or D.name(e) == "HELLO" and menue:
            continue
        b = D.roh(e)
        song = e[2] & 127 == 4 and D.name(e).startswith(("SONG", "SAMPLE "))
        neu.schreibe(D.name(e), b, e[2], (SCHRITT_GEPACKT if gepackt(b) else SCHRITT) if song else None)
    return neu


def player_auf(D):
    """The players on a disk: {name: program}. ALT = the earlier one for all songs"""
    if hasattr(D, "player"):
        return D.player()
    P = {}
    if hat_startplayer(D):
        b = spuren_lesen(bytes(D.d[:16384]))
        n = re.search(rb"(MP8\.MC|AMP) V\d", b)
        P[n[1].decode() if n else ALT] = b
    for e in D.dateien():
        if D.name(e) in (*SPIELER, ALT) and e[2] & 127 == 4:
            P.setdefault(D.name(e), D.inhalt(e)[4:])
    return P


def noetig(D):
    """The players that the songs of a disk need, on a ProDOS volume in all directories"""
    N = [D.name(e) for e in (D.alle_dateien() if hasattr(D, "player") else D.dateien())]
    return tuple(s for s, (_, vor) in SPIELER.items() if any(n.startswith(vor) for n in N))


def fehlt(D):
    """The players that are missing for the songs of a disk. A disk without any player is meant for the second drive"""
    P = player_auf(D)
    return () if not P or ALT in P else tuple(s for s in noetig(D) if s not in P)


def eigenes_menue(D):
    """Disks with more programs in their start menu (demo disks, MIDI2ALF): it stays as it is"""
    H = b"" if hasattr(D, "player") else startmenue(D)
    return b"MIDI2ALF" in H or b"INTRO" in H


def setze_player(D, spieler, sprache="de"):
    """Put the current version of these players on the disk, remove the others and adapt the start menu. The kind of disk stays.
    Without players it becomes a disk for songs only, and back"""
    spieler = tuple(s for s in SPIELER if s in spieler)
    if hasattr(D, "player"):
        return D.setze_player(spieler, sprache)
    if eigenes_menue(D) and (ALT in player_auf(D) or set(player_auf(D)) != set(spieler)):
        raise Fehler("Diese Diskette hat ein eigenes Startmenue und behaelt ihre Player")
    if D.nur_songs and not spieler:
        return
    if D.nur_songs or not spieler and (hat_startplayer(D) or _unser_menue(startmenue(D))):
        D.d[:] = zu_dos(D, sprache, spieler).d
        return
    vor = bytes(D.d)
    try:
        for n in (*SPIELER, ALT):
            if any(D.name(e) == n for e in D.dateien()):
                D.loesche(n)
        if hat_startplayer(D):
            p = player_spuren(spieler[0], sprache)
            D.d[: len(p)] = p
            spieler = spieler[1:]
        for n in spieler:
            D.schreibe(n, player_dos33(n, sprache))
        if _unser_menue(startmenue(D)) and not eigenes_menue(D):
            D.schreibe("HELLO", hello(sprache, spieler), 2)
    except Fehler:
        D.d[:] = vor
        raise


def erneuere(D, sprache="de"):
    """Put the current versions on the disk: of the players that are there, and of those that its songs need"""
    P = set(player_auf(D)) | set(noetig(D))
    setze_player(D, [s for s in SPIELER if s in P] or ["MP8.MC"], sprache)


def kann_gepackt(D):
    """Can the player on this disk load compressed songs (MP8 from version 1.2 on)? Yes if there is no player on it."""
    P = player_auf(D)
    return ALT not in P or (player_version(D) or (0, 0)) >= (1, 2)


def player_version(D, name=None):
    """Version of a player on this disk, e.g. (1, 6); without name: of the one for songs with samples, also of an earlier one.
    None if there is none, or if it is older than MP8"""
    P = player_auf(D)
    b = P.get(name or ("MP8.MC" if "MP8.MC" in P else ALT), b"")
    v = re.search(rb"(?:MP8|MP8\.MC|AMP) V(\d+)\.(\d+)", b)
    return (int(v[1]), int(v[2])) if v else None


# ---------- File formats (Document 2, sections 3 and 4) ----------
def dos(b, adresse=0x2000):
    """Content of a DOS 3.3 file of type B: address, length, data"""
    return struct.pack("<HH", adresse, len(b) & 0xFFFF) + b


def sample_datei(b):
    """b: bytes in DAC format (magnitude on the DAC curve, bit 0 = sign: even +, odd -). See Document 2, section 3."""
    if not 0 < len(b) <= 0x9000:
        raise Fehler("Sample leer oder zu lang")
    return dos(b"MC16SMP1" + bytes([TAKTE, 0]) + struct.pack("<H", len(b)) + bytes(b))


def sample_lesen(f):
    if f[4:11] != b"MC16SMP":
        raise Fehler("Keine Sample-Datei")
    return f[16 : 16 + struct.unpack("<H", f[14:16])[0]]


class Uhr:
    """Counts the time slots of the player (1 slot = 1 sample value), including the pointer change after every 128 values.
    The costs are those of Document 2, table 3."""

    def __init__(s):
        s.t = s.y = s.n = 0

    def go(s, n):
        while n >= 128 - s.y:
            k = 128 - s.y
            s.t += k + 11
            s.y = 11
            n -= k
        s.t += n
        s.y += n

    def token(s):
        s.n += 1
        if s.n % 256 == 0:
            s.go(11)

    def warte(s, w):
        s.go(6 + w)
        s.token()

    def laut(s):
        s.go(1)
        a = s.t
        s.go(1)
        if s.t - a > 1:
            s.go(1)
        s.go(1)
        s.token()

    def ton(s):
        s.go(10)
        s.n += 1
        i = 0
        while i < 4:
            a = s.t
            s.go(1)
            i = 1 if s.t - a > 1 else i + 1
        s.go(2)
        s.token()

    def spiele(s):
        s.go(8)
        while s.y >= 120:
            s.go(1)
        s.go(4)
        s.token()


VOR = 74  # samples start on a grid of 128 values, so tones are placed 74 values after their time (Document 2, "Small example")
# Memory for song and samples in pages (Document 4, section 6), by computer: (all pages, pages in the language card,
# which hold samples only, first word of the file name). With 128K the pages outside the language card exist twice:
# each bank holds half of the song and all samples that are not in the language card.
SYSTEME = {48: (120, 0, "SONG48 "), 64: (182, 33, "SONG "), 128: (329, 33, "SONG128 ")}


def abschnitt(ev, dauer, ende):
    """One section: ev = [(slot, code|'T', value)] -> (code bytes, value bytes), filled up to whole pages"""
    P = bytearray([3])
    V = bytearray([0])
    u = Uhr()
    u.warte(1)

    def warte(q, rest=8):
        while q - u.t > rest:
            w = q - u.t - 6
            w = max(1, min(255, w - w // 128 * 11))
            P.append(0)
            V.append(w)
            u.warte(w)

    for q, p, v in ev:
        warte(q)
        if p == "T":
            if u.n % 256 == 255:
                P.append(0)
                V.append(1)
                u.warte(1)  # a divisor pair must not cross a page
            P += bytes([0x40, v[0]])
            V += bytes([v[1] & 255, v[1] >> 8])
            u.ton()
        else:
            P.append(p)
            V.append(v)
            u.laut() if p & 128 else u.spiele()
    warte(dauer - 17)
    if ende:
        P.append(1)
        V.append(0)
    elif len(P) % 256:
        P.append(2)
        V.append(0)
    n = -(-len(P) // 256) * 256
    return bytes(P).ljust(n, b"\0"), bytes(V).ljust(n, b"\0")


def song_datei(titel, stereo, spuren, samples, ereignisse, grenzen, ende, einzeln=False, bedarf=None, text=()):
    """Create a song file in the format MC16SONG3, or MC16SONG4 for 128K (Document 2, section 4).
    bedarf: memory of the computer it needs (48, 64, 128), written to the header; None = not stated
    text: up to four lines of 40 characters that the player shows below the list
    ereignisse: events (seconds, 'LAUT'|'TON'|'SPIELE' = volume|tone|play, voice/track from 0, volume|divisor|sample number)
    grenzen: times at which a new section starts; equal sections are stored only once"""
    if len(samples) > 16:
        raise Fehler("Hoechstens 16 Samples")
    if len(stereo) > 9 or len(spuren) > 3 or set(stereo + spuren) - set("LMR"):
        raise Fehler("STEREO: bis 9, SPUREN: bis 3 Buchstaben aus L, M, R")
    G = sorted({0.0, *[g for g in grenzen if 0 < g < ende - 0.05]}) + [ende]
    nv = len(stereo)
    st = [(0, None)] * nv
    E = [
        (t if a == "SPIELE" else t + VOR / RATE, {"SPIELE": 0, "TON": 1, "LAUT": 2}[a], k, w)
        for t, a, k, w in ereignisse
    ]
    E.sort(key=lambda e: (round(e[0] * RATE), e[1] > 0, e[2], e[1]))
    i = 0
    bekannt = {}
    codes = []
    folge = []
    for k, (a, b) in enumerate(zip(G, G[1:])):
        ev = []
        for v, (l, d) in enumerate(st):  # repeat the state of all voices at the start
            if l and d:
                ev.append((0, "T", (144 + v, d)))
            ev.append((0, 128 + v, l))
        letzter = k == len(G) - 2
        while i < len(E) and (letzter or E[i][0] < b - 1e-7):
            t, art, n, w = E[i]
            i += 1
            q = max(0, round((t - a) * RATE))
            if art == 0:
                ev.append((q, 16 + 2 * n, w))
            elif art == 1:
                ev.append((q, "T", (144 + n, w)))
                st[n] = (st[n][0], w)
            else:
                if w != st[n][0]:
                    ev.append((q, 128 + n, w))
                    st[n] = (w, st[n][1])
        D = round((b - a) * RATE)
        key = (tuple(ev), D, letzter)
        if key not in bekannt:
            p, v = abschnitt(ev, D, letzter)
            bekannt[key] = (len(codes), len(p) // 256)
            codes += [(p[j : j + 256], v[j : j + 256]) for j in range(0, len(p), 256)]
        s0, n0 = bekannt[key]
        folge += range(s0, s0 + n0)
    if len(folge) > 256:
        raise Fehler(f"Song zu lang: {len(folge)} von hoechstens 256 Seiten in der Reihenfolge")
    if bedarf == 128 and len(codes) % 2:  # half of the pages for each bank
        codes.append((bytes(256), bytes(256)))
    m = len(codes)
    if m > (147 if bedarf == 128 else 127):
        raise Fehler(f"Songdaten zu gross ({2*m} Seiten)")
    w = bytearray(folge).ljust(256, b"\0") + b"".join(p for p, _ in codes) + b"".join(v for _, v in codes)
    zeit = uhr(w, m, len(folge)) if not einzeln else None
    if bedarf != 128:
        w = w.rstrip(b"\0") or b"\0"
    zeilen = [x.upper()[:40].ljust(40) for x in text][:4]
    if not any(x.strip() for x in zeilen):
        zeilen = []
    zeilen += [" " * 40] * (4 - len(zeilen)) if zeilen else []
    if any(not 32 <= ord(c) < 96 for x in zeilen for c in x):
        raise Fehler("Beschreibung: nur Grossbuchstaben, Ziffern und Satzzeichen")
    kopf = lambda *mehr: "".join(
        z + "\r"
        for z in ["MC16SONG4" if bedarf == 128 else "MC16SONG3"]
        + [f"BEDARF={bedarf}"] * bool(bedarf)
        + [f"TITEL={titel}", f"TAKTE={TAKTE}", f"STEREO={stereo}", f"SPUREN={spuren}"]
        + ["EINZELKARTE"] * einzeln
        + [f"SAMPLE={n}" for n in samples]
        + [x for x in mehr if x]
        + ["DATEN"]
    ).encode("ascii")
    info = "INFO=4" if zeilen else ""
    kopf = kopf(zeit, info) if len(kopf(zeit, info)) <= 248 else kopf(info)  # rather no clock than no song
    if len(kopf) > 248:
        raise Fehler(f"Songkopf zu lang ({len(kopf)} von 248 Zeichen): kuerzere Namen verwenden")
    return dos(kopf + bytes([m]) + struct.pack("<H", len(w) & 0xFFFF) + w + bytes(ord(c) | 128 for x in zeilen for c in x))


def uhr(w, m, n):
    """Header line ZEIT for the clock of the player, and the times behind the page order (Document 2, section 4).
    w: song data (changed), m: number of code pages, n: steps of the page order"""
    T = []
    s = dict(folge=w[:256], codes=w[256 : 256 + 256 * m], werte=w[256 + 256 * m :])
    ende = [e[0] for e in ablauf(s, schritte=T)][-1] / RATE
    if ende >= 600:
        return None
    T = [int(t / RATE) for t in T]
    stufe = 1 if n + (n + 1) // 2 <= 256 else 2 if n + n // 4 + 1 <= 256 else 0
    if stufe:
        d = [b - a for a, b in zip(T[::stufe], T[stufe::stufe])]
        if any(x > 15 for x in d):
            return None
        d += [0] * (len(d) % 2)
        for i in range(0, len(d), 2):
            w[n + i // 2] = d[i] << 4 | d[i + 1]
    return f"ZEIT={int(ende) // 60}:{int(ende) % 60:02d},{stufe},{n - 1:02X}"


# ---------- Song and samples compressed in one file (Document 2, section 4) ----------
def druecke(alt, neu):
    """Compress the bytes neu, which follow alt in memory. Byte below 128: so many bytes + 1 follow. From 128: copy
    (byte - 128) + 3 bytes that are already there; the negative distance follows (2 bytes)."""
    b = alt + neu
    a0, n = len(alt), len(b)
    orte = {}
    L, W = [0] * n, [0] * n  # longest match and its place
    vor = 0
    for i in range(n - 2):
        k = b[i : i + 3]
        K = orte.setdefault(k, [])
        if i >= a0:
            m = min(130, n - i)
            best, wo = 0, 0
            if vor > 3:  # the match of the byte before, one shorter
                best, wo = L[i - 1] - 1, W[i - 1] + 1
            if best < 40:
                for j in K[: -65 if len(K) > 64 else None : -1]:
                    if best and b[j : j + best + 1] != b[i : i + best + 1]:
                        continue
                    l = max(3, best)
                    while l < m and b[j + l] == b[i + l]:
                        l += 1
                    if l > best:
                        best, wo = l, j
                        if l == m:
                            break
            L[i], W[i] = min(best, m), wo
            vor = L[i]
        K.append(i)
    kosten = [0] * (n + 2)  # from a new control byte on
    lauf = [0] * (n + 2)  # inside a run of single bytes
    kopie = bytearray(n + 1)
    for i in range(n - 1, a0 - 1, -1):
        lauf[i] = 1 + min(lauf[i + 1] if i + 1 < n else 1 << 30, kosten[i + 1])
        kosten[i] = 1 + lauf[i]
        if L[i] > 2 and 3 + kosten[i + L[i]] <= kosten[i]:
            kosten[i] = 3 + kosten[i + L[i]]
            kopie[i] = 1
    aus = bytearray()
    i = a0
    while i < n:
        if kopie[i]:
            aus += bytes([128 | L[i] - 3]) + struct.pack("<H", (W[i] - i) & 0xFFFF)
            i += L[i]
        else:
            j = i + 1
            while j < n and j - i < 128 and not (kopie[j] and kosten[j] <= lauf[j]):
                j += 1
            aus += bytes([j - i - 1]) + b[i:j]
            i = j
    return bytes(aus)


def loese(alt, f, i, n):
    """Counterpart of druecke: n bytes from f[i:], returns (alt + bytes, new position)"""
    b = bytearray(alt)
    n += len(b)
    while len(b) < n:
        c = f[i]
        if c < 128:
            b += f[i + 1 : i + 2 + c]
            i += c + 2
        else:
            j = len(b) + struct.unpack("<H", f[i + 1 : i + 3])[0] - 65536
            for k in range(j, j + c - 125):
                b.append(b[k])
            i += 3
    return b, i


def _stuecke(m, n, gross):
    """The parts of the song data in the order of the file: (bank, length)"""
    return [(0, 256), (0, 128 * m), (1, 128 * m), (0, 128 * m), (1, 128 * m)] if gross else [(0, n)]


def packe_datei(f, samples):
    """Song file (MC16SONG3 or 4) and its samples {name: file} -> one compressed file (MC16SONG5 or 6)"""
    s = song_lesen(f)
    e = f.index(b"\rDATEN\r", 4) + 7
    gross = f[12] == 52
    w = f[e + 3 : e + 3 + s["laenge"]]
    aus = bytearray(f[4:12] + bytes([f[12] + 2]) + f[13 : e + 3])
    bank = [b"", b""]
    i = 0
    for k, n in _stuecke(s["seiten"], s["laenge"], gross):
        aus += druecke(bank[k], w[i : i + n])
        bank[k] += w[i : i + n]
        i += n
    aus += f[e + 3 + s["laenge"] : e + 3 + s["laenge"] + (160 if b"\rINFO=" in f[:e] else 0)]
    for n in s["samples"]:
        b = sample_lesen(samples[n])
        aus += struct.pack("<H", len(b)) + druecke(b"", b)
    return dos(bytes(aus))


def packe_alle(D):
    """Compress all songs of a disk; samples that no other file needs any more are deleted. Returns the number of songs"""
    if not kann_gepackt(D):
        raise Fehler("Der Player auf dieser Diskette ist zu alt fuer komprimierte Songs")
    N = [D.name(e) for e in D.dateien()]
    songs = [n for n in N if n.startswith(("SONG ", "SONG48 ", "SONG128 ")) and D.lies(n)[12] in b"34"]
    neu = {}
    weg = set()
    for n in songs:
        f = D.lies(n)
        S = {x: D.lies("SAMPLE " + x) for x in song_lesen(f)["samples"]}
        neu[n] = packe_datei(f, S)
        weg |= set(S)
    for n in N:
        if n.startswith("TEST "):
            weg -= set(song_lesen(D.lies(n))["samples"])
    for n in [*songs, *("SAMPLE " + x for x in weg)]:
        D.loesche(n)
    for n, f in neu.items():
        D.schreibe(n, f, schritt=SCHRITT_GEPACKT)
    return len(songs)


def musik_von(Q, ordner=""):
    """Songs and ALF songs of a disk in all directories: (name on the disk, content), songs compressed"""
    for e in Q.dateien(ordner) if hasattr(Q, "player") else Q.dateien():
        n = Q.name(e)
        if getattr(e, "ist_ordner", False):
            yield from musik_von(Q, e.eintrag.pfad)
        elif n.startswith(("SONG ", "SONG48 ", "SONG128 ", "M:")):
            f = Q.inhalt(e)
            if n[:2] != "M:" and not gepackt(f):
                f = packe_datei(f, {x: Q.lies("SAMPLE " + x) for x in song_lesen(f)["samples"]})
            yield n, f


def uebernimm(D, Q):
    """Copy all music of disk Q to disk D, on a ProDOS volume to its current directory. Songs that are already there with the
    same name are replaced. Returns their names"""
    if not kann_gepackt(D):
        raise Fehler("Der Player auf dieser Diskette ist zu alt fuer komprimierte Songs")
    namen = []
    for n, f in musik_von(Q):
        D.schreibe(n, f, 1 if n[:2] == "M:" else 4, schritt=None if n[:2] == "M:" else SCHRITT_GEPACKT)
        namen.append(n)
    return namen


def gepackt(f):
    return f[4:12] == b"MC16SONG" and f[12:13] in (b"5", b"6")


def entpacke_datei(f):
    """Counterpart of packe_datei: (song file, {name: sample file}); a file that is not compressed: (file, None)"""
    if not gepackt(f):
        return f, None
    e = f.index(b"\rDATEN\r", 4) + 7
    gross = f[12] == 54
    m = f[e]
    n = 256 + 512 * m if gross else struct.unpack("<H", f[e + 1 : e + 3])[0]
    i = e + 3
    bank = [b"", b""]
    w = b""
    for k, l in _stuecke(m, n, gross):
        a = len(bank[k])
        bank[k], i = loese(bank[k], f, i, l)
        w += bank[k][a:]
    text = f[i : i + 160] if b"\rINFO=" in f[:e] else b""
    i += len(text)
    kopf = f[4:12] + bytes([f[12] - 2]) + f[13 : e + 3]
    S = {}
    for z in f[4:e].decode("ascii").split("\r"):
        if z.startswith("SAMPLE="):
            b, i = loese(b"", f, i + 2, struct.unpack("<H", f[i : i + 2])[0])
            S[z[7:]] = sample_datei(b)
    return dos(kopf + w + text), S


def song_lesen(f):
    f = entpacke_datei(f)[0]
    if f[4:13] not in (b"MC16SONG3", b"MC16SONG4"):
        raise Fehler("Keine Song-Datei der Version 3")
    e = f.index(b"\rDATEN\r", 4) + 7
    z = [(x.split("=", 1) + [""])[:2] for x in f[4 : e - 7].decode("ascii").split("\r")[1:]]
    k = {a: b for a, b in z}
    m = f[e]
    n = struct.unpack("<H", f[e + 1 : e + 3])[0] if f[12] == 51 else 256 + 512 * m
    w = f[e + 3 : e + 3 + n].ljust(256 + 512 * m, b"\0")
    return dict(
        titel=k["TITEL"],
        stereo=k["STEREO"],
        spuren=k["SPUREN"],
        einzeln="EINZELKARTE" in k,
        bedarf=128 if f[12] == 52 else int(k["BEDARF"]) if "BEDARF" in k else None,
        samples=[b for a, b in z if a == "SAMPLE"],
        seiten=m,
        laenge=n,
        zeit=k.get("ZEIT"),
        text=[bytes(c & 127 for c in f[i : i + 40]).decode("ascii").rstrip() for i in range(e + 3 + n, e + 163 + n, 40)]
        if "INFO" in k
        else [],
        folge=w[:256],
        codes=w[256 : 256 + 256 * m],
        werte=w[256 + 256 * m :],
    )


def ablauf(s, fest=False, schritte=None):
    """Yields the entries in playing order: (slot, code, value, second code, second value)
    schritte: list that receives the time at which each step of the page order starts"""
    # fest=True: every section is timed on its own, as during creation, so that repeats show the same times
    u = Uhr()
    k = basis = 0
    i = s["folge"][0] * 256
    P, V = s["codes"], s["werte"]
    if schritte is not None:
        schritte.append(0)
    while True:
        if fest and P[i] == 3:
            basis += u.t
            u = Uhr()
        p, v, t = P[i], V[i], basis + u.t
        q = (P[i + 1], V[i + 1]) if p == 0x40 else (0, 0)
        yield (t, p, v) + q
        if p == 1:
            return
        if p in (0, 3):
            u.warte((v or 256) if p == 0 else 1)
        elif p == 2:
            u.go(6 + 11)
            u.n = 0
        elif p == 0x40:
            u.ton()
            i += 1
        elif p & 128:
            u.laut()
        else:
            u.spiele()
        i += 1
        if p == 2 or i % 256 == 0:
            k += 1
            i = s["folge"][k] * 256
            u.n = 0
            if schritte is not None:
                schritte.append(basis + u.t)


def groesse(f, samples, system=64):
    """Pages used on a computer with 48, 64 or 128K: (song, samples in main memory, samples in the language card, fits)"""
    s = song_lesen(f)
    alle, SEITEN_LC, _ = SYSTEME[system]
    song = -(-s["laenge"] // 256)
    lc = hs = 0
    for n in s["samples"]:
        k = -(-len(sample_lesen(samples[n])) // 256)
        if lc + k <= SEITEN_LC:
            lc += k
        else:
            hs += k
    if system == 128:  # one more page for the bank table; both banks need the samples
        song += 1
        hs *= 2
    return song, hs, lc, song + hs <= alle - SEITEN_LC


def song_text(f):
    s = song_lesen(f)
    E = []
    st = {}
    ende = 0
    for t, p, v, p2, v2 in ablauf(s, True):
        if p == 1:
            ende = t + 17
        elif p == 3 and t:
            E.append((t / RATE, 0, "ABSCHNITT"))
        elif p in (16, 18, 20):
            E.append((t / RATE, 1, f"SPIELE {(p-16)//2+1} {s['samples'][v]}"))
        elif p == 0x40:
            n = p2 & 15
            D = v | v2 << 8
            l, d = st.get(n, (0, 0))
            if not (l and d == D):
                E.append((max(0, (t - VOR) / RATE), 2, f"TON {n+1} {D}   # {UHR/D:.1f} Hz"))
            st[n] = (l, D)
        elif p & 128:
            n = p & 15
            l, d = st.get(n, (0, 0))
            if l != v:
                E.append((max(0, (t - VOR) / RATE), 3, f"LAUT {n+1} {v}"))
            st[n] = (v, d)
    o = (
        [
            "# MC16-Song: Zeit in Sekunden, dann der Befehl: LAUT Stimme Wert, TON Stimme Teiler, SPIELE Spur Sample",
            f"# LAUT 0-255 (32 Stufen = 6 dB). TON als Teiler ({UHR} / Frequenz) oder mit Hz, z. B. 440Hz",
            "# STEREO: Seite je Stimme (L, M, R), wichtigste Stimme zuerst. SPUREN: Seite je Sample-Spur, wichtigste zuerst.",
            "# ABSCHNITT: ab hier neuer Abschnitt. Gleiche Abschnitte belegen nur einmal Speicher.",
            f"TITEL {s['titel']}",
            f"STEREO {s['stereo']}",
            f"SPUREN {s['spuren']}",
        ]
        + ["EINZELKARTE"] * s["einzeln"]
        + [f"BEDARF {s['bedarf']}"] * bool(s["bedarf"])
        + [f"INFO {x}".rstrip() for x in s["text"]]
        + [f"SAMPLE {n}" for n in s["samples"]]
        + [""]
    )
    return (
        "\n".join(
            o
            + ["%.5f %s" % (t, x) for t, _, x in sorted(E, key=lambda e: e[0])]
            + ["%.5f ENDE" % (ende / RATE)]
        )
        + "\n"
    )


def text_song(text):
    k = dict(TITEL="OHNE TITEL", STEREO="", SPUREN="")
    einzeln = False
    bedarf = None
    info = []
    S = []
    E = []
    G = []
    ende = None

    def st(x):
        if not 1 <= int(x) <= len(k["STEREO"]):
            raise ValueError
        return int(x) - 1

    for nr, z in enumerate(text.splitlines(), 1):
        z = z.split("#")[0].strip()
        if not z:
            continue
        try:
            w = z.split()
            b = w[0].upper()
            if b in k:
                k[b] = (z.split(None, 1) + [""])[1].upper()
                k[b] = k[b] if b == "TITEL" else k[b].replace(" ", "")
                continue
            if b == "EINZELKARTE":
                einzeln = True
                continue
            if b == "BEDARF":
                bedarf = int(w[1])
                if bedarf not in SYSTEME:
                    raise ValueError
                continue
            if b == "INFO":
                info.append((z.split(None, 1) + [""])[1].upper())
                continue
            if b == "SAMPLE":
                S.append(z.split(None, 1)[1].upper())
                continue
            t = float(w[0])
            b = w[1].upper()
            if t < 0:
                raise ValueError
            if b == "ENDE":
                ende = t
            elif b == "ABSCHNITT":
                G.append(t)
            elif b == "SPIELE":
                if not 1 <= int(w[2]) <= len(k["SPUREN"]):
                    raise ValueError
                E.append((t, b, int(w[2]) - 1, S.index(z.split(None, 3)[3].upper())))
            elif b == "LAUT":
                if not 0 <= int(w[3]) <= 255:
                    raise ValueError
                E.append((t, b, st(w[2]), int(w[3])))
            elif b == "TON":
                D = round(UHR / float(w[3][:-2])) if w[3].upper().endswith("HZ") else int(w[3])
                if not 0 < D < 65536:
                    raise ValueError
                E.append((t, b, st(w[2]), D))
            else:
                raise ValueError
        except (ValueError, IndexError):
            raise Fehler(f"Zeile {nr} nicht verstanden: {z}")
    return song_datei(
        k["TITEL"],
        k["STEREO"],
        k["SPUREN"],
        S,
        E,
        G,
        ende if ende is not None else max([e[0] for e in E] + [0]) + 1,
        einzeln,
        bedarf,
        info,
    )


def wav_sample(pfad):
    with wave.open(pfad) as w:
        if w.getsampwidth() != 2:
            raise Fehler("Nur 16-Bit-WAV")
        c, r, n = w.getnchannels(), w.getframerate(), w.getnframes()
        a = struct.unpack(f"<{n*c}h", w.readframes(n))
    x = [sum(a[i : i + c]) / c for i in range(0, len(a), c)]
    sp = max(map(abs, x)) or 1
    q = r / RATE
    out = bytearray()
    for i in range(int(len(x) / q)):  # average over one sample step (simple low-pass filter)
        a0, a1 = i * q, (i + 1) * q
        y = 0
        j = int(a0)
        while j < a1 and j < len(x):
            y += x[j] * (min(a1, j + 1) - max(a0, j))
            j += 1
        y = y / q / sp * 0.97 * PEGEL[255]
        g = y < 0
        b = min(range(g, 256, 2), key=lambda v: abs(PEGEL[v] - abs(y)))
        out.append(b)
    return sample_datei(out)


def schreibe_wav(pfad, kanaele, rate, daten):
    """daten: 16-bit values as bytes"""
    with wave.open(pfad, "wb") as w:
        w.setparams((kanaele, 2, round(rate), 0, "NONE", ""))
        w.writeframes(daten)


def sample_wav(f, pfad):
    b = sample_lesen(f)
    schreibe_wav(pfad, 1, RATE, b"".join(struct.pack("<h", int((-1 if v & 1 else 1) * PEGEL[v] / PEGEL[255] * 32000)) for v in b))


def liste(D, ordner="", tief=0):
    """Show the files of a disk, on a ProDOS volume with all directories"""
    if not hasattr(D, "player"):
        for e in D.dateien():
            print("%3d Sektoren  %s" % (e[33] | e[34] << 8, D.name(e)))
        return
    for e in D.dateien(ordner):
        print("%4d Bloecke  %s%s%s" % (e.bloecke, "   " * tief, e.name, "/" if e.ist_ordner else ""))
        if e.ist_ordner:
            liste(D, e.eintrag.pfad, tief + 1)


def hinweis(D):
    """Say which players are missing for the songs of a disk"""
    if fehlt(D):
        print("Achtung: fuer Songs auf dieser Diskette fehlt der Player", ", ".join(fehlt(D)), "- siehe mc16werkzeug.py player")


def frei_text(D):
    return f"{len(D.freie())} {'Bloecke' if hasattr(D, 'player') else 'Sektoren'} frei"


def main(a):
    if len(a) > 1 and a[0] == "neu":
        sprache = "en" if "en" in a[2:] else "de"
        spieler = tuple(s for s in SPIELER if s in [x.upper() for x in a[2:]]) or tuple(SPIELER)
        spieler = () if "nur-songs" in a[2:] else spieler
        if a[1].lower().endswith((".po", ".hdv", ".2mg")):
            import prodisk

            zahl = next((int(x) for x in a[2:] if x.isdigit()), 1600)
            if not 280 <= zahl <= 65535 or a[1].lower().endswith(".2mg"):
                raise Fehler("neues ProDOS-Volume: .po oder .hdv mit 280 bis 65535 Bloecken")
            D = prodisk.neue_diskette(sprache, os.path.splitext(os.path.basename(a[1]))[0], zahl, spieler=spieler)
        else:
            D = neue_diskette(sprache, "ohne-dos" not in a[2:], spieler)
        open(a[1], "wb").write(D.abbild())
        print(a[1], "angelegt,", frei_text(D))
        return 0
    if len(a) < 2 or a[0] not in ("liste", "packe", "dos", "hole", "setze", "loesche", "ordner", "verschiebe", "uebernimm", "player", "text", "song", "sample", "wav"):
        print(__doc__)
        return 1
    lies = lambda p: open(p, "rb").read()

    def schreib(p, b):
        open(p, "wb").write(b)
        print(f"{p}: {len(b)} Bytes")

    b = a[0]
    if b in ("liste", "packe", "dos", "hole", "setze", "loesche", "ordner", "verschiebe", "uebernimm", "player"):
        D = oeffne(lies(a[1]))
        if b in ("packe", "dos") and hasattr(D, "player") or b in ("ordner", "verschiebe") and not hasattr(D, "player"):
            raise Fehler(f'"{b}" gibt es fuer diese Art von Diskette nicht')
        if b == "liste":
            liste(D)
            print(frei_text(D))
            hinweis(D)
        elif b == "player":
            N = [s for s in SPIELER if s in [x.upper() for x in a[2:]]] or noetig(D) or ["MP8.MC"]
            N = [] if "nur-songs" in a[2:] else N
            setze_player(D, N, "en" if "en" in a[2:] else "de")
            print("Player:", ", ".join(N) or "keine", "-", frei_text(D))
            hinweis(D)
            schreib(a[1], D.abbild())
        elif b == "uebernimm":
            if len(a) > 3:
                if not hasattr(D, "player"):
                    raise Fehler("Ordner gibt es nur auf ProDOS-Disketten")
                D.neuer_ordner(a[3])
                D.ordner = D.finde(a[3]).eintrag.pfad
            print(len(uebernimm(D, oeffne(lies(a[2])))), "Songs uebernommen,", frei_text(D))
            hinweis(D)
            schreib(a[1], D.abbild())
        elif b == "ordner":
            D.neuer_ordner(a[2])
            schreib(a[1], D.abbild())
        elif b == "verschiebe":
            D.verschiebe(a[2], a[3] if len(a) > 3 else "")
            schreib(a[1], D.abbild())
        elif b == "packe":
            print(packe_alle(D), "Songs komprimiert,", len(D.freie()), "Sektoren frei")
            schreib(a[1], D.d)
        elif b == "dos":
            if not hat_startplayer(D):
                raise Fehler("diese Diskette startet nicht ohne DOS")
            D = zu_dos(D, "en" if "en" in a[2:] else "de")
            print(len(D.freie()), "Sektoren frei")
            schreib(a[1], D.d)
        elif b == "hole":
            schreib(a[3], D.lies(a[2]))
        else:
            (
                D.schreibe(a[2], lies(a[3]), 1 if a[2].upper().startswith("M:") else 4)
                if b == "setze"
                else D.loesche(a[2])
            )
            schreib(a[1], D.abbild())
    elif b == "text":
        schreib(a[2], song_text(lies(a[1])).encode())
    elif b == "song":
        schreib(a[2], text_song(open(a[1], encoding="utf-8").read()))
    elif b == "sample":
        schreib(a[2], wav_sample(a[1]))
    else:
        sample_wav(lies(a[1]), a[2])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except IndexError:
        sys.exit("Fehler: Angabe fehlt (Aufruf ohne Angaben zeigt die Hilfe)")
    except UnicodeDecodeError:
        sys.exit("Fehler: keine Textdatei")
    except (Fehler, OSError, wave.Error) as x:
        sys.exit(f"Fehler: {x}")
