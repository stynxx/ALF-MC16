# (2026) VMM - Vintage Micro Music
"""The song format of the player MP8.MC (MC16SONG7): note lists, instruments with envelopes, and samples in one compressed file.

Documentation: "2 MC16 Song and Sample Format.pdf"
  file, song data                 section 3
  entries of the note lists       section 4
  tables, sound of a note         section 5

notendaten(song, ...), datei(song, ...)   vme.Song -> tables and note lists -> file. Fitting into the memory: vme.Song.packe
lies(file)                                -> Datei with header, tables, samples; .ereignisse() reads the note lists as the player does

Numbers that the player has to know as well: Source Code/MP8/sample_engine.py and loader.s"""

import bisect
import math
import struct

from dos33 import Fehler

CPU = 1020484
TAKTE = 74
RATE = CPU / TAKTE
UHR = 1782000
PEGEL = [2 ** (v // 32) * (v % 32 + 33) - 33 for v in range(256)]
AMP = [p / PEGEL[255] for p in PEGEL]  # volume byte of the card -> amplitude 0-1

NAME = b"MC16SONG7"
KOPF = 77  # length of the header
TICK = 128 / RATE  # seconds: the unit of all durations
DB = 0.4  # loudness: one step of a level in decibels
LEISE = 127  # sums of level and loudness up to this one are silent
RUHE, NOTE = 8, 9  # codes in the note lists: rest, first tone or sample
INSTR, LAUT, LAGE, ENDE = 1, 3, 4, 0  # instrument, loudness, position in the envelope tables, end of the section
BINDUNG = 128  # added to a duration: the tone changes, the envelope goes on
SPUREN = 3  # the first tracks play samples, the others are voices
KLASSEN = (48, 64)  # memory classes 0 and 1
# Pages for song data and samples: (main memory, language card), see build_player.py
SPEICHER = {48: (101, 0), 64: (121, 33)}


def code(a):
    """Amplitude 0..1 -> volume byte of the card"""
    return 0 if a <= 0.0004 else min(255, max(1, bisect.bisect_left(PEGEL, a * PEGEL[255])))


def einheit(a):
    """Amplitude 0..1 -> level 0-127 in steps of DB; 0 is silent"""
    return max(0, min(127, round(127 + 20 * math.log10(a) / DB))) if a > 1e-4 else 0


def lautstaerken():
    """Page MAP of the player: level + loudness -> volume byte"""
    return bytes(0 if i <= LEISE else code(10 ** (-(254 - i) * DB / 20)) if i < 254 else 255 for i in range(256))


def dos(b, adresse=0x2000):
    """Content of a DOS 3.3 file of type B: address, length, data"""
    return struct.pack("<HH", adresse, len(b) & 0xFFFF) + b


def ist_song(f):
    """Song file in this format, with or without the DOS header"""
    return f[4:13] == NAME or f[:9] == NAME


# ---------- Compression ----------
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


# ---------- Writing ----------
class ZuGross(Fehler):
    """A table is full or the song does not fit"""


class Huellen:
    """The tables NEX, LEV and DUR: every envelope is a chain. Position p has the level lev[p] for dur[p] steps of 18.6 ms, then nex[p]
    follows; the last one points to itself. Chains with the same end share it. Position 0 is silence"""

    def __init__(s):
        s.nex, s.lev, s.dur, s.ort = [0], [0], [255], {((0, 255),): 0}

    def lege(s, L, hoechstens=255):
        """L: level for each step; the last one is held. hoechstens: longest duration of an entry"""
        G = []
        for l in L:
            if G and G[-1][0] == l and G[-1][1] < hoechstens:
                G[-1][1] += 1
            else:
                G.append([l, 1])
        while len(G) > 1 and G[-1][0] == G[-2][0]:
            G.pop()
        G[-1][1] = hoechstens
        p = None
        for i in range(len(G) - 1, -1, -1):
            k = tuple(map(tuple, G[i:]))
            if k not in s.ort:
                s.ort[k] = len(s.lev)
                s.lev.append(G[i][0])
                s.dur.append(G[i][1])
                s.nex.append(s.ort[k] if p is None else p)
            p = s.ort[k]
        if len(s.lev) > 256:
            raise ZuGross("Zu viele verschiedene Huellkurven")
        return p


class Raster:
    """Time in microseconds -> ticks. They are counted from the start of each section, so that repeated sections get the same numbers"""

    def __init__(s, teile, ende):
        T = TICK * 1e6
        s.T = T
        s.wahl = [sorted({0} | {x for x in g if 0 < x < ende}) for g in teile] or [[0]]
        lang = lambda g: [y - x for x, y in zip(g, g[1:])]
        fehler = lambda g: abs(sum(round(d / T) for d in lang(g)) * T / g[-1] - 1) if len(g) > 1 else 0
        s.grenzen = max([g for g in s.wahl if fehler(g) < 0.001 and min(lang(g) or [1e9]) > 2e5] or [[0]], key=len)
        s.ticks = [0]
        for d in lang(s.grenzen):
            s.ticks.append(s.ticks[-1] + round(d / T))
        s.ende = max(1, s(ende))

    def __call__(s, t):
        k = max(0, bisect.bisect_right(s.grenzen, t + 2000) - 1)
        return max(0, s.ticks[k] + round((t - s.grenzen[k]) / s.T))


class Ereignis:
    """What happens on a track at one tick: lage new position in the envelope tables (release), laut loudness, and the entry that
    waits: RUHE, a tone or a sample (ton), with the start of instrument `ins`, or with bindung without a new start"""

    __slots__ = ("ton", "ins", "laut", "lage", "bindung")

    def __init__(s, ton=RUHE, ins=None, laut=None, bindung=False):
        s.ton, s.ins, s.laut, s.lage, s.bindung = ton, ins, laut, None, bindung

    def aufwand(s):
        """Time slots that the player needs, about"""
        return 14 if s.ton == RUHE else 26 if s.bindung else 36


def teilertabelle(D):
    """At most 247 different tones: (tone -> code, divisors); very similar ones are put together"""
    grenze = 0
    while True:
        G = []
        for d in sorted(D):
            if G and 1200 * math.log2(d / G[-1][0]) <= grenze:
                G[-1].append(d)
            else:
                G.append([d])
        if len(G) <= 256 - NOTE:
            break
        grenze += 1
    return {d: NOTE + i for i, g in enumerate(G) for d in g}, [round(math.exp(sum(map(math.log, g)) / len(g))) for g in G]


def _stimmen(s, tk, H, zusatz, stufung):
    """Voices of a song: ([{tick: Ereignis}], divisors)"""
    fein = lambda a: 127 - stufung * round((127 - einheit(a)) / stufung) if einheit(a) else 0
    E = [{} for _ in s.stereo]
    gilt = lambda n: zusatz or not s.instr[n.q].x
    schritt = 2 * TICK * 1e6  # every voice gets a new level with every second tick
    nr, teiler = teilertabelle({d for n in s.noten if gilt(n) for _, d in n.ton})
    pos = {}
    for q, kurve in sorted({(n.q, bool(s.kenn.get(n.v))) for n in s.noten if gilt(n)}):  # a volume curve is heard at the next entry
        i = s.instr[q]
        pos[q, kurve] = H.lege([fein(i.pegel(k * schritt) / 1000) for k in range(math.ceil(i.h[-1][0] / schritt) + 1)], 4 if kurve else 255)

    def ausklang(i, ab, d):
        """Position of a table that fades from the level at time ab to silence at d"""
        a = i.pegel(ab) / 1000
        g = 3 + stufung  # start on a coarser grid: fewer different tables
        a = 10 ** (-(127 - g * round(einheit(a) / g)) * DB / 20) if einheit(a) < 125 else 1
        n = max(1, round((d - ab) / schritt))
        return H.lege([max(0, fein(a * (1 - (k + 0.5) / n))) for k in range(n)] + [0])

    for v, N in enumerate(s.stimmen()):
        N = [(n, e) for n, e in N if gilt(n) and e > n.t]
        L = E[v]
        for j, (n, e) in enumerate(N):
            a, z, i = tk(n.t), tk(e), s.instr[n.q]
            naechste = tk(N[j + 1][0].t) if j + 1 < len(N) else 10**9
            if naechste <= a:
                continue
            z = min(max(z, a + 1), naechste)
            for y in [y for y in L if y >= a]:
                del L[y]

            def laut(t):
                l = einheit(min(1, AMP[n.l] * s.kurve(v, t)))
                return 127 if l > 125 else 2 * round(l / 2)

            L[a] = Ereignis(nr[n.ton[0][1]], pos[n.q, bool(s.kenn.get(v))], laut(n.t))
            ton = L[a].ton
            for y, d in n.ton[1:]:
                y = tk(n.t + y)
                if y <= a:
                    L[a].ton = ton = nr[d]
                elif y < z and nr[d] != ton:
                    L[y] = Ereignis(nr[d], bindung=True)
                    ton = nr[d]
            if s.kenn.get(v):  # the volume curve of the voice changes the loudness of a note that goes on
                l = L[a].laut
                for y in range(a + 2, z, 2):
                    neu = laut(n.t + (y - a) * TICK * 1e6)
                    if abs(neu - l) >= 3:
                        L.setdefault(y, Ereignis()).laut = l = neu
            ab = min(i.aus, (e - n.t) // 2)
            y = tk(e - ab)
            if i.aus and z - y >= 2 and y > a:
                L.setdefault(y, Ereignis()).lage = ausklang(i, e - n.t - ab, e - n.t)
            elif z < naechste:
                L.setdefault(z, Ereignis()).lage = 0
        for y in [y for y in L if y >= tk.ende]:
            del L[y]
    return E, teiler


def _entzerre(E):
    """The player starts one tone after the other, about 2 ms each. Where many things happen at the same tick, the fades and half of the
    tones move to the tick before: then no tone is much too late"""

    def frueher(L, y):
        if not y or y - 1 in L:
            return 0
        L[y - 1] = L.pop(y)
        return 1

    for y in sorted({y for L in E for y in L}):
        M = [L for L in E if y in L]
        if sum(L[y].aufwand() for L in M) <= 72:
            continue
        for L in M:
            if L[y].ton == RUHE:
                frueher(L, y)
        M = [L for L in M if y in L and L[y].ton != RUHE]
        n = 0
        for L in reversed(M):
            if n >= len(M) // 2:
                break
            n += frueher(L, y)


def _abschnitt(L, zeiten, a, b):
    """Entries of one track from tick a to b. Instrument and loudness are repeated at the start, so that a section can follow any other"""
    B = bytearray()
    ins = laut = None
    Z = zeiten[bisect.bisect_left(zeiten, a) : bisect.bisect_left(zeiten, b)]
    if not Z or Z[0] != a:
        Z = [a] + Z
    leer = Ereignis()
    for t, u in zip(Z, Z[1:] + [b]):
        e = L.get(t, leer)
        if e.ins is not None and e.ins != ins:
            B += bytes([INSTR, e.ins])
            ins = e.ins
        if e.laut is not None and e.laut != laut:
            B += bytes([LAUT, e.laut])
            laut = e.laut
        if e.lage is not None:
            B += bytes([LAGE, e.lage])
        d = u - t
        B += bytes([e.ton, min(d, 127) | BINDUNG * e.bindung])
        while d > 127:
            d -= 127
            B += bytes([RUHE, min(d, 127)])
    return bytes(B + bytes([ENDE]))


def notendaten(s, nummer, zusatz=True, ende=None):
    """Tables and note lists of a vme.Song: (whole pages, report). nummer: {instrument: number of its sample}; zusatz: with the extra
    waves of the converter; ende: stop at this time (microseconds). Raises ZuGross if a table overflows"""
    ende = min(ende or s.ende, s.ende)
    tk = Raster(s.teile, ende)
    schlaege = [x for x in s.schlaege if x.t < ende]
    if len(s.stereo) > 9 or len(s.spuren) > SPUREN or set(s.stereo + s.spuren) - set("LMR"):
        raise Fehler("Hoechstens 9 Stimmen und 3 Sample-Spuren")
    for stufung in (2, 3, 4, 5, 6):  # coarser levels if there are too many different envelopes
        H = Huellen()
        try:
            stimmen, teiler = _stimmen(s, tk, H, zusatz, stufung)
            break
        except ZuGross:
            if stufung == 6:
                raise
    spuren = [{} for _ in range(SPUREN)]
    # A sample starts at the pointer change after its entry. The most important track comes last: with fewer cards several tracks
    # share a DAC, and if they start together, the last one is heard
    for x in schlaege:
        spuren[len(s.spuren) - 1 - x.k][max(0, tk(x.t) - 1)] = Ereignis(NOTE + nummer[x.q])
    _entzerre(stimmen)
    # ---- note lists: for every track the division into sections that needs least memory
    schon, folgen = {}, []
    for nr, L in enumerate(spuren + stimmen):
        zeiten = sorted(L)
        best = None
        for g in tk.wahl:
            g = [tk(x) for x in g]
            for k, vor in ((1, 1), (1, 0), (2, 1), (2, 0), (4, 1), (4, 0)):  # vor: one tick earlier, because entries may have moved
                G = sorted({max(0, x - vor) for x in g[::k] if x < tk.ende} | {tk.ende})
                T = [_abschnitt(L, zeiten, a, b) for a, b in zip(G, G[1:])]
                n = sum(len(x) for x in set(T) - set(schon)) + 2 * len(T)
                if best is None or n < best[0]:
                    best = n, T
        for x in best[1]:
            schon.setdefault(x, len(schon))
        folgen.append([schon[x] for x in best[1]])
    # ---- addresses count from the start of the song data
    vorn = 5 * 256 + 2 + 2 * len(folgen)
    n = vorn + 2 * sum(len(f) + 1 for f in folgen)
    ort = {}
    for x, i in schon.items():
        ort[i] = n
        n += len(x)
    if n > 0xFE00:
        raise ZuGross("Songdaten zu gross")
    worte = []
    p = vorn
    for f in folgen:
        worte.append(p)
        p += 2 * len(f) + 2
    for f in folgen:
        worte += [ort[i] for i in f] + [0]
    voll = lambda b: bytes(b).ljust(256, b"\0")
    D = voll(H.nex) + voll(H.lev) + voll(H.dur) + voll([0] * NOTE + [d & 255 for d in teiler]) + voll([0] * NOTE + [d >> 8 for d in teiler])
    D += struct.pack(f"<H{len(worte)}H", len(worte), *worte) + b"".join(schon)
    seiten = -(-len(D) // 256)
    D = D.ljust(256 * seiten, b"\0")
    return D, dict(song=seiten, ende=ende / 1e6, ticks=tk.ende, huellen=len(H.lev), toene=len(teiler), ohne_zusatz=not zusatz)


def datei(s, D, ticks, samples, system=None):
    """Song file of the vme.Song s with the data from notendaten() and these samples (values for the DAC). system: memory of the
    computer, None = any size (for listening on the PC). Returns None if the memory is too small"""
    klang = [x.ljust(-(-len(x) // 256) * 256, b"\0") for x in samples]
    if len(klang) > 16:
        raise Fehler("Hoechstens 16 Samples")
    lang = [len(x) // 256 for x in klang]
    seiten = len(D) // 256
    klasse = next((z for z in KLASSEN if z <= (system or 64) and passt(seiten, lang, z)), None if system else 64)
    if klasse is None:
        return None
    # ---- header
    text = [z.upper()[:40].ljust(40) for z in s.text][:4]
    text = text + [" " * 40] * (4 - len(text)) if any(z.strip() for z in text) else []
    titel = s.titel.upper()[:30].ljust(30)
    if any(not 32 <= ord(c) < 96 for z in text + [titel] for c in z):
        raise Fehler("Titel und Beschreibung: nur Grossbuchstaben, Ziffern und Satzzeichen")
    sek = int(ticks * TICK)
    seite = lambda S, n: bytes("LMR".index(x) for x in S).ljust(n, b"\0")
    kopf = NAME + bytes([KLASSEN.index(klasse), len(s.stereo), len(s.spuren)]) + seite(s.stereo, 9) + seite(s.spuren[::-1], 3)
    kopf += b"%d:%02d" % (min(9, sek // 60), sek % 60) + bytes([seiten, len(klang), bool(text)]) + titel.encode() + bytes(lang).ljust(16, b"\0")
    assert len(kopf) == KOPF
    return dos(kopf + druecke(b"", D) + bytes(ord(c) | 128 for z in text for c in z) + b"".join(druecke(b"", x) for x in klang))


def passt(seiten, lang, system):
    """Does the loader find room for these pages? Samples go to the language card first, in the order of the file"""
    haupt, karte = SPEICHER[system]
    for n in lang:
        if n <= karte:
            karte -= n
        else:
            seiten += n
    return seiten <= haupt


# ---------- Reading ----------
class Datei:
    """Content of a song file. nex, lev, dur, teiler: tables; samples: values for the DAC; stereo, spuren: sides, e.g. "LMR", in the order of the file:
    voices with the most important one first, sample tracks with the most important one last"""

    def ereignisse(s, nr):
        """Entries of track nr (0-2 samples, from 3 on voices) in playing order: (tick, code, value); code INSTR, LAUT, LAGE, or
        the code of a rest, tone or sample with its duration, where BINDUNG may be added"""
        D, t = s.daten, 0
        wort = lambda p: D[p] | D[p + 1] << 8
        folge = wort(5 * 256 + 2 + 2 * nr)
        while True:
            p = wort(folge)
            folge += 2
            if p < 256:
                return
            while D[p] != ENDE:
                yield t, D[p], D[p + 1]
                if D[p] >= RUHE:
                    t += D[p + 1] & 127
                p += 2

    @property
    def ende(s):
        """Length in ticks"""
        return min(sum(w & 127 for _, c, w in s.ereignisse(n) if c >= RUHE) for n in range(SPUREN + len(s.stereo)))

    def verlauf(s):
        """What the player sends to the card: ([for each voice: (tick, 0, volume byte) or (tick, 1, divisor)], [for each track: (tick,
        number of the sample)])"""
        karte = lautstaerken()
        S, V = [], []
        for n in range(SPUREN):
            S.append([(t + 1, c - NOTE) for t, c, _ in s.ereignisse(n) if c >= NOTE])
        for v in range(len(s.stereo)):
            E, L = {}, []
            for t, c, w in s.ereignisse(SPUREN + v):
                E.setdefault(t, []).append((c, w))
            lage = laut = ins = 0
            warte = 1
            alt = None
            for t in range(s.ende):
                neu = False
                if t % 2 == (v in (3, 4, 5, 7)):  # copy A of the engine serves the voices 0-2, 6 and 8, copy B the others
                    warte -= 1
                    if not warte:
                        lage = s.nex[lage]
                        warte = s.dur[lage]
                        neu = True
                for c, w in E.get(t, ()):
                    if c == INSTR:
                        ins = w
                    elif c == LAUT:
                        laut = w
                    elif c == LAGE:
                        lage, warte = w, 1
                    elif c >= NOTE:
                        L.append((t, 1, s.teiler[c]))
                        if not w & BINDUNG:
                            lage, warte, neu = ins, s.dur[ins], True
                l = karte[s.lev[lage] + laut] if neu else alt
                if l != alt:
                    L.append((t, 0, l))
                    alt = l
            V.append(L)
        return V, S


def lies(f):
    f = f[4:] if f[4:13] == NAME else f
    if f[:9] != NAME:
        raise Fehler("Kein Song fuer MP8.MC ab Version 2" + (" (frueheres Format)" if f[:8] == b"MC16SONG" or f[4:12] == b"MC16SONG" else ""))
    s = Datei()
    s.system = KLASSEN[f[9]]
    s.stereo = "".join("LMR"[x] for x in f[12 : 12 + f[10]])
    s.spuren = "".join("LMR"[x] for x in f[21 : 21 + f[11]])
    s.zeit = f[24:28].decode("ascii")
    s.seiten = f[28]
    s.titel = f[31:61].decode("ascii").rstrip()
    s.daten, i = loese(b"", f, KOPF, 256 * f[28])
    s.text = []
    if f[30]:
        s.text = [bytes(c & 127 for c in f[j : j + 40]).decode("ascii").rstrip() for j in range(i, i + 160, 40)]
        i += 160
    s.samples = []
    for n in f[61 : 61 + f[29]]:
        b, i = loese(b"", f, i, 256 * n)
        s.samples.append(bytes(b))
    s.nex, s.lev, s.dur = s.daten[:256], s.daten[256:512], s.daten[512:768]
    s.teiler = [a | b << 8 for a, b in zip(s.daten[768:1024], s.daten[1024:1280])]
    return s
