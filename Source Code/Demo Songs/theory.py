# (2026) VMM - Vintage Micro Music
"""Notes and scales for the demo songs"""

NOTE = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}
SCALE = [0, 2, 4, 5, 7, 9, 11]


def key(name):
    """MIDI key of a note name such as "F#4" """
    return NOTE[name[:-1]] + 12 * (int(name[-1]) + 1)


def third_below(m):
    """Diatonic third (C major / A minor) below a MIDI key"""
    o, k = divmod(m, 12)
    i = SCALE.index(k) - 2
    return 12 * (o - (i < 0)) + SCALE[i % 7]
