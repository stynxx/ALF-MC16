#!/bin/bash
# Starts the program without building an app / Startet das Programm, ohne eine App zu bauen
set -u
cd "$(dirname "$0")" || exit 1
. programm/umgebung.sh
exec "$UMG/bin/python" programm/main.py "$@"
