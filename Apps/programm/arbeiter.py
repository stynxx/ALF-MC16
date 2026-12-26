# (2026) VMM - Vintage Micro Music
"""Runs the unchanged converters in a process of their own: main.py --worker COMMAND LOG ...

konv   LOG FOLDER ARGUMENTS...   mc16konv.py with these arguments, output to FOLDER, with audio preview
song   LOG SONG.bin FOLDER WAV   preview of a song file; samples as FOLDER/SAMPLE name.bin
alf    LOG SONG.alf WAV          preview of an ALF song
sample LOG SAMPLE.bin WAV        preview of a sample
ton    LOG WAV                   play a file (Windows only)
vme      LOG OUT.vme FILE NAMES OPTIONS...    import for the VMM Editor; NAMES: the 16 groups of General MIDI;
                                      option --genau: envelopes not smoothed
passt    LOG SONG.vme 64 OUT.json       does the song fit into the memory?
export   LOG SONG.vme FOLDER 48,64 1    songs for MP8 for these computers; 1 = compressed, 0 = samples in files of their own
original LOG FILE WAV            the music file itself, before the conversion
"""
import contextlib
import glob
import os
import sys
import types

HIER = os.path.dirname(os.path.realpath(__file__))
# the tools: inside the app; next to the program (download as ZIP file); in the repository in the folder "PC Tools"
WERKZEUGE = getattr(sys, "_MEIPASS", None) or next(
    (p for p in (os.path.join(HIER, "tools"), os.path.join(HIER, "..", "..", "PC Tools")) if os.path.isdir(p)), HIER
)
if WERKZEUGE not in sys.path:
    sys.path.insert(0, WERKZEUGE)


def _scipy_ersatz():
    """alf.audio() needs only resample_poly(x, 1, 4) from scipy; this small filter saves the large package"""
    import numpy as np

    def resample_poly(x, auf, ab):
        assert auf == 1
        n = 10 * ab
        k = np.arange(-n, n + 1)
        h = np.sinc(k / ab) * np.kaiser(2 * n + 1, 5.0)
        h /= h.sum()
        return np.convolve(x, h, "same")[::ab].astype(np.float32) if len(x) > 2 * n else x[::ab]

    s, g = types.ModuleType("scipy"), types.ModuleType("scipy.signal")
    g.resample_poly = resample_poly
    s.signal = g
    sys.modules.update({"scipy": s, "scipy.signal": g})


def alf_wav(roh, ziel):
    import alf

    _scipy_ersatz()
    d = alf.repair(roh)
    i = alf.analyse(d)
    i["card"] = "mc16"
    alf.audio(ziel, d, i)


def _lies(p):
    with open(p, "rb") as f:
        return f.read()


def lauf(a):
    if a[0] == "konv":
        import mc16konv

        sys.argv = ["mc16konv.py", *a[2:], "-o", a[1], "--wav"]
        r = mc16konv.main()
        for f in glob.glob(os.path.join(glob.escape(a[1]), "*.alf")):
            alf_wav(_lies(f), f[:-4] + ".wav")
        return r
    if a[0] == "song":
        import mc16konv
        import mc16werkzeug as mw

        f = _lies(a[1])
        mc16konv.wav(f, {n: _lies(os.path.join(a[2], mw.dateiname(f"SAMPLE {n}") + ".bin")) for n in mw.song_lesen(f)["samples"]}, a[3])
    elif a[0] == "alf":
        alf_wav(_lies(a[1]), a[2])
    elif a[0] == "sample":
        import mc16werkzeug as mw

        mw.sample_wav(_lies(a[1]), a[2])
    elif a[0] == "ton":
        import winsound

        winsound.PlaySound(a[1], winsound.SND_FILENAME)
    elif a[0] == "vme":
        import vme

        namen = {}
        if a[2].lower().endswith((".mid", ".midi")):  # names of the tracks, or the kind of instrument in the language of the window
            import original

            namen = {k: n or a[3].split(",")[p // 8] for k, (n, p) in original.kanaele(a[2]).items()}
        vme.Song.importiere([x for x in (a[2], *a[4:]) if x != "--genau"], namen, "--genau" in a).sichere(a[1])
    elif a[0] == "passt":
        import json

        import vme

        with open(a[3], "w") as f:
            json.dump(vme.Song.lies(a[1]).packe(int(a[2]))[2], f)
    elif a[0] == "export":
        import json

        import vme

        print("EXPORT " + json.dumps(vme.Song.lies(a[1]).exportiere(a[2], [int(x) for x in a[3].split(",")], a[4] == "1")))
    elif a[0] == "original":
        import original

        if a[1].lower().endswith(".alf"):
            alf_wav(_lies(a[1]), a[2])
        elif a[1].lower().endswith((".mid", ".midi")):
            original.midi(a[1], a[2])
        else:
            original.mod(a[1], a[2])
    return 0


def main(a):
    """a: command, log file, arguments"""
    with open(a[1], "w", encoding="utf-8") as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        try:
            return lauf([a[0], *a[2:]]) or 0
        except SystemExit as x:
            print(x.code if isinstance(x.code, str) else f"Fehler: {x.code}")
            return 1
        except Exception as x:  # shown to the user as the result of this file
            print(f"Fehler: {x or type(x).__name__}")
            return 1


if __name__ == "__main__":  # without a finished app: python arbeiter.py --worker COMMAND LOG ...
    sys.exit(main(sys.argv[2:]))
