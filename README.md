# Digital samples and square-wave music on the ALF MC16 (Apple II)
(2026) VMM - Vintage Micro Music. This development used Claude.AI (Opus 5.6) and was therefore AI-assisted.

The ALF MC16 is a music card for the Apple II from 1978. It was built for square waves only. This project plays
recorded drums and other sounds on it, together with up to six square-wave voices, without any change to the
hardware. It also plays original ALF songs and converts MIDI files and tracker modules (MOD, S3M, XM, OctaMED).

| Folder | Content |
|---|---|
| [`Binaries`](Binaries) | disk images for the Apple II and example files |
| [`PC Tools`](PC%20Tools) | converter and tools for a computer with Python 3, with the drum samples |
| [`Source Code`](Source%20Code) | commented sources, build script, emulator and tests |
| [`Apps`](Apps) | two programs with a window (German and English) for macOS, Windows and Linux, with build scripts: VMM Disk Studio (converter and disks) and VMM Editor (notes, envelopes and samples of a song) |
| [`Demos`](Demos) | demo disks with title picture and music |
| [`HOW-TO`](HOW-TO) | step-by-step guides in English and German |
| [`Dokumentation`](Dokumentation) | five PDF documents in English |
| [`Schematics`](Schematics) | circuit and board of the card |
| [`ALF Manuals`](ALF%20Manuals) | original manual |
| [`Archiv`](Archiv) | earlier states of the project as ZIP files |

## Quick start

**On the Apple II** (II+ with 48 KB or IIe with 64 or 128 KB, 1 MHz, Disk II, one to three MC16): write
`Binaries/MP8.dsk` to a floppy disk or a disk emulator and boot it. The disk contains DOS 3.3 and a menu with two
players: **MP8.MC** (Music Player 8 for the MC16) for songs with samples and **AMP** (ALF Music Player) for original ALF songs.
The keys A and M change between them. The player finds out how much memory there is. Arrow keys select a song, RETURN plays it,
F plays one song after the other, O shows the options. Put `MC16SONGS.dsk` or a DOS 3.3
disk with ALF songs into drive 2 and press D to switch the drive.

**With ProDOS** (64 KB or more, 3.5-inch drive, hard disk or memory card): `Binaries/MP8.po` is a bootable volume of 800 KB with
ProDOS, menu, player and songs. RETURN opens a folder, `..` leads back. The files `MP8.MC.SYSTEM` and `AMP.SYSTEM` and song folders can also be
copied to a hard disk. Disk II drives need the disks with DOS 3.3.

**With MIDI converter:** `Binaries/ALFMUSIC.dsk` is an English disk with a start menu, the MIDI converter, the player and a
description. Boot DOS 3.3, insert the disk and type `RUN HELLO`. `build_dos_disk.py --dos` makes a bootable copy.

**With a window:** VMM Disk Studio and VMM Editor run on macOS, Windows and Linux and need Python 3.9 to 3.14. On a Mac open Terminal, type
`bash`, drag `Apps/build.command` into the window and press Return; on Linux run the same file with `bash`; on Windows
double-click `Apps/build.bat`. This builds both apps. The files `start.command` and
`start_editor.command` (Windows: `.bat`) start the programs without building an app.
Details: [README (English).txt](Apps/README%20(English).txt).

**On the PC with commands** (Python 3, no other packages):

```
cd "PC Tools"
python3 mc16werkzeug.py neu MYDISK.dsk en
python3 mc16konv.py song.mid --disk MYDISK.dsk
python3 mc16konv.py song.mod --disk MYDISK.dsk
python3 mc16konv.py song.xm --disk MYDISK.dsk

python3 mc16werkzeug.py neu MYDISK.po en                    800 KB with ProDOS
python3 mc16werkzeug.py uebernimm MYDISK.po MYDISK.dsk      add all songs of another disk
python3 mc16werkzeug.py neu SONGS.dsk en nur-songs          disk for songs only, for drive 2
```

`--ziel 48,64,128` makes versions for computers with 48, 64 or 128 KB. The player selects the best one.
Song and samples are stored as one compressed file, which the player MP8 V1.2 unpacks while loading; `--getrennt` writes
separate files for older players. `--karten 1` or `--karten 2` arranges a song for one or two cards instead of three.

## Documentation

1. [ALF Music File Format](Dokumentation/1%20ALF%20Music%20File%20Format.pdf)
2. [MC16 Song and Sample Format](Dokumentation/2%20MC16%20Song%20and%20Sample%20Format.pdf), with the reasons for the sample rate of 13,790 Hz
3. [Playing Samples on the MC16](Dokumentation/3%20Playing%20Samples%20on%20the%20MC16.pdf)
4. [MP8: Manual and Internals](Dokumentation/4%20MP8%20Manual%20and%20Internals.pdf)
5. [Converters and Tools](Dokumentation/5%20Converters%20and%20Tools.pdf)

The sources refer to these documents by number and section.

## State of testing

The players have been confirmed on a real Apple IIe with 128 KB and three MC16 cards, and on an Apple II+ with 64 KB. This
includes the start menu of the disks with DOS 3.3, "continue", stopping with a key, the way back to the menu and to BASIC,
copying with FID and COPYA, the versions for ProDOS, the disks in `Demos` and disks for songs only. The current versions MP8.MC 1.7 and
AMP 1.1 have been confirmed, too.
Converted songs sound there like the preview on the Mac. VMM Studio, now called VMM Disk Studio, has been built and used on an
Apple M1 with macOS 26 (versions up to 3.0), including the import of XM files and the conversion of older disks. It is built
automatically for macOS, Windows and Linux with every pull request. VMM Editor has been
used on the same Mac; its songs have not been played on real hardware yet. OctaMED files have so far
been tested only in the emulator.
All versions for 48, 64 and 128 KB have also been checked in an emulator that models the head of a real disk drive and logs every write to the cards. Not yet tested on real
hardware: 48 KB, and starting from a disk controller in a slot other than 6. Reports are welcome.

**Older disks:** self-booting player disks from before 24 December 2026 can hang in real disk drives, because the boot
sector left a magnet of the drive switched on. Use the current images, or renew the player with VMM Disk Studio.

`ALFMUSIC.dsk`, `ALFMP8.dsk`, VMM Disk Studio and disks made with the option `en` have English texts. `MP8.dsk` and
`MC16SONGS.dsk` show German texts, and the options and messages of the PC programs are German; Documents 4 and 5
translate them.

## Licences

The project is published under the [GNU General Public License, version 2](LICENSE).

The original ALF software, songs and manuals are by **ALF Products Inc.** They are included with the permission of the
rights holder, which was given to the owner of this repository on condition that the source is named.

See [THIRD_PARTY.md](THIRD_PARTY.md) for the origin of the drum samples and for what is deliberately not included.
