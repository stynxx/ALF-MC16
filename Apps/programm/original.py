# (2026) VMM - Vintage Micro Music
"""Plays the music file itself, before the conversion, to compare it with the result.

MOD, S3M, XM, MED: the samples of the module, mixed like on the Amiga or the PC.
MIDI: a small synthesizer with sounds for the 16 groups of General MIDI and for the drums. A MIDI file contains
      only the notes, so every program plays it with its own sounds.
Time 0 is the same as for the options --von and --bis of mc16konv.py."""
import math

import numpy as np

import arbeiter  # noqa: F401 - sets the path to the tools
import tracker
from mc16werkzeug import schreibe_wav
from midifile import frequenz

R = 44100


def schreibe(x, ziel):
    """x: array (values, 2)"""
    s = np.abs(x).max() or 1
    schreibe_wav(ziel, 2, R, (x * (30000 / s)).astype("<i2").tobytes())


def mod(pfad, ziel, maxs=3600):
    schreibe(mische_mod(pfad, maxs), ziel)


def mische_mod(pfad, maxs=3600):
    """The module as array (values, 2) with R values per second"""
    with open(pfad, "rb") as f:
        M = tracker.lies(f.read())
    I = []
    for i in M["ins"]:
        p = np.array(i["pcm"] if i and i["pcm"] else [0], np.float32)
        I.append((np.append(p, 0), bool(i and i["loop"] and i["ll"] > 2), i["ls"] if i else 0, i["ll"] if i else 0))
    teile = []
    ende = 0.0
    q0 = 0
    alt = None

    def rechne(z, bis):
        """mix all channels up to the time bis"""
        nonlocal q0
        n = round(bis * R) - q0
        q0 += n
        y = np.zeros((n, 2), np.float32)
        a = np.arange(n, dtype=np.float64)
        for i, pos, rate, v, pan in z:
            if not (i and v and rate > 0) or i >= len(I):
                continue
            p, loop, ls, ll = I[i]
            q = pos + a * (rate / R)
            if loop:
                q = np.where(q >= ls + ll, ls + (q - ls) % ll, q)
            k = np.minimum(q.astype(np.int64), len(p) - 2) if len(p) > 1 else np.zeros(n, np.int64)
            g = q - k
            w = np.where(q < len(p) - 1, p[k] * (1 - g) + p[np.minimum(k + 1, len(p) - 1)] * g, 0) * v
            l = 1 - pan
            y[:, 0] += w * l
            y[:, 1] += w * (1 - l)
        teile.append(y)

    for t, K, _ in tracker.spiele(M, maxs):
        if alt:
            rechne(alt, t)
        alt = [(k.get("w") or k["i"], k["pos"], k["rate"], k["av"], k.get("pan", p)) for k, p in zip(K, M["pan"])]
        ende = t
    if alt:
        rechne(alt, ende + 0.02)
    return np.concatenate(teile) if teile else np.zeros((R, 2))


# Groups of General MIDI: loudness of the partials; attack, fall (time constant, 0 = none), level held, release (seconds)
KLANG = [
    ([1, 0.5, 0.25, 0.15, 0.08, 0.04], 0.003, 0.7, 0, 0.12),  # piano
    ([1, 0, 0.3, 0.1, 0, 0.05], 0.002, 0.5, 0, 0.2),  # chromatic percussion
    ([1, 0.7, 0.5, 0.4, 0, 0.3, 0, 0.2], 0.01, 0, 1, 0.05),  # organ
    ([1, 0.6, 0.4, 0.25, 0.15, 0.1], 0.003, 0.5, 0, 0.08),  # guitar
    ([1, 0.6, 0.3, 0.15, 0.05], 0.004, 0.8, 0.2, 0.06),  # bass
    ([1, 0.5, 0.33, 0.25, 0.2, 0.16, 0.14], 0.06, 0, 1, 0.12),  # strings
    ([1, 0.5, 0.33, 0.25, 0.2, 0.16], 0.05, 0, 1, 0.15),  # ensemble
    ([1, 0.8, 0.7, 0.5, 0.35, 0.25, 0.15], 0.03, 0.4, 0.7, 0.06),  # brass
    ([1, 0.2, 0.6, 0.15, 0.4, 0.1, 0.2], 0.02, 0, 1, 0.05),  # reed
    ([1, 0.15, 0.08], 0.04, 0, 1, 0.06),  # pipe
    ([1, 0.5, 0.33, 0.25, 0.2, 0.17, 0.14, 0.12], 0.005, 0.8, 0.6, 0.06),  # synth lead
    ([1, 0.4, 0.3, 0.15, 0.1], 0.12, 0, 1, 0.3),  # synth pad
    ([1, 0.4, 0.3, 0.2, 0.1, 0.1], 0.05, 1.5, 0.4, 0.3),  # effects
    ([1, 0.6, 0.5, 0.3, 0.2, 0.1], 0.003, 0.4, 0, 0.1),  # ethnic
    ([1, 0.1, 0.4, 0.1, 0.2], 0.002, 0.25, 0, 0.1),  # percussive
    ([1, 0.5, 0.5, 0.5, 0.5], 0.02, 1, 0.5, 0.2),  # sound effects
]
TAFEL = 2048


