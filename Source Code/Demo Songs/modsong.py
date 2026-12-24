"""STERNENFLUG ("star flight"): an original piece in the style of an Amiga MOD.
125 BPM, 6 ticks per row, 50 ticks per second, 16 rows per bar.

stueck() returns raw events, synth() the four chord samples. demo_songs.py turns both into files.
Format of the result: Document 2 ("2 MC16 Song and Sample Format.pdf"), section 4.
"""

TICK = 0.02
UHR = 1782000
N = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}
midi = lambda s: N[s[:-1]] + 12 * (int(s[-1]) + 1)
teiler = lambda m: round(UHR / (440 * 2 ** ((m - 69) / 12)))
AKK = dict(A=("A3", "C4", "E4"), F=("A3", "C4", "F4"), C=("G3", "C4", "E4"), G=("G3", "B3", "D4"))
GRUND = dict(A=45, F=41, C=48, G=43)
MA = [
    "A4 - - C5 - - E5 - D5 - C5 - D5 - E5 -",
    "C5 - - A4 - - F4 - A4 - C5 - D5 - C5 -",
    "E5 - - G5 - - E5 - D5 - C5 - D5 - E5 -",
    "D5 - - - B4 - D5 - G5 - - - F5 - D5 -",
    "E5 - - A5 - - G5 - E5 - D5 - C5 - D5 -",
    "C5 - - F5 - - E5 - C5 - A4 - C5 - D5 -",
    "E5 - C5 - G4 - C5 - E5 - G5 - E5 - C5 -",
    "D5 - - B4 - - G4 - B4 - D5 - G5 - - -",
]
MB = [
    "A5 - - - G5 - F5 - E5 - F5 - G5 - A5 -",
    "B5 - - - A5 - G5 - D5 - - - G5 - - -",
    "C6 - - B5 - - A5 - E5 - - - A5 - B5 -",
    "C6 - B5 - A5 - G5 - E5 - D5 - C5 - - -",
    "A4 - C5 - F5 - - - E5 - D5 - C5 - - -",
    "B4 - D5 - G5 - - - F5 - E5 - D5 - - -",
    "E5 - - - G5 - - - C6 - - - G5 - - -",
    "D5 - - - G5 - - - B5 - A5 - G5 - - -",
]
MC = [
    "E5 - - - - - - - C5 - - - - - - -",
    "F5 - - - - - - - A4 - - - C5 - - -",
    "G5 - - - - - - - E5 - - - - - - -",
    "D5 - - - - - G5 - - - - - B4 - D5 -",
]
# (chord, melody, layers): d drums, b bass, s synth chords, a arpeggio, h second voice, r snare roll, f soft hi-hats
A8 = [(c, m, "dbsah" + ("r" if i == 7 else "")) for i, (c, m) in enumerate(zip("AFCGAFCG", MA))]
B8 = [(c, m, "dbsah" + ("r" if i in (3, 7) else "")) for i, (c, m) in enumerate(zip("FGAAFGCG", MB))]
C4 = [
    (c, m, "a" + ("sb" if i > 1 else "") + ("r" if i == 3 else "") + "f")
    for i, (c, m) in enumerate(zip("AFCG", MC))
]
TAKTE = (
    [("A", None, "af"), ("F", None, "af"), ("C", None, "afsb"), ("G", None, "afsbr")]
    + A8
    + B8
    + C4
    + A8
    + B8
    + A8
)
LEITER = [0, 2, 4, 5, 7, 9, 11]


def terz(m):  # a diatonic third lower (C major / A minor)
    o, k = divmod(m, 12)
    i = LEITER.index(k) - 2
    return 12 * (o + (i < 0)) - 12 * (i < 0) * 2 + LEITER[i % 7]


