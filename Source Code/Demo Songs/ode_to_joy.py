"""Creates example files with the theme of "Ode to Joy" (L. v. Beethoven, public domain; own arrangement).

  ode_to_joy_midi()   MIDI file: melody, second voice, chords, bass, drums on channel 10
  ode_example()       the ALF song of 295 bytes that is explained byte by byte in Document 1, section 9

Documentation: "1 ALF Music File Format.pdf", section 9; "5 Converters and Tools.pdf", section 4
"""

import struct

NOTE = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}


def key(name):
    return NOTE[name[:-1]] + 12 * (int(name[-1]) + 1)


# ---------------- MIDI ----------------
Q = 240  # ticks per quarter note
END1 = "E5 1.5 D5 .5 D5 2"
END2 = "D5 1.5 C5 .5 C5 2"
LINE = "E5 1 E5 1 F5 1 G5 1 G5 1 F5 1 E5 1 D5 1 C5 1 C5 1 D5 1 E5 1 "
MIDDLE = "D5 1 D5 1 E5 1 C5 1 D5 1 E5 .5 F5 .5 E5 1 C5 1 D5 1 E5 .5 F5 .5 E5 1 D5 1 C5 1 D5 1 G4 2 "
MELODY = LINE + END1 + " " + LINE + END2 + " " + MIDDLE + LINE + END2
CHORDS = "C G C G C G C C G G G G C G C C".split()  # one chord per bar
TONES = {"C": ("C4", "E4", "G4"), "G": ("B3", "D4", "G4")}
ROOT = {"C": ("C3", "G2"), "G": ("G2", "D3")}


def third_below(m):
    """Diatonic third (C major) below a MIDI key"""
    scale = [0, 2, 4, 5, 7, 9, 11]
    o, k = divmod(m, 12)
    i = scale.index(k) - 2
    return 12 * (o - (i < 0)) + scale[i % 7]


def ode_to_joy_midi():
    tracks = [[] for _ in range(5)]  # (tick, key, velocity, length)
    bars = len(CHORDS)
    for verse in range(2):
        t0 = verse * bars * 4 * Q
        t = t0
        w = MELODY.split()
        for name, length in zip(w[::2], w[1::2]):
            d = int(float(length) * Q)
            tracks[0].append((t, key(name), 108, d - 12))
            if verse:
                tracks[1].append((t, third_below(key(name)), 80, d - 12))
            t += d
        assert t == t0 + bars * 4 * Q
        for b, c in enumerate(CHORDS):
            z = t0 + b * 4 * Q
            for beat in (1, 3) if not verse else (0.5, 1.5, 2.5, 3.5):
                for n in TONES[c][:2]:
                    tracks[2].append((z + int(beat * Q), key(n), 66, Q // 2))
            for beat, n in ((0, 0), (2, 1)):
                tracks[3].append((z + beat * Q, key(ROOT[c][n]), 100, 2 * Q - 30))
            drum = lambda beat, k, v: tracks[4].append((z + int(beat * Q), k, v, 60))
            for beat in range(4):
                drum(beat, 36 if beat % 2 == 0 else 38, 112)  # bass drum, snare
                drum(beat + 0.5, 42, 80)  # closed hi-hat
            if b % 8 == 7:  # short fill with toms at the end of every second line
                for i, k in enumerate((50, 47, 45, 41)):
                    drum(3 + i / 4, k, 100)
            if b % 8 == 0:
                drum(0, 49, 90)  # cymbal
    end = 2 * bars * 4 * Q
    for tr, ks in ((0, ("C5",)), (1, ("G4",)), (2, ("C4", "E4")), (3, ("C2",))):
        tracks[tr] += [(end, key(n), 100, 3 * Q) for n in ks]
    tracks[4] += [(end, 36, 115, 60), (end, 49, 100, 60)]

    def vlq(v):
        b = [v & 127]
        while v > 127:
            v >>= 7
            b.append(v & 127 | 128)
        return bytes(reversed(b))

    def chunk(events):
        out = b""
        last = 0
        for t, _, m in sorted(events, key=lambda e: (e[0], e[1])):
            out += vlq(t - last) + m
            last = t
        out += b"\0\xff\x2f\0"
        return b"MTrk" + struct.pack(">I", len(out)) + out

    title = b"ODE TO JOY"
    meta = [
        (0, 0, b"\xff\x03" + vlq(len(title)) + title),
        (0, 0, b"\xff\x51\x03" + (60000000 // 132).to_bytes(3, "big")),
        (0, 0, bytes([255, 0x58, 4, 4, 2, 24, 8])),
    ]
    out = [chunk(meta)]
    # channel, program, pan: clarinet, clarinet, piano, plucked bass, drums
    for tr, (ch, prog, pan) in zip(tracks, ((0, 71, 64), (1, 71, 100), (2, 0, 25), (3, 32, 64), (9, 0, 64))):
        ev = [(0, 0, bytes([0xC0 | ch, prog])), (0, 0, bytes([0xB0 | ch, 10, pan]))]
        for t, k, v, d in tr:
            ev += [(t, 2, bytes([0x90 | ch, k, v])), (t + d, 1, bytes([0x80 | ch, k, 0]))]
        out.append(chunk(ev))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(out), Q) + b"".join(out)


# ---------------- ALF example of Document 1 ----------------
def ode_example():
    cmd = lambda c, v=0: bytes([c, v & 255, v >> 8])
    pitch = lambda midi: 2 * (midi - 21)
    parts = 2
    melody = [(64, 240), (64, 240), (65, 240), (67, 240), (67, 240), (65, 240), (64, 240), (62, 240)]
    bass = [(48, 960), (43, 960)]

    def head(channel, stereo, volume):
        return (
            cmd(0xC8, channel | stereo << 8)  # CHANNEL
            + cmd(0xFC)  # KEY
            + bytes([0xFD, 4, 4])  # TIME 4/4
            + cmd(0xFB, 240)  # QUARTER
            + cmd(0xC1, 30)  # GAP
            + bytes([0xC2, 0, 254])  # TRANSPOSE 0, mask 254
            + cmd(0xC3, 65535)  # ATTACK
            + cmd(0xC4, 120)  # DECAY
            + cmd(0xC5, volume)  # VOLUME
            + cmd(0xC6, 30000)  # SUSTAIN
            + cmd(0xC7, 1500)  # RELEASE
        )

    fill = 3 - 2 * parts % 3
    sub = 1 + 2 * parts + fill  # address of the subroutine = its first reserved byte
    block = b"\xfe" * (fill + 2 * parts) + b"".join(cmd(pitch(m), d) for m, d in melody) + cmd(0xCA, sub)
    p0 = head(0x20, 0x00, 55000) + cmd(0xC9, sub) * 2 + cmd(0xC0, 240) + cmd(0xCB)
    p1 = (
        head(0x21, 0x11, 40000) + b"".join(cmd(pitch(m), d) for m, d in bass * 2) + cmd(0xC0, 240) + cmd(0xFF)
    )
    a0 = 1 + 2 * parts + len(block)
    title = "ODE TO JOY (EXCERPT)".ljust(40) + "L. V. BEETHOVEN".ljust(120)
    return (
        bytes([parts])
        + struct.pack("<HH", a0, a0 + len(p0))
        + block
        + p0
        + p1
        + bytes([190])  # initial speed
        + bytes(ord(c) | 0x80 for c in title)
    )
