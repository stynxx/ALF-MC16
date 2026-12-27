#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Renders the instrument samples at the sample rate of the player: the drum kit in ../../PC Tools/Samples, and single sounds for the
demo songs.

    python3 make_samples.py [TimGM6mb.sf2]          writes the drum kit

Needs numpy, pyfluidsynth, the library FluidSynth and the SoundFont TimGM6mb (Debian package timgm6mb-soundfont, GNU GPL version 2,
see ../../THIRD_PARTY.md). build_all.py does not run this program; it is only necessary if the sample rate or the sounds change.

Documentation: "2 MC16 Song and Sample Format.pdf", section 7 (sample values)"""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "PC Tools")
sys.path.insert(0, TOOLS)
import mc16konv as mk
import mc16werkzeug as mw

SF2 = "/usr/share/sounds/sf2/TimGM6mb.sf2"
FS = 44100
TROMMEL = 128  # bank of the drums
# name: (bank, program, keys, length in seconds, peak level, part that fades out, exponent of the fade)
KLAENGE = {
    "BASSDRUM": (TROMMEL, 0, [36], 0.160, 0.97, 0.5, 1.5),
    "SNARE": (TROMMEL, 0, [38], 0.170, 0.94, 0.5, 1.5),
    "KLATSCHEN": (TROMMEL, 0, [39], 0.130, 0.84, 0.5, 1.5),
    "HIHAT": (TROMMEL, 0, [42], 0.050, 0.56, 0.3, 1.5),
    "HIHAT OFFEN": (TROMMEL, 0, [46], 0.128, 0.50, 0.5, 1.5),
    "BECKEN": (TROMMEL, 0, [49], 0.255, 0.59, 0.5, 1.5),
    "TOM 1": (TROMMEL, 0, [50], 0.125, 0.89, 0.5, 1.5),
    "TOM 2": (TROMMEL, 0, [48], 0.125, 0.89, 0.5, 1.5),
    "TOM 3": (TROMMEL, 0, [45], 0.125, 0.91, 0.5, 1.5),
    "TOM 4": (TROMMEL, 0, [41], 0.125, 0.95, 0.5, 1.5),
    "KLAVIER AM": (0, 0, [57, 60, 64, 69], 0.219, 0.91, 0.3, 1),
    "KLAVIER F": (0, 0, [53, 57, 60, 65], 0.219, 0.91, 0.3, 1),
    "KLAVIER C": (0, 0, [48, 55, 60, 64], 0.219, 0.89, 0.3, 1),
    "KLAVIER G": (0, 0, [55, 59, 62, 67], 0.219, 0.91, 0.3, 1),
}
MISCHUNG = {"BASSDRUM+HIHAT": ("BASSDRUM", 0.86), "SNARE+HIHAT": ("SNARE", 0.89)}  # with the hi-hat at 0.33


def rendern(bank, programm, tasten, sekunden, sf2=SF2):
    """One stroke without reverb and chorus: values at the rate FS"""
    import fluidsynth

    s = fluidsynth.Synth(gain=0.5, samplerate=FS)
    s.setting("synth.reverb.active", 0)
    s.setting("synth.chorus.active", 0)
    kanal = 9 if bank == TROMMEL else 0
    s.program_select(kanal, s.sfload(sf2), bank, programm)
    for k in tasten:
        s.noteon(kanal, k, 120)
    y = s.get_samples(int((sekunden + 0.1) * FS)).reshape(-1, 2).astype(float).mean(1)
    s.delete()
    return y[int(np.flatnonzero(np.abs(y) > 0.01 * np.abs(y).max())[0]) :]


def auf_rate(y):
    """From the rate FS to the rate of the player, without image frequencies"""
    n = int(len(y) * mw.RATE / FS)
    S = np.fft.rfft(y)
    return np.fft.irfft(S[: n // 2 + 1], n)


def klang(name, sf2=SF2):
    """Sound as array, full level = 1"""
    bank, programm, tasten, sekunden, pegel, teil, hoch = KLAENGE[name]
    x = auf_rate(rendern(bank, programm, tasten, sekunden, sf2))[: round(sekunden * mw.RATE)]
    n = int(teil * len(x))
    x[-n:] *= (1 - np.arange(n) / n) ** hoch
    return x * pegel / np.abs(x).max()


def datei(x):
    """Sample file of the player"""
    return mw.sample_datei(mk.kodiere([float(y) * mw.PEGEL[255] for y in x], mw.PEGEL[255] * 0.97))


def alle(sf2=SF2):
    """{name: sample file} of the drum kit"""
    X = {n: klang(n, sf2) for n, w in KLAENGE.items() if w[0] == TROMMEL}
    for n, (a, g) in MISCHUNG.items():
        x = X[a][: round(0.128 * mw.RATE)] * g
        x[: len(X["HIHAT"])] += 0.33 * X["HIHAT"]
        w = len(x) // 3
        x[-w:] *= 1 - np.arange(w) / w
        X[n] = x
    return {n: datei(x) for n, x in X.items()}


if __name__ == "__main__":
    for n, b in alle(*sys.argv[1:2]).items():
        with open(os.path.join(TOOLS, "Samples", n + ".bin"), "wb") as f:
            f.write(b)
        print(f"{n:15} {len(b) - 16:5} values, {(len(b) - 16) / mw.RATE:.3f} s")
