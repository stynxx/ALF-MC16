# (2026) VMM - Vintage Micro Music
"""Creates sternenflug.mod, a small original module with 4 channels. It uses arpeggio, vibrato, portamento,
volume slides, a pattern break and a speed change, and serves as example and test for the converter
mc16konv.py (Document 5, "5 Converters and Tools.pdf", section 5).
"""

import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "PC Tools")
sys.path[:0] = [HERE, TOOLS]
import mc16werkzeug as mw
from theory import key

PER = [
    856,
    808,
    762,
    720,
    678,
    640,
    604,
    570,
    538,
    508,
    480,
    453,
    428,
    404,
    381,
    360,
    339,
    320,
    302,
    285,
    269,
    254,
    240,
    226,
    214,
    202,
    190,
    180,
    170,
    160,
    151,
    143,
    135,
    127,
    120,
    113,
]


# Melody of "Sternenflug", one line per bar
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


def pcm(name, ziel=16574 / 2):  # player sample to 8 bits at C-2 (8287 Hz)
    b = mw.sample_lesen(open(os.path.join(TOOLS, "Samples", name + ".bin"), "rb").read())
    x = [mw.PEGEL[v] * (-1 if v & 1 else 1) / mw.PEGEL[255] for v in b]
    q = mw.RATE / 8287
    return bytes(int(max(-1, min(1, x[int(i * q)])) * 120) & 255 for i in range(int(len(x) / q)))[:9998]


def saege(n, k=1):
    return bytes(int(100 * (1 - 2 * (i * k % n) / n)) & 255 for i in range(n))


def puls(n, w):
    return bytes((90 if i < w else -90) & 255 for i in range(n))


def dekay(n, l):
    return bytes(int(100 * (1 if i % n < n // 2 else -1) * math.exp(-3 * i / l)) & 255 for i in range(l))


INS = [
    ("bassdrum", pcm("BASSDRUM"), 0, 0, 64),
    ("snare", pcm("SNARE"), 0, 0, 60),
    ("hihat", pcm("HIHAT"), 0, 0, 40),
    ("saegebass", saege(64), 0, 64, 56),
    ("puls-arpeggio", puls(32, 8), 0, 32, 34),
    ("melodie", puls(32, 16), 0, 32, 44),
    ("zupf", dekay(32, 6400), 0, 0, 50),
]


def z(i=0, n=None, e=0, x=0):
    p = 0 if n is None else PER[n]
    return bytes([(i & 0xF0) | p >> 8, p & 255, (i & 15) << 4 | e, x])


def bau():
    pat = []
    for nr, (akk, mel) in enumerate(
        (
            ("AFCG", MA[:4]),
            ("AFCG", MA[4:]),
            ("FGAA", MB[:4]),
            ("FGCG", MB[4:]),
        )
    ):
        P = b""
        for r in range(64):
            c = akk[r // 16]
            i = r % 16
            g = {"A": 9, "F": 5, "C": 0, "G": 7}[c]
            arp = {"A": 0x37, "F": 0x47, "C": 0x47, "G": 0x47}[c]
            k1 = (
                z(1, 12)
                if i in (0, 8)
                else (
                    z(2, 12)
                    if i in (4, 12)
                    else z(3, 12) if i % 2 == 0 else z(0, None, 15, 6) if r == 1 else z()
                )
            )
            k2 = z(4, g + (12 if i % 4 == 2 else 0)) if i % 2 == 0 else z(0, None, 10, 4)
            k3 = z(5, g + 12, 0, arp) if i == 0 else z(0, None, 0, arp)
            w = mel[r // 16].split()[i]
            m = key(w) - 60 if w != "-" else None
            k4 = (
                z(
                    7 if nr == 1 else 6,
                    m - 0 if m is None or m < 36 else m - 12,
                    3 if nr == 2 and i == 4 else 0,
                    0x20 if nr == 2 and i == 4 else 0,
                )
                if m is not None
                else z(0, None, 4, 0x64) if i % 4 == 3 else z(0, None, 12, 30) if i == 15 else z()
            )
            if nr == 3 and r == 63:
                k4 = z(0, None, 13, 0)
            P += k1 + k2 + k3 + k4
        pat.append(P)
    folge = [0, 1, 0, 2, 3, 0, 1, 2, 3, 0]
    d = b"sternenflug".ljust(20, b"\0")
    for i in range(31):
        n, p, ls, ll, v = INS[i] if i < len(INS) else ("", b"", 0, 0, 0)
        p = p + b"\0" * (len(p) % 2)
        d += n.encode().ljust(22, b"\0") + struct.pack(">HBBHH", len(p) // 2, 0, v, ls // 2, max(1, ll // 2))
    d += bytes([len(folge), 127]) + bytes(folge).ljust(128, b"\0") + b"M.K." + b"".join(pat)
    for n, p, *_ in INS:
        d += p + b"\0" * (len(p) % 2)
    return d


if __name__ == "__main__":
    open("sternenflug.mod", "wb").write(bau())
