# Digital samples and square-wave music on the ALF MC16 (Apple II)
This development used Claude.AI (Opus 5.6) and was therefore AI-assisted.

The ALF MC16 is a music card for the Apple II from 1978. It was built for square waves only. This project plays
recorded drums and other sounds on it, together with up to six square-wave voices, without any change to the
hardware. It also plays original ALF songs and converts MIDI files and Amiga modules.

| Folder | Content |
|---|---|
| [`Binaries`](Binaries) | disk images for the Apple II, converter and tools for the PC, example files |
| [`Source Code`](Source%20Code) | commented sources, build script, emulator and tests |
| [`Dokumentation`](Dokumentation) | five PDF documents in English |

## Quick start

**On the Apple IIe** (64 KB, 1 MHz, Disk II in slot 6, one to three MC16): write
`Binaries/MC16PLAYER8.dsk` to a floppy disk or a disk emulator and boot it. Arrow keys select a song, RETURN plays
it. Put `MC16SONGS.dsk` or a DOS 3.3 disk with ALF songs into drive 2 and press D to switch the drive.

**On the PC** (Python 3, no other packages):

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

Sample playback was confirmed on real MC16 cards with early test disks. Player 8 and the converters have so far been
tested in an emulator only. Reports from real hardware are welcome.

Program messages, menus and option names are German; Documents 4 and 5 translate them.

## Licences

See [THIRD_PARTY.md](THIRD_PARTY.md) for the origin of the drum samples and for what is deliberately not included.
