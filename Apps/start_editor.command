#!/bin/bash
# (2026) VMM - Vintage Micro Music
# macOS, Linux: starts VMM Editor without building an app / startet den VMM Editor, ohne eine App zu bauen
cd "$(dirname "$0")" && set -- --editor "$@" && . programm/python.sh
