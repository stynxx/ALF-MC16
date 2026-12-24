"""Create DOS 3.3 disk images: 35 tracks, 16 sectors, directory on track 17.
The boot tracks 0-2 can be taken from an existing image; without one the disk is a data disk.
Used by diskette.py; see Document 5 ("5 Converters and Tools.pdf"), section 10.
"""

import struct


class Disk:
    def __init__(s, boot=None):
        s.d = bytearray(143360)
        s.used = {(17, k) for k in range(16)} | {(t, k) for t in range(3) for k in range(16)}
        s.ents = []
        if boot:
            s.d[: 3 * 4096] = boot[: 3 * 4096]

    def alloc(s):
        for t in list(range(18, 35)) + list(range(16, 2, -1)):
            for k in range(15, -1, -1):
                if (t, k) not in s.used:
                    s.used.add((t, k))
                    return t, k
        raise ValueError("Diskette voll")

    def add(s, name, typ, body):
        ns = (len(body) + 255) // 256
        nl = max(1, (ns + 121) // 122)
        L = [s.alloc() for _ in range(nl)]
        S = [s.alloc() for _ in range(ns)]
        at = lambda t, k: (t * 16 + k) * 256
        for i, (t, k) in enumerate(L):
            o = at(t, k)
            if i + 1 < nl:
                s.d[o + 1], s.d[o + 2] = L[i + 1]
            s.d[o + 5 : o + 7] = struct.pack("<H", i * 122)
            for j, (a, b) in enumerate(S[i * 122 : i * 122 + 122]):
                s.d[o + 12 + 2 * j], s.d[o + 13 + 2 * j] = a, b
        for i, (t, k) in enumerate(S):
            s.d[at(t, k) : at(t, k) + 256] = body[256 * i : 256 * i + 256].ljust(256, b"\0")
        s.ents.append((L[0], typ, name.upper(), ns + nl))

    def basic(s, name, tok):
        s.add(name, 2, struct.pack("<H", len(tok)) + tok)

    def binary(s, name, adr, data):
        s.add(name, 4, struct.pack("<HH", adr, len(data)) + data)

    def image(s):
        d = bytearray(s.d)
        at = lambda t, k: (t * 16 + k) * 256
        for i in range(15):
            o = at(17, 15 - i)
            if i < 14:
                d[o + 1], d[o + 2] = 17, 14 - i
            for j, ((t, k), typ, name, n) in enumerate(s.ents[i * 7 : i * 7 + 7]):
                e = o + 11 + 35 * j
                d[e : e + 3] = bytes([t, k, typ])
                d[e + 3 : e + 33] = bytes(ord(c) | 128 for c in name.ljust(30)[:30])
                d[e + 33 : e + 35] = struct.pack("<H", n)
        v = at(17, 0)
        d[v : v + 256] = bytes(256)
        d[v + 1 : v + 4] = bytes([17, 15, 3])
        d[v + 6] = 254
        d[v + 0x27] = 122
        d[v + 0x30] = 18
        d[v + 0x31] = 1
        d[v + 0x34 : v + 0x38] = bytes([35, 16, 0, 1])
        for t in range(35):
            b = sum(1 << k for k in range(16) if (t, k) not in s.used)
            d[v + 0x38 + 4 * t : v + 0x3A + 4 * t] = bytes([b >> 8, b & 255])
        return bytes(d)

    def free(s):
        return 560 - len(s.used)
