#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
# Converter for MP8: MIDI, modules (Amiga MOD, S3M, XM, OctaMED) and ALF -> songs with samples (MC16SONG3, MC16SONG4 for 128K), or ALF format with --alf.
#
# Documentation: "5 Converters and Tools.pdf"
#   options                          section 3
#   aus_midi()   from MIDI           section 4
#   aus_mod()    from modules        section 5 (tracker.py reads and plays them)
#   aus_alf()    from ALF songs      section 6
#   packe()      fitting into memory section 7
# Output format: "2 MC16 Song and Sample Format.pdf", sections 3 and 4
#
# All sources are first turned into the intermediate form Stueck (timelines); packe() then searches the
# finest resolution that fits, and mc16werkzeug.song_datei() writes the file.
# The text below is the help shown by the program (German; translated in Document 5, section 3).
"""(2026) VMM - Wandelt MIDI-, MOD-, S3M-, XM-, MED- und ALF-Dateien in Songs fuer den Player MP8.MC um (nur Python 3).

  python3 mc16konv.py QUELLE... [-o ORDNER] [--disk ZIEL.dsk] [--wav]

QUELLE: .mid, .mod, .s3m, .xm, .med (auch .8med, .mmd0 bis .mmd3), .alf oder Disketten mit ALF-Songs (.dsk, .do, .po; mit --song auswaehlen)
  --disk ZIEL.dsk    Songs und Samples gleich auf diese Diskette schreiben (Kopie der Player-Diskette oder leere DOS-3.3-Diskette)
                     Auch ProDOS-Disketten (.po, .hdv, .2mg), auf Wunsch in einen Ordner: --in-ordner NAME
  --getrennt         Song und Samples als einzelne, nicht komprimierte Dateien auf die Diskette schreiben (fuer Player vor
                     MP8 1.2, oder um Samples auszutauschen). Sonst kommt beides komprimiert in eine Datei.
  --alf              ALF-Format statt des neuen Formats: MIDI wird in ALF umgewandelt, ALF-Songs werden unveraendert
                     uebernommen. Auf der Diskette heissen sie M:NAME, der Player spielt sie direkt (ohne Samples).
  --wav              Hoerprobe schreiben (braucht numpy)
  --song TEXT        aus Disketten nur Songs, deren Name TEXT enthaelt
  --titel TEXT       Titel und Dateiname vorgeben
  --text "A|B|C|D"   Beschreibung, die der Player unter der Liste zeigt: bis zu 4 Zeilen mit 40 Zeichen. Ohne Angabe
                     kommt sie aus der Datei (MOD: Namen der Instrumente, MIDI: Texte und Spurnamen, ALF: Titelzeilen).
  Was unten fuer MOD gilt, gilt auch fuer S3M, XM und MED.
  --samples 1,3      MOD: diese Instrumente als Sample spielen      --toene 2,5   MOD: diese als Rechteckton
  --ohne-samples     alles mit Rechtecktoenen, ohne Schlagzeug-Samples
  --oktave N         alle Rechtecktoene um N Oktaven verschieben (-3 bis 3)
  --voller           MOD: freie Stimmen spielen immer Zusatzwellen (Akkordtoene, Quinte, Oktave), auch wenn der Song
                     dadurch kuerzer wird. Ohne Angabe geschieht das nur, wenn der Speicher reicht.
  --einfach          MOD: keine Zusatzwellen, von Akkorden nur der tiefste Ton
  --ohne-instrumente 5,18      MOD: diese Instrumente weglassen
  --ohne-kanaele 1             MOD, MIDI: diese Kanaele weglassen (MIDI: 1-16, Schlagzeug = 10)
  --ziel 64          Speicher des Rechners: 48, 64 oder 128 (KB). Mehrere Fassungen auf einmal: --ziel 48,64,128. Der Player
                     zeigt den Song nur einmal und nimmt die Fassung, die am besten passt.
  --karten 3         Zahl der MC16-Karten, fuer die der Song gemacht wird: 1, 2 oder 3 (3, 6 oder 9 Kanaele)
  --huelle auto      MOD: Lautstaerkeverlauf der Rechtecktoene: "sample" wie im Sample, "adsr" als klassische Huellkurve
                     mit betontem Anschlag. auto: bei S3M, XM und MED adsr, wo das Sample gleichmaessig laut ist, sonst sample.
  --von S, --bis S   nur diesen Ausschnitt umwandeln (Sekunden in der Originaldatei, auch mit Komma: 12.5)
  --sekunden N       hoechstens N Sekunden umwandeln"""

import sys
import os
import re
import math
import argparse
import bisect
import cmath
import operator
from collections import Counter, defaultdict
import mc16werkzeug as mw
import tracker
from mc16werkzeug import RATE, UHR, PEGEL, Fehler, teiler
from midifile import frequenz

HIER = os.path.dirname(os.path.abspath(__file__))


def code(a):
    """Amplitude 0..1 -> volume byte of the card"""
    return 0 if a <= 0.0004 else min(255, max(1, bisect.bisect_left(PEGEL, a * PEGEL[255])))


def sauber(s):
    return "".join(
        c if 32 <= ord(c) < 96 and c not in "," else " " for c in __import__("midi2alf").clean(s)
    ).strip()


def zeile(s):
    """Text in the characters of the II+"""
    return __import__("midi2alf").clean(s).strip()


def umbruch(absaetze):
    """Paragraphs -> at most 4 lines of 40 characters"""
    import textwrap

    return [z for a in absaetze if a for z in textwrap.wrap(a, 40)][:4]


def text_mod(ins):
    """Description from the names of the instruments: authors use them for messages. Names of instruments without
    sound and names that look like a message come first, the real names of instruments behind them"""
    N = [(" ".join(zeile(x["name"]).split()), x["len"]) for x in ins[1:] if "folgt" not in x]
    N = [(re.sub(r"^ST-\w\w:", "", n), l) for n, l in N]
    N = [(n, l) for n, l in N if re.search(r"[A-Z0-9]", n)]
    botschaft = lambda n, l: not l or re.search(r"^#|\bBY\b|\(C\)|[!?*]| .* ", n)
    b = any(botschaft(*x) for x in N)
    # a message often runs through several names: all names with a space belong to it
    B = [n for n, l in N if botschaft(n, l) or (b and " " in n)]
    return umbruch([" ".join(B), ", ".join(dict.fromkeys(n for n, l in N if n not in B))])


def text_midi(ev, titel):
    """Description from the texts of a MIDI file: copyright, texts, names of the tracks"""
    T = {1: [], 2: [], 3: []}
    for e in ev:
        if e[3] == 0xFF and e[4] in T:
            x = zeile(bytes(e[5]).decode("latin-1"))
            if re.search(r"[A-Z0-9]", x) and x not in T[e[4]] and x != zeile(titel):
                T[e[4]].append(x)
    return umbruch(T[2] + T[1][:8] + [", ".join(T[3])])


class Stueck:
    """Intermediate form: timelines for voices and tracks, independent of memory and time grid (Document 5, figure 2)"""

    def __init__(s, titel, karten=3):
        s.titel = titel
        s.zusatz = 0
        s.karten = karten  # MC16 cards the song is made for: 3 channels each
        s.text = []  # description, up to 4 lines
        s.ton = []
        s.laut = []
        s.spiel = []
        s.stereo = ""
        s.spuren = ""
        s.samples = []
        s.ende = 0
        s.teile = [[0]]
        s.info = []
        s.daten = {}
        # for the editor (vme.py), not used here: starts of the notes (time, voice, source), names of the sources, finest
        # grid of the piece in seconds
        s.gespart = False  # has sparen() already been used?
        s.anschlag = []
        s.quellen = {}
        s.sampletitel = {}
        s.raster = []

    def ereignisse(s, raster, stufe, anker):
        """Put events on a time grid per section and drop small volume steps. Note starts always stay fine (11 ms)."""

        def lege(t, raster=0.011):
            k = max(0, bisect.bisect_right(anker, t + 1e-6) - 1)
            a = anker[k]
            return a + round((t - a) / raster) * raster

        E = []
        nv = len(s.stereo)
        T = defaultdict(list)
        L = defaultdict(list)
        for t, v, d in s.ton:
            T[v].append((lege(t), d))
        for t, v, l, wichtig in s.laut:
            L[v].append((lege(t) if wichtig else lege(t, raster), l, wichtig))
        for v in range(nv):
            z = {}
            for t, d in T[v]:
                z[t] = d
            alt = None
            for t, d in sorted(z.items()):
                if d != alt:
                    E.append((t, "TON", v, d))
                    alt = d
            z = {}
            w = {}
            nx = 1e9
            G = []
            for t, l, wi in reversed(L[v]):
                if wi:
                    nx = t
                elif t >= nx:
                    continue
                G.append((t, l, wi))
            for t, l, wi in reversed(G):
                z[t] = l
                w[t] = w.get(t, False) or wi
            alt = 0
            for t, l in sorted(z.items()):
                if l != alt and (w[t] or l == 0 or abs(l - alt) >= stufe):
                    E.append((t, "LAUT", v, l))
                    alt = l
        for t, k, n in s.spiel:
            E.append((lege(t), "SPIELE", k, n))
        return E


SAMPLESEITEN = {48: 45, 64: 75, 128: 85}  # pages for the samples of a module, by computer
STUFEN = [(0.011, 3), (0.011, 5), (0.016, 6), (0.022, 7), (0.03, 9), (0.04, 12), (0.055, 16), (0.08, 24)]


def sparen(st):
    """Save memory: less for the samples of a module; only two toms instead of four, shorten own samples to 60 %"""
    if getattr(st, "kuerzer", None):  # module
        st.kuerzer()
        return
    um = {"TOM 2": "TOM 1", "TOM 3": "TOM 4"}
    neu = []
    for n in st.samples:
        z = um.get(n, n)
        if z not in neu:
            neu.append(z)
    st.spiel = [(t, k, neu.index(um.get(st.samples[n], st.samples[n]))) for t, k, n in st.spiel]
    alt = st.daten
    st.samples = neu
    st.daten = {n: alt[n] if n in alt else lib(n) for n in neu}
    for n in neu:
        b = mw.sample_lesen(st.daten[n])
        if os.path.exists(os.path.join(HIER, "Samples", n + ".bin")) or len(b) < 1500:
            continue
        k = int(len(b) * 0.6)
        x = [PEGEL[v] * (-1 if v & 1 else 1) * min(1, (k - j) / (k * 0.35)) for j, v in enumerate(b[:k])]
        st.daten[n] = mw.sample_datei(
            kodiere(x, max(map(abs, x)) * PEGEL[255] * 0.97 / max(1, max(map(abs, x))))
        )