def midi(pfad, ziel, maxs=3600):
    import midi2alf as m

    div, ev = m.read_midi(pfad)
    notes, _, _, spq, sig, _ = m.notes_from(div, ev)
    if not notes:
        raise ValueError("keine Noten")
    e = min(notes, key=lambda n: n["ts"])  # time 0: the bar of the first note
    z0 = e["start"] - e["ts"] % (div * 4 * sig[0] // sig[1]) / div * spq
    ende = min(maxs, max(n["end"] for n in notes) - z0 + 1.5)
    x = np.zeros((int(ende * R) + 1, 2), np.float32)
    phase = np.arange(TAFEL) * (2 * math.pi / TAFEL)
    tafeln = {}
    zufall = np.random.default_rng(1)
    rausch = zufall.uniform(-1, 1, 3 * R).astype(np.float32)
    hell = np.diff(rausch, prepend=0)
    trommeln = {}

    def trommel(k):
        if k not in trommeln:
            def ton(f0, f1, tau, n):
                a = np.arange(int(n * R)) / R
                return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-a / 0.03)) / R) * np.exp(-a / tau)

            def ger(q, tau, n):
                a = np.arange(int(n * R)) / R
                return q[: len(a)] * np.exp(-a / tau)

            if k in (35, 36):
                y = 1.3 * ton(150, 48, 0.12, 0.4)
            elif k in (38, 40, 37, 39):
                y = 0.5 * ger(rausch, 0.09, 0.35)
                y[: int(0.15 * R)] += 0.5 * ton(220, 170, 0.05, 0.15)
            elif k in (42, 44):
                y = 0.35 * ger(hell, 0.03, 0.12)
            elif k == 46:
                y = 0.35 * ger(hell, 0.18, 0.6)
            elif k in (41, 43, 45, 47, 48, 50):
                f = 70 * 2 ** ((k - 41) / 9)
                y = ton(1.6 * f, f, 0.18, 0.5)
            elif k in (49, 51, 52, 53, 55, 57, 59):
                y = 0.3 * ger(hell, 0.6 if k in (49, 52, 55, 57) else 0.3, 1.8)
            else:
                y = 0.35 * ger(hell, 0.05, 0.2) + 0.2 * ton(900, 700, 0.04, 0.2)
            trommeln[k] = y.astype(np.float32)
        return trommeln[k]

    for n in notes:
        a = int((n["start"] - z0) * R)
        if a >= len(x) or a < 0:
            continue
        amp = math.sqrt(max(0, n["amp"]))
        if n["ch"] == 9:
            y = trommel(n["key"]) * (0.5 * amp)
        else:
            g = min(15, n["prog"] // 8)
            ob, an, fall, halt, aus = KLANG[g]
            f = frequenz(n["key"] + n["bend"])
            z = max(1, min(len(ob), int(12000 / f)))
            if (g, z) not in tafeln:
                w = sum(o * np.sin((i + 1) * phase) for i, o in enumerate(ob[:z]))
                tafeln[g, z] = (w / np.abs(w).max()).astype(np.float32)
            d = max(0.03, n["end"] - n["start"])
            t = np.arange(int((d + 4 * aus) * R)) / R
            h = np.minimum(1, t / an)
            if fall:
                h = h * (halt + (1 - halt) * np.exp(-t / fall))
            h = h * np.where(t > d, np.exp(-(t - d) / aus), 1)
            y = tafeln[g, z][(t * (f * TAFEL)).astype(np.int64) % TAFEL] * (h * 0.22 * amp).astype(np.float32)
        y = y[: len(x) - a]
        p = n["pan"] / 127
        x[a : a + len(y), 0] += y * math.sqrt(1 - p)
        x[a : a + len(y), 1] += y * math.sqrt(p)
    schreibe(np.tanh(x / max(0.5, np.percentile(np.abs(x[::50]), 99.5)) * 0.9), ziel)


def kanaele(pfad):
    """Channels (1-16) of a MIDI file with their names: {channel: (name of the track, General MIDI program)}"""
    import midi2alf as m

    div, ev = m.read_midi(pfad)
    spur, prog, von = {}, {}, {}
    for _, _, tr, st, a, b in ev:
        if st == 0xFF:
            if a == 3 and tr not in spur:
                spur[tr] = bytes(b).decode("latin-1").strip()
        elif st & 0xF0 == 0xC0:
            prog.setdefault(st & 15, a)
        elif st & 0xF0 == 0x90 and b:
            von.setdefault(st & 15, tr)
    mehr = {}
    for t in von.values():
        mehr[t] = mehr.get(t, 0) + 1
    return {c + 1: (spur.get(t, "") if mehr[t] == 1 else "", prog.get(c, 0)) for c, t in sorted(von.items())}
