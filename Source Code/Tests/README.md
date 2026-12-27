# Tests

| File | Purpose | Needs |
|---|---|---|
| `check_player.py` | plays the songs of a disk in the emulator with 3, 2 and 1 cards and compares every write to the cards with an independent model | C compiler, numpy, ROM images |
| `check_demos.py` | checks picture, music and keys of the title on the disks in `Demos` | the same |
| `check_alf.py` | compares the player for ALF songs with the model of the original player | the same |
| `check_app.py` | checks the finished apps VMM Disk Studio and VMM Editor: conversion, import, export and window; also used by GitHub for macOS, Windows and Linux | the app, built with `Apps/build` |
| `check_window.py` | uses the window of VMM Disk Studio without a screen: new disks, instruments, long texts; started by `check_app.py` | PySide6, numpy |
| `check_editor.py` | uses the window of VMM Editor without a screen: memory a song needs, export without shortening; started by `check_app.py` | PySide6, numpy |
| `compare_mod.py` | compares the module simulation of the converter with libopenmpt | numpy, FFmpeg with libopenmpt |
| `emulator/apple2e.c` | Apple IIe emulator that logs all writes to the cards with their processor cycle | C compiler |
| `emulator/mc16.c` | turns such a log into the sound of one card (32-bit float) | C compiler |

`check_player.py` also takes a ProDOS volume (`MP8.po`), and `check_alf.py --prodos` plays the songs from one. The emulator then has a
card with two block drives in slot 7.

The ROM images of the Apple IIe (16 KB) and of the Disk II controller (256 bytes) are not included because Apple holds the
copyright. Set two variables to your own copies:

```
export APPLE2E_ROM=/path/to/Apple2e.rom
export DISK2_ROM=/path/to/DISK2.rom
python3 check_player.py ../../Binaries/MP8.dsk
python3 check_alf.py "../../Binaries/Examples/ode example.alf"
```

Results: Document 4, section 8, and Document 5, section 11. A run of `check_player.py` takes a few minutes.
