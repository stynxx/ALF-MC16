#!/usr/bin/env python3
# Disk and file tool for Player 8, and the library for the song and sample format.
#
# Documentation: "5 Converters and Tools.pdf", section 8 (commands)
# File formats:  "2 MC16 Song and Sample Format.pdf", sections 3 and 4
# Disk layout:   "4 Player 8 Manual and Internals.pdf", section 7
#
# Commands: neu = new disk, liste = list, hole = get, setze = put, loesche = delete,
# text/song = song to text and back, sample/wav = WAV to sample and back.
# The text below is the help shown by the program (German).
"""Werkzeug fuer die Song- und Sample-Dateien des MC16-Players (nur Python 3, keine Zusatzpakete).

  neu     DISK.dsk [en]                     startfaehige Diskette mit Player 8 anlegen, ohne Songs; en = englisch
  liste   DISK.dsk                          Inhaltsverzeichnis zeigen
  hole    DISK.dsk "DATEINAME" ziel.bin     Datei aus der Diskette holen
  setze   DISK.dsk "DATEINAME" quelle.bin   Datei auf die Diskette schreiben (ersetzt eine gleichnamige)
  loesche DISK.dsk "DATEINAME"              Datei loeschen
  text    song.bin song.txt                 Song in lesbaren Text wandeln
  song    song.txt song.bin                 Text in Song-Datei wandeln
  sample  klang.wav sample.bin              WAV (16 Bit PCM) in Sample-Datei wandeln
  wav     sample.bin klang.wav              Sample-Datei in WAV wandeln

Dateinamen auf der Diskette: Songs "SONG <Titel>" (64K), "SONG48 <Titel>", "SONG128 <Titel>",
Samples "SAMPLE <Name>", originale ALF-Songs "M:<Name>" (Typ I).
"""

import sys
import struct
import wave

