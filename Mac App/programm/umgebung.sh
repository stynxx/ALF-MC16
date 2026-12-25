# (2026) VMM - Vintage Micro Music
# Finds Python and sets up its own environment in the folder .umgebung (used by both scripts)
# Sucht Python und richtet eine eigene Umgebung im Ordner .umgebung ein (von beiden Skripten benutzt)
UMG="$PWD/.umgebung"
W=programm/tools            # the converter: part of the ZIP file, in the repository in the folder "PC Tools"
[ -d "$W" ] || W="../PC Tools"
fehler() {
  echo; echo "FEHLER / ERROR: $1"; [ -n "${2:-}" ] && echo "$2"
  echo; exit 1
}
[ -f "$W/mc16konv.py" ] || fehler "Der Ordner \"PC Tools\" fehlt. Bitte das ganze Repository laden, nicht nur den Ordner \"Mac App\"." "The folder \"PC Tools\" is missing. Please download the whole repository, not only the folder \"Mac App\"."
if ! "$UMG/bin/python" -c "import PySide6.QtWidgets, numpy, PyInstaller" >/dev/null 2>&1; then
  PY=""
  for p in "${PYTHON:-}" /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
    [ -n "$p" ] || continue
    # Without developer tools /usr/bin/python3 is only a placeholder that opens an installation window
    q=$(command -v "$p" 2>/dev/null) || continue
    if [ "$q" = /usr/bin/python3 ] && [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then continue; fi
    if "$q" -c 'import sys, venv; sys.exit(not (3, 9) <= sys.version_info[:2] <= (3, 14))' >/dev/null 2>&1; then PY="$q"; break; fi
  done
  [ -n "$PY" ] || fehler "Kein passendes Python gefunden (3.9 bis 3.14)." "No suitable Python found (3.9 to 3.14). -> https://www.python.org/downloads/macos/"
  echo "Python: $PY ($("$PY" -V 2>&1))"
  echo "Bibliotheken werden geladen, nur beim ersten Mal (etwa 150 MB) / Loading libraries, first time only (about 150 MB) ..."
  "$PY" -m venv --clear "$UMG" || fehler "Die Umgebung konnte nicht angelegt werden." "The environment could not be created."
  "$UMG/bin/python" -m pip install --quiet --disable-pip-version-check --only-binary=:all: -r programm/bibliotheken.txt \
    || "$UMG/bin/python" -m pip install --quiet --disable-pip-version-check -r programm/bibliotheken.txt \
    || fehler "Die Bibliotheken konnten nicht geladen werden. Besteht eine Internetverbindung?" "The libraries could not be loaded. Is there an internet connection?"
fi
