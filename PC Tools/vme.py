# (2026) VMM - Vintage Micro Music
"""Songs as notes, and the files .VME of the VMM Editor. Documentation: "5 Converters and Tools.pdf", section 13.

Song.importiere(["file.mod", options of mc16konv.py ...])   any piece the converter can read, in full length
Song.aus_datei(content)                                       song file of MP8.MC
Song.lies(path), song.sichere(path)                           .VME
song.packe(64)                                                song for MP8.MC, fitted into the memory of a computer with 48, 64 or 128K
song.exportiere(folder)                                       the same as it is, if it fits

A song has instruments. Each one has one envelope; it plays tones or a sample. The loudness of a note is the product of its
instrument's envelope, its own loudness and the volume curve of its voice. Envelopes and curves are linear: 1000 is the full
amplitude, straight lines between the points. Only the result becomes a volume step of the card, whose steps are nearly logarithmic.

The converter makes timelines for every voice (mc16konv.Stueck). Here they become notes with instruments, whose envelopes are
smoothed. mp8song.py writes notes, instruments and samples as a song file. All times are whole microseconds.

A file .VME is a ZIP archive: song.json, and samples/NAME.wav (16 bits)."""

import copy
import io
import json
import math
import os
import re
import wave
import zipfile

import mc16konv as mk
import mc16werkzeug as mw
import mp8song
from mc16werkzeug import Fehler
from mp8song import AMP, PEGEL, RATE, UHR

