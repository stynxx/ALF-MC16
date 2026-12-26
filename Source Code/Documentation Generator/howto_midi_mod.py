# (2026) VMM - Vintage Micro Music
"""Text and figures of the step-by-step guide in English and German. build_docs.py turns it into two PDF files in HOW-TO."""

import re

from layout import *

def make(lang):
    de=lang=='de'; L=lambda e,d_: d_ if de else e
    d=Doc(L('MIDI and MOD to the ALF MC16 - Step by Step (English)','MIDI und MOD auf der ALF MC16 - Schritt fuer Schritt (Deutsch)'),L('From MIDI and MOD Files to the ALF MC16','Von MIDI- und MOD-Dateien zur ALF MC16'),L('Step by step on an Apple IIe with three MC16 cards, using AXEL_F.MID and 6BEAT.MOD as examples','Schritt für Schritt auf einem Apple IIe mit drei MC16-Karten, am Beispiel von AXEL_F.MID und 6BEAT.MOD'),0)
    P=lambda e,g:d.p(L(e,g)); H=lambda e,g,**k:d.h2(L(e,g),**k); H3=lambda e,g:d.h3(L(e,g))
    def cmd(t): d.pre(t)
    P(
      'This guide converts a MIDI file and an Amiga module on a PC, puts both on one disk and plays them on the Apple IIe. All commands and outputs shown here come from a real run with these two files.',
      'Diese Anleitung wandelt eine MIDI-Datei und ein Amiga-Modul am PC um, bringt beide auf eine Diskette und spielt sie auf dem Apple IIe ab. Alle Befehle und Ausgaben stammen aus einem echten Durchlauf mit diesen beiden Dateien.')
    g=Svg(640,176)
    g.text(12,16,'PC',12.5,weight=600); g.text(442,16,'Apple IIe',12.5,weight=600)
    g.box(8,28,104,40,['AXEL_F.MID','MIDI'],T0); g.box(8,84,104,40,['6BEAT.MOD',L('Amiga module','Amiga-Modul')],T0)
    g.box(150,48,120,56,['mc16konv.py',L('converts','wandelt um')],T2); g.arrow((112,48),(130,48),(130,68),(148,68)); g.arrow((112,104),(130,104),(130,86),(148,86))
    g.box(308,48,104,56,['MYSONGS.dsk',L('disk image','Disketten-Abbild')],T3); g.arrow((270,76),(306,76))
    g.box(442,48,88,56,[L('disk in','Diskette in'),L('drive 1','Laufwerk 1')],T3,bold=False); g.arrow((412,76),(440,76))
    g.box(556,48,78,56,['MP8','3 × MC16'],T1); g.arrow((530,76),(554,76))
    g.box(442,128,192,40,[L('MIDI2ALF: convert MIDI','MIDI2ALF: MIDI direkt'),L('on the Apple itself (section 6)','auf dem Apple (Abschnitt 6)')],T1,size=11.5); g.line([(60,124),(60,148),(130,148)],SUB,1.2,dash='4 3') if False else None
    g.line([(60,68),(60,84)],'none'); g.arrow((4,48),(4,148),(440,148),dash='4 3'); g.line([(8,48),(4,48)],SUB,1.4); g.text(230,142,L('only for MIDI','nur für MIDI'),11,'middle',SUB)
    d.fig(g,L('The two ways. The upper way is the main subject: it works for both file types and uses recorded drums.','Die beiden Wege. Der obere ist das Hauptthema: Er funktioniert für beide Dateiarten und nutzt aufgenommenes Schlagzeug.'))
    d.note(L('<b>With a window instead of commands.</b> On a Mac, <b>VMM Studio</b> (folder <code>Mac App</code>) does steps 1 to 7 by drag and drop and plays the result before you copy the disk.','<b>Mit Fenster statt Befehlen.</b> Auf dem Mac erledigt <b>VMM Studio</b> (Ordner <code>Mac App</code>) die Schritte 1 bis 7 mit Ziehen und Ablegen und spielt das Ergebnis vor, bevor du die Diskette kopierst.'))
    # 1
    H('What you need','Was wird gebraucht?')
    d.table([L('Item','Teil'),L('Details','Einzelheiten')],[
     ['Apple II',L('This guide uses an Apple IIe with 64 or 128 KB at 1 MHz (switch off accelerators) and a Disk II controller in slot 6. An Apple II+ with 48 KB works as well, see step 6.','Diese Anleitung verwendet einen Apple IIe mit 64 oder 128 KB bei 1 MHz (Beschleuniger ausschalten) und einem Disk-II-Controller in Slot 6. Ein Apple II+ mit 48 KB geht auch, siehe Schritt 6.')],
     [L('3 × ALF MC16','3 × ALF MC16'),L('in slots 2, 3 and 4, connected to an amplifier','in den Slots 2, 3 und 4, an einen Verstärker angeschlossen')],
     ['PC',L('Windows, macOS or Linux with Python 3. No other packages are necessary.','Windows, macOS oder Linux mit Python 3. Weitere Pakete sind nicht nötig.')],
     [L('A way to the Apple','Weg zum Apple'),L('for example a floppy emulator that reads <code>.dsk</code> files, or a transfer program such as ADTPro that writes the image to a real disk','zum Beispiel ein Disketten-Emulator, der <code>.dsk</code>-Dateien liest, oder ein Übertragungsprogramm wie ADTPro, das das Abbild auf eine echte Diskette schreibt')],
     [L('Music files','Musikdateien'),'<code>AXEL_F.MID</code>, <code>6BEAT.MOD</code>']],None,widths=[24,76])
    d.table([L('Program','Programm'),L('Runs on','Läuft auf'),L('Purpose','Aufgabe')],[
     ['<code>mc16konv.py</code>','PC',L('converter: MIDI and modules to songs for the player MP8.MC','Konverter: MIDI und Module zu Songs für den Player MP8.MC')],
     ['<code>mc16werkzeug.py</code>','PC',L('creates disk images, shows and copies files','erzeugt Disketten-Abbilder, zeigt und kopiert Dateien')],
     ['MP8.MC','Apple II',L('plays the converted songs; is on every disk made with <code>mc16werkzeug.py</code>','spielt die umgewandelten Songs; ist auf jeder mit <code>mc16werkzeug.py</code> erzeugten Diskette')],
     ['AMP','Apple II',L('ALF Music Player: plays classic ALF songs; on the same disk','ALF Music Player: spielt klassische ALF-Songs; auf derselben Diskette')],
     ['MIDI2ALF','Apple II',L('only for section 6: converts MIDI on the Apple; on <code>ALFMUSIC.dsk</code>','nur für Abschnitt 6: wandelt MIDI auf dem Apple um; auf <code>ALFMUSIC.dsk</code>')]],L('The programs. All are in the repository.','Die Programme. Alle sind im Repository enthalten.'),widths=[26,16,58])
    # 2
    H('Folder structure on the PC','Verzeichnisstruktur am PC')
    P('Create a folder <code>ALF</code> with three subfolders for your files. Then copy the complete folder <code>PC Tools</code> from the repository into it, and the file <code>ALFMP8.dsk</code> from the folder <code>Binaries</code> into <code>PC Tools</code>; new disks get their DOS 3.3 from it. The files in <code>PC Tools</code> need each other and must stay together.',
      'Lege einen Ordner <code>ALF</code> mit drei Unterordnern für deine Dateien an. Kopiere dann den kompletten Ordner <code>PC Tools</code> aus dem Repository hinein und die Datei <code>ALFMP8.dsk</code> aus dem Ordner <code>Binaries</code> nach <code>PC Tools</code>; von ihr bekommen neue Disketten ihr DOS 3.3. Die Dateien in <code>PC Tools</code> brauchen einander und müssen zusammenbleiben.')
    T=[('ALF/',''),('├── PC Tools/',L('from the repository, unchanged','aus dem Repository, unverändert')),('│   ├── mc16konv.py',L('the converter','der Konverter')),('│   ├── mc16werkzeug.py',L('the disk tool','das Disketten-Werkzeug')),('│   ├── mp8mc_….bin, amp_….bin',L('the players, copied to new disks','die Player, kommen auf neue Disketten')),('│   ├── ALFMP8.dsk',L('from the folder Binaries','aus dem Ordner Binaries')),('│   ├── Samples/',L('drum sounds for MIDI files','Schlagzeugklänge für MIDI-Dateien')),('│   └── …',L('further program parts','weitere Programmteile')),('├── Music/',L('your source files','deine Quelldateien')),('│   ├── AXEL_F.MID',''),('│   └── 6BEAT.MOD',''),('├── Disks/',L('disk images','Disketten-Abbilder')),('│   ├── MYSONGS.dsk',L('is created in step 2','entsteht in Schritt 2')),('│   └── ALFMUSIC.dsk',L('from the folder Binaries, only for section 6','aus dem Ordner Binaries, nur für Abschnitt 6')),('└── Files/',L('single song and sample files, written by the converter','einzelne Song- und Sample-Dateien des Konverters'))]
    d.pre('\n'.join(f'{a:<31}{b}'.rstrip() for a,b in T))
    P('The files in <code>Files</code> are copies. Everything the Apple needs is on the disk image.','Die Dateien in <code>Files</code> sind Kopien. Alles, was der Apple braucht, steht im Disketten-Abbild.')
    # 3
    H('Conversion on the PC','Umwandlung am PC')
    H3('Step 1: Open the command line','Schritt 1: Kommandozeile öffnen')
    P('Open a terminal (on Windows: PowerShell or command prompt) and change to the folder <code>PC Tools</code>. All following commands are typed there.','Öffne ein Terminal (unter Windows: PowerShell oder Eingabeaufforderung) und wechsle in den Ordner <code>PC Tools</code>. Dort werden alle folgenden Befehle eingegeben.')
    cmd('cd "ALF/PC Tools"\npython3 --version')
    P('The second command must answer with a version number that begins with 3. On Windows, type <code>py</code> instead of <code>python3</code> in all commands.','Der zweite Befehl muss mit einer Versionsnummer antworten, die mit 3 beginnt. Unter Windows schreibt man in allen Befehlen <code>py</code> statt <code>python3</code>.')
    H3('Step 2: Create a disk','Schritt 2: Diskette anlegen')
    cmd('python3 mc16werkzeug.py neu ../Disks/MYSONGS.dsk'+L(' en',''))
    P('The disk is bootable and already contains DOS 3.3, a start menu and the players MP8.MC and AMP. It has 410 free sectors (102 KB). (<i>neu</i> = new; <code>en</code> selects English screen texts, without it they are German.)','Die Diskette ist startfähig und enthält bereits DOS 3.3, ein Startmenü und die Player MP8.MC und AMP. Frei sind 411 Sektoren (102 KB). Mit <code>en</code> am Ende des Befehls zeigt der Player englische Texte.')
    H3('Step 3: Convert the MIDI file','Schritt 3: MIDI-Datei umwandeln')
    cmd('python3 mc16konv.py ../Music/AXEL_F.MID --disk ../Disks/MYSONGS.dsk -o ../Files')
    P('The program answers in German (long lines are wrapped here):','Das Programm antwortet (lange Zeilen sind hier umbrochen):')
    d.pre('''SONG AXEL_F: 151 s, 6 Stimmen (MMLLRR), 3 Sample-Spuren, 36220 Bytes,
     Speicher 160 von 182 Seiten, Raster 55 ms
   1 Schlaege ohne passendes Sample weggelassen (Tasten 29)
   64 verdoppelte Noten zusammengefasst
   Text: LEAD SYNTH, LEAD ECHO, MARIMBA, MARIMBA|2, VIBES, SYNTHBASS,
     PERCUSSION, HIHATS
   komprimiert mit Samples: 20404 Bytes
../Disks/MYSONGS.dsk: '''+L('329','330')+''' Sektoren frei''')
    d.table([L('Output','Ausgabe'),L('Meaning','Bedeutung')],[
     ['<code>6 Stimmen (MMLLRR)</code>',L('six square-wave voices: two in the middle, two left, two right','sechs Rechteckstimmen: zwei in der Mitte, zwei links, zwei rechts')],
     ['<code>3 Sample-Spuren</code>',L('three sample tracks, one per card; here for bass drum, hi-hat and tom','drei Sample-Spuren, eine je Karte; hier für Bassdrum, Hi-Hat und Tom')],
     ['<code>160 von 182 Seiten</code>',L('memory used on the Apple: 160 of 182 pages of 256 bytes','belegter Speicher im Apple: 160 von 182 Seiten zu 256 Bytes')],
     ['<code>Raster 55 ms</code>',L('fading notes change their volume in steps of 55 ms at least, to save memory; note starts are always accurate to 11 ms','ausklingende Töne ändern ihre Lautstärke höchstens alle 55 ms, das spart Speicher; Noteneinsätze sind immer auf 11 ms genau')],
     ['<code>1 Schlaege … weggelassen</code>',L('one drum stroke (MIDI key 29) has no matching sample and is left out','ein Schlagzeug-Schlag (MIDI-Taste 29) hat kein passendes Sample und entfällt')],
     ['<code>64 verdoppelte Noten</code>',L('64 notes were played twice at the same time and are used once','64 Noten waren gleichzeitig doppelt vorhanden und werden einmal gespielt')],
     ['<code>Text: …</code>',L('description that the player shows while the song plays, here the track names of the file; | separates the lines','Beschreibung, die der Player beim Abspielen zeigt, hier die Spurnamen der Datei; | trennt die Zeilen')],
     ['<code>komprimiert … 20404 Bytes</code>',L('song and samples are packed into one file; the player unpacks it while loading','Song und Samples stehen gepackt in einer Datei; der Player entpackt sie beim Laden')],
     ['<code>'+L('329','330')+' Sektoren frei</code>',L('free sectors on the disk','freie Sektoren auf der Diskette')]],L('How to read the output.','So liest man die Ausgabe.'),widths=[36,64])
    H3('Step 4: Convert the module','Schritt 4: Modul umwandeln')
    cmd('python3 mc16konv.py ../Music/6BEAT.MOD --disk ../Disks/MYSONGS.dsk -o ../Files')
    d.pre('''SONG 6BEAT: 192 s, 3 Stimmen (RLR), 3 Sample-Spuren, 37792 Bytes,
     Speicher 175 von 182 Seiten, Raster 55 ms
   4 Kanaele, 4 Samples uebernommen, 3 Rechteckstimmen
   Instrumente: 1:Ton, 2:Sample, 3:Sample, 4:Sample, 5:Ton, 6:Ton, 7:Ton,
     8:Ton, 10:Ton, 11:Ton, 12:Ton
   1 seltene Sample/Tonhoehe-Paare weggelassen
   Instrumente aneinander angepasst (Cent): 1 (+13), 8 (-19), 7 (-16), 10 (-42)
   sehr tiefe Instrumente um Oktaven gehoben: 1 (+1)
   ohne Zusatzwellen, sonst waere der Song kuerzer
   Text: BY 4-MAT OF ANARCHY|BASSGUITAR, FLEET-SNARE1, HIHAT20,|
     FBASSDRUM, FILTERMAJ, FILTERMIN,|ENSAMBLECHORD1, ENSAMBLECHORD2,
   komprimiert mit Samples: 17315 Bytes
../Disks/MYSONGS.dsk: '''+L('260','261')+''' Sektoren frei''')
    P('A module brings its own sounds. Modules in the formats S3M, XM and OctaMED (<code>.med</code>) are converted with the same command. The converter looks at each instrument and decides whether it stays a recorded sound (<code>Sample</code>) or becomes a square wave (<code>Ton</code>, tone):','Ein Modul bringt seine Klänge selbst mit. Module der Formate S3M, XM und OctaMED (<code>.med</code>) wandelt derselbe Befehl um. Der Konverter entscheidet für jedes Instrument, ob es ein aufgenommener Klang bleibt (<code>Sample</code>) oder ein Rechteckton wird (<code>Ton</code>):')
    d.table([L('Instrument','Instrument'),L('Name in the module','Name im Modul'),L('Becomes','Wird zu')],[
     ['1','bassguitar',L('square wave','Rechteckton')],['2','fleet-snare1','Sample'],['3','hihat20','Sample'],['4','fbassdrum','Sample'],['5, 6','filtermaj, filtermin',L('square wave','Rechteckton')],['7, 8','ensamblechord1, ensamblechord2',L('square wave','Rechteckton')],['10, 11, 12','artofnoise, panpipe, longsynth',L('square wave','Rechteckton')]],L('Instruments of 6BEAT.MOD. The three drums need four sample files because one is played at two pitches.','Instrumente von 6BEAT.MOD. Die drei Trommeln brauchen vier Sample-Dateien, weil eine in zwei Tonhöhen gespielt wird.'),widths=[20,46,34])
    P('The last lines say: one rarely used sample was left out, some instruments were tuned to each other, the very low bass was raised by one octave, and free voices are not used, because that would shorten the song. The text comes from the instrument names; <code>--text "LINE 1|LINE 2"</code> replaces it. Of chord samples such as number 7 only the lowest tone is therefore played. With <code>--samples</code> you name the instruments that shall stay samples:','Die letzten Zeilen bedeuten: Ein selten benutztes Sample fehlt, einige Instrumente wurden aneinander angepasst, der sehr tiefe Bass wurde um eine Oktave angehoben, und freie Stimmen bleiben ungenutzt, weil der Song sonst kürzer würde. Der Text stammt aus den Instrumentennamen; <code>--text "ZEILE 1|ZEILE 2"</code> ersetzt ihn. Von Akkord-Samples wie Nummer 7 erklingt deshalb nur der tiefste Ton. Mit <code>--samples</code> gibst du an, welche Instrumente Samples bleiben sollen:')
    cmd('python3 mc16konv.py ../Music/6BEAT.MOD --samples 2,3,4,7 -o ../Files')
    P('Samples need much memory. In this case the program reports <code>auf 141 von 192 s gekuerzt</code>: the song is cut to 141 of 192 seconds. Add <code>--disk ../Disks/MYSONGS.dsk</code> only if you like the result; it replaces the first version.','Samples brauchen viel Speicher. In diesem Fall meldet das Programm <code>auf 141 von 192 s gekuerzt</code>, der Song endet also früher. Hänge <code>--disk ../Disks/MYSONGS.dsk</code> nur an, wenn du diese Fassung haben willst; sie ersetzt die erste.')
    P('More options help with modules: <code>--voller</code> always uses free voices for chord tones, fifths and octaves. This sounds fuller, but the song gets shorter (here 150 seconds). <code>--einfach</code> never does. <code>--ohne-instrumente 3,8</code> and <code>--ohne-kanaele 2</code> leave out instruments or channels. <code>--oktave 1</code> moves all square waves up by one octave. <code>--von 10 --bis 70</code> converts only the part from second 10 to 70. The options for channels, octave and part also work for MIDI files.','Weitere Optionen helfen bei Modulen: <code>--voller</code> nutzt freie Stimmen immer für Akkordtöne, Quinten und Oktaven. Das klingt voller, der Song wird aber kürzer (hier 150 Sekunden). <code>--einfach</code> tut das nie. <code>--ohne-instrumente 3,8</code> und <code>--ohne-kanaele 2</code> lassen Instrumente oder Kanäle weg. <code>--oktave 1</code> verschiebt alle Rechtecktöne um eine Oktave nach oben. <code>--von 10 --bis 70</code> wandelt nur den Teil von Sekunde 10 bis 70 um. Die Optionen für Kanäle, Oktave und Ausschnitt gelten auch für MIDI-Dateien.')
    P('With the option <code>--wav</code> the converter also writes a preview for the PC to the folder <code>Files</code>. This needs the additional Python package NumPy.','Mit der Option <code>--wav</code> schreibt der Konverter zusätzlich eine Hörprobe für den PC in den Ordner <code>Files</code>. Dafür ist das Python-Paket NumPy nötig.')
    H3('Step 5 (optional): MIDI as a classic ALF song','Schritt 5 (optional): MIDI als klassischer ALF-Song')
    cmd('python3 mc16konv.py ../Music/AXEL_F.MID --alf --disk ../Disks/MYSONGS.dsk -o ../Files')
    P('This creates <code>M:AXEL_F</code> in the original ALF format, with square waves only. It needs 3.5 KB instead of 36 KB. The output says that 1,024 drum notes are missing, because the MC16 cannot make noise in this format. It is interesting for comparison.','So entsteht zusätzlich <code>M:AXEL_F</code> im ursprünglichen ALF-Format, nur mit Rechtecktönen. Der Song braucht 3,5 KB statt 36 KB. Laut Ausgabe fehlen 1024 Schlagzeugnoten, weil die MC16 in diesem Format kein Rauschen erzeugen kann. Zum Vergleich ist das interessant.')
    H3('Step 6 (optional): Other computers','Schritt 6 (optional): Andere Rechner')
    P('Without further options the converter works for 64 KB. The option <code>--ziel</code> (target) selects the memory of the computer: 48 for the Apple II+, 64, or 128 for the Apple IIe with extended memory. Several versions may be on one disk, for example with <code>--ziel 48,128</code>. The player shows the title once and loads the best version.','Ohne weitere Angabe rechnet der Konverter mit 64 KB. Die Option <code>--ziel</code> wählt den Speicher des Rechners: 48 für den Apple II+, 64, oder 128 für den Apple IIe mit erweitertem Speicher. Mehrere Fassungen dürfen auf einer Diskette liegen, zum Beispiel mit <code>--ziel 48,128</code>. Der Player zeigt den Titel einmal und lädt die beste Fassung.')
    d.table([L('Song','Song'),'48 KB','64 KB','128 KB'],[['AXEL_F',L('first 100 s','die ersten 100 s'),L('complete (151 s), fades in steps of 55 ms','ganz (151 s), Ausklang in Schritten von 55 ms'),L('complete, fades in steps of 11 ms','ganz, Ausklang in Schritten von 11 ms')],['6BEAT',L('first 91 s','die ersten 91 s'),L('complete (192 s), 3 square-wave voices','ganz (192 s), 3 Rechteckstimmen'),L('complete, 5 square-wave voices, fades in steps of 11 ms','ganz, 5 Rechteckstimmen, Ausklang in Schritten von 11 ms')]],L('The two examples on the three kinds of computer.','Die beiden Beispiele auf den drei Rechnerarten.'),widths=[14,20,33,33])
    H3('Step 7: Check the disk','Schritt 7: Diskette prüfen')
    cmd('python3 mc16werkzeug.py liste ../Disks/MYSONGS.dsk')
    d.pre('  '+L('5','4')+''' Sektoren  HELLO
 55 Sektoren  MP8.MC
 26 Sektoren  AMP
 81 Sektoren  SONG AXEL_F
 69 Sektoren  SONG 6BEAT
 15 Sektoren  M:AXEL_F
'''+L('245','246')+' Sektoren frei')
    P('<code>HELLO</code> is the start menu. <code>MP8.MC</code> plays the files <code>SONG</code>, <code>AMP</code> the files <code>M:</code>. Every song is one file that contains its samples. (<i>liste</i> = list) Players from before MP8 V1.2 cannot read these files. For them, add <code>--getrennt</code> (separate) in steps 3 and 4: the samples then become files of their own.','<code>HELLO</code> ist das Startmenü. <code>MP8.MC</code> spielt die Dateien <code>SONG</code>, <code>AMP</code> die Dateien <code>M:</code>. Jeder Song ist eine Datei, die ihre Samples enthält. Player vor MP8 V1.2 können diese Dateien nicht lesen. Für sie hängst du in den Schritten 3 und 4 <code>--getrennt</code> an, dann werden die Samples eigene Dateien.')
    # 4
    H('Bring the disk to the Apple','Die Diskette zum Apple bringen')
    d.ul(L('<b>Floppy emulator:</b> copy <code>Disks/MYSONGS.dsk</code> to its memory card and select the image for drive 1.','<b>Disketten-Emulator:</b> <code>Disks/MYSONGS.dsk</code> auf die Speicherkarte kopieren und das Abbild für Laufwerk 1 wählen.'),L('<b>Real disk:</b> write the image to an empty 5.25-inch disk with your transfer program. The image is a normal DOS 3.3 image with 35 tracks (140 KB, DOS sector order).','<b>Echte Diskette:</b> das Abbild mit dem Übertragungsprogramm auf eine leere 5,25-Zoll-Diskette schreiben. Es ist ein normales DOS-3.3-Abbild mit 35 Spuren (140 KB, DOS-Sektorfolge).'))
    # 5
    H('On the Apple IIe','Am Apple IIe')
    H3('Step 8: Cards and connections','Schritt 8: Karten und Anschlüsse')
    g=Svg(640,196)
    for i in range(1,8):
        x=14+62*(i-1); c={2:T3,3:T3,4:T3,6:T0}.get(i,'#fff'); g.box(x,30,54,74,[f'Slot {i}']+({2:['MC16'],3:['MC16'],4:['MC16'],6:['Disk II']}.get(i,[])),c,size=11)
    for i,(x,t) in enumerate(((103,L('left','links')),(165,L('middle','Mitte')),(227,L('right','rechts')))): g.arrow((x,104),(x,136)); g.text(x,152,t,11.5,'middle',weight=600)
    g.text(14,20,L('slots of the Apple IIe','Slots des Apple IIe'),11.5,color=SUB)
    g.box(466,30,166,74,[L('Amplifier','Verstärker'),L('left input: slot 2 + slot 3','Eingang links: Slot 2 + Slot 3'),L('right input: slot 4 + slot 3','Eingang rechts: Slot 4 + Slot 3')],T1,size=11.5)
    g.text(14,182,L('The card in the middle is mixed to both sides.','Die mittlere Karte wird auf beide Seiten gemischt.'),11.5,color=SUB)
    d.fig(g,L('Arrangement for three cards. If your cables are the other way round, press P in the player.','Anordnung für drei Karten. Sind deine Kabel andersherum angeschlossen, drücke im Player P.'))
    H3('Step 9: Start the player','Schritt 9: Player starten')
    P('Insert the disk in drive 1 and switch the Apple on. A menu appears; RETURN starts MP8.MC. The player finds out how much memory there is and shows the list:','Lege die Diskette in Laufwerk 1 und schalte den Apple ein. Ein Menü erscheint, RETURN startet MP8.MC. Der Player stellt fest, wie viel Speicher da ist, und zeigt die Liste:')
    scr=['MP8.MC V1.6 (2026) VMM               64K',L('CARDS 3   SLOT 234  DISK S6 D1 CONT NO','KARTEN 3  SLOT 234  DISK S6 D1 FORT NEIN'),L('O:OPTIONS  L:READ DISK  A:AMP  ESC:QUIT','O:OPTIONEN  L:LESEN  A:AMP  ESC:NEUSTART'),'-'*40,'','     MP8C   AXEL_F                  64K','     MP8C   6BEAT                   64K','','','','-'*40,L(' PLAYING 0:15 / 2:30  ANY KEY STOPS',' SPIELT  0:15 / 2:30  JEDE TASTE STOPPT'),'LEAD SYNTH, LEAD ECHO, MARIMBA, MARIMBA','2, VIBES, SYNTHBASS, PERCUSSION, HIHATS']
    d.screen(scr,5,L('The player with the new disk while AXEL_F plays (redrawn from the emulator, blank lines shortened).','Der Player mit der neuen Diskette, während AXEL_F spielt (nach dem Emulator gezeichnet, Leerzeilen gekürzt).'))
    P('The settings for three cards in slots 2, 3 and 4 are already correct after starting. Otherwise press <b>K</b> for the number of cards and <b>S</b> for the first slot. <b>O</b> shows all settings on a page of their own.','Die Einstellung für drei Karten in den Slots 2, 3 und 4 ist nach dem Start schon richtig. Sonst wählt <b>K</b> die Anzahl der Karten und <b>S</b> den ersten Slot. <b>O</b> zeigt alle Einstellungen auf einer eigenen Seite.')
    H3('Step 10: Test the cards','Schritt 10: Karten testen')
    P('Press <b>T</b>. The player sounds every channel of every card in turn and shows slot and channel on the screen. If a card is silent, check its slot and cable. If left and right are exchanged, press <b>P</b>.','Drücke <b>T</b>. Der Player lässt nacheinander jeden Kanal jeder Karte erklingen und zeigt Slot und Kanal an. Bleibt eine Karte stumm, prüfe Slot und Kabel. Sind links und rechts vertauscht, drücke <b>P</b>.')
    H3('Step 11: Play','Schritt 11: Abspielen')
    d.ul(L('Select a song with the <b>arrow keys</b> and press <b>RETURN</b>.','Mit den <b>Pfeiltasten</b> einen Song wählen und <b>RETURN</b> drücken.'),L('The player loads song and samples. During playback the drive is off. The screen shows the elapsed time, the length and the description.','Der Player lädt Song und Samples. Während der Wiedergabe steht das Laufwerk. Der Bildschirm zeigt die gespielte Zeit, die Länge und die Beschreibung.'),L('<b>Any key</b> stops the music. <b>F</b> switches “continue” on or off: the next song then follows by itself.','<b>Jede Taste</b> beendet die Musik. <b>F</b> schaltet „Fortsetzen“ ein oder aus: Dann folgt der nächste Song von selbst.'),L('<b>A</b> changes to the player AMP, which shows <code>ALF AXEL_F</code> from step 5; <b>M</b> leads back. Compare both: the first has recorded drums, the second only square waves.','<b>A</b> wechselt zum Player AMP, der <code>ALF AXEL_F</code> aus Schritt 5 zeigt; <b>M</b> führt zurück. Vergleiche beide: Der erste hat aufgenommenes Schlagzeug, der zweite nur Rechtecktöne.'),ol=True)
    d.note(L('<b>Song disks for another player disk.</b> Any disk with MP8 from V1.2 plays the new songs: insert <code>MYSONGS.dsk</code> in drive 1 and press <b>L</b> (read disk), or put it into drive 2 and press <b>D</b>. <b>C</b> switches to a disk controller in another slot.','<b>Mit einer anderen Startdiskette.</b> Jede Diskette mit MP8 ab V1.2 spielt die neuen Songs: <code>MYSONGS.dsk</code> in Laufwerk 1 einlegen und <b>L</b> (Disk lesen) drücken, oder in Laufwerk 2 einlegen und <b>D</b> drücken. <b>C</b> wechselt zu einem Disketten-Controller in einem anderen Slot.'))
    # 6
    H('Alternative: convert the MIDI file on the Apple','Alternative: MIDI-Datei auf dem Apple umwandeln')
    P('The program MIDI2ALF does the whole conversion on the Apple. The result is a classic ALF song without samples. MOD files cannot be converted there. The PC is only needed to copy the MIDI file to the disk. The disk needs space for the MIDI file (104 sectors) and the song, so a demo song is deleted first:','Das Programm MIDI2ALF erledigt die ganze Umwandlung auf dem Apple. Das Ergebnis ist ein klassischer ALF-Song ohne Samples. MOD-Dateien lassen sich dort nicht umwandeln. Der PC wird nur gebraucht, um die MIDI-Datei auf die Diskette zu kopieren. Sie braucht 104 Sektoren, dazu kommt der Song. Deshalb wird zuerst ein Demo-Song gelöscht:')
    cmd('python3 mc16werkzeug.py loesche ../Disks/ALFMUSIC.dsk "SONG STERNENFLUG"\npython3 mc16werkzeug.py setze ../Disks/ALFMUSIC.dsk "AXEL_F.MID" ../Music/AXEL_F.MID')
    P('Work on a copy of the disk image. (<i>loesche</i> = delete, <i>setze</i> = put.) The disk contains no DOS: boot a DOS 3.3 disk first, insert <code>ALFMUSIC.dsk</code> and type <code>RUN HELLO</code>. (<code>ALFMP8.dsk</code> has the same content and starts by itself.) Choose <b>1</b> (MIDI2ALF) in the menu and answer the questions:','Arbeite mit einer Kopie des Abbilds. Die Diskette enthält kein DOS: Boote zuerst eine DOS-3.3-Diskette, lege dann <code>ALFMUSIC.dsk</code> ein und gib <code>RUN HELLO</code> ein. (<code>ALFMP8.dsk</code> hat denselben Inhalt und startet von selbst.) Wähle im Menü <b>1</b> (MIDI2ALF) und beantworte die Fragen. Die Texte auf dieser Diskette sind englisch:')
    d.table([L('Question on the screen','Frage auf dem Bildschirm'),L('Answer','Antwort'),L('Meaning','Bedeutung')],[
     ['<code>CARD: 1=MC1 2=MC16 ?</code>','2','ALF MC16'],['<code>NUMBER OF MC16 CARDS 1-3 ?</code>','3',L('three cards','drei Karten')],['<code>DRUMS Y/N ?</code>','Y',L('play toms and bass drum as tones','Toms und Bassdrum als Töne spielen')],['<code>MIDI FILE IN DRIVE 1/2 ?</code>','1',L('drive with the MIDI file','Laufwerk mit der MIDI-Datei')],['<code>MIDI FILE (RETURN=CATALOG):</code>','AXEL_F.MID',L('RETURN alone shows the directory','RETURN allein zeigt das Verzeichnis')],['<code>CHANNELS (RETURN=ALL …):</code>','RETURN',L('use all MIDI channels','alle MIDI-Kanäle verwenden')],['<code>WRITE TO: 1=SAME DISK …</code>','1',L('save on the same disk','auf derselben Diskette speichern')],['<code>SONG NAME (RETURN=AXEL_F)</code>','RETURN',L('the song is called <code>M:AXEL_F</code>','der Song heißt <code>M:AXEL_F</code>')]],None,widths=[42,18,40])
    P('The conversion takes about two and a half minutes. A bar shows the progress. At the end the screen looks like this:','Die Umwandlung dauert etwa zweieinhalb Minuten. Ein Balken zeigt den Fortschritt. Am Ende steht auf dem Bildschirm:')
    d.screen(['AXEL_F.MID -> M:AXEL_F','','1/3 READING MIDI','######################### 100%','2025 NOTES','2/3 ASSIGNING VOICES','######################### 100%','3/3 WRITING','######################### 100%','DONE: M:AXEL_F','10559 BYTES, 7 PARTS, TEMPO 239','1023 DRUM HITS NOT POSSIBLE (NOISE)','ANOTHER FILE Y/N ?'],-1,L('Result of MIDI2ALF for AXEL_F.MID (redrawn, remaining time omitted).','Ergebnis von MIDI2ALF für AXEL_F.MID (nachgezeichnet, ohne Restzeit).'))
    P('Answer <b>N</b> to return to the menu, choose <b>2</b> (AMP) and play <code>ALF AXEL_F</code> as in step 11.','Mit <b>N</b> geht es zurück ins Menü. Wähle dort <b>2</b> (AMP) und spiele <code>ALF AXEL_F</code> wie in Schritt 11 ab.')
    # 7
    H('If something does not work','Wenn etwas nicht klappt')
    d.table([L('Problem','Problem'),L('Solution','Lösung')],[
     [L('<code>python3</code> is not found','<code>python3</code> wird nicht gefunden'),L('Install Python 3 from python.org. On Windows use <code>py</code>.','Python 3 von python.org installieren. Unter Windows <code>py</code> verwenden.')],
     [L('“No such file or directory”','„No such file or directory“'),L('Are you in the folder <code>PC Tools</code>? Check spelling and capital letters. Put names with spaces in quotation marks.','Bist du im Ordner <code>PC Tools</code>? Schreibweise und Großbuchstaben prüfen. Namen mit Leerzeichen in Anführungszeichen setzen.')],
     ['<code>Diskette voll</code>',L('The disk is full. Create a second disk with <code>neu</code>.','Mit <code>neu</code> eine zweite Diskette anlegen.')],
     ['<code>auf … von … s gekuerzt</code>',L('The song is too long for the memory of the Apple. Use fewer samples (<code>--samples</code>, <code>--toene</code>), or make a version for 128 KB (step 6).','Der Song ist zu lang für den Speicher des Apple. Weniger Samples verwenden (<code>--samples</code>, <code>--toene</code>) oder eine Fassung für 128 KB erzeugen (Schritt 6).')],
     [L('Module is rejected','Modul wird abgelehnt'),L('It is packed or has another format (IT, FLT8). Save it as MOD, S3M or XM in a tracker program.','Sie ist gepackt oder hat ein anderes Format (IT, FLT8). In einem Tracker-Programm als MOD, S3M oder XM speichern.')],
     [L('No sound from the Apple','Kein Ton am Apple'),L('Run the card test (T). Compare the slots with the display <code>SLOT</code>.','Kartentest starten (T). Die Slots mit der Anzeige <code>SLOT</code> vergleichen.')],
     [L('Music too fast or with noise','Musik zu schnell oder mit Störungen'),L('Switch off the accelerator. The player needs exactly 1 MHz.','Beschleuniger ausschalten. Der Player braucht genau 1 MHz.')],
     [L('<code>NEEDS 128K</code>','<code>BRAUCHT 128K</code>'),L('There is only a version for more memory on the disk. Convert again with <code>--ziel 64</code> or <code>--ziel 48</code>.','Auf der Diskette ist nur eine Fassung für mehr Speicher. Mit <code>--ziel 64</code> oder <code>--ziel 48</code> erneut umwandeln.')],
     ['<code>SAMPLE FEHLT</code>'+('' if de else ' / <code>SAMPLE MISSING</code>'),L('The song was copied without its sample files. Convert it again with <code>--disk</code>.','Der Song wurde ohne seine Sample-Dateien kopiert. Mit <code>--disk</code> erneut umwandeln.')]],None,widths=[36,64])
    d.note(L('<b>State of testing (December 2026).</b> All steps on the PC were carried out under Linux with these two files. The disks were then played in an emulator of the Apple IIe with three MC16 cards, and every write to the cards was as planned. MP8 has been confirmed on a real Apple IIe with 128 KB and three MC16 cards.','<b>Stand der Tests (Dezember 2026).</b> Alle Schritte am PC wurden unter Linux mit diesen beiden Dateien ausgeführt. Die Disketten liefen danach in einem Emulator des Apple IIe mit drei MC16-Karten, dort waren alle Schreibzugriffe auf die Karten wie geplant. Auf einem echten Apple IIe mit 128 KB und drei MC16-Karten ist MP8 bestätigt.'))
    P('More details: Document 4 (MP8) and Document 5 (converters) of the project documentation.','Weitere Einzelheiten: Dokument 4 (MP8) und Dokument 5 (Konverter) der Projektdokumentation, beide auf Englisch.')
    h=d.html().replace(' &nbsp;·&nbsp; Document 0 of 5',L(' &nbsp;·&nbsp; Guide',' &nbsp;·&nbsp; Anleitung')).replace('ALF MC16 on the Apple II',L('ALF MC16 on the Apple II','ALF MC16 am Apple II'))
    h=h.replace('</style>','p:has(+pre),p:has(+.tab),p:has(+figure),pre:has(+pre){break-after:avoid}.tab{break-inside:avoid}td code{white-space:nowrap}</style>')
    if de:
        h=h.replace('<html lang="en">','<html lang="de">').replace('<b>Figure ','<b>Abbildung ').replace('<b>Table ','<b>Tabelle ').replace('content: "Page "','content: "Seite "').replace('" of "','" von "').replace('content:"Page "','content:"Seite "')
    return d.fn,h
