# (2026) VMM - Vintage Micro Music
"""Sets up an environment of its own in the folder .umgebung, then starts VMM Disk Studio or VMM Editor, or builds both apps.

    python start.py [FILES]            start VMM Disk Studio without building an app
    python start.py --editor [FILES]   start VMM Editor without building an app
    python start.py --bau              build both apps for this kind of computer (macOS, Windows or Linux)

Called by start.command, start_editor.command and build.command (macOS, Linux) and by the .bat files (Windows). Needs Python 3.9 to 3.14."""
import os
import shutil
import subprocess
import sys

# name, program, picture, identifier, files of the folder Binaries: DOS 3.3 and ProDOS for new disks
APPS = (
    ("VMM Disk Studio", "main.py", "symbol", "de.vmm.diskstudio", ("ALFMP8.dsk", "MP8.po")),
    ("VMM Editor", "editor.py", "editor", "de.vmm.editor", ()),
)
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
HIER = os.path.dirname(os.path.abspath(__file__))
OBEN = os.path.dirname(HIER)
UMG = os.path.join(OBEN, ".umgebung")
PY = os.path.join(UMG, *(("Scripts", "python.exe") if WIN else ("bin", "python")))
# the converter: part of the ZIP file, in the repository in the folder "PC Tools"
W = next((p for p in (os.path.join(HIER, "tools"), os.path.join(OBEN, "..", "PC Tools")) if os.path.exists(os.path.join(p, "mc16konv.py"))), None)
MODULE = ("tracker", "mc16konv", "mc16werkzeug", "midi2alf", "alf", "alfdrums", "prodos", "prodisk", "original", "mp8song", "vme")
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


def baue(name, programm, bild, kennung, disketten):
    print(f"{name} wird gebaut / Building {name} ...", flush=True)
    bau = os.path.join(OBEN, ".bau")
    daten = [(os.path.join(W, "Samples"), "Samples"), (os.path.join(W, "*.bin"), "."), (os.path.join(HIER, bild + ".png"), ".")]
    for n in disketten:
        daten.append((next(p for p in (os.path.join(W, n), os.path.join(W, "..", "Binaries", n)) if os.path.exists(p)), "."))
    a = ["--noconfirm", "--clean", "--log-level", "ERROR", "--windowed", "--name", name]
    a += ["--icon", os.path.join(HIER, bild + (".icns" if MAC else ".ico" if WIN else ".png"))]
    a += ["--osx-bundle-identifier", kennung] if MAC else []
    a += ["--paths", HIER, "--paths", os.path.abspath(W)]
    a += [x for m in MODULE for x in ("--hidden-import", m)] + [x for m in OHNE for x in ("--exclude-module", m)]
    a += [x for p, z in daten for x in ("--add-data", f"{os.path.abspath(p)}:{z}")]
    a += ["--distpath", os.path.join(bau, "fertig"), "--workpath", os.path.join(bau, "arbeit"), "--specpath", bau]
    if not lauf("-m", "PyInstaller", *a, os.path.join(HIER, programm)):
        fehler(f"{name} konnte nicht gebaut werden. Bitte die Meldungen darüber schicken.", f"{name} could not be built. Please send the messages above.")
    z = name + (".app" if MAC else "")
    ziel = os.path.join(OBEN, z)
    if not os.path.exists(os.path.join(bau, "fertig", z)):
        fehler(f"{name} fehlt nach dem Bauen.", f"{name} is missing after the build.")
    if os.path.isdir(ziel):
        shutil.rmtree(ziel)
    os.rename(os.path.join(bau, "fertig", z), ziel)
    shutil.rmtree(bau, ignore_errors=True)
    return ziel


def baue_alle():
    Z = [baue(*a) for a in APPS]
    print("\nFertig / Done:", *Z, sep="\n  ")
    if MAC:
        print("Du kannst beide in den Ordner Programme ziehen. / You can drag both to the Applications folder.")
        subprocess.run(["open", "-R", Z[0]])
    else:
        e = ".exe" if WIN else ""
        print(f'Zum Starten darin "{APPS[0][0]}{e}" oder "{APPS[1][0]}{e}" öffnen. Jeder Ordner muss zusammenbleiben.')
        print(f'To start, open "{APPS[0][0]}{e}" or "{APPS[1][0]}{e}" in there. Keep each folder together.')


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(errors="replace")  # a console of Windows does not know every character
    umgebung()
    if sys.argv[1:2] == ["--bau"]:
        baue_alle()
    else:
        n = sys.argv[1:2] == ["--editor"]
        sys.exit(subprocess.run([PY, os.path.join(HIER, APPS[n][1]), *sys.argv[1 + n :]]).returncode)
