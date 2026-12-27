# Digitale Samples und Rechteckmusik auf der ALF MC16 (Apple II)
[English](README.md)

(2026) VMM - Vintage Micro Music. Diese Entwicklung entstand mit Unterstützung von Claude.AI (Opus 5.6).

Die ALF MC16 ist eine Musikkarte für den Apple II von 1978. Gebaut wurde sie nur für Rechtecktöne. Dieses Projekt spielt auf ihr
aufgenommenes Schlagzeug und andere Klänge, zusammen mit bis zu sieben Rechteckstimmen und ohne jeden Umbau der Hardware. Es spielt
auch originale ALF-Songs und wandelt MIDI-Dateien und Tracker-Module um (MOD, S3M, XM, OctaMED).

| Ordner | Inhalt |
|---|---|
| [`Binaries`](Binaries) | Disketten-Abbilder für den Apple II und Beispieldateien |
| [`PC Tools`](PC%20Tools) | Konverter und Werkzeuge für einen Rechner mit Python 3, mit den Schlagzeug-Samples |
| [`Source Code`](Source%20Code) | kommentierte Quellen (Englisch), Bauprogramm, Emulator und Prüfungen |
| [`Apps`](Apps) | zwei Programme mit Fenster (Deutsch und Englisch) für macOS, Windows und Linux: VMM Disk Studio (Konverter und Disketten) und VMM Editor (Noten, Hüllkurven und Samples eines Songs) |
| [`Demos`](Demos) | Demo-Disketten mit Titelbild und Musik |
| [`HOW-TO`](HOW-TO) | Anleitungen Schritt für Schritt auf Deutsch und Englisch |
| [`Dokumentation`](Dokumentation) | sechs PDF-Dokumente, alle auf Deutsch und Englisch |
| [`Schematics`](Schematics) | Schaltung und Platine der Karte |
| [`ALF Manuals`](ALF%20Manuals) | Originalhandbuch |
| [`Archiv`](Archiv) | frühere Stände des Projekts als ZIP-Dateien |

## Schnellstart

**Am Apple II** (II+ mit 48 KB oder IIe mit 64 oder 128 KB, 1 MHz, Disk II, eine bis drei MC16): Schreibe `Binaries/MP8.dsk` auf eine
Diskette oder in einen Disketten-Emulator und boote sie. Ein Menü zeigt zwei Player: **MP8.MC** für Songs mit Samples und **AMP** für
originale ALF-Songs. Die Tasten A und M wechseln zwischen ihnen. Die Pfeiltasten wählen einen Song, RETURN spielt ihn, F spielt einen nach dem
anderen, O zeigt die Optionen. Lege `MC16SONGS.dsk` oder eine DOS-3.3-Diskette mit ALF-Songs in Laufwerk 2 und drücke D.

**Mit ProDOS** (ab 64 KB; 3,5-Zoll-Laufwerk, Festplatte oder Speicherkarte): `Binaries/MP8.po` ist ein startfähiges Volume von 800 KB.

**Mit Fenster:** VMM Disk Studio und VMM Editor brauchen Python 3.9 bis 3.14. Auf dem Mac Terminal öffnen, `bash` eingeben, `Apps/build.command` ins
Fenster ziehen und Return drücken; unter Linux dieselbe Datei mit `bash` starten, unter Windows `Apps/build.bat` doppelklicken.
Einzelheiten: [LIESMICH (Deutsch).txt](Apps/LIESMICH%20(Deutsch).txt).

**Am PC mit Befehlen** (Python 3, keine weiteren Pakete):

```
cd "PC Tools"
python3 mc16werkzeug.py neu MEINE.dsk                       neue Diskette mit Playern
python3 mc16konv.py song.mid --disk MEINE.dsk               MIDI umwandeln und dazulegen
python3 mc16konv.py song.mod --disk MEINE.dsk               ebenso ein Modul
python3 mc16werkzeug.py neu MEINE.po                        800 KB mit ProDOS
```

## Neue Architektur (MP8.MC 2.1)

- Ein Song (Format MC16SONG8) besteht aus **Noten und Instrumenten** statt aus einer Liste aller Schreibzugriffe auf die Karte. Die Songdaten brauchen
  etwa ein Fünftel des Speichers, und fertige Songs lassen sich wieder bearbeiten.
- **Zwei DACs spielen Samples mit 15.945 Hz** statt drei mit 13.790 Hz. Der dritte ist eine siebte Rechteckstimme. Der Konverter verteilt das
  Schlagzeug auf beide Kanäle.
- Die Hüllkurven haben 125 Schritte pro Sekunde, und Noten setzen genauer ein.
- Ab Version 2.2 können Songs **128 KB** nutzen: 80,5 KB für Noten und Samples statt 44,25 KB bei 64 KB. 48 KB und 64 KB funktionieren wie bisher.

Warum so entschieden wurde und welche anderen Wege geprüft wurden, erklärt
[Dokument 6](Dokumentation/6%20Die%20neue%20Architektur%20von%20MP8%20%28Deutsch%29.pdf).

Songs aus früheren Versionen spielt der Player **nicht**: Wandle die Originaldateien neu um. Der VMM Editor öffnet seine eigenen Dateien (`.VME`) ab
Version 1.2. Der vollständige frühere Stand liegt in [`Archiv`](Archiv). Originale ALF-Songs sind nicht betroffen.

## Dokumentation

1. [ALF-Musikdateiformat](Dokumentation/1%20ALF-Musikdateiformat%20%28Deutsch%29.pdf)
2. [MC16 Song- und Sample-Format](Dokumentation/2%20MC16%20Song-%20und%20Sample-Format%20%28Deutsch%29.pdf)
3. [Samples auf der MC16](Dokumentation/3%20Samples%20auf%20der%20MC16%20%28Deutsch%29.pdf)
4. [MP8: Bedienung und Technik](Dokumentation/4%20MP8%20Bedienung%20und%20Technik%20%28Deutsch%29.pdf)
5. [Konverter und Werkzeuge](Dokumentation/5%20Konverter%20und%20Werkzeuge%20%28Deutsch%29.pdf)
6. [Die neue Architektur von MP8](Dokumentation/6%20Die%20neue%20Architektur%20von%20MP8%20%28Deutsch%29.pdf)

## Stand der Tests

**MP8.MC 2.2, AMP 1.3, VMM Disk Studio 4.4 und VMM Editor 2.2 sind im Emulator geprüft, aber noch nicht auf einem echten Apple II.** Der Emulator
bildet den Kopf eines echten Laufwerks nach und protokolliert jeden Schreibzugriff auf die Karten. Alle Songs der Disketten liefen mit 48, 64 und
128 KB und mit einer, zwei und drei Karten wie geplant. Die vorigen Versionen (MP8.MC 1.7, AMP 1.1) sind auf einem Apple IIe mit 128 KB und drei Karten
und auf einem Apple II+ mit 64 KB bestätigt. Auf echter Hardware nicht getestet: 48 KB, OctaMED-Dateien und der Start von einem Controller in einem
anderen Slot als 6. Rückmeldungen sind willkommen.

## Lizenzen

Das Projekt steht unter der [GNU General Public License, Version 2](LICENSE). Die originale ALF-Software, die Songs und Handbücher stammen von
**ALF Products Inc.** Sie sind mit Erlaubnis des Rechteinhabers enthalten, unter der Bedingung, dass die Quelle genannt wird. Zur Herkunft der
Schlagzeug-Samples und zu bewusst nicht enthaltenen Teilen siehe [THIRD_PARTY.md](THIRD_PARTY.md) (Englisch).