CPU = 1020484
TAKTE = 74
RATE = CPU / TAKTE
UHR = 1782000
PEGEL = [2 ** (v // 32) * (v % 32 + 33) - 33 for v in range(256)]


class Fehler(Exception):
    pass


# ---------- Disk image (DOS 3.3, 35 tracks, 16 sectors) ----------
class Diskette:
    def __init__(s, daten):
        if len(daten) != 143360:
            raise Fehler("Kein 140K-Abbild in DOS-Sektorfolge (.dsk/.do)")
        s.d = bytearray(daten)

    def sek(s, t, k):
        return memoryview(s.d)[(t * 16 + k) * 256 : (t * 16 + k) * 256 + 256]

    def eintraege(s):
        t, k = s.d[17 * 4096 + 1], s.d[17 * 4096 + 2]
        n = 0
        while t and n < 16:
            c = s.sek(t, k)
            n += 1
            for i in range(7):
                e = c[11 + 35 * i : 46 + 35 * i]
                if e[0] == 0:
                    return
                yield e
            t, k = c[1], c[2]

    @staticmethod
    def name(e):
        return "".join(chr(b & 127) for b in e[3:33]).rstrip()

    def finde(s, name):
        for e in s.eintraege():
            if e[0] != 255 and s.name(e) == name.upper():
                return e
        raise Fehler(f"Datei nicht gefunden: {name}")

    def sektoren(s, e):
        t, k = e[0], e[1]
        L = []
        S = []
        while t:
            L.append((t, k))
            c = s.sek(t, k)
            S += [(c[i], c[i + 1]) for i in range(12, 256, 2) if c[i]]
            t, k = c[1], c[2]
        return L, S

    def lies(s, name):
        _, S = s.sektoren(s.finde(name))
        b = b"".join(bytes(s.sek(*x)) for x in S)
        if b[4:13] == b"MC16SONG4":  # may be longer than the length in the DOS header can say
            e = b.index(b"\rDATEN\r", 4) + 7
            return b[: e + 3 + 256 + 512 * b[e] + (160 if b"\rINFO=" in b[:e] else 0)]
        return (
            b[: 2 + struct.unpack("<H", b[:2])[0]]
            if s.finde(name)[2] & 127 in (1, 2)
            else b[: 4 + struct.unpack("<H", b[2:4])[0]]
        )

    def frei(s, t, k, setze=None):
        o = 17 * 4096 + 0x38 + 4 * t + (0 if k >= 8 else 1)
        m = 1 << (k & 7)
        if setze is not None:
            s.d[o] = s.d[o] | m if setze else s.d[o] & ~m
        return bool(s.d[o] & m)

    def freie(s):
        return [
            (t, k) for t in [*range(18, 35), *range(16, 3, -1)] for k in range(15, -1, -1) if s.frei(t, k)
        ]

    def loesche(s, name):
        e = s.finde(name)
        L, S = s.sektoren(e)
        for x in L + S:
            s.frei(*x, setze=True)
        e[32] = e[0]
        e[0] = 255

    def schreibe(s, name, daten, typ=4):
        name = name.upper()
        alt = bytes(s.d)
        try:
            s.loesche(name)
        except Fehler:
            pass
        ns = -(-len(daten) // 256)
        nl = -(-ns // 122)
        F = s.freie()
        if len(F) < ns + nl:
            s.d[:] = alt
            raise Fehler(f"Diskette voll: {ns+nl} Sektoren noetig, {len(F)} frei")
        platz = next((e for e in s._alle() if e[0] in (0, 255)), None)
        if platz is None:
            s.d[:] = alt
            raise Fehler("Verzeichnis voll")
        L, S = F[:nl], F[nl : nl + ns]
        for i, x in enumerate(L):
            c = bytearray(256)
            c[1:3] = bytes(L[i + 1]) if i + 1 < nl else b"\0\0"
            c[5:7] = struct.pack("<H", i * 122)
            for j, y in enumerate(S[i * 122 : i * 122 + 122]):
                c[12 + 2 * j : 14 + 2 * j] = bytes(y)
            s.sek(*x)[:] = c
        for i, x in enumerate(S):
            s.sek(*x)[:] = daten[i * 256 : i * 256 + 256].ljust(256, b"\0")
        for x in L + S:
            s.frei(*x, setze=False)
        platz[:] = (
            bytes([*L[0], typ])
            + bytes(ord(c) | 128 for c in name.ljust(30)[:30])
            + struct.pack("<H", ns + nl)
        )

    def _alle(s):
        t, k = s.d[17 * 4096 + 1], s.d[17 * 4096 + 2]
        while t:
            c = s.sek(t, k)
            for i in range(7):
                yield c[11 + 35 * i : 46 + 35 * i]
            t, k = c[1], c[2]


# ---------- File formats (Document 2, sections 3 and 4) ----------
def dos(b):
    return struct.pack("<HH", 0x2000, len(b) & 0xFFFF) + b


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
    roh = []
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


def song_lesen(f):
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


def sample_wav(f, pfad):
    b = sample_lesen(f)
    with wave.open(pfad, "w") as w:
        w.setparams((1, 2, round(RATE), 0, "NONE", ""))
        w.writeframes(
            b"".join(struct.pack("<h", int((-1 if v & 1 else 1) * PEGEL[v] / PEGEL[255] * 32000)) for v in b)
        )


def main(a):
    if len(a) > 1 and a[0] == "neu":
        import os

        d = bytearray(143360)
        p = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"player_system{'_en' if 'en' in a[2:] else ''}.bin"), "rb").read()
        d[: len(p)] = p
        v = 17 * 4096
        for i in range(14):
            o = v + (15 - i) * 256
            d[o + 1], d[o + 2] = 17, 14 - i
        d[v + 1 : v + 4] = bytes([17, 15, 3])
        d[v + 6] = 254
        d[v + 0x27] = 122
        d[v + 0x30] = 18
        d[v + 0x31] = 1
        d[v + 0x34 : v + 0x38] = bytes([35, 16, 0, 1])
        for t in range(4, 35):
            if t != 17:
                d[v + 0x38 + 4 * t : v + 0x3A + 4 * t] = b"\xff\xff"
        open(a[1], "wb").write(d)
        print(a[1], "angelegt,", len(Diskette(d).freie()), "Sektoren frei")
        return 0
    if len(a) < 2 or a[0] not in ("liste", "hole", "setze", "loesche", "text", "song", "sample", "wav"):
        print(__doc__)
        return 1
    lies = lambda p: open(p, "rb").read()

    def schreib(p, b):
        open(p, "wb").write(b)
        print(f"{p}: {len(b)} Bytes")

    b = a[0]
    if b in ("liste", "hole", "setze", "loesche"):
        D = Diskette(lies(a[1]))
        if b == "liste":
            for e in D.eintraege():
                if e[0] != 255:
                    print("%3d Sektoren  %s" % (e[33] | e[34] << 8, D.name(e)))
            print(len(D.freie()), "Sektoren frei")
        elif b == "hole":
            schreib(a[3], D.lies(a[2]))
        else:
            (
                D.schreibe(a[2], lies(a[3]), 1 if a[2].upper().startswith("M:") else 4)
                if b == "setze"
                else D.loesche(a[2])
            )
            schreib(a[1], D.d)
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
