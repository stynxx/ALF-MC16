# Digital samples and square-wave music on the ALF MC16 (Apple II)
This development used Claude.AI (Opus 5.6) and was therefore AI-assisted.

The ALF MC16 is a music card for the Apple II from 1978. It was built for square waves only. This project plays
recorded drums and other sounds on it, together with up to six square-wave voices, without any change to the
hardware. It also plays original ALF songs and converts MIDI files and Amiga modules.

| Folder | Content |
|---|---|
| [`Binaries`](Binaries) | disk images for the Apple II, converter and tools for the PC, example files |
| [`Source Code`](Source%20Code) | commented sources, build script, emulator and tests |
| [`Mac App`](Mac%20App) | MC16 Disk Studio: converter and disk editor with a window (German and English), with build script |
| [`Demos`](Demos) | demo disks with title picture and music |
| [`HOW-TO`](HOW-TO) | step-by-step guides in English and German |
| [`Dokumentation`](Dokumentation) | five PDF documents in English |
| [`Schematics`](Schematics) | circuit and board of the card |
| [`ALF Manuals`](ALF%20Manuals) | original manual |

## Quick start

**On the Apple IIe** (64 KB, 1 MHz, Disk II in slot 6, one to three MC16): write
`Binaries/MC16PLAYER8.dsk` to a floppy disk or a disk emulator and boot it. Arrow keys select a song, RETURN plays
it. Put `MC16SONGS.dsk` or a DOS 3.3 disk with ALF songs into drive 2 and press D to switch the drive.

**With DOS 3.3:** `Binaries/ALFMUSIC.dsk` is an English disk with a start menu, the MIDI converter, the player and a
description. Boot DOS 3.3, insert the disk and type `RUN HELLO`. `build_dos_disk.py --dos` makes a bootable copy.

**On the Mac with a window:** open Terminal, type `bash`, drag `Mac App/App bauen.command` into the window and press
Return. The script builds `MC16 Disk Studio.app`. Details: [README (English).txt](Mac%20App/README%20(English).txt).

**On the PC with commands** (Python 3, no other packages):

```
cd "Binaries/PC Tools"
python3 mc16werkzeug.py neu MYDISK.dsk
python3 mc16konv.py song.mid --disk MYDISK.dsk
python3 mc16konv.py song.mod --disk MYDISK.dsk
```

## Documentation

1. [ALF Music File Format](Dokumentation/1%20ALF%20Music%20File%20Format.pdf)
2. [MC16 Song and Sample Format](Dokumentation/2%20MC16%20Song%20and%20Sample%20Format.pdf), with the reasons for the sample rate of 13,790 Hz
3. [Playing Samples on the MC16](Dokumentation/3%20Playing%20Samples%20on%20the%20MC16.pdf)
4. [Player 8: Manual and Internals](Dokumentation/4%20Player%208%20Manual%20and%20Internals.pdf)
5. [Converters and Tools](Dokumentation/5%20Converters%20and%20Tools.pdf)

The sources refer to these documents by number and section.

## State of testing

Sample playback was confirmed on real MC16 cards with early test disks. The demo for the Apple IIe has been started on a
real computer from a disk emulator (CFFA3000), and `ALFMP8.dsk` from a real floppy disk. The current versions have been
checked in an emulator that also models the head of a real disk drive. The Mac app has been built and started on an
Apple M1 with macOS 26. Reports from real hardware are welcome.

**Older disks:** self-booting player disks from before 24 December 2026 can hang in real disk drives, because the boot
sector left a magnet of the drive switched on. Use the current images, or renew the player with the Mac app.

`ALFMUSIC.dsk`, `ALFMP8.dsk` and the Mac app are available in English. The messages, menus and option names of the other programs are German; Documents 4 and 5 translate them.

## Licences

The project is published under the [GNU General Public License, version 2](LICENSE).

The original ALF software, songs and manuals are by **ALF Products Inc.** They are included with the permission of the
rights holder, which was given to the owner of this repository on condition that the source is named.

See [THIRD_PARTY.md](THIRD_PARTY.md) for the origin of the drum samples and for what is deliberately not included.
