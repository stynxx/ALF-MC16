# (2026) VMM - Vintage Micro Music
"""Checks the finished app of VMM Disk Studio in the folder Apps on this computer (macOS, Windows, Linux).

    python3 check_app.py                 convert the example files with the app, compare the songs with those of
                                         PC Tools/mc16konv.py, and open the window for some seconds without a screen
    python3 check_app.py --pack FILE.zip pack the app

mc16konv.py runs in the environment that the build script has made (Apps/.umgebung)."""

import glob
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
APPS, NAME = os.path.join(ROOT, "Apps"), "VMM Disk Studio"
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
APP = os.path.join(APPS, NAME + (".app" if MAC else ""))
EXE = os.path.join(APP, *(("Contents", "MacOS") if MAC else ()), NAME + (".exe" if WIN else ""))
PYTHON = os.path.join(APPS, ".umgebung", *(("Scripts", "python.exe") if WIN else ("bin", "python")))


def content(folder):
    out = {}
    for p in glob.glob(os.path.join(folder, "*")):
        if p.endswith((".bin", ".alf")):
            with open(p, "rb") as f:
                out[os.path.basename(p)] = f.read()
    return out


def check():
    tmp = tempfile.mkdtemp()
    for i, name in enumerate(("sternenflug.mod", "ode to joy.mid", "ode example.alf")):
        source = os.path.join(ROOT, "Binaries", "Examples", name)
        args = [source, "--titel=WHAT? " + str(i), *(["--alf"] if name.endswith(".alf") else [])]  # ? is not allowed in names of Windows
        a, b, log = (os.path.join(tmp, x + str(i)) for x in "abl")
        os.makedirs(a)
        r = subprocess.run([EXE, "--worker", "konv", log, a, *args], timeout=300).returncode
        with open(log, encoding="utf-8") as f:
            text = f.read()
        subprocess.run([PYTHON, os.path.join(ROOT, "PC Tools", "mc16konv.py"), *args, "-o", b], check=True, capture_output=True, timeout=300)
        same = content(a) == content(b) and content(a)
        print(f"{name}: {len(content(a))} files,", "same as mc16konv.py" if same else "DIFFERENT")
        if r or not same or not glob.glob(os.path.join(a, "*.wav")):
            sys.exit(text or "no output")
    p = subprocess.Popen([EXE], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, stderr=subprocess.PIPE)
    time.sleep(15)
    if p.poll() is not None:
        sys.exit(f"the window has closed: {p.returncode} {p.stderr.read().decode(errors='replace')}")
    p.kill()
    print("window: opens")


def pack(target):
    if MAC:  # keeps links and rights
        subprocess.run(["ditto", "-c", "-k", "--keepParent", APP, target], check=True)
    elif WIN:
        import shutil

        shutil.make_archive(target.removesuffix(".zip"), "zip", APPS, NAME)
    else:
        subprocess.run(["zip", "-qry", os.path.abspath(target), NAME], cwd=APPS, check=True)
    print(target, os.path.getsize(target) // 1000000, "MB")


if __name__ == "__main__":
    pack(sys.argv[2]) if sys.argv[1:2] == ["--pack"] else check()