def packe(st, system=64):
    """Find the finest resolution and the best section length that fit into memory (Document 5, section 7)"""

    def probiere(r, stufe, ende):
        best = None
        for g in st.teile:
            g = [x for x in g if x < ende - 0.05]
            E = [e for e in st.ereignisse(r, stufe, g) if e[0] < ende]
            try:
                f = mw.song_datei(st.titel, st.stereo, st.spuren, st.samples, E, g, ende, bedarf=system, text=st.text)
            except Fehler as x:
                if "Songkopf" in str(x) or "Hoechstens" in str(x):
                    raise
                continue
            so, hs, lc, ok = mw.groesse(f, st.daten, system)
            if ok and system == 64 and mw.groesse(f, st.daten, 48)[3]:
                f = f.replace(b"BEDARF=64", b"BEDARF=48", 1)
            if ok and (best is None or so < best[1]):
                best = (f, so, hs, lc)
        return best

    for durchgang in (0, 1):
        for r, stufe in STUFEN[:5] if durchgang == 0 else STUFEN[2:]:
            b = probiere(r, stufe, st.ende)
            if b:
                return b, r, stufe, st.ende
        if durchgang == 0 and not st.gespart:
            sparen(st)
            st.gespart = True
    G = max(st.teile, key=len)

    def kuerze(r, stufe):
        """does not fit: cut the end"""
        lo, hi, b = 0, len(G), None
        while hi - lo > 1:
            m = (lo + hi) // 2
            x = probiere(r, stufe, G[m]) if G[m] > 1 else None
            if x:
                lo, b = m, x
            else:
                hi = m
        return b, r, stufe, G[lo]

    x = kuerze(0.04, 12)
    if getattr(st, "dicht", False) and x[3] < 0.9 * st.ende:  # a much shorter piece: rather coarser fades
        y = kuerze(0.08, 24)
        if y[3] > 1.1 * x[3] and (x[3] < 0.8 * st.ende or y[3] > 0.95 * st.ende):
            x = y
    if not x[0]:
        raise Fehler("passt nicht in den Speicher")
    st.info.append(f"zu lang fuer {system}K: auf {x[3]:.0f} von {st.ende:.0f} s gekuerzt")
    return x


SEITEN = {1: "M", 2: "LR", 3: "LMR"}  # sides of the cards


def stimmen_frei(st):
    """Channels that the sample tracks leave for square-wave voices"""
    return 3 * st.karten - len(st.spuren)


def seiten_verteilen(st, wunsch):
    """Map wanted sides (0 left .. 1 right) to the cards; three cards get equal numbers of voices, if possible"""
    if st.karten == 3:
        frei = dict.fromkeys("LMR", 2 if len(st.spuren) == 3 else 3)
    else:
        frei = {c: 3 - st.spuren.count(c) for c in SEITEN[st.karten]}
    out = []
    for w in wunsch:
        c = min((c for c in frei if frei[c]), key=lambda c: abs({"L": 0.15, "M": 0.5, "R": 0.85}[c] - w))
        frei[c] -= 1
        out.append(c)
    return "".join(out)


def rangfolge(st, wichtig):
    """Renumber the voices by importance"""
    o = sorted(range(len(wichtig)), key=lambda v: -wichtig[v])
    neu = {v: i for i, v in enumerate(o)}
    st.ton = [(t, neu[v], d) for t, v, d in st.ton]
    st.laut = [(t, neu[v], l, w) for t, v, l, w in st.laut]
    st.anschlag = [(t, neu[v], q) for t, v, q in st.anschlag]
    return o


def lib(name):
    p = os.path.join(HIER, "Samples", name + ".bin")
    if not os.path.exists(p):
        raise Fehler(f"Sample-Datei fehlt: {p}")
    return open(p, "rb").read()


# ---------------- Drums: General MIDI key -> (sample, track); track 0 middle, 1 left, 2 right (Document 5, table 2) ----------------
TROMMEL = {
    35: ("BASSDRUM", 0),
    36: ("BASSDRUM", 0),
    38: ("SNARE", 1),
    40: ("SNARE", 1),
    37: ("SNARE", 1),
    39: ("KLATSCHEN", 1),
    42: ("HIHAT", 2),
    44: ("HIHAT", 2),
    46: ("HIHAT OFFEN", 2),
    50: ("TOM 1", 1),
    48: ("TOM 1", 1),
    47: ("TOM 2", 0),
    45: ("TOM 3", 0),
    43: ("TOM 4", 2),
    41: ("TOM 4", 2),
    49: ("BECKEN", 2),
    57: ("BECKEN", 2),
    55: ("BECKEN", 2),
    52: ("BECKEN", 2),
    51: ("HIHAT", 2),
    59: ("HIHAT", 2),
    53: ("HIHAT", 2),
    54: ("HIHAT", 2),
    69: ("HIHAT", 2),
    70: ("HIHAT", 2),
    82: ("HIHAT", 2),
}


def trommeln_zusammen(st, namen):
    """One track for each card: with one card everything, with two cards the hi-hats and cymbals have their own track.
    Simultaneous strokes become one of the ready-made mixtures, or the more important one is played."""
    ord_ = list(dict.fromkeys(x[0] for x in TROMMEL.values()))
    spur = lambda sp: 1 if st.karten == 2 and sp == 2 else 0
    G = defaultdict(list)
    for t, sp, n in st.spiel:
        G[t, spur(sp)].append(n)
    alt = {}  # track -> (time, sample)
    out = []
    verl = 0
    for (t, sp), N in sorted(G.items()):
        N.sort(key=ord_.index)
        n = N[0]
        rest = len(N) - 1
        if rest and N[0] in ("BASSDRUM", "SNARE") and "HIHAT" in N:
            n += "+HIHAT"
            rest -= 1
        verl += rest
        if n == "HIHAT" and sp in alt and alt[sp][1] != "HIHAT" and t - alt[sp][0] < 0.09:
            verl += 1  # would cut off the stroke before
            continue
        alt[sp] = (t, n)
        out.append((t, sp, n))
    st.spiel = out
    namen[:] = sorted({n for _, _, n in out})
    return verl


def trommeln(st, schlaege):
    """schlaege: strokes as (seconds, key, strength 0..1)"""
    weg = Counter()
    namen = []
    H = []
    ord_ = list(dict.fromkeys(x[0] for x in TROMMEL.values()))
    alle = sorted({TROMMEL[k][1] for _, k, a in schlaege if k in TROMMEL})
    verl = 0
    for t, k, a in sorted(schlaege):
        if a < 0.03:
            continue
        if k not in TROMMEL:
            weg[k] += 1
        else:
            H.append((t,) + TROMMEL[k])
    i = 0
    while i < len(H):  # spread simultaneous strokes over free tracks
        j = i
        while j < len(H) and H[j][0] < H[i][0] + 0.008:
            j += 1
        belegt = {}
        G = sorted(set((n, sp) for _, n, sp in H[i:j]), key=lambda x: ord_.index(x[0]))
        for n, sp in G:
            if sp in belegt:
                sp = next((q for q in alle if q not in belegt and q not in [x[1] for x in G]), None)
            if sp is None:
                verl += 1
                continue
            belegt[sp] = n
            if n not in namen:
                namen.append(n)
            st.spiel.append((H[i][0], sp, n))
        i = j
    if st.karten < 3 and st.spiel:
        verl += trommeln_zusammen(st, namen)
    if verl:
        st.info.append(f"{verl} gleichzeitige Schlaege ohne freie Spur weggelassen")
    namen.sort(key=lambda n: (ord_.index(n.split("+")[0]), n))
    genutzt = sorted({x[1] for x in st.spiel})
    st.spuren = "".join(("MLR" if st.karten == 3 else SEITEN[st.karten])[i] for i in genutzt)
    st.samples = namen
    st.spiel = [(t, genutzt.index(sp), namen.index(n)) for t, sp, n in st.spiel]
    st.daten = {n: lib(n) for n in namen}
    if weg:
        st.info.append(
            f'{sum(weg.values())} Schlaege ohne passendes Sample weggelassen (Tasten {", ".join(map(str,sorted(weg)))})'
        )


