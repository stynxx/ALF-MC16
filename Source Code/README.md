# Source Code

"Document 1" to "Document 6" are the PDF files in the folder `Dokumentation`. Every source file names the sections
that belong to it.

## Build

```
python3 build_all.py            build everything in ../Binaries and ../Demos
python3 build_all.py --check    build in a temporary folder and compare
```

Python 3 is enough; the 6502 assembler is part of the sources. The build is reproducible: unchanged sources give
exactly the files in `Binaries` and `Demos`.

`pack_app.py` packs VMM Disk Studio and VMM Editor with the tools as a ZIP file that works without the repository.

## Overview

| Folder / file | Content | Documentation |
|---|---|---|
| **`MP8/`** | | |
| `sample_engine.py` | generates the 6502 program that plays samples and voices with exact timing | 3, sections 4 to 6; 2, sections 4 to 6 |
| `boot.s` | boot sector and disk routine | 4, sections 6 and 7 |
| `loader.s` | loading and unpacking, assignment to the cards | 4, sections 4 to 6; 2, section 3 |
| `controller.s` | search for disk controllers | 4, section 6 |
| `menu.s`, `texts_de.s`, `texts_en.s` | menu, directory, card test; screen texts | 4, section 2 |
| `setup.s` | start: tests the memory, unpacks the player and puts it into its place; also the start from DOS 3.3 | 4, sections 6 and 7 |
| `boot_prodos.s`, `disk_prodos.s`, `dir_prodos.s` | version for ProDOS: blocks, files, directories | 4, section 7 |
| `wechsel_dos.s`, `wechsel_prodos.s` | change to the other player without a restart | 4, section 3 |
| `alf_player.s` | player for original ALF songs (AMP) | 1, sections 3 to 8; 4, section 3 |
| `build_player.py` | assembles the players MP8.MC and AMP into `PC Tools/mp8mc_*.bin` and `amp_*.bin` | 4, sections 6 and 7 |
| **`../PC Tools/`** | **the only copy of the programs for the PC**, also used by the apps, the tests and the build scripts | |
| `mc16konv.py` | converter: MIDI, tracker modules (MOD, S3M, XM, OctaMED), ALF to songs with samples | 5, sections 3 to 7 |
| `mp8song.py` | song format: writes and reads song files | 2, sections 3 to 5 |
| `vme.py` | songs as notes, files of VMM Editor | 5, section 13 |
| `mc16werkzeug.py` | commands for disks, songs as text | 5, section 8 |
| `dos33.py` | reads and writes DOS 3.3 disk images | 5, section 8 |
| `midifile.py` | reads and writes MIDI files | 5, section 4 |
| `tracker.py` | reads MOD, S3M, XM and OctaMED files, plays them tick by tick | 5, section 5 |
| `alfconv.py` | converter between ALF, MIDI and MP3 | 5, section 9 |
| `alf.py` | ALF format, model of the original player, card simulation | 1 |
| `alfdrums.py` | rules for drums in both directions | 5, sections 6 and 9 |
| `midi2alf.py` | notes from MIDI events, assignment of voices, ALF writer | 5, sections 4 and 9 |
| `prodos.py` | reads and writes ProDOS volumes | 5, section 8; 1, section 1 |
| `prodisk.py` | ProDOS volumes with songs, used like DOS 3.3 disks; new volumes | 4, section 7 |
| **`MIDI2ALF/`** | converter on the Apple II: `midi2alf.bas.txt` (Applesoft), `kern.s` (6502), `diskette.py` (makes disks) | 5, section 10 |
| **`DOS 3.3 Disk/`** | start menus `hello.bas.txt`, `hello_mp8.bas.txt` (song disks) and `hello_demo.bas.txt` (demo disks), description `README.TXT`, `build_dos_disk.py` (English disk; `--dos` makes it bootable) | 5, section 10 |
| **`Demo Disks/`** | title of the disks in `../Demos`: `intro.s` and `intro2.s` (start, loading), pictures as PBM files, `build_demos.py` | 4, section 7 |
| **`Demo Songs/`** | demo songs as files of VMM Editor, programs that create the example files | 5, section 13 |
| **`Tests/`** | emulator and checks, see the README there | 4, section 8; 5, section 11 |
| **`Common/`** | `asm6502.py`, the assembler | |
| **`Samples/`** | program that renders the drum samples from the SoundFont TimGM6mb | 2, section 7 |
| **`Documentation Generator/`** | text and figures of the PDF files in `Dokumentation`, `HOW-TO` and `TODO`; `*.de.txt`: German texts | |

## Names

Comments are English. Many names in the programs are German, as are all program messages. The most frequent ones:

| German | English | German | English |
|---|---|---|---|
| Abschnitt | section | Raster | time grid |
| Ausklang | release | Schlag, Schlagzeug | stroke, drums |
| Diskette | disk | Seite | page; also: side |
| Ereignis | event | Spur | track |
| Fehler | error | Stimme | voice |
| Hülle, Hüllkurve | envelope | Stück | piece of music |
| Karte | card | Takt | bar; processor cycle |
| laut | loud, volume | Teiler | divisor |
| lesen, schreiben | read, write | Ton | tone (square wave) |
| Pegel | level | Uhr | clock |
