# (2026) VMM - Vintage Micro Music
"""Sets up an environment of its own in the folder .umgebung, then starts VMM Disk Studio or builds the app.

    python start.py [FILES]     start the program without building an app
    python start.py --bau       build the app for this kind of computer (macOS, Windows or Linux)

Called by start.command and build.command (macOS, Linux) and start.bat and build.bat (Windows). Needs Python 3.9 to 3.14."""
import os
import shutil
import subprocess
import sys

NAME = "VMM Disk Studio"
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
HIER = os.path.dirname(os.path.abspath(__file__))
OBEN = os.path.dirname(HIER)
UMG = os.path.join(OBEN, ".umgebung")
PY = os.path.join(UMG, *(("Scripts", "python.exe") if WIN else ("bin", "python")))
# the converter: part of the ZIP file, in the repository in the folder "PC Tools"
W = next((p for p in (os.path.join(HIER, "tools"), os.path.join(OBEN, "..", "PC Tools")) if os.path.exists(os.path.join(p, "mc16konv.py"))), None)
MODULE = ("tracker", "mc16konv", "mc16werkzeug", "midi2alf", "alf", "alfdrums", "prodos", "prodisk", "original")
OHNE = ("scipy", "tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick")


def fehler(de, en):
    sys.exit(f"\nFEHLER / ERROR: {de}\n{en}\n")


def lauf(*a):
    return subprocess.run([PY, *a]).returncode == 0


def umgebung():
    if not W:
        fehler('Der Ordner "PC Tools" fehlt. Bitte das ganze Repository laden, nicht nur den Ordner "Apps".',
               'The folder "PC Tools" is missing. Please download the whole repository, not only the folder "Apps".')
    if os.path.exists(PY) and subprocess.run([PY, "-c", "import PySide6.QtWidgets, numpy, PyInstaller"], capture_output=True).returncode == 0:
        return
    if not (3, 9) <= sys.version_info[:2] <= (3, 14):
        fehler("Kein passendes Python (3.9 bis 3.14).", "No suitable Python (3.9 to 3.14). -> https://www.python.org/downloads/")
    print("Python:", sys.executable, sys.version.split()[0])
    print("Bibliotheken werden geladen, nur beim ersten Mal (etwa 150 MB) / Loading libraries, first time only (about 150 MB) ...", flush=True)
    if subprocess.run([sys.executable, "-m", "venv", "--clear", UMG]).returncode:
        fehler("Die Umgebung konnte nicht angelegt werden.", "The environment could not be created.")
    pip = ("-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", os.path.join(HIER, "bibliotheken.txt"))
    if not lauf(*pip, "--only-binary=:all:") and not lauf(*pip):
        fehler("Die Bibliotheken konnten nicht geladen werden. Besteht eine Internetverbindung?",
               "The libraries could not be loaded. Is there an internet connection?")


def baue():
    print("Die App wird gebaut / Building the app ...", flush=True)
    bau = os.path.join(OBEN, ".bau")
    daten = [(os.path.join(W, "Samples"), "Samples"), (os.path.join(W, "*.bin"), "."), (os.path.join(HIER, "symbol.png"), ".")]
    for n in ("ALFMP8.dsk", "MP8.po"):  # DOS 3.3 and ProDOS for new disks
        daten.append((next(p for p in (os.path.join(W, n), os.path.join(W, "..", "Binaries", n)) if os.path.exists(p)), "."))
    a = ["--noconfirm", "--clean", "--log-level", "ERROR", "--windowed", "--name", NAME]
    a += ["--icon", os.path.join(HIER, "symbol." + ("icns" if MAC else "ico" if WIN else "png"))]
    a += ["--osx-bundle-identifier", "de.vmm.diskstudio"] if MAC else []
    a += ["--paths", HIER, "--paths", os.path.abspath(W)]
    a += [x for m in MODULE for x in ("--hidden-import", m)] + [x for m in OHNE for x in ("--exclude-module", m)]
    a += [x for p, z in daten for x in ("--add-data", f"{os.path.abspath(p)}:{z}")]
    a += ["--distpath", os.path.join(bau, "fertig"), "--workpath", os.path.join(bau, "arbeit"), "--specpath", bau]
    if not lauf("-m", "PyInstaller", *a, os.path.join(HIER, "main.py")):
        fehler("Die App konnte nicht gebaut werden. Bitte die Meldungen darüber schicken.", "The app could not be built. Please send the messages above.")
    z = NAME + (".app" if MAC else "")
    ziel = os.path.join(OBEN, z)
    if not os.path.exists(os.path.join(bau, "fertig", z)):
        fehler("Die App fehlt nach dem Bauen.", "The app is missing after the build.")
    if os.path.isdir(ziel):
        shutil.rmtree(ziel)
    os.rename(os.path.join(bau, "fertig", z), ziel)
    shutil.rmtree(bau, ignore_errors=True)
    print(f"\nFertig / Done:  {ziel}")
    if MAC:
        print("Du kannst sie in den Ordner Programme ziehen. / You can drag it to the Applications folder.")
        subprocess.run(["open", "-R", ziel])
    else:
        n = NAME + (".exe" if WIN else "")
        print(f'Zum Starten darin "{n}" öffnen. Der Ordner muss zusammenbleiben.\nTo start it, open "{n}" in there. Keep the folder together.')


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(errors="replace")  # a console of Windows does not know every character
    umgebung()
    if sys.argv[1:2] == ["--bau"]:
        baue()
    else:
        sys.exit(subprocess.run([PY, os.path.join(HIER, "main.py"), *sys.argv[1:]]).returncode)
