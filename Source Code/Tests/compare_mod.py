# (2026) VMM - Vintage Micro Music
"""Compares the tracker simulation in mc16konv.py with libopenmpt (through ffmpeg).

    python3 compare_mod.py module1.mod module2.s3m ...        needs numpy and an ffmpeg with libopenmpt

Prints both lengths and the similarity of the spectra in windows of 85 ms (1 = equal).
Documentation: "5 Converters and Tools.pdf", sections 5 and 11
"""

import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Mac App", "programm"))
import original  # plays the simulation of the converter (tracker.py)

R = original.R


def ref(p):
    """Module played by libopenmpt"""
    return (
        np.frombuffer(
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-i", p, "-ar", str(R), "-ac", "2", "-f", "f32le", "-"],
                capture_output=True,
            ).stdout,
            np.float32,
        )
        .reshape(-1, 2)
        .astype(float)
    )


if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            r = ref(p)
            e = original.mische_mod(p, 400)
        except Exception as x:
            print(p, "ERROR", repr(x))
            continue
        n = min(len(r), len(e))
        if n < R:
            print(p, "too short", len(r) / R, len(e) / R)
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
                len(r) / R,
                len(e) / R,
                np.median(c[l]),
                np.quantile(c[l], 0.1),
                np.median(c[l][len(c[l]) * 3 // 4 :]),
            )
        )
