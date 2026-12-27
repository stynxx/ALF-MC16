# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 6 in English and German. build_docs.py turns it into two PDF files."""

from layout import *


def make(lang):
    de = lang == "de"
    L = lambda e, g: g if de else e
    d = Doc(
        L("6 The New Architecture of MP8", "6 Die neue Architektur von MP8 (Deutsch)"),
        L("The New Architecture of MP8", "Die neue Architektur von MP8"),
        L(
            "Companion to the change from MP8.MC 1.7 to 2.1: what is different, why it was decided this way, and what has to be done with existing songs",
            "Begleitdokument zum Wechsel von MP8.MC 1.7 auf 2.1: was anders ist, warum so entschieden wurde und was mit vorhandenen Songs zu tun ist",
        ),
        6,
    )
    P = lambda e, g: d.p(L(e, g))
    H = lambda e, g, **k: d.h2(L(e, g), **k)
    H3 = lambda e, g: d.h3(L(e, g))
    UL = lambda *x, **k: d.ul(*(L(*y) for y in x), **k)

    H("In short", "Das Wichtigste in Kürze")
    P(
        "Two decisions changed the player from the ground up. First, a song now consists of <b>notes and instruments</b> instead of a list of all writes to the card. Second, <b>two DACs</b> play samples instead of three, but with a higher sample rate, and the third one becomes a seventh square-wave voice.",
        "Zwei Entscheidungen haben den Player von Grund auf verändert. Erstens besteht ein Song jetzt aus <b>Noten und Instrumenten</b> statt aus einer Liste aller Schreibzugriffe auf die Karte. Zweitens spielen <b>zwei statt drei DACs</b> Samples, dafür mit höherer Abtastrate, und der dritte wird zur siebten Rechteckstimme.",
    )
    d.table(
        ["", "MP8.MC 1.7", "MP8.MC 2.1", L("Why", "Warum")],
        [
            [L("Song data", "Songdaten"), L("all register writes, calculated on the PC", "alle Registerzugriffe, am PC berechnet"), L("note lists and envelopes, calculated by the Apple II", "Notenlisten und Hüllkurven, der Apple II rechnet"), L("a fifth of the memory, songs can be edited", "ein Fünftel des Speichers, Songs sind bearbeitbar")],
            [L("Sample DACs", "Sample-DACs"), "3", "2", L("three samples at once are rare", "drei Samples zugleich sind selten")],
            [L("Sample rate", "Abtastrate"), "13.790 Hz" if de else "13,790 Hz", "15.945 Hz" if de else "15,945 Hz", L("clearer sound", "klarerer Klang")],
            [L("Square-wave voices", "Rechteckstimmen"), "6", "7", L("the channel of the third sample DAC is free", "der Kanal des dritten Sample-DAC ist frei")],
            [L("Steps of the envelopes", "Schritte der Hüllkurven"), "11–80 ms", "8 ms", L("125 per second are finer than the ear can tell apart", "125 pro Sekunde sind feiner, als das Ohr unterscheidet")],
            [L("Memory for songs, 48 / 64 KB", "Speicher für Songs, 48 / 64 KB"), "30 / 45 KB", "31 / 44 KB", L("the new playback program is short", "das neue Abspielprogramm ist kurz")],
            [L("128 KB", "128 KB"), L("a format of its own, 82 KB", "eigenes Format, 82 KB"), L("like 64 KB; from version 2.2 on 80 KB in the same format", "wie 64 KB; ab Version 2.2 80 KB im selben Format"), L("only useful for long samples", "nur für lange Samples nützlich")],
        ],
        L("Both architectures, for three cards.", "Beide Architekturen, bei drei Karten."),
        widths=[19, 25, 26, 30],
    )

    H("Step 1: Notes instead of register writes", "Schritt 1: Noten statt Registerzugriffe")
    P(
        "Up to version 1.7 the converter calculated every volume step of every note in advance. That made the player simple and every write exact, but the songs large: a fading tone needed 20 to 60 bytes. Long pieces only fitted with coarse fades, shortened samples or a cut end, and there was a format of its own for 128 KB.",
        "Bis Version 1.7 rechnete der Konverter jede Lautstärkestufe jeder Note vorher aus. Der Player war dadurch einfach und jeder Zugriff exakt, aber die Songs waren groß: Ein ausklingender Ton brauchte 20 bis 60 Bytes. Lange Stücke passten nur mit grobem Ausklingen, gekürzten Samples oder abgeschnittenem Ende, und für 128 KB gab es ein eigenes Format.",
    )
    P(
        "Now a note has two bytes, and the envelope of an instrument is stored once. The player adds level and loudness and looks up the result in a table. Document 2 describes this in detail. The price is a time grid: notes start in steps of 8 ms, and notes that start together begin one after the other.",
        "Jetzt hat eine Note zwei Bytes, und die Hüllkurve eines Instruments steht einmal im Song. Der Player addiert Pegel und Lautstärke und schlägt das Ergebnis in einer Tabelle nach. Dokument 2 beschreibt das im Einzelnen. Der Preis ist ein Zeitraster: Noten beginnen in Schritten von 8 ms, und gleichzeitige Noten beginnen nacheinander.",
    )
    P(
        "This step was compared with version 1.7 on a real Apple IIe with three cards. Both sounded very much alike.",
        "Dieser Schritt wurde auf einem echten Apple IIe mit drei Karten mit Version 1.7 verglichen. Beide klangen sehr ähnlich.",
    )

    H("Step 2: Two sample DACs", "Schritt 2: Zwei Sample-DACs")
    H3("The computing time", "Die Rechenzeit")
    P(
        "The processor sends every sample value itself. One value for one DAC takes 19 cycles. With three DACs, 74 cycles were necessary, and only 13 of them were left for the music.",
        "Der Prozessor schickt jeden Samplewert selbst. Ein Wert für einen DAC kostet 19 Prozessortakte. Mit drei DACs waren 74 Takte nötig, und nur 13 davon blieben für die Musik.",
    )
    g = Svg(640, 196)
    for i, (t, k, m, r, s) in enumerate(((L("before", "früher"), 3, 13, L("13.8 kHz", "13,8 kHz"), "1"), (L("possible", "möglich"), 2, 13, L("18.6 kHz", "18,6 kHz"), L("1.35", "1,35")), (L("now", "jetzt"), 2, 22, L("15.9 kHz", "15,9 kHz"), L("1.96", "1,96")))):
        y = 26 + 54 * i
        g.text(4, y + 23, t, 12, weight=600)
        x = 66
        for n, w, c in [("DAC", 19, T3)] * k + [("", 4, T0), (L("music", "Musik"), m, T2)]:
            g.box(x, y, w * 5.3, 36, [n, str(w)] if n else [""], c, size=11)
            x += w * 5.3
        g.text(474, y + 22, r, 12, weight=600)
        g.text(540, y + 22, L("music × ", "Musik × ") + s, 11.5, color=SUB)
    g.text(66, 16, L("processor cycles for one sample value", "Prozessortakte für einen Samplewert"), 11, color=SUB)
    d.fig(g, L("Division of the computing time. “Music ×”: time for notes and envelopes per second, compared with the player before.", "Aufteilung der Rechenzeit. „Musik ×“: Zeit für Noten und Hüllkurven pro Sekunde, verglichen mit dem früheren Player."))
    P(
        "Without the third DAC there are two ways to use the gain: a rate of 18.6 kHz, or a smaller step to 15.9 kHz and much more time for the music. The second way was chosen, because it helps everywhere:",
        "Ohne den dritten DAC lässt sich der Gewinn auf zwei Arten nutzen: 18,6 kHz oder ein kleinerer Schritt auf 15,9 kHz und viel mehr Zeit für die Musik. Gewählt wurde der zweite Weg, weil er überall hilft:",
    )
    UL(
        ("<b>Sound of the samples.</b> In the simulation the distance between signal and errors grows by 3 dB for melodic instruments and 2.5 dB for drums. The highest frequency rises from 6.9 to 8 kHz.", "<b>Klang der Samples.</b> In der Simulation wächst der Abstand zwischen Signal und Fehlern bei Melodieinstrumenten um 3 dB und beim Schlagzeug um 2,5 dB. Die höchste Frequenz steigt von 6,9 auf 8 kHz."),
        ("<b>Notes on time.</b> With 22 cycles many steps of the program that needed two time slots fit into one. A new tone takes 0.8 instead of 2.1 ms.", "<b>Pünktliche Noten.</b> Mit 22 Prozessortakten passen viele Schritte des Programms, die zwei Zeitscheiben brauchten, in eine. Ein neuer Ton dauert 0,8 statt 2,1 ms."),
        ("<b>Smooth envelopes.</b> All voices get their next level 125 times per second. About 50 per second might still be audible as steps, 125 are not. More would be a waste.", "<b>Glatte Hüllkurven.</b> Alle Stimmen bekommen 125-mal pro Sekunde ihren nächsten Pegel. Rund 50 pro Sekunde wären vielleicht noch als Stufen hörbar, 125 sind es nicht. Mehr wäre Verschwendung."),
        ("<b>Memory.</b> The playback program shrank from 12.0 to 6.3 KB. This outweighs the 16 % that the samples grow.", "<b>Speicher.</b> Das Abspielprogramm ist von 12,0 auf 6,3 KB geschrumpft. Das wiegt die 16 % auf, um die die Samples wachsen."),
    )
    H3("How often do samples overlap?", "Wie oft überlagern sich Samples?")
    P(
        "Two DACs are enough only if three samples rarely meet. To find out, the strokes of 16 converted pieces were counted: MIDI files and modules with 4 to 16 channels. The table shows how many strokes would lose an audible part if the DACs had to be shared. A sample counts as audible until it is 30 dB below its loudest part.",
        "Zwei DACs genügen nur, wenn selten drei Samples zusammentreffen. Dafür wurden die Schläge von 16 umgewandelten Stücken ausgezählt, MIDI-Dateien und Module mit 4 bis 16 Kanälen. Die Tabelle zeigt, wie viele Schläge einen hörbaren Teil verlieren würden, wenn sie sich die DACs teilen müssen. Als hörbar gilt ein Sample, bis es 30 dB unter seiner lautesten Stelle liegt.",
    )
    d.table(
        [L("Pieces", "Stücke"), L("cut off with one DAC", "abgeschnitten mit einem DAC"), L("with two DACs", "mit zwei DACs")],
        [
            [L("9 pieces with simple drums", "9 Stücke mit einfachem Schlagzeug"), "0–9 %", "0–0,2 %" if de else "0–0.2 %"],
            [L("4 pieces with many hi-hats", "4 Stücke mit vielen Hi-Hats"), "31–35 %", "0–2,4 %" if de else "0–2.4 %"],
            [L("3 modules with dense drums", "3 Module mit dichtem Schlagzeug"), "30–40 %", "6–12 %"],
        ],
        L("Strokes that would be cut off, out of 16 pieces.", "Schläge, die abgeschnitten würden, bei 16 Stücken."),
        widths=[46, 28, 26],
        num=(1, 2),
    )
    P(
        "One DAC is clearly too few, two are almost always enough.",
        "Ein DAC ist deutlich zu wenig, zwei reichen fast immer.",
    )

    H("Which sample goes where?", "Welches Sample kommt wohin?")
    P(
        "The converter on the PC distributes the strokes to both channels. The Apple II only plays the finished assignment and loses no time. These rules apply:",
        "Der Konverter am PC verteilt die Schläge auf beide Kanäle. Der Apple II spielt nur die fertige Zuordnung und verliert keine Zeit. Es gelten diese Regeln:",
    )
    UL(
        ("<b>Every sound has a home side.</b> Otherwise a hi-hat would jump between left and right. Sounds that often come together get different sides.", "<b>Jeder Klang hat eine Stammseite.</b> Sonst spränge eine Hi-Hat zwischen links und rechts. Klänge, die oft zusammentreffen, bekommen verschiedene Seiten."),
        ("<b>It moves over only if necessary,</b> that is if its own side still sounds clearly and the other one is quieter.", "<b>Er weicht nur aus, wenn es nötig ist,</b> also wenn seine Seite noch deutlich klingt und die andere leiser ist."),
        ("<b>If both are busy,</b> the new stroke replaces the sound that has faded most. Bass drum and snare have priority. A stroke that is much weaker is left out.", "<b>Sind beide belegt,</b> ersetzt der neue Schlag den Klang, der am weitesten ausgeklungen ist. Bassdrum und Snare haben Vorrang. Ein viel schwächerer Schlag entfällt."),
        ("<b>Equal bars get the same distribution,</b> so that repeats are still stored only once.", "<b>Gleiche Takte werden gleich verteilt,</b> damit Wiederholungen weiterhin nur einmal gespeichert werden."),
        ol=True,
    )
    P(
        "The channels lie on the left and on the right. This leaves two voices on the left, three in the middle and two on the right. In VMM Editor every sample track can be moved to another card, for example if the bass drum shall come from the middle.",
        "Die Kanäle liegen links und rechts. Damit bleiben links zwei Stimmen, in der Mitte drei und rechts zwei. Im VMM Editor lässt sich jede Sample-Spur auf eine andere Karte legen, zum Beispiel wenn die Bassdrum aus der Mitte kommen soll.",
    )

    H("Ways that were rejected", "Verworfene Wege")
    d.table(
        [L("Idea", "Idee"), L("Advantage", "Vorteil"), L("Why not", "Warum nicht")],
        [
            [
                L("<b>Samples without a sign,</b> all values positive", "<b>Samples ohne Vorzeichen,</b> alle Werte positiv"),
                L("only 9 cycles for a value, up to 21 kHz with three DACs", "nur 9 Prozessortakte je Wert, bis 21 kHz mit drei DACs"),
                L("half the level (–6 dB) and more noise. On the real card the samples lost clarity and above all loudness", "halber Pegel (–6 dB) und mehr Rauschen. Auf der echten Karte verloren die Samples an Klarheit und vor allem an Lautstärke"),
            ],
            [
                L("<b>Adding up samples for one DAC</b>", "<b>Samples für einen DAC zusammenrechnen</b>"),
                L("two samples need about 30 instead of 38 cycles, one more channel is free", "zwei Samples brauchen etwa 30 statt 38 Prozessortakte, ein weiterer Kanal ist frei"),
                L("the sum has to fit into one byte, so each sample loses 6 dB, even if it plays alone. The samples would have to be linear, which makes quiet parts noisy. No stereo", "die Summe muss in ein Byte passen, deshalb verliert jedes Sample 6 dB, auch wenn es allein spielt. Die Samples müssten linear sein, dadurch rauschen leise Stellen. Kein Stereo"),
            ],
            [
                L("<b>Three DACs</b> as before", "<b>Drei DACs</b> wie bisher"),
                L("three independent samples", "drei unabhängige Samples"),
                L("the third one is rarely used, but costs sample rate, a voice and half of the computing time for the music", "der dritte wird selten gebraucht, kostet aber Abtastrate, eine Stimme und die halbe Rechenzeit für die Musik"),
            ],
            [
                L("<b>Two DACs with 18.6 kHz</b>", "<b>Zwei DACs mit 18,6 kHz</b>"),
                L("about 3 dB less error than now", "etwa 3 dB weniger Fehler als jetzt"),
                L("35 instead of 16 % more memory for samples, and only 13 cycles for the music", "35 statt 16 % mehr Speicher für Samples und nur 13 Prozessortakte für die Musik"),
            ],
            [
                L("<b>Distribution of the samples by the player</b>", "<b>Verteilung der Samples durch den Player</b>"),
                L("adapts to the number of cards", "passt sich der Zahl der Karten an"),
                L("costs computing time and cannot look at the whole song", "kostet Rechenzeit und kann nicht den ganzen Song betrachten"),
            ],
        ],
        L("Of the new ideas, only the first one was tried on real hardware; the others were calculated.", "Von den neuen Ideen wurde nur die erste auf echter Hardware ausprobiert, die anderen sind berechnet."),
        widths=[24, 30, 46],
    )

    H("Results", "Ergebnisse")
    d.table(
        [L("Property", "Eigenschaft"), L("Note lists, three DACs (test version)", "Notenlisten, drei DACs (Testfassung)"), "MP8.MC 2.1"],
        [
            [L("Tones start after their place on the grid: half of them within", "Töne beginnen nach ihrem Platz im Raster: die Hälfte innerhalb von"), "4–7 ms", "2–4 ms"],
            ["95 %", "6–23 ms", "4–9 ms"],
            [L("the latest", "der späteste"), "40 ms", "19 ms"],
            [L("Steps of the envelopes", "Schritte der Hüllkurven"), L("18.6 ms", "18,6 ms"), L("8 ms", "8 ms")],
            [L("Pages for songs, 48 / 64 KB", "Seiten für Songs, 48 / 64 KB"), "101 / 154", "124 / 177"],
            [L("Module of 299 s, 48 KB", "Modul von 299 s, 48 KB"), L("259 s", "259 s"), L("complete", "vollständig")],
            [L("Dense module of 169 s, 64 KB", "Dicht gesetztes Modul von 169 s, 64 KB"), "146 s", L("complete", "vollständig")],
        ],
        L("Measured in the emulator with three cards.", "Gemessen im Emulator mit drei Karten."),
        widths=[50, 28, 22],
        num=(1, 2),
    )
    P(
        "In all checks the values of the samples were exactly 64 processor cycles apart, and all tones, envelopes and samples were as planned: Apple II+ with 48 KB, Apple IIe with 64 and 128 KB, DOS 3.3 and ProDOS, with one, two and three cards.",
        "Bei allen Prüfungen lagen die Samplewerte genau 64 Prozessortakte auseinander, und alle Töne, Hüllkurven und Samples kamen wie geplant: Apple II+ mit 48 KB, Apple IIe mit 64 und 128 KB, DOS 3.3 und ProDOS, mit einer, zwei und drei Karten.",
    )

    H("What has to be done", "Was ist zu tun?")
    d.table(
        [L("You have", "Vorhanden"), L("What to do", "Was tun")],
        [
            [L("MIDI files, modules (MOD, S3M, XM, OctaMED)", "MIDI-Dateien, Module (MOD, S3M, XM, OctaMED)"), L("Convert them again with VMM Disk Studio, VMM Editor or <code>mc16konv.py</code>.", "Mit VMM Disk Studio, VMM Editor oder <code>mc16konv.py</code> neu umwandeln.")],
            [L("Songs for MP8.MC before version 2.1", "Songs für MP8.MC vor Version 2.1"), L("They are not played any more (message UNKNOWN FORMAT). Convert the original again, or use the player from the folder <code>Archiv</code>.", "Sie werden nicht mehr gespielt (Meldung UNBEKANNTES FORMAT). Das Original neu umwandeln oder den Player aus dem Ordner <code>Archiv</code> benutzen.")],
            [L("Files <code>.VME</code> from VMM Editor 1.2 or later", "Dateien <code>.VME</code> ab VMM Editor 1.2"), L("They open. Three sample tracks become two, and the samples are converted to the new rate. The brighter sound needs a new import, because the old files contain no high frequencies.", "Sie lassen sich öffnen. Aus drei Sample-Spuren werden zwei, und die Samples werden auf die neue Rate umgerechnet. Den helleren Klang gibt es nur mit einem neuen Import, weil die alten Dateien keine hohen Frequenzen enthalten.")],
            [L("Files <code>.VME</code> from VMM Editor 1.0 or 1.1", "Dateien <code>.VME</code> von VMM Editor 1.0 oder 1.1"), L("Import the original again.", "Das Original neu importieren.")],
            [L("Disks with an earlier player", "Disketten mit einem früheren Player"), L("Renew the player with VMM Disk Studio and convert the songs again.", "Den Player mit VMM Disk Studio erneuern und die Songs neu umwandeln.")],
            [L("Original ALF songs", "Originale ALF-Songs"), L("Nothing. Their format is unchanged, and AMP plays them as before.", "Nichts. Ihr Format ist unverändert, und AMP spielt sie wie bisher.")],
        ],
        None,
        widths=[34, 66],
    )
    P(
        "There is no backward compatibility on purpose: a player for both formats would have needed most of the memory that the new one saves. The complete earlier state, with all programs and documents, is in the folder <code>Archiv</code>.",
        "Auf Rückwärtskompatibilität wurde bewusst verzichtet: Ein Player für beide Formate hätte den größten Teil des Speichers gebraucht, den der neue spart. Der vollständige frühere Stand mit allen Programmen und Dokumenten liegt im Ordner <code>Archiv</code>.",
    )
    d.note(
        L(
            "<b>State of testing (December 2026).</b> The step to note lists has been heard on a real Apple IIe with three MC16 cards, still with three DACs. The version with two DACs and 15,945 Hz runs as expected as MP8.MC 2.2 on a real Apple IIe with 128 KB.",
            "<b>Stand der Tests (Dezember 2026).</b> Der Schritt zu Notenlisten wurde auf einem echten Apple IIe mit drei MC16-Karten gehört, noch mit drei DACs. Die Fassung mit zwei DACs und 15.945 Hz läuft als MP8.MC 2.2 auf einem echten Apple IIe mit 128 KB wie erwartet.",
        )
    )
    P(
        "More: Document 2 (song format), Document 3 (samples on the MC16), Document 4 (player), Document 5 (converter).",
        "Mehr dazu: Dokument 2 (Song-Format), Dokument 3 (Samples auf der MC16), Dokument 4 (Player), Dokument 5 (Konverter).",
    )
    return d.fn, d.html(lang)
