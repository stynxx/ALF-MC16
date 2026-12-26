# (2026) VMM - Vintage Micro Music
"""Songs as notes, and the files .VME of the VMM Editor. Documentation: "5 Converters and Tools.pdf", section 13.

Song.importiere(["file.mod", options of mc16konv.py ...])   any piece the converter can read, in full length
Song.aus_datei(content, samples)                              song for MP8 (MP8S, MP8C)
Song.lies(path), song.sichere(path)                           .VME
song.packe(64)                                                song for MP8, fitted into the memory of a computer with 48, 64 or 128K

A song has instruments. Each one has one envelope; it plays tones or a sample. The loudness of a note is the sum of its
instrument's envelope, its own loudness and the volume curve of its voice, all in steps of the card: 32 steps are a factor of 2.

The converter makes timelines for every voice (mc16konv.Stueck). Here they become notes and go back to timelines without loss,
so that an unchanged piece gives the same song as the converter. All times are whole microseconds.

A file .VME is a ZIP archive: song.json, and samples/NAME.wav (16 bits)."""

import io
import json
import math
import os
import re
import wave
import zipfile

import mc16konv as mk
import mc16werkzeug as mw
from mc16werkzeug import PEGEL, RATE, UHR, Fehler

VERSION = 2
STILL = -192  # lowest value of a volume curve: silence
LAUTER = 32  # highest one
SCHRITT = 11000  # time step of the envelopes in microseconds
TIEF, HOCH = 63600, 356  # divisors of the lowest and the highest tone, about 28 Hz and 5 kHz
NAMEN = {"de": "C C# D D# E F F# G G# A A# H".split(), "en": "C C# D D# E F F# G G# A A# B".split()}
us = lambda t: round(t * 1e6)


def tonnummer(teiler):
    """Divisor -> number of the tone as in MIDI (60 = C4), with fractions"""
    return 69 + 12 * math.log2(UHR / teiler / 440)


def teiler_von(nummer):
    return max(HOCH, min(TIEF, round(UHR / (440 * 2 ** ((nummer - 69) / 12)))))


def tonname(teiler, sprache="de"):
    n = round(tonnummer(teiler))
    return f"{NAMEN[sprache][n % 12]}{n // 12 - 1}"


def nummer_von(text):
    """C4, A#3, H2 (German) or B2 -> number of the tone; None: not a name"""
    m = re.fullmatch(r"\s*([A-Ha-h])(#?)(-?\d)\s*", text)
    if not m:
        return None
    n = dict(C=0, D=2, E=4, F=5, G=7, A=9, H=11, B=11)[m[1].upper()] + len(m[2]) + 12 * (int(m[3]) + 1)
    return n if 21 <= n <= 111 else None