def stueck(fs):
    ev = []
    tick = lambda z, t=0: round((0.1 + (z * 6 + t) * TICK) * fs)

    def ton(z, t, v, m):
        d = teiler(m)
        ev.append((tick(z, t), 1, 16 + v, (d & 255, d >> 8)))

    stand = {}

    def laut(z, t, v, l):
        if stand.get(v) != l:
            ev.append((tick(z, t), 2, v, l))
            stand[v] = l

    def smp(z, spur, nm):
        ev.append((max(0, tick(z) - 74), 0, ("T", spur), nm))

    lautev = []
    L = lambda z, t, v, l: lautev.append((z * 6 + t, v, l))
    mel = []
    for ta, (c, m, teile) in enumerate(TAKTE):
        z0 = ta * 16
        ak = [midi(x) for x in AKK[c]]
        if m:
            w = m.split()
            i = 0
            while i < 16:
                j = i + 1
                while j < 16 and w[j] == "-":
                    j += 1
                mel.append((z0 + i, j - i, midi(w[i]), "h" in teile))
                i = j
        for i in range(16):
            if "d" in teile:
                if "r" in teile and i >= 12:
                    smp(z0 + i, 0, "snare")
                elif i in (0, 8) or (i == 10 and ta % 2):
                    smp(z0 + i, 0, "kick")
                elif i in (4, 12):
                    smp(z0 + i, 0, "snare")
                elif i % 2 == 0:
                    smp(z0 + i, 0, "hat")
            elif "f" in teile:
                if "r" in teile and i >= 8 and (i % 2 == 0 or i >= 12):
                    smp(z0 + i, 0, "snare")
                elif i % 4 == 2:
                    smp(z0 + i, 0, "hat")
            if "b" in teile and i in (0, 3, 6, 8, 11, 14):
                smp(z0 + i, 1, "b" + str("AFCG".index(c)))
            if "s" in teile and i in (3, 6, 10, 14):
                smp(z0 + i, 2, "s" + str("AFCG".index(c)))
        # Arpeggios: two voices, each with a new tone every 2 ticks, offset by one tick (together 50 tones per second)
        ar = [ak[0] + 12, ak[1] + 12, ak[2] + 12, ak[1] + 12]
        br = [ak[2] + 24, ak[1] + 24, ak[0] + 24]
        for k in range(48):
            ton(z0, 2 * k, 1, ar[k % 4] if ta > 1 else ar[k % 3])
            if ta >= 2:
                ton(z0, 2 * k + 1, 3, br[k % 3])
        for i in range(0, 16, 4):
            a = (168 if m else 186) - (0 if i % 8 == 0 else 8)
            L(z0 + i, 0, 1, a - 4)
            if ta >= 2:
                L(z0 + i, 1, 3, a - 20)
        # square-wave bass: root note in octaves
        if "b" in teile:
            for i in range(0, 16, 2):
                ton(z0 + i, 0, 5, GRUND[c] - (0 if i % 4 else 12) + 12)
                L(z0 + i, 0, 5, 176)
                L(z0 + i + 1, 2, 5, 128)
        else:
            ton(z0, 0, 5, GRUND[c])
            L(z0, 0, 5, 150)
    # melody with vibrato, thirds and echo (3 rows later, softer)
    for z, n, m, h in mel:
        ton(z, 0, 0, m)
        L(z, 0, 0, 214)
        L(z, 4, 0, 202)
        if n > 4:
            for k, x in enumerate(range(12, n * 6 - 3, 4)):
                ton(z, x, 0, m + (0.22, 0, -0.22, 0)[k % 4])
        L(z + n - 1, 4, 0, 180)
        if h:
            ton(z, 0, 2, terz(m))
            L(z, 0, 2, 186)
            L(z + n - 1, 4, 2, 160)
        else:
            L(z, 0, 2, 0)
        ton(z + 3, 0, 4, m)
        L(z + 3, 0, 4, 166)
        L(z + 3 + n - 1, 4, 4, 140)
    ende = len(TAKTE) * 16  # final chord on all channels
    lautev = [e for e in lautev if e[0] < ende * 6]
    ev = [e for e in ev if e[0] < tick(ende) - 80]
    for v, m in enumerate((81, 64, 72, 76, 69, 45)):
        ton(ende, 0, v, m)
        [
            L(ende, k * 10, v, max(0, l - k * 18))
            for k in range(12)
            for l in ((214, 190, 196, 184, 180, 190)[v],)
        ]
    for v in range(6):
        L(ende, 120, v, 0)
    smp(ende, 0, "kick")
    smp(ende, 1, "b0")
    smp(ende, 2, "s0")
    last = {}
    for t, v, l in sorted(lautev, key=lambda e: e[0]):
        last[t, v] = l
    for (t, v), l in sorted(last.items()):
        laut(0, t, v, l)
    return ev, 0.1 + ende * 6 * TICK + 2.6


def synth(c, sr=44100, laenge=0.128):
    """Synth chord: detuned sawtooth waves with falling brightness, like a sampled tracker chord"""
    import numpy as np

    t = np.arange(int(laenge * sr)) / sr
    y = np.zeros(len(t))
    for x in [midi(x) for x in AKK[c]] + [midi(AKK[c][0]) + 12]:
        for d in (-0.09, 0.09):
            f = 440 * 2 ** ((x + d - 69) / 12)
            for h in range(1, int(6000 / f) + 1):
                y += np.sin(2 * np.pi * f * h * t + h * d * 9) / h * np.exp(-t * (3 + h * 1.6))
    y *= np.minimum(1, t * 600) * np.minimum(1, (laenge - t) * 25)
    return y / np.abs(y).max() * 0.92
