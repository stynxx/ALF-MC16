# (2026) VMM - Vintage Micro Music
"""Standard MIDI files: reading and writing events. The only place in this project that knows the file format.

What the events mean is decided by the programs: midi2alf.py (notes), alf.py (ALF to MIDI), diskette.py (smaller files
for the Apple II). Documentation: "5 Converters and Tools.pdf", section 4.
"""

import struct


def frequenz(key):
    """Frequency in Hz of a MIDI key; fractions are allowed (69 = A4 = 440 Hz)"""
    return 440 * 2 ** ((key - 69) / 12)


def vlq(v):
    """Number of variable length"""
    b = [v & 127]
    while v > 127:
        v >>= 7
        b.append(v & 127 | 128)
    return bytes(reversed(b))


def meta(typ, daten):
    return bytes([0xFF, typ]) + vlq(len(daten)) + daten


def track(ev, running=False):
    """ev: [(tick, order, message)] in any order; running: leave out repeated status bytes"""
    out = b""
    last = 0
    status = None
    for t, _, m in sorted(ev, key=lambda e: e[:2]):
        out += vlq(t - last) + (m[1:] if running and m[0] == status else m)
        status = m[0] if m[0] < 0xF0 else None
        last = t
    out += b"\0\xff\x2f\0"
    return b"MTrk" + struct.pack(">I", len(out)) + out


def datei(div, tracks, running=False):
    """MIDI file with div ticks per quarter: format 0 for one track, otherwise format 1"""
    return b"MThd" + struct.pack(">IHHH", 6, len(tracks) > 1, len(tracks), div) + b"".join(track(e, running) for e in tracks)


def lies(d):
    """(ticks per quarter, events in order of time); event: (tick, number, track, status, byte 1, byte 2),
    for meta events: status 0xFF, type, content"""
    assert d[:4] == b"MThd", "keine MIDI-Datei"
    hl, fmt, ntr, div = struct.unpack(">IHHH", d[4:14])
    pos = 8 + hl
    ev = []
    order = 0
    assert fmt < 2 and not div & 0x8000, "nur Format 0/1 mit Viertel-Teilung"
    for tr in range(ntr):
        i = pos + 8
        pos = end = i + struct.unpack(">I", d[pos + 4 : pos + 8])[0]
        t = 0
        status = 0

        def var():
            nonlocal i
            v = 0
            while True:
                b = d[i]
                i += 1
                v = v << 7 | b & 127
                if not b & 128:
                    return v

        while i < end:
            t += var()
            if d[i] & 128:
                status = d[i]
                i += 1
            if status == 0xFF:
                typ = d[i]
                i += 1
                n = var()
                ev.append((t, order, tr, 0xFF, typ, d[i : i + n]))
                i += n
            elif status in (0xF0, 0xF7):
                n = var()
                i += n
            else:
                k = 1 if status & 0xF0 in (0xC0, 0xD0) else 2
                ev.append((t, order, tr, status, d[i], d[i + 1] if k == 2 else 0))
                i += k
            order += 1
    ev.sort(key=lambda e: e[:2])
    return div, ev


def doppelt(noten):
    """Files in the old Microsoft double format contain the piece twice (channels 1-10 and 11-16).
    noten: (channel from 0, tick, key); result: {copy: original} if the upper channels have the same notes."""
    by = {}
    for c, t, k in noten:
        by.setdefault(c, set()).add((t, k))
    out = {}
    for c in range(10, 16):
        for o in range(10):
            if c in by and o in by and len(by[c]) >= 8 and len(by[c] & by[o]) >= 0.9 * len(by[c]):
                out[c] = o
                break
    return out
