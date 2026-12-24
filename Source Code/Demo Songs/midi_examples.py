"""Creates small MIDI files with traditional tunes (public domain; arrangements made for this project).

They are short enough to be converted on the Apple II in about a minute.

  JINGLE BELLS     J. Pierpont, 1857              melody, second voice, chords, bass, drums
  SILENT NIGHT     F. X. Gruber, 1818             melody, second voice, broken chords, bass
  FRERE JACQUES    French, 18th century           canon for three voices, bass
  ODE TO JOY       L. v. Beethoven, 1824          melody, second voice, chords, bass, drums

Documentation: "5 Converters and Tools.pdf", section 10
"""

import struct
from ode_to_joy import Q, key, third_below

DRUM = {"b": 36, "s": 38, "h": 42, "j": 54}  # bass drum, snare, closed hi-hat, tambourine
CHORD = {
    "C": ("C3", "C4 E4 G4"),
    "F": ("F2", "C4 F4 A4"),
    "G": ("G2", "B3 D4 G4"),
    "D": ("D3", "C4 D4 F#4"),
    "-": None,
}


def notes(text):
    """ "E5 1 R 2 ..." (note, quarters) -> [(tick, key, ticks)], length"""
    t = 0
    out = []
    w = text.split()
    assert len(w) % 2 == 0
    for n, d in zip(w[::2], w[1::2]):
        d = int(float(d) * Q)
        if n != "R":
            out.append((t, key(n), d))
        t += d
    return out, t


