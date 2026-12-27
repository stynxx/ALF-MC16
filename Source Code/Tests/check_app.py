# (2026) VMM - Vintage Micro Music
"""Checks the finished apps VMM Disk Studio and VMM Editor in the folder Apps on this computer (macOS, Windows, Linux).

    python3 check_app.py                 convert the example files with VMM Disk Studio and compare the songs with
                                         those of PC Tools/mc16konv.py; import them with VMM Editor and export songs;
                                         open both windows for some seconds without a screen; use the windows of
                                         both (check_window.py, check_editor.py)
    python3 check_app.py --pack FILE.zip pack the apps

mc16konv.py runs in the environment that the build script has made (Apps/.umgebung)."""

import glob
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
APPS, NAMES = os.path.join(ROOT, "Apps"), ("VMM Disk Studio", "VMM Editor")
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
ENDING = ".app" if MAC else ""
exe = lambda name: os.path.join(APPS, name + ENDING, *(("Contents", "MacOS") if MAC else ()), name + (".exe" if WIN else ""))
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
    for test in ("check_window.py", "check_editor.py"):
        # PYTHONUTF8: the windows show characters that the output of Windows does not know
        subprocess.run([PYTHON, os.path.join(HERE, test)], check=True, timeout=300, env={**os.environ, "PYTHONUTF8": "1"})
    for i, name in enumerate(("sternenflug.mod", "ode to joy.mid", "ode example.alf")):
        source = os.path.join(ROOT, "Binaries", "Examples", name)
        args = [source, "--titel=WHAT? " + str(i), *(["--alf"] if name.endswith(".alf") else [])]  # ? is not allowed in names of Windows
        a, b, log = (os.path.join(tmp, x + str(i)) for x in "abl")
        os.makedirs(a)
        r = subprocess.run([exe(NAMES[0]), "--worker", "konv", log, a, *args], timeout=300).returncode
        with open(log, encoding="utf-8") as f:
            text = f.read()
        subprocess.run([PYTHON, os.path.join(ROOT, "PC Tools", "mc16konv.py"), *args, "-o", b], check=True, capture_output=True, timeout=300)
        same = content(a) == content(b) and content(a)
        print(f"{name}: {len(content(a))} files,", "same as mc16konv.py" if same else "DIFFERENT")
        if r or not same or not glob.glob(os.path.join(a, "*.wav")):
            sys.exit(text or "no output")
        song, log = os.path.join(tmp, f"{i}.vme"), log + "e"
        o = os.path.join(tmp, "o" + str(i))
        os.makedirs(o)
        for args in (["vme", log, song, source, ",".join(["Instrument"] * 16)], ["export", log, song, o]):  # import and export of the editor
            r = subprocess.run([exe(NAMES[1]), "--worker", *args], timeout=300).returncode
            with open(log, encoding="utf-8") as f:
                text = f.read()
            if r or "Fehler" in text:
                sys.exit(text or "no output")
        print(f"{name}: editor", os.path.getsize(song), "bytes ->", *(f"{n} {len(x)} bytes" for n, x in content(o).items()))
    for name in NAMES:
        p = subprocess.Popen([exe(name)], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, stderr=subprocess.PIPE)
        time.sleep(15)
        if p.poll() is not None:
            sys.exit(f"the window of {name} has closed: {p.returncode} {p.stderr.read().decode(errors='replace')}")
        p.kill()
        print(f"window of {name}: opens")


def pack(target):
    import shutil

    folder = os.path.join(tempfile.mkdtemp(), "VMM Apps")
    os.makedirs(folder)
    for name in NAMES:
        shutil.copytree(os.path.join(APPS, name + ENDING), os.path.join(folder, name + ENDING), symlinks=True)
    if MAC:  # keeps links and rights
        subprocess.run(["ditto", "-c", "-k", "--keepParent", folder, target], check=True)
    elif WIN:
        shutil.make_archive(target.removesuffix(".zip"), "zip", os.path.dirname(folder), "VMM Apps")
    else:
        subprocess.run(["zip", "-qry", os.path.abspath(target), "VMM Apps"], cwd=os.path.dirname(folder), check=True)
    print(target, os.path.getsize(target) // 1000000, "MB")


if __name__ == "__main__":
    pack(sys.argv[2]) if sys.argv[1:2] == ["--pack"] else check()
