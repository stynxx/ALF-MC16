# (2026) VMM - Vintage Micro Music
"""Text of the overview of the next goals in English and German. build_docs.py turns it into two PDF files in TODO."""

from layout import *


def make(lang):
    de = lang == "de"
    L = lambda e, g: g if de else e
    d = Doc(
        L("Next Goals (English)", "Weitere Ziele (Deutsch)"),
        L("Next Goals", "Weitere Ziele"),
        L("What is planned after MP8.MC 2.2, VMM Disk Studio 4.4 and VMM Editor 2.2", "Was nach MP8.MC 2.2, VMM Disk Studio 4.4 und VMM Editor 2.2 geplant ist"),
        L("Plan, 27 December 2026", "Planung, 27. Dezember 2026"),
    )
    P = lambda e, g: d.p(L(e, g))
    H = lambda e, g, **k: d.h2(L(e, g), **k)
    UL = lambda *x, **k: d.ul(*(L(*y) for y in x), **k)

    H("Overview", "Übersicht")
    P(
        "The present version does what was required of it: it converts MIDI files and tracker modules, edits songs and plays them with samples on one to three ALF MC16. This document collects what is to follow. The order is a proposal; within a part, the upper points come first.",
        "Die jetzige Version erfüllt, was von ihr verlangt war: Sie wandelt MIDI-Dateien und Tracker-Module um, bearbeitet Songs und spielt sie mit Samples auf einer bis drei ALF MC16. Dieses Dokument sammelt, was folgen soll. Die Reihenfolge ist ein Vorschlag; innerhalb eines Teils stehen die ersten Schritte oben.",
    )
    d.table(
        [L("Part", "Teil"), L("Goal", "Ziel"), L("Effort", "Aufwand"), L("Depends on", "Braucht vorher")],
        [
            ["A", L("Confirm the present version on real computers", "Die jetzige Version auf echten Rechnern bestätigen"), L("small", "klein"), "–"],
            ["B1", L("Sample editor in VMM Editor", "Sample-Editor im VMM Editor"), L("medium", "mittel"), "–"],
            ["B2", L("Open songs in VMM Editor from VMM Disk Studio", "Songs aus VMM Disk Studio im VMM Editor öffnen"), L("small", "klein"), "–"],
            ["B3", L("Move the import of music files to VMM Editor", "Import der Musikdateien in den VMM Editor verlegen"), L("medium", "mittel"), "B2"],
            ["C1", L("Player and converter for ALF MC1 and AE Super Music Synthesizer", "Player und Konverter für ALF MC1 und AE Super Music Synthesizer"), L("large", "groß"), "–"],
            ["C2", L("Player and converter for the Mockingboard", "Player und Konverter für das Mockingboard"), L("large", "groß"), "C1"],
            ["C3", L("Import of VGM files", "Import von VGM-Dateien"), L("medium", "mittel"), L("useful with C1 and C2", "sinnvoll mit C1 und C2")],
            ["C4", L("Player for the Mountain Computer Music System", "Player für das Mountain Computer Music System"), L("large, open", "groß, offen"), L("measurements", "Messungen")],
        ],
        L("The goals at a glance.", "Die Ziele auf einen Blick."),
        widths=[8, 54, 16, 22],
    )

    H("Part A: Confirm the present version", "Teil A: Die jetzige Version bestätigen")
    P(
        "MP8.MC 2.2 runs as expected on a real Apple IIe with 128 KB, including a song for 128 KB. Songs from VMM Disk Studio 4.4 play correctly there, and VMM Editor 2.2 has passed a first test. The following points have been checked only in the emulator with this version, or have not been reported separately:",
        "MP8.MC 2.2 läuft auf einem echten Apple IIe mit 128 KB wie erwartet, auch mit einem Song für 128 KB. Songs aus VMM Disk Studio 4.4 spielen dort richtig, und der VMM Editor 2.2 hat einen ersten Test bestanden. Die folgenden Punkte sind mit dieser Version nur im Emulator geprüft oder noch nicht einzeln gemeldet:",
    )
    UL(
        ("Apple II+ with 64 KB, and any Apple II with 48 KB", "Apple II+ mit 64 KB sowie ein Apple II mit 48 KB"),
        ("one and two cards instead of three", "eine und zwei Karten statt drei"),
        ("ProDOS with the 800 KB volume, a hard disk and a memory card. Version 2.2 has not been started with ProDOS at all, not even in the emulator; only the program part for ProDOS ran there.", "ProDOS mit dem Volume von 800 KB, einer Festplatte und einer Speicherkarte. Version 2.2 wurde mit ProDOS noch gar nicht gestartet, auch nicht im Emulator; dort lief nur der Programmteil für ProDOS."),
        ("both demo disks", "die beiden Demo-Disketten"),
        ("songs from OctaMED files, and a disk controller in a slot other than 6", "Songs aus OctaMED-Dateien und ein Disketten-Controller in einem anderen Slot als 6"),
        ("VMM Editor in longer use, and the sound output of both programs on Windows", "der VMM Editor im längeren Einsatz und die Tonausgabe beider Programme unter Windows"),
    )

    H("Part B: VMM Editor and VMM Disk Studio", "Teil B: VMM Editor und VMM Disk Studio")
    d.h3(L("B1 Sample editor", "B1 Sample-Editor"))
    P(
        "Samples can be exchanged today, but not changed. The window of a sample instrument is to become a simple editor:",
        "Samples lassen sich heute austauschen, aber nicht verändern. Das Fenster eines Sample-Instruments soll ein einfacher Editor werden:",
    )
    UL(
        ("load your own WAV files as samples", "eigene WAV-Dateien als Samples laden"),
        ("cut the beginning and the end", "Anfang und Ende beschneiden"),
        ("play slower or faster; the pitch changes with it, as on a tape recorder", "verlangsamen und beschleunigen; die Tonhöhe ändert sich mit, wie bei einem Tonband"),
        ("show the length while editing: how many kilobytes the sample needs and what is left with 48, 64 and 128 KB", "die Länge beim Bearbeiten anzeigen: wie viele Kilobytes das Sample braucht und was bei 48, 64 und 128 KB übrig bleibt"),
        ("listen to the result as it will sound on the card", "das Ergebnis so anhören, wie es auf der Karte klingt"),
    )
    P(
        "One second of a sample needs 15.6 KB. Silence at the end is already left out if it comes from the envelope. Silence that is part of the sample itself is still stored; it could be left out as well.",
        "Eine Sekunde Sample braucht 15,6 KB. Stille am Ende fällt heute schon weg, wenn sie durch die Hüllkurve entsteht. Stille, die im Sample selbst steckt, wird noch gespeichert; auch sie könnte wegfallen.",
    )
    d.h3(L("B2 Connection of the two programs", "B2 Verbindung der beiden Programme"))
    P(
        "VMM Disk Studio gets the command “Edit song”. It starts VMM Editor if that program is in the same folder, and takes over the new version after saving. It also accepts files <code>.VME</code> and makes the song for the Apple II from them.",
        "VMM Disk Studio bekommt den Befehl „Song bearbeiten“. Er startet den VMM Editor, wenn dieser im selben Ordner liegt, und übernimmt nach dem Sichern die neue Fassung. Auch <code>.VME</code>-Dateien nimmt es dann an und erzeugt daraus den Song für den Apple II.",
    )
    d.h3(L("B3 Move the import", "B3 Import verlegen"))
    P(
        "In the end VMM Disk Studio only takes care of disks, players and folders, and all music files are imported in VMM Editor. Before that, VMM Editor must be able to do what the Studio does today: convert several files at once without opening each one, and offer the same settings, including the priority between sound and length. Until then the import stays in the Studio. The converter remains one common program for both.",
        "Am Ende kümmert sich VMM Disk Studio nur noch um Disketten, Player und Ordner, und alle Musikdateien werden im VMM Editor importiert. Vorher muss der VMM Editor können, was das Studio heute leistet: mehrere Dateien auf einmal umwandeln, ohne jede zu öffnen, und dieselben Einstellungen bieten, auch die Gewichtung zwischen Klang und Länge. Bis dahin bleibt der Import im Studio. Der Konverter bleibt ein gemeinsames Programm für beide.",
    )

    H("Part C: More cards and formats", "Teil C: Weitere Karten und Formate", brk=True)
    P(
        "Every kind of card needs a player of its own, because all of them together do not fit into the memory. Menu, disk routines and song format are shared, as they are now for DOS 3.3 and ProDOS. Song files then name their card, and each player shows only the songs it can play. VMM Disk Studio already lists the ALF MC1, the AE card and the Mockingboard as “not available yet”.",
        "Jede Art von Karte braucht einen eigenen Player, weil alle zusammen nicht in den Speicher passen. Menü, Diskettenroutinen und Song-Format werden gemeinsam benutzt, wie jetzt schon für DOS 3.3 und ProDOS. Song-Dateien nennen dann ihre Karte, und jeder Player zeigt nur die Songs, die er spielen kann. VMM Disk Studio führt die ALF MC1, die AE-Karte und das Mockingboard schon als „noch nicht verfügbar“ auf.",
    )
    d.table(
        [L("Player", "Player"), L("Cards", "Karten"), L("Sound chip", "Soundchip"), L("What has to be clarified", "Was zu klären ist")],
        [
            ["<code>MP8.SN</code>", "ALF MC1, AE Super Music Synthesizer", "SN76489", L("noise for drums; low notes are missing, high ones are coarsely tuned; whether samples are possible", "Rauschen für Schlagzeug; tiefe Töne fehlen, hohe sind grob gestimmt; ob Samples möglich sind")],
            ["<code>AMP</code>", L("the same", "dieselben"), "SN76489", L("play original ALF songs for the MC1 with their noise, too", "auch originale ALF-Songs für die MC1 mit ihrem Rauschen spielen")],
            ["<code>MP8.AY</code>", "Mockingboard", "AY-3-8910, YM2149", L("one or two cards; envelopes of the chip", "eine oder zwei Karten; Hüllkurven des Chips")],
            ["<code>MP8.MS</code>", "Mountain Computer Music System", L("16 oscillators with waveforms", "16 Oszillatoren mit Wellenformen"), L("works in a completely different way; how much it slows the processor down has to be measured", "arbeitet völlig anders; wie stark sie den Prozessor bremst, muss gemessen werden")],
        ],
        L("Planned players. The names are proposals.", "Geplante Player. Die Namen sind Vorschläge."),
        widths=[13, 27, 20, 40],
    )
    d.h3(L("VGM files", "VGM-Dateien"))
    P(
        "A VGM file is a log of the writes to the sound chips of a game console or a computer. The import begins with the SN76489, the AY-3-8910 and the YM2149, whose square waves suit the cards, also as compressed <code>.vgz</code>. For other chips the program names the chip and refuses the file. Fast arpeggios and changes of volume will need much memory. No VGM files go into the repository, because most of them are protected game music.",
        "Eine VGM-Datei ist ein Protokoll der Zugriffe auf die Soundchips einer Spielkonsole oder eines Computers. Der Import beginnt mit SN76489, AY-3-8910 und YM2149, deren Rechtecktöne zu den Karten passen, auch gepackt als <code>.vgz</code>. Bei anderen Chips nennt das Programm den Chip und lehnt die Datei ab. Schnelle Arpeggios und Lautstärkewechsel werden viel Speicher brauchen. Ins Repository kommen keine VGM-Dateien, weil es meist geschützte Spielmusik ist.",
    )

    H("Ideas for later", "Ideen für später")
    P("These points have come up, but have not been decided:", "Diese Punkte sind aufgekommen, aber nicht entschieden:")
    UL(
        ("<b>Two samples at once with one card.</b> Today a new sample cuts off the one before. Added up, bass drum and hi-hat could sound together, but each at half the volume.", "<b>Zwei Samples zugleich mit einer Karte.</b> Heute schneidet ein neues Sample das vorige ab. Zusammengerechnet könnten Bassdrum und Hi-Hat gleichzeitig klingen, aber jedes nur mit halber Lautstärke."),
        ("<b>More room with 128 KB.</b> A song may have 36 KB of notes at most, and every sample must fit in one piece into the language card or the auxiliary memory.", "<b>Mehr Platz bei 128 KB.</b> Ein Song darf höchstens 36 KB Noten haben, und jedes Sample muss am Stück in die Language Card oder den Zusatzspeicher passen."),
    )

    H("Fixed conditions", "Feste Vorgaben")
    UL(
        ("Everything runs on original hardware: Apple II+ with 48 KB and Apple IIe, real 140 KB disks, one to three cards. ProDOS and 800 KB are an addition from 64 KB on.", "Alles läuft auf originaler Hardware: Apple II+ mit 48 KB und Apple IIe, echte Disketten mit 140 KB, eine bis drei Karten. ProDOS und 800 KB sind ein Zusatz ab 64 KB."),
        ("The original ALF format stays as it is. Earlier song formats of this project need not be supported.", "Das originale ALF-Format bleibt unverändert. Frühere eigene Song-Formate müssen nicht unterstützt werden."),
        ("The programs run on macOS, Windows and Linux, also with Python 3.9.", "Die Programme laufen unter macOS, Windows und Linux, auch mit Python 3.9."),
        ("Programs and documents are in German and English.", "Programme und Dokumente gibt es auf Deutsch und Englisch."),
    )
    return d.fn, d.html(lang)