def midi(title, bpm, beats, tracks):
    """tracks: [(channel, program, pan, velocity, [(tick, key, ticks)])]; format 1, running status"""

    def vlq(v):
        b = [v & 127]
        while v > 127:
            v >>= 7
            b.append(v & 127 | 128)
        return bytes(reversed(b))

    def chunk(ev):
        out = b""
        last = 0
        status = None
        for t, _, m in sorted(ev, key=lambda e: e[:2]):
            out += vlq(t - last)
            last = t
            out += m[1:] if m[0] == status else m
            status = m[0] if m[0] < 0xF0 else None
        out += b"\0\xff\x2f\0"
        return b"MTrk" + struct.pack(">I", len(out)) + out

    n = title.encode()
    out = [
        chunk(
            [
                (0, 0, b"\xff\x03" + vlq(len(n)) + n),
                (0, 1, b"\xff\x51\x03" + (60000000 // bpm).to_bytes(3, "big")),
                (0, 2, bytes([255, 0x58, 4, beats, 2, 24, 8])),
            ]
        )
    ]
    for ch, prog, pan, vel, nn in tracks:
        ev = [(0, 0, bytes([0xC0 | ch, prog])), (0, 0, bytes([0xB0 | ch, 10, pan]))]
        for t, k, d in nn:
            gap = 0 if ch == 9 else min(12, d // 8)
            ev += [(t, 2, bytes([0x90 | ch, k, vel])), (t + d - gap, 1, bytes([0x90 | ch, k, 0]))]
        out.append(chunk(ev))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(out), Q) + b"".join(out)


def drums(pattern, bars, beats):
    """pattern: one bar in eighth notes, e.g. "bh h sh h" (words = eighths, letters = drums, . = rest)"""
    w = pattern.split()
    return [
        (int((b * beats + i / 2) * Q), DRUM[c], 60)
        for b in range(bars)
        for i, x in enumerate(w)
        for c in x
        if c != "."
    ]


def jingle_bells():
    m = "E5 1 E5 1 E5 2 E5 1 E5 1 E5 2 E5 1 G5 1 C5 1.5 D5 .5 E5 4 F5 1 F5 1 F5 1.5 F5 .5 F5 1 E5 1 E5 1 E5 .5 E5 .5 "
    mel, end = notes(m + "E5 1 D5 1 D5 1 E5 1 D5 2 G5 2 " + m + "G5 1 G5 1 F5 1 D5 1 C5 4")
    bars = "C C C C F C D G C C C C F C G C".split()
    assert end == len(bars) * 4 * Q
    ch = [
        (int((4 * b + x) * Q), key(n), Q // 2)
        for b, c in enumerate(bars)
        for x in (1, 3)
        for n in CHORD[c][1].split()[:2]
    ]
    ba = [((4 * b + x) * Q, key(CHORD[c][0]), 2 * Q) for b, c in enumerate(bars) for x in (0, 2)]
    low = [(t, third_below(k), d) for t, k, d in mel]
    dr = drums("bj j sj j bj j sj j", len(bars), 4)
    return midi(
        "JINGLE BELLS",
        184,
        4,
        [
            (0, 71, 64, 110, mel),
            (1, 71, 100, 78, low),
            (2, 0, 28, 66, ch),
            (3, 32, 64, 100, ba),
            (9, 0, 64, 96, dr),
        ],
    )


def silent_night():
    a = "G4 1.5 A4 .5 G4 1 E4 3 "
    c = "A4 2 A4 1 C5 1.5 B4 .5 A4 1 G4 1.5 A4 .5 G4 1 E4 3 "
    mel, end = notes(
        a
        + a
        + "D5 2 D5 1 B4 3 C5 2 C5 1 G4 3 "
        + c
        + c
        + "D5 2 D5 1 F5 1.5 D5 .5 B4 1 C5 3 E5 3 C5 1.5 G4 .5 E4 1 G4 1.5 F4 .5 D4 1 C4 3 C4 3"
    )
    mel = [(t, k + 12, d) for t, k, d in mel]
    bars = "C C C C G G C C F F C C F F C C G G C C C G C C".split()
    assert end == len(bars) * 3 * Q
    low = [(t, third_below(k), d) for t, k, d in mel]
    arp = [
        ((3 * b + i) * Q, key(n), Q) for b, c in enumerate(bars) for i, n in enumerate(CHORD[c][1].split())
    ]
    ba = [(3 * b * Q, key(CHORD[c][0]), 3 * Q) for b, c in enumerate(bars)]
    return midi(
        "SILENT NIGHT",
        108,
        3,
        [(0, 73, 64, 108, mel), (1, 73, 100, 74, low), (2, 0, 28, 64, arp), (3, 32, 64, 92, ba)],
    )


def frere_jacques():
    x = "C5 1 D5 1 E5 1 C5 1 " * 2 + "E5 1 F5 1 G5 2 " * 2
    x += "G5 .5 A5 .5 G5 .5 F5 .5 E5 1 C5 1 " * 2 + "C5 1 G4 1 C5 2 " * 2
    one, n = notes(x)
    voice = lambda start, times, shift: [
        (t + start * 8 * Q + r * n, k + shift, d) for r in range(times) for t, k, d in one
    ]
    total = 2 * n + 16 * Q
    ba = [(b * 2 * Q, key("C3" if b % 2 == 0 else "G2"), 2 * Q) for b in range(total // (2 * Q))]
    return midi(
        "FRERE JACQUES",
        132,
        4,
        [
            (0, 71, 64, 104, voice(0, 2, 0)),
            (1, 73, 28, 96, voice(1, 2, 0)),
            (2, 0, 100, 100, voice(2, 2, -12)),
            (3, 32, 64, 84, ba),
        ],
    )


def ode_to_joy():
    """One verse, shorter than the example in ode_to_joy.py"""
    from ode_to_joy import CHORDS, MELODY

    mel, end = notes(MELODY)
    low = [(t, third_below(k), d) for t, k, d in mel]
    ch = [
        ((4 * b + x) * Q, key(n), Q // 2)
        for b, c in enumerate(CHORDS)
        for x in (1, 3)
        for n in CHORD[c][1].split()[:2]
    ]
    ba = [((4 * b + x) * Q, key(CHORD[c][0]), 2 * Q) for b, c in enumerate(CHORDS) for x in (0, 2)]
    dr = drums("bh h sh h bh h sh h", len(CHORDS), 4)
    return midi(
        "ODE TO JOY",
        132,
        4,
        [
            (0, 71, 64, 108, mel),
            (1, 71, 100, 76, low),
            (2, 0, 28, 64, ch),
            (3, 32, 64, 98, ba),
            (9, 0, 64, 96, dr),
        ],
    )


def all_files():
    return {
        "JINGLE BELLS": jingle_bells(),
        "SILENT NIGHT": silent_night(),
        "FRERE JACQUES": frere_jacques(),
        "ODE TO JOY": ode_to_joy(),
    }