class Instrument:
    """n name, f colour (number, or "#rrggbb"), h envelope as corner points [[microseconds, 0-255]], its last value is held; aus:
    length of the fade at the end of a note; s name of its sample, None = tones; x: extra waves that the converter has added.
    eigen: the envelope was edited. Until then every imported note keeps its original curve, and h shows the typical one;
    orig: (h, aus) as imported"""

    __slots__ = ("n", "f", "h", "aus", "s", "eigen", "x", "orig")

    def __init__(s, n, f=0, h=None, aus=0, sample=None, eigen=True, x=False, orig=None):
        s.n, s.f, s.h, s.aus, s.s, s.eigen, s.x, s.orig = n, f, h or [[0, 255]], aus, sample, eigen, x, orig

    def kopie(s, **neu):
        i = Instrument(s.n, s.f, s.h, s.aus, s.s, s.eigen, s.x, s.orig)
        for k, x in neu.items():
            setattr(i, k, x)
        return i

    def pegel(s, z):
        """Value of the envelope at time z, without the fade at the end"""
        P = s.h
        if z <= P[0][0]:
            return P[0][1]
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            if z < x1:
                return y0 + (y1 - y0) * (z - x0) / max(1, x1 - x0)
        return P[-1][1]

    def stufen(s, d):
        """Volume steps [[time, 0-255]] of a note with duration d"""
        aus = min(s.aus, d // 2)
        ab, tief = d - aus, None
        L = []
        z = 0
        while z < max(1, d):
            if z < ab or not aus:
                l = s.pegel(z)
                if z > s.h[-1][0] and L and L[-1][1] == round(l):  # held: go on where it fades
                    if not aus:
                        break
                    z = ab
                    continue
            else:
                tief = s.pegel(ab) if tief is None else tief
                l = tief * (1 - (z - ab) / aus)
            l = max(0, min(255, round(l)))
            if not L or l != L[-1][1]:
                L.append([z, l])
            z = min(z + SCHRITT, ab) if z < ab else z + SCHRITT
        return L


class Note:
    """v voice, t start, d duration; ton [[time in the note, divisor]]; q instrument; l loudness 0-255 at the peak of the envelope;
    laut original volume steps [[time in the note, 0-255]] or None; w: how exactly the converter places it on the time grid:
    + 1 = the end exactly, + 4 = the start exactly, + 2 = the start on the coarser grid, 0 = its volume is that of the note before"""

    __slots__ = ("v", "t", "d", "ton", "q", "l", "laut", "w")

    def __init__(s, v, t, d, ton, q, l=200, laut=None, w=5):
        s.v, s.t, s.d, s.ton, s.q, s.l, s.laut, s.w = v, t, d, ton, q, l, laut, w

    def kopie(s, **neu):
        n = Note(s.v, s.t, s.d, s.ton, s.q, s.l, s.laut, s.w)
        for k, x in neu.items():
            setattr(n, k, x)
        return n

    def hauptton(s):
        """The divisor that sounds longest"""
        dauer = {}
        for (a, x), b in zip(s.ton, [e[0] for e in s.ton[1:]] + [max(s.d, s.ton[-1][0] + 1)]):
            dauer[x] = dauer.get(x, 0) + max(0, min(b, s.d) - min(a, s.d))
        return max(dauer, key=dauer.get)

    def transponiert(s, n):
        """by n semitones"""
        return s.kopie(ton=[[a, teiler_von(tonnummer(x) + n)] for a, x in s.ton])


class Schlag:
    """One sample that is played: k track, t time, q instrument, l loudness in steps (0 = as the sample is)"""

    __slots__ = ("k", "t", "q", "l")

    def __init__(s, k, t, q, l=0):
        s.k, s.t, s.q, s.l = k, t, q, l

    def kopie(s, **neu):
        x = Schlag(s.k, s.t, s.q, s.l)
        for k, y in neu.items():
            setattr(x, k, y)
        return x


# ---- Envelopes: corner points for editing <-> volume steps ----
def ecken(laut, d, genau=6):
    """Few corner points [[time, volume]] that follow the steps with an error of at most `genau`"""
    P = [[a, l] for a, l in laut if a < d] or [[0, laut[0][1]]]
    if d > P[-1][0]:
        P.append([d, P[-1][1]])
    behalte = {0, len(P) - 1}
    offen = [(0, len(P) - 1)]
    while offen:
        a, b = offen.pop()
        (x0, y0), (x1, y1) = P[a], P[b]
        fehler, wo = 0, 0
        for i in range(a + 1, b):
            y = y0 + (y1 - y0) * (P[i][0] - x0) / max(1, x1 - x0)
            if abs(P[i][1] - y) > fehler:
                fehler, wo = abs(P[i][1] - y), i
        if fehler > genau:
            behalte.add(wo)
            offen += [(a, wo), (wo, b)]
    return [P[i] for i in sorted(behalte)]


def adsr(an=0.0, ab=0.1, halten=0.6):
    """Corner points of a classic envelope: attack and decay in seconds, sustain 0-1"""
    an, ab = us(an), us(ab)
    # 32 steps are half the loudness, so a part of the loudness is a distance in steps
    h = max(0, 255 + round(32 * math.log2(max(halten, 0.004))))
    return ([[0, 160], [an, 255]] if an else [[0, 255]]) + ([[an + max(1, ab), h]] if h < 255 else [])


def kennwert(P, t):
    """Value of a volume curve [[time, steps]] at time t"""
    if not P:
        return 0
    if t <= P[0][0]:
        return P[0][1]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        if t < x1:
            return y0 + (y1 - y0) * (t - x0) / max(1, x1 - x0)
    return P[-1][1]


def _lage(n):
    """An original curve for comparison: (volume steps with 255 as peak, length of the fade at the end)"""
    hoch = max(l for _, l in n.laut)
    L = [[a, max(0, l - hoch + 255)] for a, l in n.laut]
    P = ecken(L, n.d, 8)
    aus = 0
    if len(P) > 2 and P[-2][1] - P[-1][1] > 40 and n.d - P[-2][0] < min(400000, n.d * 0.5):
        aus = n.d - P[-2][0]
    return L, aus


def typisch(N):
    """The envelope that suits these notes best: (corner points, fade at the end, notes that differ clearly)"""
    G = [_lage(n) for n in N]
    R = sorted(a for _, a in G if a)
    aus = R[len(R) // 2] if len(R) > len(G) / 2 else 0
    zeiten = [*range(0, 220000, SCHRITT), *range(220000, 6000000, 4 * SCHRITT)]
    W = []  # for each note its values at these times, as long as it does not fade
    for n, (L, a) in zip(N, G):
        w, i = [], 0
        for z in zeiten:
            if z and z >= n.d - a:
                break
            while i + 1 < len(L) and L[i + 1][0] <= z:
                i += 1
            w.append(L[i][1])
        W.append(w)
    P = []
    for j, z in enumerate(zeiten):
        x = sorted(w[j] for w in W if len(w) > j)
        if len(x) < max(1, len(W) / 20):
            break
        P.append([z, x[len(x) // 2]])
    anders = [n for n, w in zip(N, W) if sum(abs(a - p[1]) for a, p in zip(w, P)) / len(w) > 24]
    h = ecken(P, P[-1][0], 5)
    if len(h) > 1 and h[-1][1] == h[-2][1]:
        h.pop()
    hoch = max(l for _, l in h)  # the peak is always 255
    return [[a, l - hoch + 255] for a, l in h], aus, anders


def wav_bytes(daten):
    """Sample file of the player -> WAV without loss"""
    b = mw.sample_lesen(daten)
    f = io.BytesIO()
    with wave.open(f, "wb") as w:
        w.setparams((1, 2, round(RATE), 0, "NONE", ""))
        w.writeframes(b"".join((4 * PEGEL[v] * (-1 if v & 1 else 1)).to_bytes(2, "little", signed=True) for v in b))
    return f.getvalue()


def aus_wav(b):
    with wave.open(io.BytesIO(b)) as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise ValueError
        d = w.readframes(w.getnframes())
    x = [int.from_bytes(d[i : i + 2], "little", signed=True) for i in range(0, len(d), 2)]
    return mw.sample_datei(mk.kodiere(x, 4 * PEGEL[255] * 0.97))


GANZ = PEGEL[255] * 0.97  # kodiere() with this value changes nothing


def pegelwerte(daten):
    """Sample file of the player -> list of values, full level = PEGEL[255]"""
    return [-PEGEL[v] if v & 1 else PEGEL[v] for v in mw.sample_lesen(daten)]


def samplesseiten(st):
    return sum(-(-len(mw.sample_lesen(b)) // 256) for b in st.daten.values())


def kuerze_samples(st, budget):
    """Shorten the samples of a piece to so many pages: frequent and loud parts are worth most, as in mc16konv.aus_mod"""
    zahl = {}
    for _, _, n in st.spiel:
        zahl[n] = zahl.get(n, 0) + 1
    X = {j: pegelwerte(st.daten[n]) for j, n in enumerate(st.samples)}
    wert = {j: [zahl.get(j, 1) ** (0.6 if st.dicht else 0.4) * math.sqrt(sum(y * y for y in x[a : a + 256]) / 256) for a in range(0, len(x), 256)] for j, x in X.items()}
    for j, n in mk.teile_seiten(list(X), wert, budget, False).items():
        if 256 * n < len(X[j]):
            st.daten[st.samples[j]] = mw.sample_datei(mk.kodiere(mk.kuerze_sample(X[j], n, st.dicht), GANZ))


class Song:
    def __init__(s):
        s.titel = "OHNE TITEL"
        s.text = []
        s.karten = 3
        s.stereo = []  # side of every voice, the most important one first: L, M, R
        s.spuren = []  # side of every sample track
        s.kenn = {}  # volume curves: ("v", voice) or ("k", track) -> [[time, steps]]
        s.instr = {}  # number -> Instrument
        s.noten = []
        s.schlaege = []
        s.samples = {}  # name -> sample file of the player, in full length
        s.ende = 0
        s.teile = [[0]]  # places at which the song may be divided into sections, several choices
        s.raster = []  # finest grid of the original
        s.dicht = False
        s.info = []  # messages of the import

    # ---- timelines of the converter ----
    @classmethod
    def aus_stueck(cls, st, namen=None):
        """namen: names for the sources, where the piece has none"""
        s = cls()
        s.titel, s.text, s.karten = st.titel, list(st.text), st.karten
        s.stereo, s.spuren = list(st.stereo), list(st.spuren)
        s.samples = {n: st.daten[n] for n in st.samples}
        s.ende = us(st.ende)
        s.teile = [sorted({us(x) for x in g}) for g in st.teile]
        s.raster = sorted({us(x) for x in st.raster})
        s.dicht = bool(getattr(st, "dicht", False))
        s.info = list(st.info)
        for v in range(len(st.stereo)):
            E = {}  # time -> [divisor, volume, exact, source of a new note]
            for t, w, d in st.ton:
                if w == v:
                    E.setdefault(us(t), [None] * 4)[0] = d
            for t, w, l, wi in st.laut:
                if w == v:
                    e = E.setdefault(us(t), [None] * 4)
                    e[1:3] = l, bool(e[2] or wi)
            for t, w, q in st.anschlag:
                if w == v:
                    E.setdefault(us(t), [None] * 4)[3] = q
            n = None
            teiler, pegel, quelle = 1000, 0, None
            stumm = None  # start of a note that is still silent
            for t, (d, l, wi, q) in sorted(E.items()):
                teiler = d or teiler
                neu = q is not None or not pegel
                quelle = quelle if q is None else q
                pegel = pegel if l is None else l
                if pegel and neu:
                    if n:
                        n.d = t - n.t
                    n = Note(v, t, s.ende - t, [[0, teiler]], quelle, 0, [[0, pegel]], 0 if l is None else 4 if wi else 2)
                    if q is None and stumm and t - stumm[0] < 30000:  # rises from 0
                        n.t, n.w = stumm[0], 4
                        n.ton, n.laut = [[0, stumm[1]]] + [[t - n.t, teiler]] * (teiler != stumm[1]), [[0, 0], [t - n.t, pegel]]
                    s.noten.append(n)
                    stumm = None
                elif not pegel:
                    if n:
                        n.d, n.w = t - n.t, n.w + bool(wi)
                        n = None
                    stumm = (t, teiler) if q is not None else stumm
                elif n:
                    if d and d != n.ton[-1][1]:
                        n.ton.append([t - n.t, d])
                    if l and l != n.laut[-1][1]:
                        n.laut.append([t - n.t, l])
        s.noten = [n for n in s.noten if n.d > 0]
        s._instrumente({**{q: str(x) for q, x in st.quellen.items()}, **(namen or {})})
        nr = {}
        zahl = {}
        for n in s.samples:  # the same sample at several pitches gets numbers
            nr[n] = s.neue_nummer()
            t = st.sampletitel.get(n) or n
            zahl[t] = zahl.get(t, 0) + 1
            s.instr[nr[n]] = Instrument(f"{t} ({zahl[t]})" if zahl[t] > 1 else t, nr[n], sample=n)
        s.schlaege = [Schlag(k, us(t), nr[st.samples[n]]) for t, k, n in st.spiel]
        s.ordne()
        return s

    def _instrumente(s, quellen):
        """Instruments for the notes of an import. Notes of a source whose envelopes differ clearly get up to three"""
        Q = {}
        for n in s.noten:
            n.l = max(l for _, l in n.laut)
            Q.setdefault(n.q, []).append(n)
        for q in sorted(Q, key=lambda q: (len(str(q)) - str(q).endswith("+"), str(q))):
            zusatz = str(q).endswith("+")
            name = quellen.get(int(str(q)[:-1]) if zusatz else q, "").strip()
            zahl = str(q).rstrip("+")
            name = name if name.startswith(zahl + " ") or name.endswith(" " + zahl) else f"{zahl} {name}".strip()
            offen = Q[q]
            for art in ("", " B", " C"):
                h, aus, anders = typisch(offen)
                if art == " C" or len(anders) < max(4, 0.1 * len(offen)):
                    anders = []
                i = s.neue_nummer()
                s.instr[i] = Instrument(name + art + " +" * zusatz, i, h, aus, None, False, zusatz, (h, aus))
                weg = set(anders)
                for n in offen:
                    if n not in weg:
                        n.q = i
                offen = anders
                if not offen:
                    break

    def neue_nummer(s):
        return max(s.instr, default=-1) + 1

    def ordne(s):
        s.noten.sort(key=lambda n: (n.v, n.t))
        s.schlaege.sort(key=lambda x: (x.k, x.t))

    def stimmen(s):
        """[(note, end)] for each voice in time order; a note ends at the latest where the next one starts"""
        V = [[] for _ in s.stereo]
        for n in sorted(s.noten, key=lambda n: n.t):
            V[n.v].append(n)
        return [[(n, min(n.t + n.d, s.ende, N[i + 1].t if i + 1 < len(N) else s.ende)) for i, n in enumerate(N)] for N in V]

    def verlauf(s, n, ende):
        """Volume steps [[time in the note, 0-255]] that are heard: envelope, loudness of the note and volume curve of the voice"""
        i = s.instr[n.q]
        if n.laut and not i.eigen:
            L, hoch = n.laut, max(l for _, l in n.laut)
        else:
            L, hoch = i.stufen(ende - n.t), 255
        P = s.kenn.get(("v", n.v))
        if n.l == hoch and not P:
            return L
        wert = lambda l, k: 0 if not l or k <= STILL else max(0, min(255, round(l + n.l - hoch + k)))
        if not P:
            return [[a, wert(l, 0)] for a, l in L]
        Z = {a for a, _ in L}
        for (x0, y0), (x1, y1) in zip(P, P[1:]):  # more steps where the curve rises or falls
            if y0 != y1 and x1 > n.t and x0 < ende:
                Z |= {z for z in range(0, ende - n.t, 2 * SCHRITT) if x0 <= n.t + z <= x1 + 2 * SCHRITT}
        aus, j = [], 0
        for z in sorted(Z):
            while j + 1 < len(L) and L[j + 1][0] <= z:
                j += 1
            l = wert(L[j][1], kennwert(P, n.t + z))
            if not aus or l != aus[-1][1]:
                aus.append([z, l])
        return aus

    def lautstaerke(s, x):
        """Loudness of a stroke in steps. The player has no volume for samples: every loudness is a sample of its own, so there
        are only steps of a factor of 2. None = silent"""
        k = kennwert(s.kenn.get(("k", x.k)), x.t)
        return None if k <= STILL else max(-160, min(32, 32 * round((x.l + k) / 32)))

    def klangdatei(s, q, l=0):
        """Sample file of an instrument with its envelope, l steps louder"""
        i = s.instr[q]
        daten = s.samples[i.s]
        if not l and not i.aus and all(y == 255 for _, y in i.h):
            return daten
        x = pegelwerte(daten)
        g = min(2 ** (l / 32), PEGEL[255] / max(1, max(map(abs, x))))
        d = len(x)
        aus = min(d // 2, round(i.aus / 1e6 * RATE))
        huelle = [PEGEL[max(0, min(255, round(i.pegel(z / RATE * 1e6))))] / PEGEL[255] for z in range(0, d, 32)]
        x = [y * g * huelle[j // 32] * (min(1, (d - j) / aus) if aus else 1) for j, y in enumerate(x)]
        while len(x) > 256 and max(map(abs, x[-256:])) < 1:  # silence at the end needs no memory
            del x[-256:]
        return mw.sample_datei(mk.kodiere(x, GANZ))

    def stueck(s, stumm=(), zusatz=True):
        """Timelines for the converter; stumm: voices and tracks ("v", n) or ("k", n) to leave out; zusatz: with extra waves"""
        st = mk.Stueck(s.titel, s.karten)
        st.text, st.stereo, st.spuren = list(s.text), "".join(s.stereo), "".join(s.spuren)
        st.ende, st.teile = s.ende / 1e6, [[x / 1e6 for x in g] for g in s.teile]
        st.dicht = s.dicht
        for v, N in enumerate(s.stimmen()):
            if ("v", v) in stumm:
                continue
            pegel = 0
            N = [x for x in N if zusatz or not s.instr[x[0].q].x]
            for i, (n, e) in enumerate(N):
                if e <= n.t:
                    continue
                st.ton += [((n.t + a) / 1e6, v, d) for a, d in n.ton if n.t + a < e]
                L = [((n.t + a) / 1e6, v, l, a == 0 and n.w > 3) for a, l in s.verlauf(n, e) if n.t + a < e]
                st.laut += L[n.w < 2 and L[0][2] == pegel :]
                pegel = L[-1][2]
                if i + 1 == len(N) or N[i + 1][0].t > e:
                    st.laut.append((e / 1e6, v, 0, bool(n.w & 1)))
                    pegel = 0
        nummer = {}  # (instrument, loudness) -> number of the sample
        inhalt = {}
        for x in sorted(s.schlaege, key=lambda x: list(s.instr).index(x.q)):
            l = s.lautstaerke(x)
            if ("k", x.k) in stumm or x.t >= s.ende or l is None:
                continue
            if (x.q, l) not in nummer:
                b = s.klangdatei(x.q, l)
                if b not in inhalt:
                    name = s.instr[x.q].s
                    if name in st.daten:
                        name = next(n for n in (name[:20] + z for z in "ABCDEFGHIJKLMNOPQRSTUVWXYZ") if n not in st.daten and n not in s.samples)
                    inhalt[b] = len(st.samples)
                    st.samples.append(name)
                    st.daten[name] = b
                nummer[x.q, l] = inhalt[b]
            st.spiel.append((x.t / 1e6, x.k, nummer[x.q, l]))
        return st

    def pruefe(s):
        if len(s.spuren) > min(3, s.karten) or len(s.stereo) + len(s.spuren) > 3 * s.karten:
            raise Fehler("Zu viele Stimmen fuer diese Zahl von Karten")
        if not s.noten and not s.schlaege:
            raise Fehler("Der Song ist leer")

    # ---- export: only here the song is fitted into the memory ----
    def packe(s, system=64):
        """Song for MP8: (song file, {name: sample file}, report)"""
        s.pruefe()

        def versuch(zusatz):
            st = s.stueck(zusatz=zusatz)
            voll = samplesseiten(st)
            if voll > mk.SAMPLESEITEN[system]:
                kuerze_samples(st, mk.SAMPLESEITEN[system])
            if any(n in s.samples and not os.path.exists(os.path.join(mk.HIER, "Samples", n + ".bin")) for n in st.samples):
                st.kuerzer = lambda: kuerze_samples(st, max(12, int(0.66 * samplesseiten(st))))
            return st, mk.packe(st, system), voll

        st, p, voll = versuch(True)
        ohne = False
        if any(i.x for i in s.instr.values()) and not (p[3] > st.ende - 0.5 and p[1] < 0.056):
            # extra waves must not shorten the song, nor make the fades coarser than 55 ms
            st0, p0, _ = versuch(False)
            if p0[3] > p[3] + 0.5 or p0[1] * 1.5 < p[1]:
                st, p, ohne = st0, p0, True
        (F, so, hs, lc), r, _, ende = p
        return F, st.daten, dict(system=system, seiten=so + hs + lc, alle=mw.SYSTEME[system][0], song=so, samples=hs + lc, raster=r, ende=ende, gekuerzt=ende < s.ende / 1e6 - 0.5, gespart=samplesseiten(st) < voll, ohne_zusatz=ohne)

    def exportiere(s, ordner, systeme=(64,), packen=True):
        """Write files that VMM Disk Studio and mc16werkzeug.py take. Returns (names, reports)"""
        D, R = {}, []
        titel = mk.sauber(s.titel)[:21].strip() or "OHNE TITEL"
        for z in sorted(systeme):
            F, S, r = s.packe(z)
            R.append(r)
            D[f"{mw.SYSTEME[z][2]}{titel}"] = mw.packe_datei(F, S) if packen else F
            for n, b in {} if packen else S.items():
                if D.setdefault("SAMPLE " + n, b) != b:
                    raise Fehler("Samples der Fassungen unterscheiden sich: bitte komprimiert exportieren")
        N = []
        for n, b in D.items():
            N.append(os.path.join(ordner, mw.dateiname(n) + ".bin"))
            with open(N[-1], "wb") as f:
                f.write(b)
        return N, R

    # ---- import ----
    @classmethod
    def importiere(cls, argumente, namen=None):
        """argumente: file and options of mc16konv.py. Nothing is shortened here. namen: {number of the source: name}"""
        o = mk.lies_argumente(argumente)
        pfad = o.quelle[0]
        name = os.path.splitext(os.path.basename(pfad))[0]
        o.system, o.ungekuerzt = 128, True
        e = os.path.splitext(pfad)[1].lower()
        if e in (".mid", ".midi"):
            f = lambda: mk.aus_midi(pfad, o)
        elif mk.tracker.ist_modul(os.path.basename(pfad)):
            f = lambda: mk.aus_mod(pfad, o)
        elif e == ".alf":
            with open(pfad, "rb") as q:
                d = q.read()
            f = lambda: mk.aus_alf(d, name, o)
        else:
            raise Fehler(f"Unbekannter Dateityp: {os.path.basename(pfad)}")
        return cls.aus_stueck(mk.mache(f, o), namen)

    @classmethod
    def aus_datei(cls, f, samples=None):
        """Song for MP8. Starts of notes, bars and names are not in it: a note starts where the tone changes by more than a
        semitone or gets clearly louder. samples: {name: file} for MP8S"""
        if f[:8] == b"MC16SONG":
            f = mw.dos(f)
        g, S = mw.entpacke_datei(f)
        k = mw.song_lesen(g)
        S = samples if S is None else S
        fehlt = [n for n in k["samples"] if n not in (S or {})]
        if fehlt:
            raise Fehler(f"Sample-Datei fehlt: SAMPLE {fehlt[0]}.bin")
        karten = 3 if len(k["stereo"]) + len(k["spuren"]) > 6 or "M" in k["stereo"] + k["spuren"] and len(set(k["stereo"] + k["spuren"])) > 1 or len(k["spuren"]) > 2 else 2 if set(k["stereo"] + k["spuren"]) & set("LR") else 1
        st = mk.Stueck(k["titel"], max(karten, len(k["spuren"])))
        st.text, st.stereo, st.spuren, st.samples, st.daten = k["text"], k["stereo"], k["spuren"], k["samples"], {n: S[n] for n in k["samples"]}
        nv = len(st.stereo)
        ton, laut = [0] * nv, [0] * nv
        wechsel = [-1.0] * nv  # last change of the tone: faster changes are an arpeggio within the note
        start = [-1.0] * nv  # the player writes tone and volume one after the other: together they are one start
        G = []

        def beginn(z, n):
            if z - start[n] > 0.008:
                start[n] = z
                st.anschlag.append((z, n, n + 1))
            return start[n]

        for t, p, v, p2, v2 in mw.ablauf(k):
            z = max(0, (t - mw.VOR) / RATE)
            if p == 3:
                G.append(t / RATE)
            elif p == 1:
                st.ende = (t + 17) / RATE
            elif p in (16, 18, 20):
                st.spiel.append((t / RATE, (p - 16) // 2, v))
            elif p == 0x40:
                n, d = p2 & 15, v | v2 << 8
                if d != ton[n]:
                    if laut[n] and ton[n] and abs(tonnummer(d) - tonnummer(ton[n])) > 0.8 and z - wechsel[n] > 0.07:
                        z = beginn(z, n)
                    elif z - start[n] < 0.008:
                        z = start[n]
                    ton[n], wechsel[n] = d, z
                    st.ton.append((z, n, d))
            elif p & 128:
                n = p & 15
                if v != laut[n]:
                    if v > laut[n] + 10 or not laut[n]:
                        z = beginn(z, n)
                    elif z - start[n] < 0.008:
                        z = start[n]
                    laut[n] = v
                    st.laut.append((z, n, v, z == start[n] or v == 0))
        st.teile = [G or [0.0], [0.0]]
        st.quellen = {n + 1: f"STIMME {n + 1}" for n in range(nv)}
        return cls.aus_stueck(st)

    # ---- .VME ----
    def sichere(s, pfad):
        s.ordne()
        d = dict(
            vme=VERSION, titel=s.titel, text=s.text, karten=s.karten, stereo="".join(s.stereo), spuren="".join(s.spuren), ende=s.ende, dicht=s.dicht, info=s.info,
            instrumente=[[q, i.n, i.f, i.h, i.aus, i.s, int(i.eigen), int(i.x), i.orig] for q, i in s.instr.items()],
            kennlinien=[[a, n, P] for (a, n), P in sorted(s.kenn.items()) if P], teile=s.teile, raster=s.raster, samples=list(s.samples),
            noten=[[n.v, n.t, n.d, n.q, n.l, n.w, n.ton, n.laut] for n in s.noten], schlaege=[[x.k, x.t, x.q, x.l] for x in s.schlaege],
        )
        with open(pfad + ".neu", "wb") as f:
            with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
                fest = lambda n: zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0))  # the same song always gives the same file
                z.writestr(fest("song.json"), json.dumps(d, ensure_ascii=False, separators=(",", ":")), zipfile.ZIP_DEFLATED)
                for i, (n, b) in enumerate(s.samples.items()):
                    z.writestr(fest(f"samples/{i + 1:02d} {mw.dateiname(n)}.wav"), wav_bytes(b), zipfile.ZIP_DEFLATED)
        os.replace(pfad + ".neu", pfad)

    @classmethod
    def lies(cls, pfad):
        s = cls()
        try:
            with zipfile.ZipFile(pfad) as z:
                d = json.loads(z.read("song.json"))
                if d["vme"] > VERSION:
                    raise Fehler("Diese .VME-Datei braucht eine neuere Fassung des Programms")
                w = sorted(n for n in z.namelist() if n.startswith("samples/"))
                if len(w) != len(d["samples"]):
                    raise ValueError("samples")
                s.samples = {n: aus_wav(z.read(p)) for n, p in zip(d["samples"], w)}
            s.titel, s.text, s.karten, s.ende = str(d["titel"]), [str(x) for x in d["text"]][:4], int(d["karten"]), int(d["ende"])
            s.stereo, s.spuren = list(d["stereo"]), list(d["spuren"])
            s.dicht, s.info = bool(d["dicht"]), d["info"]
            s.teile, s.raster = d["teile"], d["raster"]
            if d["vme"] == 1:
                s._lies1(d)
            else:
                s.instr = {int(q): Instrument(n, f, h, aus, sample, bool(eigen), bool(x), orig and tuple(orig)) for q, n, f, h, aus, sample, eigen, x, orig in d["instrumente"]}
                s.kenn = {(a, int(n)): P for a, n, P in d["kennlinien"]}
                s.noten = [Note(int(v), int(t), int(l), ton, q, int(laut0), laut, int(w)) for v, t, l, q, laut0, w, ton, laut in d["noten"]]
                s.schlaege = [Schlag(int(k), int(t), q, int(l)) for k, t, q, l in d["schlaege"]]
            gut = s.karten in (1, 2, 3) and not set(s.stereo + s.spuren) - set("LMR") and s.ende > 0
            gut = gut and all(0 <= n.v < len(s.stereo) and n.ton and n.t >= 0 and s.instr[n.q].s is None for n in s.noten)
            gut = gut and all(i.s is None or i.s in s.samples for i in s.instr.values())
            if not gut or not all(0 <= x.k < len(s.spuren) and s.instr[x.q].s is not None for x in s.schlaege):
                raise ValueError("song.json")
        except Fehler:
            raise
        except OSError:
            raise
        except zipfile.BadZipFile:
            raise Fehler(f"Keine .VME-Datei oder beschaedigt: {os.path.basename(pfad)}") from None
        except Exception as x:  # the reason helps to find a fault of the program
            raise Fehler(f"Keine .VME-Datei oder beschaedigt: {os.path.basename(pfad)} ({type(x).__name__}: {x})") from None
        return s

    def _lies1(s, d):
        """Files of VMM Editor 1.0: no instruments, every note has its own envelope"""
        s.noten = [Note(int(v), int(t), int(l), ton, q, 0, laut, int(w)) for v, t, l, q, w, ton, laut in d["noten"] if l > 0]
        s._instrumente({int(q): "" if n.isdigit() else n for q, n in d["quellen"].items()})
        nr = {}
        for n in s.samples:
            nr[n] = s.neue_nummer()
            s.instr[nr[n]] = Instrument(n, nr[n], sample=n)
        s.schlaege = [Schlag(int(k), int(t), nr[n]) for k, t, n in d["schlaege"]]

    # ---- sound ----
    def klang(s, stumm=()):
        """Calculated sound of the whole piece as 16-bit values with 2 * RATE per second, as MP8 would play it with enough
        memory"""
        import numpy as np

        st = s.stueck(stumm)
        x = lambda t: round(t * RATE * 2)
        ton = [[] for _ in s.stereo]
        for t, v, d in st.ton:
            ton[v].append((x(t), 1, d))
        for t, v, l, _ in st.laut:
            ton[v].append((x(t), 0, l))
        sp = [[] for _ in s.spuren]
        for t, k, n in st.spiel:
            sp[k].append((x(t), st.daten[st.samples[n]]))
        n = x(st.ende) + 4000
        for E in ton + sp:
            E.sort(key=lambda e: e[0])
        y = mk.klang(ton, sp, st.stereo, st.spuren, n)
        # the same loudness no matter what is muted
        y *= 30000 / max(3.0, float(np.abs(y).max()))
        return y.astype("<i2")

    def hoere(s, pfad, stumm=()):
        mw.schreibe_wav(pfad, 2, RATE * 2, s.klang(stumm).tobytes())

    def hoere_eins(s, n, pfad):
        """One note or one sample on its own"""
        k = Song()
        k.stereo, k.spuren, k.instr, k.samples = ["M"], ["M"], s.instr, s.samples
        if isinstance(n, Schlag):
            k.schlaege = [n.kopie(k=0, t=0, l=min(0, n.l))]
            k.ende = us(len(mw.sample_lesen(s.samples[s.instr[n.q].s])) / RATE)
        else:
            k.noten = [n.kopie(v=0, t=0)]
            k.ende = n.d
        k.hoere(pfad)
