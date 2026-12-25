# (2026) VMM - Vintage Micro Music
"""Creates the demo songs of the player disk in the format MC16SONG3. Needs only Python 3.

  SONG STERNENFLUG (MOD)   original piece from modsong.py: 6 voices, 3 sample tracks, repeated sections
  SONG DREI SAMPLES        "three samples": drums, bass and piano chords on the three DACs of ONE card
  TEST SAMPLES             bass drum, snare, hi-hat; played by the card test (key T)

Documentation: "2 MC16 Song and Sample Format.pdf", section 4 (song files);
               "4 MP8 Manual and Internals.pdf", sections 2 and 5
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "PC Tools")
sys.path[:0] = [HERE, TOOLS]
import mc16werkzeug as mw
import modsong

# short names used in the event lists -> sample files
FILES = {"kick": "BASSDRUM", "snare": "SNARE", "hat": "HIHAT"}
FILES.update({f"b{i}": "BASS " + c for i, c in enumerate("AFCG")})
FILES.update({f"s{i}": "SYNTH " + c for i, c in enumerate(("AM", "F", "C", "G"))})
FILES.update({f"k{i}": "KLAVIER " + c for i, c in enumerate(("AM", "F", "C", "G"))})  # Klavier = piano
ORDER = "kick snare b0 b1 b2 b3 hat s0 s1 s2 s3 k0 k1 k2 k3".split()


def sample(name):
    """Content of a sample file, from the drum kit of the converter or from this folder."""
    for folder in (os.path.join(TOOLS, "Samples"), os.path.join(HERE, "Samples")):
        path = os.path.join(folder, name + ".bin")
        if os.path.exists(path):
            return open(path, "rb").read()
    raise FileNotFoundError(name)


def make(title, stereo, tracks, events, seconds, sections, single=False):
    """events: (seconds, 'SPIELE' (play) | 'TON' (tone) | 'LAUT' (volume), track or voice, value)"""
    names = sorted({e[3] for e in events if e[1] == "SPIELE"}, key=ORDER.index)
    ev = [(t, a, k, names.index(w) if a == "SPIELE" else w) for t, a, k, w in events]
    return mw.song_datei(title, stereo, tracks, [FILES[n] for n in names], ev, sections, seconds, single)


def sternenflug():
    fs = 1e6  # modsong counts in microseconds here
    raw, seconds = modsong.stueck(fs)
    ev = []
    for q, kind, a, b in raw:
        if kind == 0:  # modsong places samples 74 units early for older players; undo that
            ev.append(((q + 74) / fs, "SPIELE", a[1], b))
        elif kind == 1:
            ev.append((q / fs, "TON", a - 16, b[0] | b[1] << 8))
        else:
            ev.append((q / fs, "LAUT", a, b))
    # one section per bar, so that repeated bars are stored once (Document 2, "Sections and repeats")
    sections = [0.1 + modsong.TICK * 96 * i - 0.003 for i in range(1, len(modsong.TAKTE) + 1)]
    return make("STERNENFLUG", "MLRRLM", "MLR", ev, seconds, sections)


def drei_samples():
    rate = mw.RATE
    step = 60 / 126 / 2  # eighth notes at 126 BPM
    at = lambda n: (max(0, round((0.15 + n * step) * rate) - 74) + 74) / rate
    bars = [None, None, 0, 1, 2, 3, 0, 1, 2, 3, 0]  # chord per bar: two bars of drums, then Am F C G
    ev = []
    for t, chord in enumerate(bars):
        z = t * 8
        if t == len(bars) - 1:
            ev += [(at(z), "SPIELE", 0, "kick"), (at(z), "SPIELE", 1, "b0"), (at(z), "SPIELE", 2, "k0")]
            break
        for i, name in enumerate("kick hat snare hat kick kick snare hat".split()):
            ev.append((at(z + i), "SPIELE", 0, name))
        c = chord if chord is not None else 0
        if t >= 1:
            ev += [(at(z + i), "SPIELE", 1, f"b{c}") for i in (0, 1, 3, 4, 5, 7)]
        if t >= 2:
            ev += [(at(z + i), "SPIELE", 2, f"k{c}") for i in (0, 3, 6)]
    return make("DREI SAMPLES", "", "LMR", ev, (len(bars) - 1) * 8 * step + 0.8, [], True)


def test():
    ev = [(0.1 + 0.35 * i, "SPIELE", 0, n) for i, n in enumerate(("kick", "snare", "hat"))]
    return make("TEST", "", "M", ev, 1.4, [], True)


def all_files():
    """{name on the disk: content} with all songs and the samples they need"""
    files = {
        "SONG STERNENFLUG (MOD)": sternenflug(),
        "SONG DREI SAMPLES": drei_samples(),
        "TEST SAMPLES": test(),
    }
    needed = {n for f in files.values() for n in mw.song_lesen(f)["samples"]}
    needed |= {"BASSDRUM+HIHAT", "SNARE+HIHAT"}  # ready-made mixtures for fewer cards (Document 4, section 5)
    for n in sorted(needed):
        files["SAMPLE " + n] = sample(n)
    return files


if __name__ == "__main__":
    for name, content in all_files().items():
        print(f"{len(content):6d} bytes  {name}")
