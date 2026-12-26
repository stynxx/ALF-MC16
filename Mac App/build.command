#!/bin/bash
# (2026) VMM - Vintage Micro Music
# Builds "VMM Studio.app" in this folder / Baut "VMM Studio.app" in diesem Ordner
set -u
cd "$(dirname "$0")" || exit 1
echo "VMM Studio"
. programm/umgebung.sh
echo "Die App wird gebaut / Building the app ..."
W_ABS="$(cd "$W" && pwd)"
DOS="$W_ABS/ALFMP8.dsk"; [ -f "$DOS" ] || DOS="$W_ABS/../Binaries/ALFMP8.dsk"
PRO="$W_ABS/MP8.po"; [ -f "$PRO" ] || PRO="$W_ABS/../Binaries/MP8.po"
[ "$(uname)" = Darwin ] && S=programm/symbol.icns || S=programm/symbol.png
"$UMG/bin/python" -m PyInstaller --noconfirm --clean --log-level ERROR --windowed --name "VMM Studio" \
  --icon "$PWD/$S" --osx-bundle-identifier de.vmm.studio --paths programm --paths "$W" \
  --hidden-import tracker --hidden-import mc16konv --hidden-import mc16werkzeug --hidden-import midi2alf --hidden-import alf --hidden-import alfdrums --hidden-import prodos --hidden-import prodisk --hidden-import original \
  --exclude-module scipy --exclude-module tkinter --exclude-module PySide6.QtNetwork --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick \
  --add-data "$W_ABS/Samples:Samples" --add-data "$W_ABS/player_system.bin:." --add-data "$W_ABS/player_system_en.bin:." --add-data "$W_ABS/hello_de.bin:." --add-data "$W_ABS/hello_en.bin:." --add-data "$DOS:." --add-data "$PRO:." --add-data "$W_ABS/player_prodos.bin:." --add-data "$W_ABS/player_prodos_en.bin:." --add-data "$W_ABS/startup_de.bin:." --add-data "$W_ABS/startup_en.bin:." --add-data "$PWD/programm/symbol.png:." \
  --distpath .bau/fertig --workpath .bau/arbeit --specpath .bau programm/main.py \
  || fehler "Die App konnte nicht gebaut werden. Bitte die Meldungen darüber schicken." "The app could not be built. Please send the messages above."
Z="VMM Studio"; [ "$(uname)" = Darwin ] && Z="$Z.app"
[ -e ".bau/fertig/$Z" ] || fehler "Die App fehlt nach dem Bauen." "The app is missing after the build."
rm -rf "./$Z" && mv ".bau/fertig/$Z" "./$Z" && rm -rf ./.bau
echo
echo "Fertig / Done:  $PWD/$Z"
echo "Du kannst sie in den Ordner Programme ziehen. / You can drag it to the Applications folder."
[ "$(uname)" = Darwin ] && open -R "$Z"
exit 0
