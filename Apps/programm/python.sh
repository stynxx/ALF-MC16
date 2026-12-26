# (2026) VMM - Vintage Micro Music
# Finds a suitable Python on macOS and Linux and runs start.py with it (used by both .command files)
# Sucht ein passendes Python unter macOS und Linux und startet damit start.py (von beiden .command-Dateien benutzt)
for p in "${PYTHON:-}" /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  [ -n "$p" ] || continue
  # Without developer tools /usr/bin/python3 is only a placeholder that opens an installation window
  q=$(command -v "$p" 2>/dev/null) || continue
  if [ "$q" = /usr/bin/python3 ] && [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then continue; fi
  if "$q" -c 'import sys, venv; sys.exit(not (3, 9) <= sys.version_info[:2] <= (3, 14))' >/dev/null 2>&1; then
    exec "$q" programm/start.py "$@"
  fi
done
echo
echo "FEHLER / ERROR: Kein passendes Python gefunden (3.9 bis 3.14)."
echo "No suitable Python found (3.9 to 3.14). -> https://www.python.org/downloads/"
exit 1
