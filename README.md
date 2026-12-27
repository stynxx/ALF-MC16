# Digital samples and square-wave music on the ALF MC16 (Apple II)
[Deutsch](README%20%28Deutsch%29.md)

(2026) VMM - Vintage Micro Music. This development used Claude.AI (Opus 5.6) and was therefore AI-assisted.

The ALF MC16 is a music card for the Apple II from 1978. It was built for square waves only. This project plays
recorded drums and other sounds on it, together with up to seven square-wave voices, without any change to the
hardware. It also plays original ALF songs and converts MIDI files and tracker modules (MOD, S3M, XM, OctaMED).

| Folder | Content |
|---|---|
| [`Binaries`](Binaries) | disk images for the Apple II and example files |
| [`PC Tools`](PC%20Tools) | converter and tools for a computer with Python 3, with the drum samples |
| [`Source Code`](Source%20Code) | commented sources, build script, emulator and tests |
| [`Apps`](Apps) | two programs with a window (German and English) for macOS, Windows and Linux, with build scripts: VMM Disk Studio (converter and disks) and VMM Editor (notes, envelopes and samples of a song) |
| [`Demos`](Demos) | demo disks with title picture and music |
| [`HOW-TO`](HOW-TO) | step-by-step guides in English and German |
| [`Dokumentation`](Dokumentation) | six PDF documents, all in English and German |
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
ProDOS, menu, players and songs. RETURN opens a folder, `..` leads back. The files `MP8.MC.SYSTEM` and `AMP.SYSTEM` and song folders can also be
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

A song is one file with notes, instruments and samples. Most songs run from 48 KB on. If one does not, `--ziel 48,64` adds a shortened
version for 48 KB, and the player selects the right one. `--karten 1` or `--karten 2` arranges a song for one or two cards instead of three.

## New architecture (MP8.MC 2.1)

From version 2.1 on, the player works in a new way:

- A song (format MC16SONG8) consists of **notes and instruments** instead of a list of all writes to the card. The song data need about a fifth of
  the memory, and finished songs can be edited again.
- **Two DACs play samples at 15,945 Hz**, instead of three at 13,790 Hz. The third one is a seventh square-wave voice. The converter distributes the
  drums to both channels.
- The envelopes have 125 steps per second, and notes start more precisely.
- From version 2.2 on, songs can use **128 KB**: 80.5 KB for notes and samples instead of 44.25 KB with 64 KB. 48 KB and 64 KB work as before.

Why it was decided this way, and which other ways were examined, is explained in Document 6.

The player does **not** play songs made for earlier versions: convert the original files again. VMM Editor opens its own files (`.VME`) from version
1.2 on. The complete earlier state is in [`Archiv`](Archiv). Original ALF songs are not affected.

## Documentation

| | English | Deutsch |
|---|---|---|
| 1 | [ALF Music File Format](Dokumentation/1%20ALF%20Music%20File%20Format.pdf) | [ALF-Musikdateiformat](Dokumentation/1%20ALF-Musikdateiformat%20%28Deutsch%29.pdf) |
| 2 | [MC16 Song and Sample Format](Dokumentation/2%20MC16%20Song%20and%20Sample%20Format.pdf) | [MC16 Song- und Sample-Format](Dokumentation/2%20MC16%20Song-%20und%20Sample-Format%20%28Deutsch%29.pdf) |
| 3 | [Playing Samples on the MC16](Dokumentation/3%20Playing%20Samples%20on%20the%20MC16.pdf) | [Samples auf der MC16](Dokumentation/3%20Samples%20auf%20der%20MC16%20%28Deutsch%29.pdf) |
| 4 | [MP8: Manual and Internals](Dokumentation/4%20MP8%20Manual%20and%20Internals.pdf) | [MP8: Bedienung und Technik](Dokumentation/4%20MP8%20Bedienung%20und%20Technik%20%28Deutsch%29.pdf) |
| 5 | [Converters and Tools](Dokumentation/5%20Converters%20and%20Tools.pdf) | [Konverter und Werkzeuge](Dokumentation/5%20Konverter%20und%20Werkzeuge%20%28Deutsch%29.pdf) |
| 6 | [The New Architecture of MP8](Dokumentation/6%20The%20New%20Architecture%20of%20MP8.pdf) | [Die neue Architektur von MP8](Dokumentation/6%20Die%20neue%20Architektur%20von%20MP8%20%28Deutsch%29.pdf) |

The sources refer to these documents by number and section.

## State of testing

**MP8.MC 2.2, AMP 1.3, VMM Disk Studio 4.4 and VMM Editor 2.2 have been checked in the emulator, but not yet on a real Apple II.** The emulator
models the head of a real disk drive and logs every write to the cards. All songs of the disks were played with 48, 64 and 128 KB and with one, two and three
cards: the spacing of the sample values, all tones, envelopes and samples were as predicted. Test disks with note lists, but still
with three sample channels, have been compared with the previous version on a real Apple IIe with three MC16 cards and sounded nearly the same.

The previous versions (MP8.MC 1.7, AMP 1.1, VMM Disk Studio 3.1, VMM Editor 1.2) have been confirmed on an Apple IIe with 128 KB and three cards and on an
Apple II+ with 64 KB, including ProDOS, the disks in `Demos` and disks for songs only; the programs with a window on an Apple M1 with macOS 26.
The programs are built automatically for macOS, Windows and Linux with every pull request. Not yet tested on real hardware: 48 KB, OctaMED files, and
starting from a disk controller in a slot other than 6. Reports are welcome.

**Older disks:** self-booting player disks from before 24 December 2026 can hang in real disk drives, because the boot
sector left a magnet of the drive switched on. Use the current images, or renew the player with VMM Disk Studio.

`ALFMUSIC.dsk`, `ALFMP8.dsk`, VMM Disk Studio and disks made with the option `en` have English texts. `MP8.dsk` and
`MC16SONGS.dsk` show German texts, and the options and messages of the PC programs are German; the English versions of Documents 4 and 5
translate them.

## Licences

The project is published under the [GNU General Public License, version 2](LICENSE).

The original ALF software, songs and manuals are by **ALF Products Inc.** They are included with the permission of the
rights holder, which was given to the owner of this repository on condition that the source is named.

See [THIRD_PARTY.md](THIRD_PARTY.md) for the origin of the drum samples and for what is deliberately not included.
