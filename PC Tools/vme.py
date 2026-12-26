# (2026) VMM - Vintage Micro Music
"""Songs as notes, and the files .VME of the VMM Editor. Documentation: "5 Converters and Tools.pdf", section 13.

Song.importiere(["file.mod", options of mc16konv.py ...])   any piece the converter can read
Song.aus_datei(content, samples)                              song for MP8 (MP8S, MP8C)
Song.lies(path), song.sichere(path)                           .VME
song.packe(64)                                                song for MP8 for a computer with 48, 64 or 128K

The converter makes timelines for every voice (mc16konv.Stueck). Here they become notes and go back to timelines without loss,
so that an unchanged piece gives the same song as the converter. All times are whole microseconds.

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
from mc16werkzeug import PEGEL, RATE, UHR, Fehler

VERSION = 1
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


class Note:
    """v voice, t start, d duration; ton [[time in the note, divisor]], laut [[time in the note, volume 0-255]], both from
    time 0 on; q source: number of the instrument, channel or part; w: how exactly the converter places
    it on the time grid: + 1 = the end exactly, + 4 = the start exactly, + 2 = the start on the coarser grid, 0 = its volume is that
    of the note before"""

    __slots__ = ("v", "t", "d", "ton", "laut", "q", "w")

    def __init__(s, v, t, d, ton, laut, q=None, w=5):
        s.v, s.t, s.d, s.ton, s.laut, s.q, s.w = v, t, d, ton, laut, q, w

    def kopie(s, **neu):
        n = copy.deepcopy(s)
        for k, x in neu.items():
            setattr(n, k, x)
        return n

    def hauptton(s):
        """The divisor that sounds longest"""
        dauer = {}
        for (a, x), b in zip(s.ton, [e[0] for e in s.ton[1:]] + [max(s.d, s.ton[-1][0] + 1)]):
            dauer[x] = dauer.get(x, 0) + max(0, min(b, s.d) - min(a, s.d))
        return max(dauer, key=dauer.get)

    def transponiere(s, n):
        """by n semitones"""
        s.ton = [[a, teiler_von(tonnummer(x) + n)] for a, x in s.ton]

    def pegel(s, z):
        """Volume at time z in the note"""
        l = s.laut[0][1]
        for a, x in s.laut:
            if a > z:
                break
            l = x
        return l


class Schlag:
    """One sample that is played: k track, t time, n name of the sample"""

    __slots__ = ("k", "t", "n")

    def __init__(s, k, t, n):
        s.k, s.t, s.n = k, t, n

    def kopie(s, **neu):
        x = Schlag(s.k, s.t, s.n)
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


def stufen(punkte, d):
    """Corner points -> steps of 11 ms"""
    P = sorted([max(0, a), max(0, min(255, round(l)))] for a, l in punkte)
    aus = []
    i = 0
    for z in range(0, max(1, d), SCHRITT):
        while i + 1 < len(P) and P[i + 1][0] <= z:
            i += 1
        l = P[i][1]
        if i + 1 < len(P) and z >= P[i][0]:
            (x0, y0), (x1, y1) = P[i], P[i + 1]
            l = round(y0 + (y1 - y0) * (z - x0) / max(1, x1 - x0))
        if not aus:
            aus.append([0, max(1, l)])  # a note must be heard at its start
        elif l != aus[-1][1]:
            aus.append([z, l])
    return aus


def adsr(spitze, d, an=0.0, ab=0.1, halten=0.6, aus=0.05):
    """Corner points of a classic envelope; an, ab, aus in seconds, halten 0-1 of the loudness spitze (0-255)"""
    an, ab, aus = us(an), us(ab), min(us(aus), d // 2)
    # 32 steps are half the loudness, so a part of the loudness is a distance in steps
    h = max(0, spitze + round(32 * math.log2(max(halten, 0.004))))
    P = [[0, max(1, spitze - 40) if an else spitze]] + ([[an, spitze]] if an else [])
    if an + ab < d - aus:
        P.append([an + ab, h])
    P.append([max(P[-1][0] + 1, d - aus), h])
    P.append([max(P[-1][0] + 1, d), 0 if aus else h])
    return P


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


class Song:
    def __init__(s):
        s.titel = "OHNE TITEL"
        s.text = []
        s.karten = 3
        s.system = 64  # computer the piece was imported for
        s.stereo = []  # side of every voice, the most important one first: L, M, R
        s.spuren = []  # side of every sample track
        s.noten = []
        s.schlaege = []
        s.samples = {}  # name -> sample file of the player
        s.ende = 0
        s.teile = [[0]]  # places at which the song may be divided into sections, several choices
        s.raster = []  # finest grid of the original
        s.quellen = {}  # number -> name of the instrument
        s.dicht = s.gespart = False
        s.info = []  # messages of the import

    # ---- timelines of the converter ----
    @classmethod
    def aus_stueck(cls, st, system=64):
        s = cls()
        s.titel, s.text, s.karten, s.system = st.titel, list(st.text), st.karten, system
        s.stereo, s.spuren = list(st.stereo), list(st.spuren)
        s.samples = {n: st.daten[n] for n in st.samples}
        s.schlaege = [Schlag(k, us(t), st.samples[n]) for t, k, n in st.spiel]
        s.ende = us(st.ende)
        s.teile = [sorted({us(x) for x in g}) for g in st.teile]
        s.raster = sorted({us(x) for x in st.raster})
        s.quellen = {q: str(n) for q, n in st.quellen.items()}
        s.dicht, s.gespart = bool(getattr(st, "dicht", False)), st.gespart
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
                    n = Note(v, t, s.ende - t, [[0, teiler]], [[0, pegel]], quelle, 0 if l is None else 4 if wi else 2)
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
        s.ordne()
        return s

    def ordne(s):
        s.noten.sort(key=lambda n: (n.v, n.t))
        s.schlaege.sort(key=lambda x: (x.k, x.t))

    def stimmen(s):
        """[(note, end)] for each voice in time order; a note ends at the latest where the next one starts"""
        V = [[] for _ in s.stereo]
        for n in sorted(s.noten, key=lambda n: n.t):
            V[n.v].append(n)
        return [[(n, min(n.t + n.d, s.ende, N[i + 1].t if i + 1 < len(N) else s.ende)) for i, n in enumerate(N)] for N in V]

    def stueck(s, stumm=()):
        """Timelines for the converter; stumm: voices and tracks ("v", n) or ("k", n) to leave out"""
        st = mk.Stueck(s.titel, s.karten)
        st.text, st.stereo, st.spuren = list(s.text), "".join(s.stereo), "".join(s.spuren)
        st.ende, st.teile = s.ende / 1e6, [[x / 1e6 for x in g] for g in s.teile]
        st.dicht, st.gespart = s.dicht, s.gespart
        for v, N in enumerate(s.stimmen()):
            if ("v", v) in stumm:
                continue
            pegel = 0
            for i, (n, e) in enumerate(N):
                if e <= n.t:
                    continue
                st.ton += [((n.t + a) / 1e6, v, d) for a, d in n.ton if n.t + a < e]
                L = [((n.t + a) / 1e6, v, l, a == 0 and n.w > 3) for a, l in n.laut if n.t + a < e]
                st.laut += L[n.w < 2 and L[0][2] == pegel :]
                pegel = L[-1][2]
                if i + 1 == len(N) or N[i + 1][0].t > e:
                    st.laut.append((e / 1e6, v, 0, bool(n.w & 1)))
                    pegel = 0
        namen = [n for n in s.samples if any(x.n == n for x in s.schlaege)]
        st.samples, st.daten = namen, {n: s.samples[n] for n in namen}
        st.spiel = [(x.t / 1e6, x.k, namen.index(x.n)) for x in s.schlaege if ("k", x.k) not in stumm and x.t < s.ende]
        return st

    def pruefe(s):
        if len(s.spuren) > min(3, s.karten) or len(s.stereo) + len(s.spuren) > 3 * s.karten:
            raise Fehler("Zu viele Stimmen fuer diese Zahl von Karten")
        if not s.noten and not s.schlaege:
            raise Fehler("Der Song ist leer")

    def packe(s, system=64):
        """Song for MP8: (song file, {name: sample file}, report)"""
        s.pruefe()
        st = s.stueck()
        if system < s.system:
            st.gespart = False
        (F, so, hs, lc), r, _, ende = mk.packe(st, system)
        gekuerzt = ende < s.ende / 1e6 - 0.5
        spart = st.gespart and not (s.gespart and system >= s.system)
        return F, st.daten, dict(system=system, seiten=so + hs + lc, alle=mw.SYSTEME[system][0], song=so, samples=hs + lc, raster=r, ende=ende, gekuerzt=gekuerzt, gespart=spart)

    def exportiere(s, ordner, systeme=(64,), packen=True):
        """Write files that VMM Disk Studio and mc16werkzeug.py take. Returns (names, reports)"""
        N, R = [], []
        titel = mk.sauber(s.titel)[:21].strip() or "OHNE TITEL"
        for z in sorted(systeme):
            F, S, r = s.packe(z)
            R.append(r)
            D = {f"{mw.SYSTEME[z][2]}{titel}": mw.packe_datei(F, S) if packen else F}
            if not packen:
                D.update({"SAMPLE " + n: b for n, b in S.items()})
            for n, b in D.items():
                p = os.path.join(ordner, mw.dateiname(n) + ".bin")
                if len(R) > 1 and os.path.exists(p) and p in N and open(p, "rb").read() != b:
                    raise Fehler("Samples der Fassungen unterscheiden sich: bitte komprimiert exportieren")
                with open(p, "wb") as f:
                    f.write(b)
                N.append(p)
        return list(dict.fromkeys(N)), R

    # ---- import ----
    @classmethod
    def importiere(cls, argumente):
        """argumente: file and options of mc16konv.py"""
        o = mk.lies_argumente(argumente)
        pfad = o.quelle[0]
        name = os.path.splitext(os.path.basename(pfad))[0]
        o.system = max(o.ziel)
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
        st, p = mk.baue(f, o)
        st.info = [x for x in st.info if not x.startswith("zu lang fuer")]  # the editor keeps the whole piece
        return cls.aus_stueck(st, o.system)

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
        st.gespart = True
        return cls.aus_stueck(st, k["bedarf"] or 64)

    # ---- .VME ----
    def sichere(s, pfad):
        s.ordne()
        d = dict(
            vme=VERSION, titel=s.titel, text=s.text, karten=s.karten, system=s.system, stereo="".join(s.stereo), spuren="".join(s.spuren), ende=s.ende,
            dicht=s.dicht, gespart=s.gespart, info=s.info, quellen={str(q): n for q, n in s.quellen.items()}, teile=s.teile, raster=s.raster, samples=list(s.samples),
            noten=[[n.v, n.t, n.d, n.q, n.w, n.ton, n.laut] for n in s.noten], schlaege=[[x.k, x.t, x.n] for x in s.schlaege],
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
            s.titel, s.text, s.karten, s.system, s.ende = str(d["titel"]), [str(x) for x in d["text"]][:4], int(d["karten"]), int(d["system"]), int(d["ende"])
            s.stereo, s.spuren = list(d["stereo"]), list(d["spuren"])
            s.dicht, s.gespart, s.info = bool(d["dicht"]), bool(d["gespart"]), d["info"]
            s.quellen = {int(q): n for q, n in d["quellen"].items()}
            s.teile, s.raster = d["teile"], d["raster"]
            s.noten = [Note(int(v), int(t), int(l), ton, laut, q, int(w)) for v, t, l, q, w, ton, laut in d["noten"]]
            s.schlaege = [Schlag(int(k), int(t), n) for k, t, n in d["schlaege"]]
            gut = s.karten in (1, 2, 3) and s.system in mw.SYSTEME and not set(s.stereo + s.spuren) - set("LMR") and s.ende > 0
            gut = gut and all(0 <= n.v < len(s.stereo) and n.ton and n.laut and n.t >= 0 for n in s.noten)
            if not gut or not all(0 <= x.k < len(s.spuren) and x.n in s.samples for x in s.schlaege):
                raise ValueError
        except Fehler:
            raise
        except OSError:
            raise
        except zipfile.BadZipFile:
            raise Fehler(f"Keine .VME-Datei oder beschaedigt: {os.path.basename(pfad)}") from None
        except Exception as x:  # the reason helps to find a fault of the program
            raise Fehler(f"Keine .VME-Datei oder beschaedigt: {os.path.basename(pfad)} ({type(x).__name__}: {x})") from None
        return s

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

    def hoere_note(s, n, pfad):
        """One note or one sample on its own"""
        k = Song()
        k.stereo, k.spuren = ["M"], ["M"]
        if isinstance(n, Schlag):
            k.samples = {n.n: s.samples[n.n]}
            k.schlaege = [n.kopie(k=0, t=0)]
            k.ende = us(len(mw.sample_lesen(s.samples[n.n])) / RATE)
        else:
            k.noten = [n.kopie(v=0, t=0)]
            k.ende = n.d
        k.hoere(pfad)
