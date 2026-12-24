"""Compares the tracker simulation in mc16konv.py with libopenmpt (through ffmpeg).

    python3 compare_mod.py module1.mod module2.mod ...        needs numpy and an ffmpeg with libopenmpt

Prints both lengths and the similarity of the spectra in windows of 85 ms (1 = equal).
Documentation: "5 Converters and Tools.pdf", sections 5 and 11
"""

import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "PC Tools"))
import mc16konv as k


def ref(p):
    """Module played by libopenmpt"""
    return (
        np.frombuffer(
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-i", p, "-ar", "48000", "-ac", "2", "-f", "f32le", "-"],
                capture_output=True,
            ).stdout,
            np.float32,
        )
        .reshape(-1, 2)
        .astype(float)
    )


def eigen(p, maxs=400):
    """The same module played by our own simulation"""
    M = k.lies_mod(open(p, "rb").read())
    out = np.zeros((int(maxs * 48000) + 9999, 2))
    ph = [0.0] * M["kan"]
    T = [
        (t, [(q["i"], q["rate"], q["av"], q["pos"], q["neu"]) for q in K])
        for t, K, _ in k.spiele_mod(M, maxs)
    ]
    arr = [None] + [np.array(i["pcm"] + [0, 0], float) / 128 for i in M["ins"][1:]]
    for j, (t, Z) in enumerate(T):
        a = int(round(t * 48000))
        b = int(round(T[j + 1][0] * 48000)) if j + 1 < len(T) else a + 960
        for c, (i, r, v, p0, neu) in enumerate(Z):
            if not i or not r or not v:
                continue
            x = M["ins"][i]
            q = p0 + np.arange(b - a) * r / 48000
            if x["loop"]:
                e = x["ls"] + x["ll"]
                q = np.where(q >= e, x["ls"] + (q - x["ls"]) % x["ll"], q)
            m = q < len(x["pcm"])
            g = q[m].astype(int)
            out[a:b, 0 if c % 4 in (0, 3) else 1][m] += arr[i][g] * v / 64
    return out[:b], T


if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            r = ref(p)
            e, T = eigen(p)
        except Exception as x:
            print(p, "ERROR", repr(x))
            continue
        n = min(len(r), len(e))
        if n < 48000:
            print(p, "too short", len(r) / 48000, len(e) / 48000)
            continue
        # compare spectra in windows of 85 ms; mono, because libopenmpt uses a narrower panorama
        a = r[:n].sum(1)
        b = e[:n].sum(1)
        W = 4096
        S = lambda y: np.abs(np.fft.rfft(y[: n // W * W].reshape(-1, W) * np.hanning(W), axis=1))[:, 4:700]
        A, B = S(a), S(b)
        c = (A * B).sum(1) / np.sqrt((A**2).sum(1) * (B**2).sum(1) + 1e-9)
        l = (A**2).sum(1) > 1e-3 * (A**2).sum(1).max()
        print(
            "%-28s length reference %.1f own %.1f s, spectral similarity median %.3f, 10%% quantile %.3f, last quarter %.3f"
            % (
                p.split("/")[-1][:28],
                len(r) / 48000,
                len(e) / 48000,
                np.median(c[l]),
                np.quantile(c[l], 0.1),
                np.median(c[l][len(c[l]) * 3 // 4 :]),
            )
        )