# ---------------- MIDI ----------------
def aus_midi(pfad, o):
    import midi2alf as m

    div, ev = m.read_midi(pfad)
    notes, texts, names, spq, sig, _ = m.notes_from(div, ev)
    dop = m.doppelkanaele(notes)
    notes = [n for n in notes if n["ch"] not in dop]
    if not notes:
        raise Fehler("keine Noten")
    if all(n["ch"] + 1 in o.ohne_kanaele for n in notes):
        raise Fehler("alle Instrumente oder Kanaele sind weggelassen")
    st = Stueck(
        sauber(([x for x in names if x.strip()] or [os.path.splitext(os.path.basename(pfad))[0]])[0])[:30]
        or "MIDI",
        o.karten,
    )
    st.text = text_midi(ev, st.titel)
    if dop:
        st.info.append("doppelte Kanaele entfallen: " + ", ".join(str(c + 1) for c in sorted(dop)))
    tempo = [(0, 0.0, 500000)]
    for t, _, _, s_, a, b in ev:
        if s_ == 0xFF and a == 0x51:
            t0, z0, q = tempo[-1]
            tempo.append((t, z0 + (t - t0) * q / 1e6 / div, int.from_bytes(b, "big")))
    tk = [x[0] for x in tempo]

    def sek(t):
        t0, z0, q = tempo[bisect.bisect_right(tk, t) - 1]
        return z0 + (t - t0) * q / 1e6 / div

    erst = min(n["ts"] for n in notes)
    takt = div * 4 * sig[0] // sig[1]
    erst -= erst % takt
    z0 = sek(erst) - 0.05
    notes = [n for n in notes if n["ch"] + 1 not in o.ohne_kanaele]
    if o.von or o.bis < 1e8:  # part of the piece, times counted from the first bar

        def tick(z):
            t0, z1, q = tempo[bisect.bisect_right([x[1] for x in tempo], z) - 1]
            return round(t0 + (z - z1) * 1e6 * div / q)

        a, e = tick(sek(erst) + o.von), tick(sek(erst) + o.bis) if o.bis < 1e8 else 1 << 60
        # drums only if they start inside; a tone that sounds at the cut starts there
        notes = [n for n in notes if n["ts"] < e and (n["ts"] >= a or (n["ch"] != 9 and n["te"] > a + div // 8))]
        if not notes:
            raise Fehler("keine Noten in diesem Ausschnitt")
        for n in notes:
            n["ts"], n["te"] = max(a, n["ts"]), min(e, n["te"])
        z0 = sek(a) - 0.05
    perc = [n for n in notes if n["ch"] == 9]
    mel = [n for n in notes if n["ch"] != 9]
    top = max(n["amp"] for n in notes) or 1
    if perc and not o.ohne_samples:
        trommeln(st, [(sek(n["ts"]) - z0, n["key"], n["amp"] / top) for n in perc])
    nv = stimmen_frei(st)
    # same pitch at the same time only once (the loudest)
    d = {}
    for n in mel:
        k = (n["ts"], n["key"])
        if k not in d or n["amp"] > d[k]["amp"]:
            d[k] = n
    if len(d) < len(mel):
        st.info.append(f"{len(mel)-len(d)} verdoppelte Noten zusammengefasst")
    mel = sorted(d.values(), key=lambda n: (n["ts"], -n["key"]))
    for n in mel:
        n["s"] = n["ts"]
        n["e"] = max(n["ts"] + 1, n["te"])
    V, drop, cut = m.allocate(mel, nv) if mel else ([], 0, 0)
    V = [v for v in V if v]
    if drop or cut:
        st.info.append(
            f"Stimmen reichen nicht ueberall: {drop} von {len(mel)} Noten weggelassen, {cut} gekuerzt"
        )
    for v, N in enumerate(V):
        for i, n in enumerate(N):
            a, b = sek(n["ts"]) - z0, sek(n["e"]) - z0
            nx = sek(N[i + 1]["ts"]) - z0 if i + 1 < len(N) else 1e9
            f = frequenz(n["key"] + n["bend"])
            while f < 28:
                f *= 2
            st.ton.append((a, v, teiler(f)))
            st.anschlag.append((a, v, n["ch"] + 1))
            sp = max(40, code(n["amp"] / top) - 34)
            an, ab, hal, aus = m.envelope(n["prog"])
            fall = sp * (1 - hal)
            t = a
            if an:
                st.laut += [(a + an * k / 4, v, int(sp * (0.55 + 0.45 * k / 4)), k == 0) for k in range(5)]
                t = a + an
            else:
                st.laut.append((a, v, sp, True))
            k = 1
            b = min(b, nx)
            while t + k * 0.011 < b and k * 0.011 < ab * (1 - hal) + 0.011 and fall:
                st.laut.append((t + k * 0.011, v, int(max(sp * hal, sp - sp * k * 0.011 / ab)), False))
                k += 1
            l = st.laut[-1][2]
            k = 1
            while b + k * 0.011 < min(nx, b + aus):
                st.laut.append((b + k * 0.011, v, int(l * max(0, 1 - k * 0.011 / aus)), False))
                k += 1
            if nx > b + aus + 0.005:
                st.laut.append((b + aus if aus > 0.011 else b, v, 0, True))
    if V:
        w = [
            sum((n["e"] - n["s"]) * n["amp"] for n in N)
            * (1 + max(-0.5, (sum(n["key"] for n in N) / len(N) - 60) / 24))
            for N in V
        ]
        o_ = rangfolge(st, w)
        V = [V[i] for i in o_]
        st.stereo = seiten_verteilen(st, [sorted(n["pan"] for n in N)[len(N) // 2] / 127 for N in V])
    st.quellen = {c + 1: p for c, p in sorted({(n["ch"], n["prog"]) for n in mel}, reverse=True)}
    letzte = max(n["te"] for n in notes)
    st.raster = [z for k in range((letzte - erst) * 4 // div + 1) for z in [sek(erst + k * div // 4) - z0] if z >= 0]
    st.ende = sek(letzte) - z0 + 0.6
    st.teile = [
        [0]
        + [
            z
            for k in range(1, (letzte - erst) // (takt * g) + 1)
            for z in [sek(erst + k * takt * g) - z0 - 0.006]
            if z > 0.1
        ]
        for g in (1, 2, 4, 8)
    ] + [[0]]
    return st


# ---------------- Tracker modules (Document 5, section 5) ----------------
def tonhoehe(i):
    """Basic period of an instrument in sample values, and quality 0..1 (autocorrelation)"""
    p = i["pcm"]
    if len(p) < 32 and not (i["loop"] and i["ll"] > 3):
        return 32.0, 0.0
    if i["loop"]:
        q = p[i["ls"] : i["ls"] + i["ll"]]
        q = (q * (2600 // max(1, len(q)) + 1))[:2600]
    else:
        a = min(len(p) // 5, 1500)
        q = p[a : a + 2600]
    m = sum(q) / len(q)
    q = [x - m for x in q]
    n = min(800, len(q) // 2)
    if n < 24 or not any(q):
        return 32.0, 0.0
    e0 = sum(x * x for x in q[:n])
    ac = []
    e = e0
    for l in range(1, min(800, len(q) - n)):
        e += q[l + n - 1] ** 2 - q[l - 1] ** 2
        ac.append(sum(map(operator.mul, q[:n], q[l : l + n])) / math.sqrt(max(1, e0 * e)))
    s = next((l for l, x in enumerate(ac) if x < 0.5), 0)
    mx = max(ac[s:] or [0])  # search only behind the first peak
    if mx <= 0:
        return 32.0, 0.0
    l = next(
        (
            l
            for l in range(s, len(ac))
            if ac[l] >= 0.88 * mx and ac[l] >= ac[max(0, l - 1)] and (l + 1 >= len(ac) or ac[l] >= ac[l + 1])
        ),
        ac.index(max(ac)),
    )
    y0, y1, y2 = ac[max(0, l - 1)], ac[l], ac[min(len(ac) - 1, l + 1)]
    k = y0 - 2 * y1 + y2
    P = l + 1 + (max(-0.5, min(0.5, 0.5 * (y0 - y2) / k)) if k else 0)
    if i["loop"] and i["ll"] <= 4 * P * 8:
        P = i["ll"] / max(1, round(i["ll"] / P))  # short loop: whole periods
    return P, mx


def spektrum(q):
    """Spectral peaks of a waveform: [(frequency in periods per sample value, amplitude 0..1)], lowest first"""
    n = 8192
    m = sum(q) / len(q)
    a = [(x - m) * (0.5 - 0.5 * math.cos(2 * math.pi * j / len(q))) for j, x in enumerate(q)]
    z = [complex(x) for x in a[:n]] + [0j] * (n - len(a))
    j = 0  # fast Fourier transform without numpy
    for i in range(1, n):
        b = n >> 1
        while j & b:
            j ^= b
            b >>= 1
        j |= b
        if i < j:
            z[i], z[j] = z[j], z[i]
    l = 2
    while l <= n:
        h = l // 2
        W = [cmath.exp(-2j * math.pi * k / l) for k in range(h)]
        for i in range(0, n, l):
            for k in range(h):
                u, v = z[i + k], z[i + k + h] * W[k]
                z[i + k], z[i + k + h] = u + v, u - v
        l *= 2
    A = [abs(x) for x in z[: n // 2]]
    br = 2 * n // len(q) + 1  # half width of a peak
    A[: br // 2 + 1] = [0] * (br // 2 + 1)
    mx = max(A) or 1
    G = []
    for i in range(1, n // 2 - 1):
        if A[i] >= 0.1 * mx and A[i] == max(A[max(0, i - br) : i + br + 1]):
            k = A[i - 1] - 2 * A[i] + A[i + 1]
            G.append(((i + (0.5 * (A[i - 1] - A[i + 1]) / k if k else 0)) / n, A[i] / mx))
    return G


def klangteil(i):
    """4096 sample values with the steady sound of the instrument"""
    p = i["pcm"]
    if i["loop"]:
        q = p[i["ls"] : i["ls"] + i["ll"]]
        return (q * (4096 // max(1, len(q)) + 1))[:4096]
    a = min(len(p) // 5, 1500)
    return p[a : a + 4096]


def tonlage(i):
    """What is heard when the instrument plays: (period in sample values, further chord tones in semitones, quality).
    tonhoehe() finds the period after which the waveform repeats. For a chord this is a tone one to three octaves below
    the chord that nobody hears, so the spectrum decides about the octave."""
    P, g = tonhoehe(i)
    if g < 0.5:
        return P, (), g
    G = spektrum(klangteil(i))
    if not G:
        return P, (), g
    staerke = lambda f: max((a for x, a in G if abs(x / f - 1) < 0.035), default=0)
    F = 1 / P
    if staerke(F) < 0.15:  # the period is not a tone of its own: chord, or a tone found octaves too low
        T = []
        tief = next((f for f, a in G if a >= 0.22), 0)  # lowest clear partial
        for f, a in G:
            if a >= 0.22 and f < 2.1 * tief and not any(abs(f / x - round(f / x)) < 0.03 * f / x for x in T):
                T.append(f)
        if not T or T[0] < F:
            return P, (), g
        H = [round(12 * math.log2(f / T[0])) for f in T]
        n = T[0] / F
        if len(T) == 1 and n > 1.5 and abs(n - round(n)) < 0.06 and math.log2(round(n)) % 1:
            return P, (), g  # e.g. only the harmonics 3 and 6: the ear adds the fundamental
        return 1 / T[0], tuple(h for h in H[1:] if 2 < h < 12)[:2], g
    k = max((1, 2), key=lambda k: staerke(F * 2**k))
    if staerke(F) < 0.45 and staerke(F * 2**k) > 2.2 * staerke(F):  # e.g. a flute with a weak undertone
        return P / 2**k, (), g
    return P, (), g


def schichten(i, P, ak):
    """Additional square waves for an instrument: ((semitones, loudness), ...), and the benefit 0..1"""
    G = spektrum(klangteil(i))
    st = lambda f0: max((a for f, a in G if abs(f * P / f0 - 1) < 0.02), default=0)
    if ak:
        T = [h for h in range(1, 12) if st(2 ** (h / 12)) >= 0.25]
        if len(T) > 3 or any(y - x < 3 for x, y in zip(T, T[1:])) or (T and T[0] < 3):
            return (), 0.0  # a run of notes or a cluster, not a chord
        mx = max(st(1), *[st(2 ** (h / 12)) for h in ak])
        t = [(h, 0.75) for h in ak if st(2 ** (h / 12)) >= 0.3 * mx]
        if t and len(ak) == 1:
            t.append((12, 0.45))  # root and fifth: add the octave, as in a power chord
        return tuple(t), 1.0 if t else 0.0
    o2 = min(1.0, st(2) / max(st(1), 0.05))  # a square wave has no even harmonics: the octave adds 2, 6, 10 ...
    return (((12, 0.6 * o2),), 0.4 * o2) if o2 >= 0.3 else ((), 0.0)


def huelle(i):
    """Loudness curve of the instrument: RMS value per 128 samples"""
    p = i["pcm"]
    return [
        math.sqrt(sum(x * x for x in p[a : a + 128]) / max(1, len(p[a : a + 128]))) / 128
        for a in range(0, len(p), 128)
    ] or [0]


def adsr(x, h, rate, dauer):
    """Classic envelope for a square wave that takes the place of a sample. h: loudness curve of the sample, rate: typical
    values per second, dauer: typical time from note to note. A sample that is equally loud all the time shows the start of a
    note by its sound; a square wave cannot do this, repeated notes would become one long tone. Returns (attack in s, decay
    in s, sustain 0..1, loudness at the peak, value from which the sample fades), or None if the sample has a clear curve
    of its own."""
    if x["loop"] or len(h) < 4:
        return None
    n = max(2, min(len(h), int(dauer * rate / 128) + 1))
    K = h[:n]
    kopf = max(K[: max(1, n // 2)])
    ende = sorted(K[n // 2 :])[len(K[n // 2 :]) // 2]
    flach = min(1.0, ende / kopf) if kopf else 0
    if flach < 0.45:
        return None
    an = next(j for j, y in enumerate(K) if y >= 0.8 * kopf) * 128 / rate
    k = min(1.0, (flach - 0.45) / 0.3)  # the more equal, the stronger the accent
    sus = 1 - 0.55 * k
    mittel = sum(K) / len(K)
    aus = next((j for j in range(len(h) - 1, 0, -1) if h[j] >= 0.6 * mittel), len(h)) * 128  # the sample itself ends here
    return min(an, 0.03), 0.07, sus, mittel * (1 + 0.35 * k), aus


def umrechnen(pcm, rate, start, sek, schleife=None):
    """Convert PCM at `rate` to the rate of the player (average over one step against image frequencies)"""
    q = rate / RATE
    n = int(min(sek * RATE, (len(pcm) - start) / q))
    out = []
    for k in range(max(0, n)):
        a, b = start + k * q, start + (k + 1) * q
        j = int(a)
        if q <= 1:
            f = a - j
            out.append(pcm[j] * (1 - f) + (pcm[j + 1] if j + 1 < len(pcm) else 0) * f)
        else:
            y = 0
            while j < b and j < len(pcm):
                y += pcm[j] * (min(b, j + 1) - max(a, j))
                j += 1
            out.append(y / q)
    return out


def kodiere(x, gr):
    k = PEGEL[255] * 0.97 / max(gr, 1e-9)
    out = bytearray()
    for y in x:
        y *= k
        g = y < 0
        b = min(127, bisect.bisect_left(PEGEL[g::2], abs(y)))
        b = b - 1 if b and abs(PEGEL[2 * b + g] - abs(y)) > abs(PEGEL[2 * b - 2 + g] - abs(y)) else b
        out.append(2 * b + g)
    return bytes(out)


SCHLAG = (
    "kick",
    "snare",
    "hat",
    "drum",
    "bd",
    "sd",
    "hh",
    "clap",
    "tom",
    "perc",
    "crash",
    "cymb",
    "bass dr",
    "bassdr",
    "ride",
    "shak",
    "conga",
    "rim",
)


def stimmen_teilen(S, kan, nv, akt, hoch, seite, muster):
    """More channels than voices: give every note its own place, the important ones first: melody, then bass, then the
    accompaniment, last echoes and doubled notes. S: {channel: [[time, divisor, loudness, start of a note], ...]} for every
    tick; muster: [(time, pattern number)]; a repeated pattern gets the same voices again, so that it is stored only once.
    Adds the voices ("v", n) to S, akt, hoch and seite. Returns the voices and the numbers of notes that were left out
    and cut, of echoes among them, and of all notes."""
    n_t = len(S[kan[0]])
    zeit = [x[0] for x in S[kan[0]]]
    N = []  # notes: channel, first tick, end, divisor at the start, loudness
    for c in kan:
        z = S[c]
        a = None
        for j in range(n_t + 1):
            laut = j < n_t and z[j][2] > 0
            if a is not None and (not laut or z[j][3]):
                l = sorted(x[2] for x in z[a:j])
                N.append(dict(c=c, a=a, e=j, d=z[a][1], l=l[-1 - len(l) // 4]))
                a = None
            if laut and a is None:
                a = j
    N.sort(key=lambda n: (n["a"], -n["l"]))
    # ---- What is the note? ----
    aktiv = []
    for n in N:
        aktiv = [m for m in aktiv if m["e"] > n["a"] or zeit[n["a"]] - zeit[m["a"]] < 0.6]
        n["echo"] = any(
            m["c"] != n["c"] and not m.get("echo") and abs(m["d"] / n["d"] - 1) < 0.015 and m["l"] >= n["l"] and zeit[n["a"]] - zeit[m["a"]] < 0.6
            for m in aktiv
        )
        aktiv.append(n)
    for j, n in enumerate(N):
        n["hoch"] = math.log2(UHR / n["d"] / 110)  # octaves above 110 Hz
        n["rolle"] = 0.0
    klingt = []
    j = 0
    while j < len(N):  # at every start: the most prominent high tone is the melody, the lowest one the bass
        k = j
        while k < len(N) and N[k]["a"] == N[j]["a"]:
            k += 1
        klingt = [m for m in klingt if m["e"] > N[j]["a"]] + [m for m in N[j:k] if not m["echo"]]
        if klingt:
            mel = max(klingt, key=lambda m: m["l"] + 20 * min(3.5, m["hoch"]))
            tief = max(klingt, key=lambda m: m["d"])
            if mel["a"] == N[j]["a"]:
                mel["rolle"] = 1.0
            if tief["a"] == N[j]["a"] and tief["hoch"] < 1.2 and tief is not mel:
                tief["rolle"] = 0.8
        j = k
    # a line stays a line: half of the value comes from the other notes of the channel within the same pattern
    G = defaultdict(list)
    grenze = [bisect.bisect_left(zeit, t - 1e-6) for t, _ in muster]
    for n in N:
        n["m"] = max(0, bisect.bisect_right(grenze, n["a"]) - 1)
        G[n["c"], n["m"]].append(n["rolle"])
    for n in N:
        g = G[n["c"], n["m"]]
        n["wert"] = n["l"] / 255 + 0.5 * n["rolle"] + 0.5 * sum(g) / len(g) - 0.7 * n["echo"]
    # ---- Places ----
    belegt = [bytearray(n_t) for _ in range(nv)]
    wer = [dict() for _ in range(nv)]  # tick -> channel, at the ends of the notes
    platz = []  # [voice, first tick, end, note]
    weg = kurz = echos = 0
    frueher = {}  # (pattern, distance to its start, channel) -> voice
    for n in sorted(N, key=lambda n: (n["m"], -n["wert"])):
        a, e = n["a"], n["e"]
        key = (muster[n["m"]][1], a - grenze[n["m"]], n["c"])
        wunsch = frueher.get(key)
        frei = []
        for v in range(nv):
            b = belegt[v].find(1, a, e)
            f = (e if b < 0 else b) - a
            frei.append((f >= e - a and v == wunsch, f, wer[v].get(a) == n["c"] or wer[v].get(e) == n["c"], -v))
        _, f, _, v = max(frei)
        v = -v
        if f < e - a and (f < 0.5 * (e - a) and zeit[min(a + f, n_t - 1)] - zeit[a] < 0.12 or f == 0):
            # a less important note of the pattern before may be cut
            alt = [x for x in platz[-60:] if x[1] < grenze[n["m"]] and x[1] < a < x[2] and x[3]["wert"] < n["wert"]]
            alt = [x for x in alt if belegt[x[0]].find(1, x[2], max(x[2], e)) < 0]
            if not alt:
                weg += 1
                echos += n["echo"]
                continue
            x = min(alt, key=lambda x: x[3]["wert"])
            v, f = x[0], e - a
            belegt[v][a : x[2]] = bytes(x[2] - a)
            x[2] = a
            kurz += 1
        kurz += f < e - a
        belegt[v][a : a + f] = b"\1" * f
        wer[v][a] = wer[v][a + f] = n["c"]
        platz.append([v, a, a + f, n])
        frueher[key] = v
    neu = [("v", v) for v in range(nv)]
    summe = [[0.0, 0.0] for _ in range(nv)]
    akt_, hoch_ = [0.0] * nv, [0.0] * nv
    for v in range(nv):
        S[neu[v]] = [[t, None, 0, False, None] for t in zeit]
    for v, a, e, n in platz:
        z = S[neu[v]]
        z[a:e] = [list(x) for x in S[n["c"]][a:e]]
        z[a][3] = True
        g = sum(x[2] for x in z[a:e]) / 255 * (0.3 + max(0, n["wert"]))
        akt_[v] += g
        hoch_[v] += g * n["hoch"]
        summe[v][0] += g * seite[n["c"]]
        summe[v][1] += g
    neu = [x for x in neu if akt_[x[1]] > 0]
    for x in neu:
        akt[x], hoch[x], seite[x] = akt_[x[1]], hoch_[x[1]], summe[x[1]][0] / summe[x[1]][1]
    return neu, (weg, kurz, echos, len(N))


def teile_seiten(kand, wert, budget, streichen=True):
    """Distribute `budget` pages to the samples kand, the most valuable pages first. wert: value of every page of a sample.
    streichen: samples may be left out. Returns {sample: pages}"""
    while True:
        n = {k: min(2, len(wert[k])) for k in kand}
        while sum(n.values()) < budget:
            m = [k for k in kand if n[k] < len(wert[k])]
            if not m:
                break
            n[max(m, key=lambda k: wert[k][n[k]])] += 1
        # a sample that would be heard only in part, although it goes on loudly, is worse than none
        arm = [k for k in kand if n[k] < min(5, len(wert[k])) and sum(wert[k][: n[k]]) < 0.4 * sum(wert[k])]
        if not arm or len(kand) <= 3 or not streichen:
            return n
        kand.remove(min(arm, key=lambda k: sum(wert[k])))


def kuerze_sample(ganz, seiten, fein):
    """The first pages of a sample, faded out at the end"""
    x = ganz[: 256 * seiten]
    w = min(len(x) // 2, int(0.05 * RATE)) if len(x) < len(ganz) else min(60, len(x) // 4)
    if fein and len(x) < 0.7 * len(ganz):  # e.g. a cymbal: let it fade instead of cutting it
        return [y * (1 - j / len(x)) ** 1.5 for j, y in enumerate(x)]
    return [y * min(1, (len(x) - j) / w) for j, y in enumerate(x)]


def aus_mod(pfad, o):
    M = tracker.lies(open(pfad, "rb").read())
    I = M["ins"]
    st = Stueck(sauber(M["titel"] or os.path.splitext(os.path.basename(pfad))[0])[:30] or M["art"], o.karten)
    st.text = text_mod(M["ins"])
    maxs = min(o.bis, o.von + 420)
    A = []
    pos = []
    for t, K, p in tracker.spiele(M, maxs):
        A.append(
            (
                t,
                [
                    (
                        k["i"],
                        k["rate"],
                        0 if k["i"] in o.ohne_instrumente or M["an"][c] + 1 in o.ohne_kanaele else k["av"],
                        k["pos"],
                        None if k["i"] in o.ohne_instrumente or M["an"][c] + 1 in o.ohne_kanaele else k["neu"],
                    )
                    for c, k in enumerate(K)
                ],
            )
        )
        if p:
            pos.append((t, p))
    if not A:
        raise Fehler("leeres Modul")
    if o.von:
        A = [x for x in A if x[0] >= o.von - 1e-6]
        if not A:
            raise Fehler("der Ausschnitt beginnt hinter dem Ende")
        t0 = A[0][0]
        A = [(t - t0, z) for t, z in A]
        pos = [(t - t0, p) for t, p in pos if t >= t0]
    if not any(v > 0 for _, Z in A for _, _, v, _, _ in Z):
        raise Fehler("alle Instrumente oder Kanaele sind weggelassen")
    ende = A[-1][0] + 0.02
    nutz = defaultdict(Counter)
    for t, Z in A:
        for i, r, v, _, neu in Z:
            if neu is not None and i:
                nutz[i][(round(12 * math.log2(max(r, 1) / 8287)), neu)] += 1
    ton, alss = {}, set()
    form = {}  # instrument -> classic envelope
    abstand = defaultdict(list)  # instrument -> times between its notes
    for c in range(M["kan"]):
        N = [(t, Z[c][0]) for t, Z in A if Z[c][4] is not None]
        for (t, i), (t2, _) in zip(N, N[1:]):
            abstand[i].append(t2 - t)
    art = []
    for i in sorted(nutz):
        x = I[i]
        if not x["pcm"]:
            continue
        P, akkord, g = tonlage(x)
        if M["art"] != "MOD":  # the names are often lines of a message: only the start of a word counts ("hat", not "that")
            hint = bool(re.search(r"\b(" + "|".join((*SCHLAG, "beat", "break", "brk")) + ")", x["name"].lower()))
        else:
            hint = any(h in x["name"].lower() for h in SCHLAG)
        hoehen = len({k[0] for k in nutz[i]})
        s = (hint and not x["loop"]) or (not x["loop"] and (hoehen <= 2 or (g < 0.55 and hoehen <= 5)))
        r = 8287 * 2 ** (sorted(q for q, _ in nutz[i].elements())[sum(nutz[i].values()) // 2] / 12)  # usual values per second
        # drums without a telling name: nearly always played at the same pitch, and either short and deep, or much noise
        einer = max(nutz[i].values()) > 0.95 * sum(nutz[i].values()) and sum(nutz[i].values()) >= 32
        p = x["pcm"][:6400]
        wechsel = sum((a < 0) != (b < 0) for a, b in zip(p, p[1:])) / 2 / len(p)  # periods per value, counted at the zero crossings
        trommel = M["art"] != "MOD" and einer and (r / P < 110 and len(x["pcm"]) / r < 0.35 or g < 0.8 and wechsel * P > 6)
        if g >= 0.6 and not hint and not trommel and len(x["pcm"]) / 8287 > 0.35:  # e.g. a guitar chord: cut off as a sample
            s = False
        if trommel and not x["loop"]:
            s = True
        if "adlib" in x:
            P, akkord, g, s = 32.0, (), 1.0, False
        if g < 0.5 and hoehen <= 12:  # noise: also with a loop it is no tone
            s = True
        if M["art"] != "MOD" and not x["loop"] and g < 0.8:  # hi-hats at several pitches: a "tone" of more than 4 kHz is noise
            s = s or r / P > 4000
        if i in o.samples:
            s = True
        if i in o.toene or o.ohne_samples:
            s = False
        if s:
            alss.add(i)
        else:
            h = Counter()
            for (q, _), n in nutz[i].items():
                h[q] += n
            mitte = sorted(h.elements())[sum(h.values()) // 2]
            sch, nutzen = schichten(x, P, akkord)
            ton[i] = (P, huelle(x), sch, nutzen)
            if o.huelle == "adsr" or (o.huelle == "auto" and M["art"] != "MOD"):
                abst = sorted(abstand[i])
                kurve = adsr(x, ton[i][1], 8287 * 2 ** (mitte / 12), min(0.6, abst[len(abst) // 2]) if abst else 0.4)
                if kurve:
                    form[i] = kurve
        art.append(f"{i}:{'Sample' if s else 'Ton'}")
    # ---- Common tuning: samples of a module are often out of tune with each other; square waves make that audible ----
    if ton:
        zeit_ = defaultdict(Counter)
        for t, Z in A:
            for i, r, v, _, _ in Z:
                if i in ton and r > 0 and v > 2:
                    zeit_[i][r] += 1
        ab = {i: 12 * math.log2(c.most_common(1)[0][0] / ton[i][0] / 440) % 1 for i, c in zeit_.items()}
        g = {i: sum(c.values()) for i, c in zeit_.items()}
        w = sum(g[i] * cmath.exp(2j * math.pi * ab[i]) for i in ab)
        mitte = cmath.phase(w) / 2 / math.pi
        for i in ab:
            d = (ab[i] - mitte + 0.5) % 1 - 0.5
            ton[i] = (ton[i][0] * 2 ** (d / 12), *ton[i][1:])
            if abs(d) > 0.1:
                st.gestimmt = getattr(st, "gestimmt", []) + [f"{i} ({-100*d:+.0f})"]
    # ---- Select and convert samples: frequent ones first, while there is room ----
    kurz = "".join(c for c in st.titel if c.isalnum())[:3].ljust(3, "X")
    voll_ = getattr(o, "ungekuerzt", False)  # for the editor: whole samples, they are shortened when the song is exported
    if o.system != 64 and not voll_:  # other samples than the version for 64K
        kurz = kurz[:2] + {48: "4", 128: "8"}[o.system]
    fein = M["art"] != "MOD"
    voll = defaultdict(list)  # instrument -> usual volume of the loud strokes
    for _, Z in A:
        for i, _, v, _, neu in Z:
            if neu is not None and v > 0:
                voll[i].append(v)
    voll = {i: sorted(L)[int(0.8 * (len(L) - 1))] for i, L in voll.items()}
    leise = 0
    schlaege = []  # (time, channel, key, duration until the next note); key: instrument, pitch, start, 1 = half as loud
    for c in range(M["kan"]):
        N = [(t, Z[c]) for t, Z in A if Z[c][4] is not None and Z[c][0]]
        for j, (t, (i, r, v, _, neu)) in enumerate(N):
            if i in alss and v > 0:
                if fein and v < 0.35 * voll[i]:  # fading echo: the player has no volume for samples
                    leise += 1
                    continue
                schlaege.append(
                    (
                        t,
                        c,
                        (i, round(12 * math.log2(r / 8287)), neu, int(fein and v < 0.7 * voll[i])),
                        (N[j + 1][0] if j + 1 < len(N) else ende) - t,
                        v,
                        r,
                    )
                )
    zahl = Counter(s[2] for s in schlaege)
    rate = {s[2]: s[5] for s in schlaege}
    dauer = defaultdict(float)
    laut = defaultdict(float)
    for s in schlaege:
        dauer[s[2]] = max(dauer[s[2]], s[3])
        laut[s[2]] = max(laut[s[2]], s[4])
    # Every sample gets as many pages as it is worth: frequent and loud parts first. A key that is worth too little uses
    # the sample of the same instrument at a pitch close by, or is left out.
    def rauschen(x):
        """a long, even noise such as a cymbal"""
        y = x[: int(0.3 * RATE)]
        wechsel = sum((a < 0) != (b < 0) for a, b in zip(y, y[1:])) / len(y) * RATE / 2
        return len(x) > 0.25 * RATE and wechsel > 1200 and math.sqrt(sum(a * a for a in y) / len(y)) > 0.3 * max(map(abs, y))

    # room in the text header for the names of the samples, with the clock (17 characters) or without it
    hoechstens = lambda uhr: (248 - 75 - 17 * uhr - len(o.titel or st.titel)) // len(f"SAMPLE={kurz}01\r")
    lang = {}
    zischt = set()
    for k in zahl:
        x = umrechnen(I[k[0]]["pcm"], rate[k], k[2], min(2.6 if voll_ else 0.8, dauer[k] + 0.02))
        while len(x) > 256 and max(map(abs, x[-256:])) < 0.03 * max(map(abs, x)):
            x = x[:-256]  # silence at the end
        if k[3] and len(x) > 768 and not voll_:  # the quiet version may be shorter
            x = x[: max(768, int(0.6 * len(x)) // 256 * 256)]
            x = [y * min(1, 1.6 * (1 - j / len(x))) for j, y in enumerate(x)]
        if fein and rauschen(x):  # cymbals: 0.37 s that fade away have to do
            n = len(x) if voll_ else min(len(x), 5120)
            x = [y * (1 - j / n) ** 1.2 for j, y in enumerate(x[:n])]
            zischt.add(k)
        if len(x) >= 8 and any(x):
            lang[k] = x
    wert = {
        k: [
            (5 if k[0] in o.samples else 1) * zahl[k] ** (0.6 if fein else 0.4) * laut[k] / 64 * math.sqrt(sum(y * y for y in x[a : a + 256]) / 256)
            for a in range(0, len(x), 256)
        ]
        for k, x in lang.items()
    }

    def verteile(budget, kand=None):
        if not kand:
            kand = sorted(lang, key=lambda k: -sum(wert[k][:6]))
            if fein:  # first the best pitch of every instrument, so that none is missing because of variants of another
                erste = list({k[0]: k for k in reversed(kand)}.values())
                mehr = [k for k in kand if k not in erste]
                kand = sorted(erste, key=kand.index) + [k for n, k in enumerate(mehr) if sum(q[0] == k[0] for q in mehr[:n]) < 2]
            kand = kand[: min(12, hoechstens(fein))]
        return teile_seiten(kand, wert, budget)

    # loudness of the tones: full level of the card for ref, times 0.42
    ref = max([max(h) * max(1, I[i]["vol"]) / 64 for i, (_, h, _, _) in ton.items()] or [1]) or 1

    def schneide(budget):
        n = verteile(budget)
        spitze = {k: max(map(abs, lang[k])) * laut[k] / 64 for k in n}
        mxs = max(spitze.values(), default=1) or 1
        roh = {}
        for k in n:
            x = kuerze_sample(lang[k], n[k], fein)
            p = min(1, spitze[k] / mxs)
            p = max(0.2, p) if fein else 0.35 + 0.65 * p
            if k in zischt:  # drums may be louder than in the module, but not a noise that goes on
                p = min(p, max(0.1, 1.2 * 0.42 / ref * spitze[k] / 128))
            roh[k] = (x, (max(map(abs, x)) or 1) / p)
        return roh

    roh = schneide(10**6 if voll_ else SAMPLESEITEN[o.system])
    ersatz = {}
    for k in zahl:
        if k not in roh:
            m = [q for q in roh if q[0] == k[0] and q[2:] == k[2:] and abs(q[1] - k[1]) <= (12 if fein else 5)]
            if m:
                ersatz[k] = min(m, key=lambda q: abs(q[1] - k[1]))
    schlaege = [(t, c, ersatz.get(k, k), d, v, r) for t, c, k, d, v, r in schlaege]
    if st.karten == 1:  # simultaneous strokes on the only track: ready-made mixtures of the most frequent pairs
        G = defaultdict(set)
        for t, c, k, *_ in schlaege:
            if k in roh:
                G[round(t / 0.015)].add(k)
        paare = Counter(p for K in G.values() for p in [tuple(sorted(K, key=lambda k: -sum(wert[k][:6]))[:2])] if len(p) == 2)
        paare = {p: n for p, n in paare.most_common(min({48: 1, 64: 1, 128: 4}[o.system], max(0, hoechstens(True) - len(roh)))) if n >= 8}
        for p, n in paare.items():
            a, b = (roh[k] for k in p)
            x = [0.0] * max(len(a[0]), len(b[0]))
            for y, g in (a, b):
                for j, v in enumerate(y):
                    x[j] += v / g
            m = ("mix", *p)
            lang[m] = x
            wert[m] = [n ** (0.6 if fein else 0.4) * 100 * math.sqrt(sum(y * y for y in x[j : j + 256]) / 256) for j in range(0, len(x), 256)]
            zahl[m] = n
            roh[m] = (x, max(1.0, max(map(abs, x))))
        neu_ = []
        fertig = set()
        for x in schlaege:
            q = round(x[0] / 0.015)
            p = tuple(sorted(G.get(q, ()), key=lambda k: -sum(wert[k][:6]))[:2])
            if p in paare and x[2] in p:
                if q in fertig:
                    continue
                fertig.add(q)
                x = (x[0], x[1], ("mix", *p), *x[3:])
            neu_.append(x)
        schlaege = neu_
    weg_ = len({k for k in zahl if k not in roh and k not in ersatz})
    if weg_:
        st.info.append(f"{weg_} seltene Sample/Tonhoehe-Paare weggelassen")
    if leise:
        st.info.append(f"{leise} leise Sample-Echos weggelassen")
    st.samples = [f"{kurz}{n+1:02d}" for n in range(len(roh))]
    nr = {k: n for n, k in enumerate(roh)}
    name = lambda k: "+".join(map(name, k[1:])) if k[0] == "mix" else f"{k[0]} {I[k[0]]['name'].strip()}".strip()
    st.sampletitel = {st.samples[n]: name(k) for k, n in nr.items()}
    for k, n in nr.items():
        x, g = roh[k]
        st.daten[st.samples[n]] = mw.sample_datei(kodiere(x, g))

    def kuerzer():
        """the same samples in about two thirds of the memory; the least important ones are left out"""
        n = verteile(max(12, int(0.66 * sum(-(-len(x) // 256) for x, _ in roh.values()))), list(roh))
        namen, D, um = [], {}, {}
        for k, j in nr.items():
            if k not in n:
                continue
            x, g = roh[k]
            if 256 * n[k] < len(x):
                x = x[: 256 * n[k]]
                w = min(len(x) // 2, int(0.05 * RATE))
                x = [y * min(1, (len(x) - q) / w) for q, y in enumerate(x)]
            um[j] = len(namen)
            namen.append(st.samples[j])
            D[st.samples[j]] = mw.sample_datei(kodiere(x, g))
        st.spiel = [(t, sp, um[j]) for t, sp, j in st.spiel if j in um]
        st.samples, st.daten = namen, D
        if len(n) < len(roh):  # correct the report
            st.info = [z.replace(f" {len(roh)} Samples ", f" {len(n)} Samples ") for z in st.info if "seltene Sample" not in z]
            st.info.insert(2, f"{weg_ + len(roh) - len(n)} seltene Sample/Tonhoehe-Paare weggelassen")

    st.kuerzer = kuerzer
    # ---- Sample tracks: channels with the most strokes get fixed tracks ----
    heim = {c: j for j, (c, _) in enumerate(Counter(s[1] for s in schlaege if s[2] in nr).most_common(st.karten))}
    spk = [0.0] * st.karten
    verl = 0
    if st.karten < 3:  # few tracks: the loudest of simultaneous strokes, and a weak one never cuts off a strong one
        kraft = {k: sum(wert[k][:6]) / zahl[k] ** (0.6 if fein else 0.4) for k in nr}
        G = defaultdict(list)
        for x in schlaege:
            if x[2] in nr:
                G[round(x[0] / 0.015)].append(x)
        alt = [(-9.0, 0.0)] * st.karten
        for _, L in sorted(G.items()):
            frei = set(range(st.karten))
            for t, c, k, *_ in sorted(L, key=lambda x: -kraft[x[2]]):
                j = min(frei, key=lambda j: (alt[j][0] > t - 0.12 and alt[j][1] > 1.5 * kraft[k], heim.get(c) != j, alt[j][0]), default=None)
                if j is None or (alt[j][0] > t - 0.12 and alt[j][1] > 1.5 * kraft[k]):
                    verl += 1
                    continue
                frei.discard(j)
                alt[j] = (t, kraft[k])
                st.spiel.append((t, j, nr[k]))
        schlaege = []
    for t, c, k, _, v, r in sorted(schlaege, key=lambda s: (s[0], heim.get(s[1], 9))):
        if k not in nr:
            continue
        j = heim.get(c)
        if j is None:
            j = min(range(3), key=lambda j: spk[j])
            if spk[j] > t + 0.01:
                verl += 1
                continue
        spk[j] = t + len(roh[k][0]) / RATE
        st.spiel.append((t, j, nr[k]))
    if verl:
        st.info.append(f"{verl} Samples ohne freie Spur weggelassen")
    T = max([j for _, j, _ in st.spiel], default=-1) + 1
    pan = lambda c: M["pan"][c]
    pl = [""] * T
    frei = SEITEN[st.karten]
    for c, j in sorted(heim.items(), key=lambda x: x[1]):
        if j < T:
            q = min(frei, key=lambda s: abs({"L": 0.15, "M": 0.5, "R": 0.85}[s] - pan(c)))
            frei = frei.replace(q, "")
            pl[j] = q
    st.spuren = "".join(x or frei[0] for x in pl)
    # ---- Square-wave voices: one per channel ----
    nv = min(M["kan"], stimmen_frei(st))
    # Chord samples: voices that no channel needs play the other chord tones (at most two per channel)
    spielt = Counter(c for _, Z in A for c, (i, r, v, _, _) in enumerate(Z) if i in ton and r > 0 and v > 0)
    pool = min(o.zusatz, stimmen_frei(st) - min(nv, len(spielt)))  # voices that are free all the time
    vorher = [None] * pool
    arp = set()  # notes with a tracker arpeggio: additional tones would only blur them
    for c in range(M["kan"]):
        N = [j for j, (t, Z) in enumerate(A) if Z[c][4] is not None] + [len(A)]
        for x, y in zip(N, N[1:]):
            R_ = [A[j][1][c][1] for j in range(x, min(y, x + 24))]
            if sum(1 for u, w in zip(R_, R_[1:]) if u > 0 and w > 0 and abs(math.log2(w / u)) > 0.2) >= 3:
                arp.add((c, A[x][0]))
    platzt = [False] * pool  # was the voice used at all?
    platz = [None] * pool  # (channel, number of the layer, instrument) that a free voice plays at the moment
    akt = dict.fromkeys(range(M["kan"]), 0.0)
    hoch = dict.fromkeys(range(M["kan"]), 0.0)
    S = defaultdict(list)
    heb = [1] * M["kan"]
    seit = [0.0] * M["kan"]
    for t, Z in A:
        klang = {}
        for c, (i, r, v, p, neu) in enumerate(Z):
            l = a_ = 0
            d = None
            f = 0
            if i in ton and r > 0 and v > 0:
                P, h, sch, nutzen = ton[i]
                x = I[i]
                q = p
                if x["loop"] and q >= x["ls"] + x["ll"]:
                    q = x["ls"] + (q - x["ls"]) % x["ll"]
                    z = h[x["ls"] // 128 : (x["ls"] + x["ll"]) // 128 + 1]
                    e = sum(z) / max(1, len(z))
                else:
                    e = h[int(q) // 128] if q < len(x["pcm"]) else 0
                if i in form:
                    an, ab, sus, spitze, aus = form[i]
                    if neu is not None:
                        seit[c] = t
                    z = t - seit[c]
                    e_ = spitze * (0.5 + 0.5 * z / an if z < an else sus + (1 - sus) * math.exp(-(z - an) / ab))
                    e = e_ if q < aus else min(e_, e)
                if neu is not None:
                    heb[c] = 1
                    while r / P * heb[c] < 27.5 and heb[c] < 8:
                        heb[c] *= 2
                f = r / P * heb[c]
                while f > 5000:
                    f /= 2
                a_ = min(1, e * v / 64 / ref)
                if f > 27.5 and a_ > 0.002:
                    d = teiler(f)
                    klang[c] = (i, f, a_, neu)
            S[c].append([t, d, a_ if d else 0, neu is not None, i])
        # Free voices are given out at the start of a note only and stay with it until it ends: all layers or none.
        # A channel that had them before keeps them for the next note if it can use them.
        for j, x in enumerate(platz):
            if x and (x[0] not in klang or klang[x[0]][3] is not None or klang[x[0]][0] != x[2]):  # also a change of the instrument within a note
                vorher[j] = x[0]
                platz[j] = None
        neue = [(c, x[0], x[2]) for c, x in klang.items() if x[3] is not None and ton[x[0]][2] and (c, t) not in arp]
        for c, i, a_ in sorted(neue, key=lambda x: -ton[x[1]][3] * (0.3 + x[2]) * (1.4 if x[0] in vorher else 1)):
            n = len(ton[i][2])
            leer = sorted((j for j, x in enumerate(platz) if x is None), key=lambda j: vorher[j] != c)
            if len(leer) >= n and a_ > 0.05:
                for m, j in enumerate(leer[:n]):
                    platz[j] = (c, m, i)
                    platzt[j] = True
        teil = defaultdict(float)
        for x in platz:
            if x:
                teil[x[0]] += ton[klang[x[0]][0]][2][x[1]][1] ** 2
        for c in range(M["kan"]):
            z = S[c][-1]
            l = max(0, code(0.42 * z[2] / math.sqrt(1 + 0.75 * teil[c]))) if z[2] else 0
            z[2] = l
            akt[c] += l / 255
            if z[1] and l:
                hoch[c] += math.log2(UHR / z[1] / 110) * l / 255
        for j, x in enumerate(platz):
            if x:
                c, n, _ = x
                i, f, a_, neu = klang[c]
                fk, w = 2 ** (ton[i][2][n][0] / 12), ton[i][2][n][1]
                l = code(0.42 * a_ * w / math.sqrt(1 + 0.75 * teil[c])) if f * fk < 6000 else 0
                S["x", j].append((t, teiler(f * fk) if l else None, l, neu is not None, i))
            else:
                S["x", j].append((t, None, 0, False, None))
    kan = sorted((c for c in range(M["kan"]) if akt[c] > 0), key=lambda c: -akt[c])
    seite = {c: pan(c) for c in kan}
    if len(kan) > nv:
        kan, fort = stimmen_teilen(S, kan, nv, akt, hoch, seite, [(t, M["folge"][q]) for t, (q, r) in pos if r == 0] or [(0.0, 0)])
        if fort[0] or fort[1]:
            st.info.append("%d von %d Toenen weggelassen, davon %d Echos; %d gekuerzt" % (fort[0], fort[3], fort[2], fort[1]))
    stimmen = kan + [("x", j) for j in range(pool) if platzt[j]]
    for v, c in enumerate(stimmen):
        ld = ll = None
        for t, d, l, neu, i in S[c]:
            if l and (neu or not ll):
                st.anschlag.append((t, v, f"{i}+" if isinstance(c, tuple) and c[0] == "x" else i))
            if M["art"] != "MOD" and ld and d and not neu and abs(d / ld - 1) < 0.008:
                d = ld  # vibrato and slides of less than 14 cents need much memory and are hardly heard
            if d and d != ld and l:
                st.ton.append((t, v, d))
                ld = d
            if l != ll:
                st.laut.append((t, v, l, neu or (ll or 0) == 0))
                ll = l
        st.laut.append((ende, v, 0, True))
    if kan:
        # with fewer cards the additional chord tones are the first ones to be left out
        o_ = rangfolge(
            st,
            [akt[c] * (0.5 + max(0, hoch[c] / max(akt[c], 1e-9))) for c in kan]
            + [-1 - n for _, n in stimmen[len(kan) :]],
        )
        stimmen = [stimmen[i] for i in o_]
        st.stereo = seiten_verteilen(st, [seite.get(c, 0.5) for c in stimmen])
    st.quellen = {i: I[i]["name"].strip() for i in sorted(ton)}
    st.raster = [t for t, _ in pos]
    st.ende = ende + 0.1
    g64 = []
    g32 = []
    g16 = []
    for t, (q, r) in pos:
        if r == 0 or not g64:
            g64.append(t)
        if r % 32 == 0:
            g32.append(t)
        if r % 16 == 0:
            g16.append(t)
    st.teile = [[0] + [x - 0.004 for x in g if x > 0.01] for g in (g64, g32, g16)]
    st.info.insert(0, "Instrumente: " + ", ".join(art))
    st.info.insert(0, f"{M['kan']} Kanaele, {len(roh)} Samples uebernommen, {len(stimmen)} Rechteckstimmen")
    st.zusatz = sum(platzt)  # voices that play extra waves
    st.dicht = M["art"] != "MOD"
    if getattr(st, "gestimmt", None):
        st.info.append("Instrumente aneinander angepasst (Cent): " + ", ".join(st.gestimmt))
    if form:
        st.info.append("Huellkurve mit betontem Anschlag: Instrument " + ", ".join(map(str, sorted(form))))
    return st


# ---------------- ALF songs (Document 5, section 6) ----------------
def aus_alf(d, name, o):
    import alf
    import alfdrums

    d = alf.repair(d)
    i = alf.analyse(d)
    D = {} if o.ohne_samples else alfdrums.find_drums(d, i)
    i["card"] = "mc16"
    st = Stueck(sauber(name)[:30], o.karten)
    st.text = [zeile(x)[:40] for x in i["titles"]] if "titles" in i else []
    maxs = min(o.bis, o.von + 400)
    n = i["n"]
    tick = None
    schl = []
    lv = [None] * n
    w = [0.0] * n
    hh = [0.0] * n
    k = 0
    poss = [1] * n
    dts = 0
    for k, (dt, P, new) in enumerate(alf.play(d, i, maxsec=maxs)):
        dts += dt
    tick = dts / (k + 1)
    t = 0.05  # even time grid, so that repeats stay equal
    k0 = math.ceil(o.von / tick)
    if k0 >= k:
        raise Fehler("der Ausschnitt beginnt hinter dem Ende")
    for k, (dt, P, new) in enumerate(alf.play(d, i, maxsec=maxs)):
        if k < k0:
            for j, p in enumerate(P):
                if D.get((k, j)) or j in new:
                    p.trommel = bool(D.get((k, j)))
            continue
        if k == k0:
            new = range(n)  # tones that already sound
        t = 0.05 + (k - k0) * tick
        for j, p in enumerate(P):
            hit = D.get((k, j))
            if hit:
                if hit[1] > 0:
                    schl.append((t, abs(hit[0]), hit[1] / 127))
                p.trommel = True
            elif j in new:
                p.trommel = False
                st.ton.append((t, j, max(1, p.div)))
                st.anschlag.append((t, j, j + 1))
                poss[j] = p.pos
            v = 0 if getattr(p, "trommel", False) or p.noise else max(0, min(255, p.cur >> 8))
            if v != lv[j]:
                st.laut.append((t, j, v, j in new))
                lv[j] = v
            if v:
                w[j] += PEGEL[v]
                hh[j] += PEGEL[v] * math.log2(UHR / max(1, p.div) / 110)
    if schl:
        trommeln(st, schl)
    st.ende = t + 0.3
    akt = [j for j in range(n) if w[j] > 0][:]
    akt = sorted(akt, key=lambda j: -w[j])[: stimmen_frei(st)]
    um = {j: q for q, j in enumerate(akt)}
    if len(akt) < sum(x > 0 for x in w):
        st.info.append(f"{sum(x>0 for x in w)-len(akt)} leise Parts entfallen zugunsten der Samples")
    st.ton = [(a, um[v], x) for a, v, x in st.ton if v in um]
    st.laut = [(a, um[v], x, y) for a, v, x, y in st.laut if v in um]
    st.anschlag = [(a, um[v], x) for a, v, x in st.anschlag if v in um]
    st.quellen = {j + 1: f"PART {j + 1}" for j in um}
    if akt:
        o_ = rangfolge(st, [w[j] * (0.6 + max(0, hh[j] / w[j]) / 3) for j in akt])
        akt = [akt[q] for q in o_]
        st.stereo = seiten_verteilen(st, [{0: 0.15, 1: 0.5, 2: 0.85}.get(poss[j], 0.5) for j in akt])
    q = next((int(x.split("(")[1][:-1]) for x in i["listing"] if " QUARTER " in x), 48)
    st.raster = [z for a in range(int((st.ende + k0 * tick) / tick * 4 / q) + 1) for z in [0.05 + tick * (q * a / 4 - k0)] if z >= 0]
    st.teile = [
        [0]
        + [
            z
            for a in range(1, int((st.ende + k0 * tick) / (tick * q * g)) + 1)
            for z in [0.05 + tick * (q * g * a - k0) - 0.004]
            if z > 0.1
        ]
        for g in (3, 4, 8, 16, 32)
        if tick * q * g > 0.4
    ] + [[0]]
    return st


# ---------------- Audio preview ----------------
def klang(ton, sp, stereo, spuren, n):
    """Calculated sound as array (n, 2) with 2 * RATE values per second. ton: for each voice [(place, 0, volume) or (place, 1,
    divisor)], sp: for each track [(place, content of the sample file)]; places count values, in order"""
    import numpy as np

    fs = RATE * 2
    y = np.zeros((n, 2))
    pan = {"L": (1, 0.25), "M": (0.7, 0.7), "R": (0.25, 1)}
    P = np.array(PEGEL) / PEGEL[255]
    for v, E in enumerate(ton):
        f_ = np.zeros(n)
        a = np.zeros(n)
        d = l = 0
        for (t, k, x), nx in zip(E, [e[0] for e in E[1:]] + [n]):
            if k:
                d = x
            else:
                l = x
            f_[t:nx] = UHR / d if d else 0
            a[t:nx] = P[l]
        ph = np.cumsum(f_ / fs) % 1
        z = np.where(ph < 0.5, 1.0, -1.0) * a
        z[f_ > fs / 2] = 0
        for c in (0, 1):
            y[:, c] += z * pan[stereo[v]][c]
    for j, E in enumerate(sp):
        for (t, datei), nx in zip(E, [e[0] for e in E[1:]] + [n]):
            b = np.frombuffer(mw.sample_lesen(datei), np.uint8)
            z = np.repeat(P[b] * np.where(b & 1, -1, 1), 2)[: max(0, min(nx, n) - t)]
            for c in (0, 1):
                y[t : t + len(z), c] += z * pan[spuren[j]][c]
    return y


def wav(f, samples, pfad):
    import numpy as np

    s = mw.song_lesen(f)
    A = list(mw.ablauf(s))
    ton = [[] for _ in s["stereo"]]
    sp = [[] for _ in s["spuren"]]
    for t, p, v, p2, v2 in A:
        if p & 128:
            ton[p & 15].append((t * 2, 0, v))
        elif p == 0x40:
            ton[p2 & 15].append((t * 2, 1, v | v2 << 8))
        elif p in (16, 18, 20):
            sp[(p - 16) // 2].append((t * 2 + 128, samples[s["samples"][v]]))
    y = klang(ton, sp, s["stereo"], s["spuren"], int(A[-1][0] * 2) + 4000)
    y *= 30000 / max(1e-9, np.abs(y).max())
    mw.schreibe_wav(pfad, 2, RATE * 2, y.astype("<i2").tobytes())


# ---------------- Command line ----------------
def mache(f, o, zusatz=4):
    """Make a piece with f(). zusatz: at most so many free voices play extra waves"""
    o.zusatz = 0 if o.einfach else zusatz
    st = f()
    if o.oktave:  # all square-wave voices, within the range of the card
        st.ton = [(t, v, max(356, min(63600, round(d / 2**o.oktave)))) for t, v, d in st.ton]
    if o.titel:
        st.titel = sauber(o.titel)[:30]
    if o.text is not None:
        st.text = [zeile(x)[:40] for x in o.text.split("|")][:4]
    return st


def baue(f, o):
    """Make a piece with f() and fit it into the memory of o.system: (Stueck, result of packe)"""

    def bau(zusatz=4):
        st = mache(f, o, zusatz)
        return st, packe(st, o.system)

    st, p = bau()
    # extra waves must not shorten the song, nor make the fades coarser than 55 ms: then use fewer of them
    passt = lambda st, p: p[3] > st.ende - 0.5 and p[1] < 0.056
    if st.zusatz and not o.voller and not passt(st, p):
        ganz = st.zusatz
        st0, p0 = bau(0)
        wahl = None
        if p0[3] > st0.ende - 0.5:  # a song that is too long anyway needs the memory for its length
            for n in range(ganz - 1, 0, -1):
                st2, p2 = bau(n)
                if st2.zusatz and passt(st2, p2):
                    wahl = st2, p2
                    st2.info.append(f"{st2.zusatz} von {ganz} Zusatzstimmen, sonst waere der Song kuerzer")
                    break
        if not wahl and (p0[3] > p[3] + 0.5 or p0[1] * 1.5 < p[1]):
            wahl = st0, p0
            st0.info.append("ohne Zusatzwellen, sonst waere der Song kuerzer")
        st, p = wahl or (st, p)
    return st, p


def lies_argumente(a=None):
    """Options of the command line, also used by the editor (vme.py)"""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    zl = lambda s: {int(x) for x in s.split(",") if x}
    p.add_argument("quelle", nargs="+")
    p.add_argument("-o", "--ordner", default=".")
    p.add_argument("--disk")
    p.add_argument("--in-ordner", default="")
    p.add_argument("--alf", action="store_true")
    p.add_argument("--wav", action="store_true")
    p.add_argument("--song")
    p.add_argument("--titel")
    p.add_argument("--text")
    p.add_argument("--samples", type=zl, default=set())
    p.add_argument("--toene", type=zl, default=set())
    p.add_argument("--ohne-samples", action="store_true")
    p.add_argument("--sekunden", type=float)
    p.add_argument("--von", type=float, default=0)
    p.add_argument("--bis", type=float)
    p.add_argument("--oktave", type=int, default=0, choices=range(-3, 4))
    p.add_argument("--einfach", "--einzeltoene", action="store_true")
    p.add_argument("--voller", "--akkorde", action="store_true")
    p.add_argument("--ohne-instrumente", type=zl, default=set())
    p.add_argument("--ohne-kanaele", type=zl, default=set())
    p.add_argument("--ziel", type=zl, default={64})
    p.add_argument("--karten", type=int, default=3, choices=(1, 2, 3))
    p.add_argument("--getrennt", action="store_true")
    p.add_argument("--huelle", default="auto", choices=("auto", "sample", "adsr"))
    o = p.parse_args(a)
    if not o.ziel or o.ziel - set(mw.SYSTEME):
        p.error("--ziel: 48, 64 oder 128")
    o.system = 64
    o.von = max(0, o.von)
    o.bis = min(o.bis or 1e9, o.von + (o.sekunden or 1e9))
    if o.bis <= o.von:
        p.error("--bis muss hinter --von liegen")
    return o


def main():
    o = lies_argumente()
    fehler = 0
    jobs = []
    for q in o.quelle:
        e = os.path.splitext(q)[1].lower()
        nm = os.path.splitext(os.path.basename(q))[0]
        try:
            if e in (".mid", ".midi") and o.alf:
                import midi2alf

                T = [zeile(x) for x in o.text.split("|")] if o.text is not None else text_midi(midi2alf.read_midi(q)[1], nm)
                x = midi2alf.convert(q, "mc16", titles=(T + [""] * 4)[:4] if any(T) else None, von=o.von, bis=o.bis, ohne=o.ohne_kanaele, parts=3 * o.karten)
                [print("   " + z) for z in x[3]]
                if any(T):
                    print("   Text: " + "|".join(T[:4]))
                jobs.append((nm, None, x[0]))
            elif e in (".mid", ".midi"):
                jobs.append((nm, lambda q=q: aus_midi(q, o), None))
            elif tracker.ist_modul(os.path.basename(q)):
                jobs.append((nm, lambda q=q: aus_mod(q, o), None))
            elif e in (".alf", ".dsk", ".do", ".po"):
                import alf

                L = [(nm, open(q, "rb").read())] if e == ".alf" else list(alf.songs(q))
                if o.song:
                    L = [x for x in L if o.song.lower() in x[0].lower()]
                if e != ".alf" and not o.song and not o.alf and len(L) > 1:
                    print(f"{q}: {len(L)} Songs, bitte mit --song auswaehlen:", ", ".join(x[0] for x in L))
                    fehler = 1
                    continue
                jobs += [(n, lambda n=n, d=d: aus_alf(d, n, o), d) for n, d in L]
            else:
                print(f"Unbekannter Dateityp: {q}")
                fehler = 1
        except (OSError, Fehler) as x:
            print(f"Fehler bei {q}: {x}")
            fehler = 1
    os.makedirs(o.ordner, exist_ok=True)
    D = None
    if o.disk:
        try:
            D = mw.oeffne(open(o.disk, "rb").read())
        except (OSError, Fehler) as x:
            sys.exit(f"Fehler: {o.disk}: {x}")
    if o.in_ordner:
        if not hasattr(D, "player"):
            sys.exit("Fehler: --in-ordner geht nur mit einer ProDOS-Diskette")
        D.neuer_ordner(o.in_ordner)
        D.ordner = D.finde(o.in_ordner).eintrag.pfad
    if D is not None and not o.getrennt and not mw.kann_gepackt(D):
        print("Aelterer Player auf der Diskette: Songs und Samples werden als einzelne Dateien geschrieben")
        o.getrennt = True
    # classic ALF songs run on every computer, the others exist once for each memory size
    jobs = [(*j, z) for j in jobs for z in ([64] if o.alf else sorted(o.ziel))]
    for nm, f, roh, o.system in jobs:
        try:
            if o.alf and roh is not None:
                n = "M:" + sauber(o.titel or nm)[:21]
                if len(roh) > 0x9400:
                    raise Fehler(f"{len(roh)} Bytes: zu gross fuer den Player (hoechstens 37 KB)")
                open(os.path.join(o.ordner, mw.dateiname(n[2:]) + ".alf"), "wb").write(roh)
                if D is not None:
                    D.alf(n, roh)
                print(f"{n}: {len(roh)} Bytes")
                continue
            st, p = baue(f, o)
            (F, so, hs, lc), r, stufe, ende = p
            name = sauber(o.titel or st.titel or nm)[:21].strip()
            alle, _, vor = mw.SYSTEME[o.system]
            print(
                f"{vor}{name}: {ende:.0f} s, {len(st.stereo)} Stimmen ({st.stereo}), {len(st.spuren)} Sample-Spuren, {len(F)} Bytes, Speicher {so+hs+lc} von {alle} Seiten, Raster {r*1000:.0f} ms"
            )
            [print("   " + x) for x in st.info]
            if any(st.text):
                print("   Text: " + "|".join(st.text))
            pf = os.path.join(o.ordner, mw.dateiname(name) + ("" if o.system == 64 else f".{o.system}K"))
            open(pf + ".song.bin", "wb").write(F)
            for n, b in st.daten.items():
                open(os.path.join(o.ordner, mw.dateiname(f"SAMPLE {n}") + ".bin"), "wb").write(b)
            if o.wav:
                wav(F, st.daten, pf + ".wav")
            if D is not None:
                alt = bytes(D.d)
                try:
                    if o.getrennt:
                        D.schreibe(vor + name, F, schritt=mw.SCHRITT)
                        for n, b in st.daten.items():
                            D.schreibe("SAMPLE " + n, b, schritt=mw.SCHRITT)
                    else:
                        g = mw.packe_datei(F, st.daten)
                        D.schreibe(vor + name, g, schritt=mw.SCHRITT_GEPACKT)
                        print(f"   komprimiert mit Samples: {len(g)} Bytes")
                except Fehler:
                    D.d[:] = alt
                    raise
        except (Fehler, OSError, AssertionError) as x:
            print(f"Fehler bei {nm}: {x}")
            fehler = 1
    if D is not None:
        open(o.disk, "wb").write(D.abbild())
        print(f"{o.disk}: {mw.frei_text(D)}")
        mw.hinweis(D)
    return fehler


if __name__ == "__main__":
    sys.exit(main())
