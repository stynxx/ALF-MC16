# PC Tools
[Deutsch](#deutsch)

Converter and tools for a computer with Python 3; no other packages are necessary. The files need each other and must
stay in one folder. This is the only copy in the repository: the apps, the build script, the tests and the
documentation use it as well. Documentation: [Document 5](../Dokumentation/5%20Converters%20and%20Tools.pdf).

| File | Purpose |
|---|---|
| `mc16konv.py` | converter: MIDI, modules (MOD, S3M, XM, OctaMED) and ALF songs to songs for the player MP8.MC |
| `mc16werkzeug.py` | makes player disks, manages files on them, shows songs as text |
| `alfconv.py` | converts between ALF, MIDI and MP3 |
| `dos33.py` | library: disk images with DOS 3.3 |
| `prodos.py`, `prodisk.py` | library: ProDOS volumes, and songs on them |
| `midifile.py` | library: reads and writes MIDI files |
| `tracker.py` | library: reads MOD, S3M, XM and OctaMED files and plays them tick by tick |
| `mp8song.py` | library: the song format MC16SONG8, writes and reads song files |
| `vme.py` | library: songs as notes for VMM Editor, files `.VME` |
| `midi2alf.py` | library: notes, voices, ALF songs from MIDI |
| `alf.py`, `alfdrums.py` | library: ALF format, model of the original player, drums |
| `Samples/` | drum samples ([origin and licence](../THIRD_PARTY.md)) |
| `hello_….bin`, `startup_….bin` | start menu for disks with DOS 3.3 and with ProDOS, generated from `Source Code/DOS 3.3 Disk` |
| `mp8mc_….bin`, `amp_….bin` | the players MP8.MC and AMP for DOS 3.3 and ProDOS with German and English texts, generated from `Source Code/MP8` |

New disks contain DOS 3.3. The tools take it from `ALFMP8.dsk` in the folder `Binaries`, and ProDOS from `MP8.po`; if you
use this folder alone, copy these files into it. `neu ... ohne-dos` makes disks without DOS.

Start with

```
python3 mc16werkzeug.py neu MYDISK.dsk en
python3 mc16konv.py song.mod --disk MYDISK.dsk
```

## Deutsch

Konverter und Werkzeuge für einen Rechner mit Python 3; weitere Pakete sind nicht nötig. Die Dateien brauchen einander und müssen in einem Ordner
bleiben. Dies ist die einzige Fassung im Repository: Auch die Programme mit Fenster, das Bauprogramm, die Prüfungen und die Dokumentation benutzen sie.
Dokumentation: [Dokument 5](../Dokumentation/5%20Konverter%20und%20Werkzeuge%20%28Deutsch%29.pdf).

| Datei | Zweck |
|---|---|
| `mc16konv.py` | Konverter: MIDI, Module (MOD, S3M, XM, OctaMED) und ALF-Songs zu Songs für den Player MP8.MC |
| `mc16werkzeug.py` | legt Player-Disketten an, verwaltet Dateien darauf, zeigt Songs als Text |
| `alfconv.py` | wandelt zwischen ALF, MIDI und MP3 um |
| `Samples/` | Schlagzeug-Samples ([Herkunft und Lizenz](../THIRD_PARTY.md), Englisch) |
| übrige `.py` | Bibliotheken für Disketten, Musikdateien und Song-Formate |
| `….bin` | Startmenüs und Player für neue Disketten, erzeugt aus `Source Code` |

Neue Disketten enthalten DOS 3.3. Die Werkzeuge nehmen es aus `ALFMP8.dsk` im Ordner `Binaries`, ProDOS aus `MP8.po`. Wer nur diesen Ordner benutzt,
kopiert beide Dateien hinein. `neu ... ohne-dos` legt Disketten ohne DOS an. So geht es los:

```
python3 mc16werkzeug.py neu MEINE.dsk
python3 mc16konv.py song.mod --disk MEINE.dsk
```
