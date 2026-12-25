# PC Tools

Converter and tools for a computer with Python 3; no other packages are necessary. The files need each other and must
stay in one folder. This is the only copy in the repository: the Mac app, the build script, the tests and the
documentation use it as well. Documentation: [Document 5](../Dokumentation/5%20Converters%20and%20Tools.pdf).

| File | Purpose |
|---|---|
| `mc16konv.py` | converter: MIDI, modules (MOD, S3M, XM, OctaMED) and ALF songs to songs for the player MP8 |
| `mc16werkzeug.py` | makes player disks, manages files on them, edits songs and samples; library for the song format |
| `alfconv.py` | converts between ALF, MIDI and MP3 |
| `dos33.py` | library: disk images with DOS 3.3 |
| `prodos.py` | library: reads ProDOS disk images |
| `midifile.py` | library: reads and writes MIDI files |
| `tracker.py` | library: reads MOD, S3M, XM and OctaMED files and plays them tick by tick |
| `midi2alf.py` | library: notes, voices, ALF songs from MIDI |
| `alf.py`, `alfdrums.py` | library: ALF format, model of the original player, drums |
| `Samples/` | drum samples ([origin and licence](../THIRD_PARTY.md)) |
| `hello_de.bin`, `hello_en.bin` | start menu for disks with DOS 3.3, generated from `Source Code/DOS 3.3 Disk` |
| `player_system.bin`, `player_system_en.bin` | the player MP8 with German and English texts, generated from `Source Code/MP8` |

New disks contain DOS 3.3. The tools take it from `ALFMP8.dsk` in the folder `Binaries`; if you use this folder alone, copy
that file into it. `neu ... ohne-dos` makes disks without DOS.

Start with

```
python3 mc16werkzeug.py neu MYDISK.dsk en
python3 mc16konv.py song.mod --disk MYDISK.dsk
```