VERSION = 5
VOLL = 1000  # full amplitude in envelopes and volume curves
FEIN = 5  # smallest change of the volume within a note, in steps of the card (1 dB)
HOECHST = 1500  # highest value of a volume curve
SCHRITT = 11000  # time step of the envelopes in microseconds
TIEF, HOCH = 63600, 356  # divisors of the lowest and the highest tone, about 28 Hz and 5 kHz
NAMEN = {"de": "C C# D D# E F F# G G# A A# H".split(), "en": "C C# D D# E F F# G G# A A# B".split()}
us = lambda t: round(t * 1e6)
stufe = mp8song.code  # amplitude 0-1 -> volume step of the card; AMP: and back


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
    """n name, f colour (number, or "#rrggbb"), h envelope as corner points [[microseconds, 0-1000]], its last value is held; aus:
    length of the fade at the end of a note; s name of its sample, None = tones; x: extra waves that the converter has added; orig: (h, aus)
    as imported"""

    __slots__ = ("n", "f", "h", "aus", "s", "x", "orig")

    def __init__(s, n, f=0, h=None, aus=0, sample=None, x=False, orig=None):
        s.n, s.f, s.h, s.aus, s.s, s.x, s.orig = n, f, h or [[0, VOLL]], aus, sample, x, orig

    def kopie(s, **neu):
        i = Instrument(s.n, s.f, s.h, s.aus, s.s, s.x, s.orig)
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

    def zeiten(s, d):
        """Times in a note of duration d at which the volume may change"""
        ab = d - min(s.aus, d // 2)
        Z = {0} | {z for (x0, y0), (x1, y1) in zip(s.h, s.h[1:]) if y0 != y1 for z in (*range(x0, min(x1, d), SCHRITT), x1) if z < d}
        return Z | set(range(ab, d, SCHRITT))

    def wert(s, z, d):
        """Amplitude 0-1 at time z of a note of duration d"""
        ab = d - min(s.aus, d // 2)
        return s.pegel(min(z, ab)) / VOLL * (max(0, 1 - (z - ab) / (d - ab)) if z > ab else 1)


class Note:
    """v voice, t start, d duration; ton [[time in the note, divisor]]; q instrument; l loudness at the peak of the envelope as volume step 0-255;
    laut: original volume steps [[time in the note, 0-255]], only during the import"""

    __slots__ = ("v", "t", "d", "ton", "q", "l", "laut")

    def __init__(s, v, t, d, ton, q, l=200, laut=None):
        s.v, s.t, s.d, s.ton, s.q, s.l, s.laut = v, t, d, ton, q, l, laut

    def kopie(s, **neu):
        n = Note(s.v, s.t, s.d, s.ton, s.q, s.l, s.laut)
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
    """One sample that is played: k track, t time, q instrument"""

    __slots__ = ("k", "t", "q")

    def __init__(s, k, t, q):
        s.k, s.t, s.q = k, t, q

    def kopie(s, **neu):
        x = Schlag(s.k, s.t, s.q)
        for k, y in neu.items():
            setattr(x, k, y)
        return x


# ---- Envelopes: corner points for editing <-> volume steps ----
def ecken(laut, d, genau=6):
    """Few corner points [[time, volume]] that follow the steps with an error of at most `genau`"""
    P = [[a, l] for a, l in laut if a < d] or [[0, laut[0][1]]]
    if d > P[-1][0]:
        P.append([d, P[-1][1]])
    return vereinfache(P, genau)


def vereinfache(P, genau):
    """The points of the line P that are necessary so that no other one lies farther than `genau` from it"""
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
    an, ab, h = us(an), us(ab), round(VOLL * halten)
    return ([[0, 200], [an, VOLL]] if an else [[0, VOLL]]) + ([[an + max(1000, ab), h]] if h < VOLL else [])


def kennwert(P, t):
    """Value of a volume curve [[time, 0-1500]] at time t, 1 = unchanged"""
    if not P:
        return 1
    if t <= P[0][0]:
        return P[0][1] / VOLL
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        if t < x1:
            return (y0 + (y1 - y0) * (t - x0) / max(1, x1 - x0)) / VOLL
    return P[-1][1] / VOLL


def _lage(n):
    """An original curve for comparison: (volume steps with 255 as peak, length of the fade at the end)"""
    hoch = max(l for _, l in n.laut)
    L = [[a, max(0, l - hoch + 255)] for a, l in n.laut]
    P = ecken(L, n.d, 8)
    aus = 0
    if len(P) > 2 and P[-2][1] - P[-1][1] > 40 and n.d - P[-2][0] < min(400000, n.d * 0.5):
        aus = n.d - P[-2][0]
    return L, aus


def fallend(Y):
    """The falling line of steps that is closest to the values Y: rising parts are replaced by their mean value"""
    G = []  # [mean value, number]
    for y in Y:
        G.append([y, 1])
        while len(G) > 1 and G[-1][0] > G[-2][0]:
            (b, m), (a, n) = G.pop(), G.pop()
            G.append([(a * n + b * m) / (n + m), n + m])
    return [y for y, n in G for _ in range(n)]


def typisch(N):
    """The smoothed envelope that suits these notes best: (corner points, fade at the end, notes that differ clearly,
    peak of the smoothed envelope compared with the original one)"""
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
    hoch = max(l for _, l in P)
    A = [[z, VOLL * AMP[max(0, l - hoch + 255)]] for z, l in P]
    # A sound that is there within 25 ms starts at once: the short rise is only a trace of the measurement
    j = next((j for j, (_, y) in enumerate(A) if y > 0.9 * VOLL), 0)
    if A[j][0] <= 25000:
        A[: j + 1] = [[z, VOLL] for z, _ in A[: j + 1]]
    # Beats and tremolo of a sample cost much memory and sound restless as square waves: the envelope rises once and falls once
    Y = [y for _, y in A]
    k = next(j for j, y in enumerate(Y) if y >= 0.7 * max(Y))
    Y = [-y for y in fallend([-y for y in Y[: k + 1]])][:k] + fallend(Y[k:])
    G = [[z, y] for (z, _), y in zip(A, Y)]
    for genau in (40, 55, 75, 100, 150):  # few straight lines
        h = [[z, round(y)] for z, y in vereinfache(G, genau)]
        if len(h) <= 5:
            break
    hoch = max(y for _, y in h)
    h = [[z, round(y * VOLL / hoch)] for z, y in h]
    while len(h) > 1 and abs(h[-1][1] - h[-2][1]) < 30:
        h.pop()
    return h, aus, anders, hoch / VOLL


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
        d, rate = w.readframes(w.getnframes()), w.getframerate()
    x = [int.from_bytes(d[i : i + 2], "little", signed=True) for i in range(0, len(d), 2)]
    if rate != round(RATE):  # from a version with another sample rate
        x = mk.umrechnen(x, rate, 0, 60)
    return mw.sample_datei(mk.kodiere(x, 4 * PEGEL[255] * 0.97))


GANZ = PEGEL[255] * 0.97  # kodiere() with this value changes nothing


def pegelwerte(daten):
    """Sample file of the player -> list of values, full level = PEGEL[255]"""
    return [-PEGEL[v] if v & 1 else PEGEL[v] for v in mw.sample_lesen(daten)]


class Song:
    def __init__(s):
        s.titel = "OHNE TITEL"
        s.text = []
        s.karten = 3
        s.stereo = []  # side of every voice, the most important one first: L, M, R
        s.spuren = []  # side of every sample track
        s.kenn = {}  # volume curves: voice -> [[time, 0-1500]]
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
            E = {}  # time -> [divisor, volume, source of a new note]
            for t, w, d in st.ton:
                if w == v:
                    E.setdefault(us(t), [None] * 3)[0] = d
            for t, w, l, _ in st.laut:
                if w == v:
                    E.setdefault(us(t), [None] * 3)[1] = l
            for t, w, q in st.anschlag:
                if w == v:
                    E.setdefault(us(t), [None] * 3)[2] = q
            n = None
            teiler, pegel, quelle = 1000, 0, None
            stumm = None  # start of a note that is still silent
            for t, (d, l, q) in sorted(E.items()):
                teiler = d or teiler
                neu = q is not None or not pegel
                quelle = quelle if q is None else q
                pegel = pegel if l is None else l
                if pegel and neu:
                    if n:
                        n.d = t - n.t
                    n = Note(v, t, s.ende - t, [[0, teiler]], quelle, 0, [[0, pegel]])
                    if q is None and stumm and t - stumm[0] < 30000:  # rises from 0
                        n.t = stumm[0]
                        n.ton, n.laut = [[0, stumm[1]]] + [[t - n.t, teiler]] * (teiler != stumm[1]), [[0, 0], [t - n.t, pegel]]
                    s.noten.append(n)
                    stumm = None
                elif not pegel:
                    if n:
                        n.d = t - n.t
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
        """Instruments for the notes of an import. Notes of a source whose envelopes differ clearly get up to four"""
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
            for art in ("", " B", " C", " D"):
                h, aus, anders, hoch = typisch(offen)
                if art == " D" or len(anders) < max(3, 0.03 * len(offen)):
                    anders = []
                i = s.neue_nummer()
                s.instr[i] = Instrument(name + art + " +" * zusatz, i, h, aus, None, zusatz, (h, aus))
                weg = set(anders)
                for n in offen:
                    if n not in weg:
                        n.q = i
                        n.laut, n.l = None, max(1, stufe(AMP[n.l] * min(1, hoch)))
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

    def kurve(s, v, t):
        """Value of the volume curve of voice v at time t, 1 = unchanged"""
        return kennwert(s.kenn.get(v), t)

    def verlauf(s, n, ende):
        """Volume steps [[time in the note, 0-255]] for the display: envelope, loudness of the note and volume curve of the voice"""
        i, d = s.instr[n.q], ende - n.t
        P = s.kenn.get(n.v) or []
        Z = i.zeiten(d)
        for (x0, y0), (x1, y1) in zip(P, P[1:]):  # more steps where the curve rises or falls
            if y0 != y1 and x1 > n.t and x0 < ende:
                Z |= {z for z in range(0, d, 2 * SCHRITT) if x0 <= n.t + z <= x1 + 2 * SCHRITT}
        aus = []
        for z in sorted(Z):
            l = stufe(min(1, i.wert(z, d) * AMP[n.l] * s.kurve(n.v, n.t + z)))
            if not aus or abs(l - aus[-1][1]) >= FEIN or not l and aus[-1][1]:
                aus.append([z, l])
        return aus

    def klangwerte(s, q):
        """Values for the DAC of an instrument with a sample: its envelope is calculated into the waveform"""
        i = s.instr[q]
        daten = s.samples[i.s]
        if not i.aus and all(y == VOLL for _, y in i.h):
            return mw.sample_lesen(daten)
        x = pegelwerte(daten)
        d = us(len(x) / RATE)
        huelle = [i.wert(min(d, z / RATE * 1e6), d) for z in range(0, len(x) + 16, 16)]
        x = [y * (huelle[j // 16] + (huelle[j // 16 + 1] - huelle[j // 16]) * (j % 16) / 16) for j, y in enumerate(x)]
        while len(x) > 256 and max(map(abs, x[-256:])) < 1:  # silence at the end needs no memory
            del x[-256:]
        return mk.kodiere(x, GANZ)

    def samplewerte(s):
        """Samples that are played: ({instrument: number}, [values for the DAC]); equal ones are stored once"""
        nr, X = {}, []
        for q in dict.fromkeys(x.q for x in s.schlaege if x.t < s.ende):
            b = s.klangwerte(q)
            if b not in X:
                X.append(b)
            nr[q] = X.index(b)
        return nr, X

    def pruefe(s):
        if len(s.spuren) > min(mp8song.SPUREN, s.karten) or len(s.stereo) + len(s.spuren) > 3 * s.karten:
            raise Fehler("Zu viele Stimmen fuer diese Zahl von Karten")
        if not s.noten and not s.schlaege:
            raise Fehler("Der Song ist leer")

    # ---- export: only here the song is fitted into the memory ----
    def bedarf(s):
        """Does the song fit as it is? {system: report} for every size of memory, in pages: seiten needed, alle there are, fehlt too many"""
        s.pruefe()
        nr, X = s.samplewerte()
        lang = [-(-len(x) // 256) for x in X]
        r = mp8song.notendaten(s, nr)[1]
        song, samples = r["song"], sum(lang)
        return {z: dict(r, system=z, samples=samples, seiten=song + samples, alle=mp8song.platz(z), fehlt=mp8song.fehlt(song, lang, z)) for z in mp8song.KLASSEN}

    def packe_ganz(s):
        """Song for MP8.MC as it is, nothing is shortened: (song file, report) for the smallest computer that has room for it"""
        B = s.bedarf()
        r = next((r for r in B.values() if not r["fehlt"]), None)
        if not r:
            r = B[max(B)]
            raise Fehler(f"Der Song ist zu gross: {mw.kb(r['seiten'] * 256)} K noetig, {mw.kb(r['alle'] * 256)} K moeglich")
        nr, X = s.samplewerte()
        D, b = mp8song.notendaten(s, nr)
        return mp8song.datei(s, D, b["ticks"], X, r["system"]), dict(r, laeuft=r["system"])

    def packe(s, system=64, gewicht="mitte"):
        """Song for MP8.MC, fitted into the memory: (song file, report). gewicht: what is given up first if the memory is too small.
        mitte: shorter samples, then the extra waves of the converter, at last the end of the song. klang: the samples stay
        long, rather the end is missing. laenge: the end stays, rather shorter samples or none, then without the last voices"""
        s.pruefe()
        haupt, karte = mp8song.SPEICHER[system]
        raum = lambda song: karte + (mp8song.HILFS if system == 128 else haupt - song)  # pages for samples
        lang = lambda X: [-(-len(x) // 256) for x in X]
        nr, X = s.samplewerte()
        alles = sum(lang(X))

        def versuch(q, zusatz, ende, wenigstens):
            """q: the song or a part of it; ende: its length; wenigstens: pages that the samples need if they are shortened"""
            try:
                D, r = mp8song.notendaten(q, nr, zusatz, ende)
            except mp8song.ZuGross:
                return None
            Y = X if q.schlaege else []
            while not mp8song.passt(r["song"], lang(Y), system):
                frei = min(raum(r["song"]), sum(lang(Y)) - 1)
                if frei < min(wenigstens, alles):
                    return None
                Z = q.kuerze_samples(nr, X, frei)
                if sum(lang(Z)) >= sum(lang(Y)):
                    return None
                Y = Z
            return D, dict(r, song_von=q), Y

        def gekuerzt(q, zusatz, wenigstens, mindestens=0):
            """cut the end, but keep so much of the length"""
            G = sorted({x for g in s.teile for x in g if max(1e6, mindestens * s.ende) < x < s.ende})
            lo, hi, r = -1, len(G), None
            while hi - lo > 1:
                m = (lo + hi) // 2
                x = versuch(q, zusatz, G[m], wenigstens)
                if x:
                    lo, r = m, x
                else:
                    hi = m
            return r

        def plan():
            """the attempts, one after the other"""
            reihe = [True, False] if any(i.x for i in s.instr.values()) else [True]
            viel = {48: 45, 64: 75, 128: 75}[system]
            if gewicht == "klang" and alles:
                w = int(min(0.8 * alles, 0.75 * raum(0)))
                while w > viel:
                    yield versuch(s, True, s.ende, w)
                    yield gekuerzt(s, True, w, 2 / 3)
                    w = int(0.9 * w)
            for w in (viel, viel // 2, *((viel // 4, 1) if gewicht == "laenge" else ())):
                for z in reihe:
                    yield versuch(s, z, s.ende, w)
            q = s
            if gewicht == "laenge":
                q = copy.copy(s)
                if s.noten:
                    q.schlaege, q.spuren = [], []
                    yield versuch(q, reihe[-1], s.ende, 0)
                    while len(q.stereo) > max(3, len(s.stereo) // 2):
                        q = copy.copy(q)
                        q.stereo = q.stereo[:-1]
                        q.noten = [n for n in q.noten if n.v < len(q.stereo)]
                        yield versuch(q, reihe[-1], s.ende, 0)
            yield gekuerzt(q, reihe[-1], viel // 2 if q is s else 0)

        r = next((r for r in plan() if r), None)
        if not r:
            raise Fehler("passt nicht in den Speicher")
        D, b, Y = r
        samples = sum(lang(Y))
        F = mp8song.datei(b["song_von"], D, b["ticks"], Y, system)
        b.update(system=system, samples=samples, seiten=b["song"] + samples, alle=mp8song.platz(system))
        b.update(gekuerzt=b["ende"] < s.ende / 1e6 - 0.5, gespart=0 < samples < alles, ohne_samples=alles > 0 and not Y, ohne_zusatz=b["ohne_zusatz"] and any(i.x for i in s.instr.values()))
        b["stimmen"] = len(b.pop("song_von").stereo)
        b["laeuft"] = mp8song.lies(F).system  # smallest computer that has room for it
        return F, b

    def kuerze_samples(s, nr, X, budget):
        """Shorten the samples to so many pages: frequent and loud parts are worth most"""
        zahl = [0] * len(X)
        for x in s.schlaege:
            if x.q in nr:
                zahl[nr[x.q]] += 1
        X = [[-PEGEL[v] if v & 1 else PEGEL[v] for v in b] for b in X]
        wert = {j: [zahl[j] ** (0.6 if s.dicht else 0.4) * math.sqrt(sum(y * y for y in x[a : a + 256]) / 256) for a in range(0, len(x), 256)] for j, x in enumerate(X)}
        n = mk.teile_seiten(list(wert), wert, budget, False)
        return [mk.kodiere(mk.kuerze_sample(x, n[j], s.dicht) if 256 * n[j] < len(x) else x, GANZ) for j, x in enumerate(X)]

    def dateiname(s, system=64):
        """Name of the song on a disk"""
        return mw.songname(mk.sauber(s.titel)[:21].strip() or "OHNE TITEL", system)

    def exportiere(s, ordner):
        """Write a file that VMM Disk Studio and mc16werkzeug.py take. Nothing is shortened. Returns (name, report)"""
        F, r = s.packe_ganz()
        n = os.path.join(ordner, mw.dateiname(s.dateiname(r["laeuft"])) + ".bin")
        with open(n, "wb") as f:
            f.write(F)
        return n, r

    # ---- import ----
    @classmethod
    def importiere(cls, argumente, namen=None):
        """argumente: file and options of mc16konv.py. Nothing is shortened here. namen: {number of the source: name}"""
        o = mk.lies_argumente(argumente)
        pfad = o.quelle[0]
        name = os.path.splitext(os.path.basename(pfad))[0]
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
    def aus_datei(cls, f):
        """Song file of MP8.MC. It has notes and instruments, but no names"""
        k = mp8song.lies(f)
        s = cls()
        s.titel, s.text = k.titel, k.text
        s.stereo, s.spuren = list(k.stereo), list(k.spuren[::-1])
        s.karten = 3 if "M" in s.stereo + s.spuren and set(s.stereo + s.spuren) - {"M"} else 2 if set(s.stereo + s.spuren) & set("LR") else 1
        s.karten = max(s.karten, len(s.spuren), -(-(len(s.stereo) + len(s.spuren)) // 3))
        T = mp8song.TICK * 1e6
        s.ende = round(k.ende * T)
        schritt = T
        pegel = lambda l: VOLL * 10 ** (-(127 - l) * mp8song.DB / 20) if l else 0

        def kette(p):
            P, z = [], 0
            while True:
                P.append([round(z * schritt), round(pegel(k.lev[p]))])
                if k.nex[p] == p:
                    return P
                z += k.dur[p]
                p = k.nex[p]

        nr, aus = {}, {}
        for v in range(len(s.stereo)):
            n = None
            ins, laut = 0, 127
            for t, c, w in k.ereignisse(mp8song.SPUREN + v):
                z = round(t * T)
                if c == mp8song.INSTR:
                    ins = w
                elif c == mp8song.LAUT:
                    laut = w
                elif c == mp8song.LAGE:
                    if n:  # the note ends when the table is at its end
                        L = kette(w)
                        n.d = z - n.t + L[-1][0]
                        aus.setdefault(n.q, []).append(L[-1][0])
                elif c >= mp8song.NOTE and w & mp8song.BINDUNG and n:
                    n.ton.append([z - n.t, k.teiler[c]])
                elif c >= mp8song.NOTE:
                    if n:
                        n.d = min(n.d, z - n.t)
                    if ins not in nr:
                        nr[ins] = q = s.neue_nummer()
                        h = vereinfache(kette(ins), 12)
                        s.instr[q] = Instrument(f"INSTRUMENT {len(nr)}", q, h, orig=(h, 0))
                    n = Note(v, z, s.ende - z, [[0, k.teiler[c]]], nr[ins], max(1, stufe(pegel(laut) / VOLL)))
                    s.noten.append(n)
        for q, L in aus.items():
            i = s.instr[q]
            i.aus = sorted(L)[len(L) // 2]
            i.orig = (i.h, i.aus)
        for j, b in enumerate(k.samples):
            x = f"SAMPLE {j + 1}"
            s.samples[x] = mw.sample_datei(b)
            q = s.neue_nummer()
            s.instr[q] = Instrument(x, q, sample=x)
            nr["s", j] = q
        for n in range(len(s.spuren)):
            s.schlaege += [Schlag(len(s.spuren) - 1 - n, round((t + 1) * T), nr["s", c - mp8song.NOTE]) for t, c, _ in k.ereignisse(n) if c >= mp8song.NOTE]
        s.teile = [[0]]
        s.ordne()
        return s

    # ---- .VME ----
    def sichere(s, pfad):
        s.ordne()
        d = dict(
            vme=VERSION, titel=s.titel, text=s.text, karten=s.karten, stereo="".join(s.stereo), spuren="".join(s.spuren), ende=s.ende, dicht=s.dicht, info=s.info,
            instrumente=[[q, i.n, i.f, i.h, i.aus, i.s, int(i.x), i.orig] for q, i in s.instr.items()],
            kennlinien=[[v, P] for v, P in sorted(s.kenn.items()) if P], teile=s.teile, raster=s.raster, samples=list(s.samples),
            noten=[[n.v, n.t, n.d, n.q, n.l, n.ton] for n in s.noten], schlaege=[[x.k, x.t, x.q] for x in s.schlaege],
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
            if d["vme"] < 3:
                raise Fehler("Diese .VME-Datei ist von einer Version vor 1.2 und kann nicht mehr gelesen werden: bitte neu importieren")
            if d["vme"] == 3:  # VMM Editor 1.2: notes could also have a course of their own
                d["instrumente"] = [[*i[:6], *i[7:]] for i in d["instrumente"]]
                d["noten"] = [[*n[:5], n[6]] for n in d["noten"]]
            s.instr = {int(q): Instrument(n, f, h, aus, sample, bool(x), orig and tuple(orig)) for q, n, f, h, aus, sample, x, orig in d["instrumente"]}
            s.kenn = {int(v): P for v, P in d["kennlinien"]}
            s.noten = [Note(int(v), int(t), int(l), ton, q, int(laut)) for v, t, l, q, laut, ton in d["noten"]]
            s.schlaege = [Schlag(int(x[0]), int(x[1]), x[2]) for x in d["schlaege"]]
            gut = s.karten in (1, 2, 3) and not set(s.stereo + s.spuren) - set("LMR") and s.ende > 0
            gut = gut and all(0 <= n.v < len(s.stereo) and n.ton and n.t >= 0 and s.instr[n.q].s is None for n in s.noten)
            gut = gut and all(i.s is None or i.s in s.samples for i in s.instr.values())
            if not gut or not all(0 <= x.k < len(s.spuren) and s.instr[x.q].s is not None for x in s.schlaege):
                raise ValueError("song.json")
            if len(s.spuren) > mp8song.SPUREN:
                s._zwei_spuren()
        except Fehler:
            raise
        except OSError:
            raise
        except zipfile.BadZipFile:
            raise Fehler(f"Keine .VME-Datei oder beschaedigt: {os.path.basename(pfad)}") from None
        except Exception as x:  # the reason helps to find a fault of the program
            raise Fehler(f"Keine .VME-Datei oder beschaedigt: {os.path.basename(pfad)} ({type(x).__name__}: {x})") from None
        return s

    def _zwei_spuren(s):
        """A song with three sample tracks, from a version before 2.1: distribute the strokes to two"""
        klang, wunsch, zahl = {}, {}, {}
        for x in s.schlaege:
            if x.q not in klang:
                klang[x.q] = mk.huelle_db(pegelwerte(s.samples[s.instr[x.q].s])), mk.WICHTIG.get(s.instr[x.q].s, 1)
            wunsch[x.q] = wunsch.get(x.q, 0) + {"L": 0.15, "M": 0.5, "R": 0.85}[s.spuren[x.k]]
            zahl[x.q] = zahl.get(x.q, 0) + 1
        st = mk.Stueck(s.titel, s.karten)
        E = mk.spuren_legen(st, [(x.t / 1e6, x.q, 1, 9) for x in s.schlaege], klang, {q: w / zahl[q] for q, w in wunsch.items()}, min(mp8song.SPUREN, s.karten))
        s.spuren, s.schlaege = list(st.spuren), [Schlag(j, us(t), q) for t, j, q in E]
        s.info = [*s.info, *st.info]
        s.ordne()

    # ---- sound ----
    def klang(s, stumm=()):
        """Sound of the whole song as MP8.MC plays it with enough memory: 16-bit values, left and right, 2 * RATE per second.
        stumm: voices and tracks ("v", n) or ("k", n) to leave out"""
        k = Song()
        for x in ("karten", "stereo", "spuren", "kenn", "instr", "samples", "ende", "teile"):
            setattr(k, x, getattr(s, x))
        k.noten = [n for n in s.noten if ("v", n.v) not in stumm]
        k.schlaege = [x for x in s.schlaege if ("k", x.k) not in stumm]
        nr, X = k.samplewerte()
        try:
            D, r = mp8song.notendaten(k, nr)
        except mp8song.ZuGross:  # too many different envelopes: without the extra waves
            D, r = mp8song.notendaten(k, nr, False)
        return mk.klang_von(mp8song.datei(k, D, r["ticks"], X), 3.0)  # the same loudness no matter what is muted

    def hoere(s, pfad, stumm=()):
        mw.schreibe_wav(pfad, 2, RATE * 2, s.klang(stumm).tobytes())

    def hoere_eins(s, n, pfad):
        """One note or one sample on its own"""
        k = Song()
        k.stereo, k.spuren, k.instr, k.samples = ["M"], ["M"], s.instr, s.samples
        if isinstance(n, Schlag):
            k.schlaege = [n.kopie(k=0, t=0)]
            k.ende = us(len(mw.sample_lesen(s.samples[s.instr[n.q].s])) / RATE)
        else:
            k.noten = [n.kopie(v=0, t=0)]
            k.ende = n.d
        k.hoere(pfad)
