# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 2 in English and German. build_docs.py turns it into two PDF files."""

import math
import os
import sys

from layout import *

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "PC Tools"))
import mp8song as m8
import vme

# Pages of memory for the song data and for the samples, and length of the file: measured with VMM Editor 1.2 and 2.1 for 64K
VERGLEICH = (("sternenflug.mod", 89, 16, 8907, 17, 17, 5396), ("ode to joy.mid", 75, 64, 19419, 13, 73, 18103))


def beispiel():
    """A song of one second: two notes of one voice, the second one with a change of the tone, and two bass drums"""
    s = vme.Song()
    s.titel, s.stereo, s.spuren, s.ende = "MINIMAL", ["L"], ["M"], 1000000
    s.instr = {0: vme.Instrument("PIANO", 0, [[0, 1000], [90000, 500]], 60000), 1: vme.Instrument("BASSDRUM", 1, sample="BASSDRUM")}
    s.noten = [vme.Note(0, 0, 400000, [[0, vme.teiler_von(69)]], 0, 255), vme.Note(0, 500000, 500000, [[0, vme.teiler_von(72)], [200000, vme.teiler_von(76)]], 0, 230)]
    s.schlaege = [vme.Schlag(0, 9300, 1), vme.Schlag(0, 509300, 1)]
    with open(os.path.join(vme.mk.HIER, "Samples", "BASSDRUM.bin"), "rb") as f:
        s.samples = {"BASSDRUM": f.read()}
    f, _ = s.packe(64)
    return f, m8.lies(f)


def make(lang):
    de = lang == "de"
    L = lambda e, g: g if de else e
    zahl = lambda x: f"{x:,}".replace(",", "." if de else ",")
    komma = lambda x, n=1: f"{x:.{n}f}".replace(".", "," if de else ".")
    d = Doc(
        L("2 MC16 Song and Sample Format", "2 MC16 Song- und Sample-Format (Deutsch)"),
        L("The MC16 Song and Sample Format", "Das MC16-Song- und Sample-Format"),
        L(
            "File format MC16SONG8: note lists, instruments with envelopes and samples; how the player turns them into sound; comparison with the earlier format",
            "Dateiformat MC16SONG8: Notenlisten, Instrumente mit Hüllkurven und Samples; wie der Player daraus Klang macht; Vergleich mit dem früheren Format",
        ),
        2,
    )
    P = lambda e, g: d.p(L(e, g))
    H = lambda e, g, **k: d.h2(L(e, g), **k)
    H3 = lambda e, g: d.h3(L(e, g))
    UL = lambda *x, **k: d.ul(*(L(*y) for y in x), **k)

    # ---------- 1 ----------
    H("The idea", "Die Idee")
    P(
        "A song for the player MP8.MC consists of <b>notes</b>, <b>instruments</b> and <b>samples</b>. The note list says: tone C4 with instrument 3, this loud, this long. How the tone fades is written down only once, in the envelope of the instrument. The Apple II calculates the course of the volume itself while the music plays, and at the same time it sends 15,945 values per second to each of two sample channels.",
        "Ein Song für den Player MP8.MC besteht aus <b>Noten</b>, <b>Instrumenten</b> und <b>Samples</b>. In der Notenliste steht: Ton C4 mit Instrument 3, so laut, so lang. Wie der Ton ausklingt, steht nur einmal da, nämlich in der Hüllkurve des Instruments. Den Verlauf der Lautstärke rechnet der Apple II beim Spielen selbst aus, und gleichzeitig schickt er 15.945 Werte pro Sekunde an jeden von zwei Sample-Kanälen.",
    )
    P(
        "The earlier format (MC16SONG3 to 6) knew no notes. The converter on the PC calculated every single write to the card in advance, and the song was the list of these writes.",
        "Das frühere Format (MC16SONG3 bis 6) kannte keine Noten. Der Konverter am PC rechnete jeden einzelnen Schreibzugriff auf die Karte vorher aus, und der Song war die Liste dieser Zugriffe.",
    )
    g = Svg(640, 226)
    g.text(8, 18, L("Earlier: list of all writes to the card", "Früher: Liste aller Schreibzugriffe"), 12.5, weight=600)
    g.text(338, 18, L("Now: note and instrument", "Jetzt: Note und Instrument"), 12.5, weight=600)
    alt = [("80 F0", L("volume 240", "Lautstärke 240")), ("40 90 CA 0F", L("tone 4042", "Ton 4042")), ("00 9A", L("wait", "warten")), ("80 E9", L("volume 233", "Lautstärke 233")), ("00 9A", L("wait", "warten")), ("80 E2", L("volume 226", "Lautstärke 226")), ("00 9A", L("wait", "warten")), ("…", L("20 to 60 bytes per note", "20 bis 60 Bytes je Note"))]
    g.rect(8, 28, 290, 186, T2)
    for i, (a, b) in enumerate(alt):
        g.text(20, 48 + 22 * i, a, 11.5, mono=True)
        g.text(130, 48 + 22 * i, b, 11.5, color=SUB)
    g.rect(338, 28, 294, 52, T1)
    g.text(350, 50, "12 2B", 11.5, mono=True)
    g.text(410, 50, L("tone 18, 43 ticks: 2 bytes", "Ton 18, 43 Takte: 2 Bytes"), 11.5, color=SUB)
    g.text(350, 70, L("instrument and loudness only when they change", "Instrument und Lautstärke nur, wenn sie wechseln"), 11, color=SUB)
    g.arrow((485, 82), (485, 102))
    g.rect(338, 104, 294, 110, T3)
    g.text(350, 122, L("envelope of the instrument, stored once", "Hüllkurve des Instruments, einmal gespeichert"), 11.5, color=SUB)
    pts = [(352, 134), (380, 134), (380, 146), (408, 146), (408, 158), (444, 158), (444, 170), (490, 170), (490, 180), (550, 180), (550, 190), (618, 190)]
    g.line([(352, 204), (618, 204)], LINE, 1)
    g.line(pts, C3, 2.2)
    d.fig(g, L("The same fading tone in both formats.", "Derselbe ausklingende Ton in beiden Formaten."))

    # ---------- 2 ----------
    H("Earlier format and new format", "Früheres und neues Format im Vergleich")
    d.table(
        ["", L("Earlier: MC16SONG3 to 6", "Früher: MC16SONG3 bis 6"), L("New: MC16SONG8", "Neu: MC16SONG8")],
        [
            [L("Song data", "Songdaten"), L("finished register writes with waiting times", "fertige Registerzugriffe mit Wartezeiten"), L("note lists, one for each voice and sample track", "Notenlisten, eine je Stimme und Sample-Spur")],
            [L("Envelopes", "Hüllkurven"), L("each step of each note is stored", "jede Stufe jeder Note steht im Song"), L("one table for each instrument, calculated by the player", "eine Tabelle je Instrument, der Player rechnet")],
            [L("Repeats", "Wiederholungen"), L("a section repeats only if all voices play the same again", "ein Abschnitt wiederholt sich nur, wenn alle Stimmen gleich spielen"), L("each voice has its own order of sections", "jede Stimme hat ihre eigene Reihenfolge der Abschnitte")],
            [L("Time", "Zeit"), L("steps of 0.07 ms, the converter counts processor cycles", "Schritte von 0,07 ms, der Konverter zählt Prozessortakte"), L("ticks of 8.03 ms", "Takte von 8,03 ms")],
            [L("Volume steps", "Lautstärkestufen"), L("as fine as the memory allows: every 11 to 80 ms", "so fein, wie der Speicher erlaubt: alle 11 bis 80 ms"), L("every 8 ms, always", "immer alle 8 ms")],
            [L("Sample channels", "Sample-Kanäle"), L("3 with 13,790 Hz, next to 6 voices", "3 mit 13.790 Hz, dazu 6 Stimmen"), L("2 with 15,945 Hz, next to 7 voices", "2 mit 15.945 Hz, dazu 7 Stimmen")],
            [L("Samples", "Samples"), L("up to 16, in the song or in files of their own", "bis zu 16, im Song oder in eigenen Dateien"), L("up to 16, always in the song", "bis zu 16, immer im Song")],
            [L("Memory", "Speicher"), L("48, 64 or 128 KB; the third kind has a layout of its own", "48, 64 oder 128 KB; die dritte Art mit eigenem Aufbau"), L("48, 64 or 128 KB, always the same layout", "48, 64 oder 128 KB, immer derselbe Aufbau")],
            [L("Fewer cards than planned", "Weniger Karten als geplant"), L("voices share the channels, important ones first", "Stimmen teilen sich die Kanäle, wichtige zuerst"), L("the last voices are left out", "die letzten Stimmen entfallen")],
            [L("Back to notes", "Zurück zu Noten"), L("only estimated", "nur geschätzt"), L("exact; VMM Editor reads finished songs", "genau; der VMM Editor liest fertige Songs")],
        ],
        L("Differences between the formats.", "Unterschiede der Formate."),
        widths=[20, 40, 40],
    )
    R = [[f"<code>{n}</code>", str(a), str(b), zahl(c), str(e), str(f), zahl(h)] for n, a, b, c, e, f, h in VERGLEICH]
    d.table(
        [L("Piece", "Stück"), L("earlier: song", "früher: Song"), "Samples", L("file, bytes", "Datei, Bytes"), L("new: song", "neu: Song"), "Samples", L("file, bytes", "Datei, Bytes")],
        R,
        L("The two example files of this project: memory in pages of 256 bytes, and size on the disk.", "Die beiden Beispieldateien des Projekts: Speicher in Seiten zu 256 Bytes und Größe auf der Diskette."),
        num=(1, 2, 3, 4, 5, 6),
        widths=[22, 13, 13, 14, 12, 12, 14],
    )
    P(
        "Longer pieces gain more. A module of 192 seconds needed 145 pages, shorter samples and coarse fades in the earlier format; now it needs 33 pages and nothing is shortened. Pieces that had to be cut before are now complete.",
        "Längere Stücke gewinnen noch mehr. Ein Modul von 192 Sekunden brauchte im früheren Format 145 Seiten, gekürzte Samples und grobes Ausklingen. Jetzt sind es 33 Seiten, und nichts ist gekürzt. Stücke, die früher abgeschnitten wurden, sind jetzt ganz enthalten.",
    )
    H3("Advantages of the new format", "Vorteile des neuen Formats")
    UL(
        ("<b>Much less memory.</b> The song data shrink to about a fifth. The space goes to longer pieces, longer samples and more voices.", "<b>Viel weniger Speicher.</b> Die Songdaten schrumpfen auf etwa ein Fünftel. Der Platz kommt längeren Stücken, längeren Samples und mehr Stimmen zugute."),
        ("<b>Smooth fades in every song.</b> Coarse steps to save memory are a thing of the past.", "<b>Gleichmäßiges Ausklingen in jedem Song.</b> Grobe Stufen, um Speicher zu sparen, gibt es nicht mehr."),
        ("<b>Most songs run with 48 KB,</b> so one file is enough for all computers. Songs with long samples can use 128 KB.", "<b>Die meisten Songs laufen mit 48 KB.</b> Eine Datei reicht dann für alle Rechner. Songs mit langen Samples können 128 KB nutzen."),
        ("<b>Clearer samples and one more voice.</b> The higher sample rate and the seventh voice come from giving up the third sample channel (section 6 and Document 6).", "<b>Klarere Samples und eine Stimme mehr.</b> Die höhere Abtastrate und die siebte Stimme sind möglich, weil der dritte Sample-Kanal entfällt (Abschnitt 6 und Dokument 6)."),
        ("<b>Shorter files</b> load faster.", "<b>Kürzere Dateien</b> laden schneller."),
        ("<b>A song can be edited again,</b> because notes and instruments are really in the file.", "<b>Ein Song lässt sich wieder bearbeiten,</b> weil Noten und Instrumente wirklich in der Datei stehen."),
        ("<b>Changing the number of cards or the sides</b> needs no reloading.", "<b>Andere Kartenzahl oder vertauschte Seiten</b> verlangen kein neues Laden."),
    )
    H3("Disadvantages", "Nachteile")
    UL(
        ("<b>Coarser timing.</b> A note starts on a grid of 8.03 ms. If several notes start together, the player begins one after the other, about 1 ms each. In the test pieces with three cards, 95 % of the tones start at most 4 to 9 ms after their place on the grid, the latest one after 19 ms.", "<b>Gröberes Zeitraster.</b> Eine Note beginnt auf einem Raster von 8,03 ms. Beginnen mehrere zugleich, startet der Player eine nach der anderen, je etwa 1 ms. In den Teststücken mit drei Karten beginnen 95 % der Töne höchstens 4 bis 9 ms nach ihrem Platz im Raster, der späteste nach 19 ms."),
        ("<b>Only what the format can express.</b> All notes of an instrument have the same envelope. The earlier format could store any course for any note.", "<b>Es geht nur, was das Format ausdrücken kann.</b> Alle Noten eines Instruments haben dieselbe Hüllkurve. Das frühere Format konnte für jede Note einen beliebigen Verlauf speichern."),
        ("<b>Fixed tables.</b> At most 247 different tones and 256 entries for all envelopes. If a piece needs more, the converter combines very similar ones.", "<b>Feste Tabellen.</b> Höchstens 247 verschiedene Töne und 256 Einträge für alle Hüllkurven. Braucht ein Stück mehr, fasst der Konverter sehr ähnliche zusammen."),
        ("<b>Two samples at a time instead of three.</b> The converter distributes the strokes and leaves out the least important one if three meet. In 13 of 16 test pieces this concerns at most 2.4 % of the strokes (Document 6).", "<b>Zwei Samples zugleich statt drei.</b> Der Konverter verteilt die Schläge und lässt den unwichtigsten weg, wenn drei zusammentreffen. In 13 von 16 Teststücken betrifft das höchstens 2,4 % der Schläge (Dokument 6)."),
        ("<b>With fewer cards</b> than the song was made for, voices are missing for the whole song. Before, they could use a channel that was quiet at the moment. The converter can arrange a piece for one or two cards instead.", "<b>Mit weniger Karten</b>, als der Song vorsieht, fehlen Stimmen im ganzen Song. Früher konnten sie einen gerade ruhigen Kanal benutzen. Der Konverter kann ein Stück aber gezielt für eine oder zwei Karten einteilen."),
        ("<b>No compatibility.</b> MP8.MC from version 2.1 on plays only MC16SONG8. Earlier songs need the earlier player, which is in the folder <code>Archiv</code>. Original ALF songs are not affected.", "<b>Keine Kompatibilität.</b> MP8.MC spielt ab Version 2.1 nur MC16SONG8. Frühere Songs brauchen den früheren Player, er liegt im Ordner <code>Archiv</code>. Originale ALF-Songs sind nicht betroffen."),
    )

    # ---------- 3 ----------
    H("The song file", "Die Song-Datei")
    P(
        "A song is one file with everything it needs. On a DOS 3.3 disk it has the type B and a name that begins with <code>SONG</code> (from 64 KB on), <code>SONG48</code> (from 48 KB on) or <code>SONG128</code> (128 KB) and a space. DOS puts 4 bytes in front, address and length; the player ignores the address. On a ProDOS volume the file has the type BIN and begins directly with the header.",
        "Ein Song ist eine einzige Datei mit allem, was er braucht. Auf einer DOS-3.3-Diskette hat sie den Typ B und einen Namen, der mit <code>SONG</code> (ab 64 KB), <code>SONG48</code> (ab 48 KB) oder <code>SONG128</code> (128 KB) und einem Leerzeichen beginnt. DOS stellt 4 Bytes voran, Adresse und Länge; die Adresse beachtet der Player nicht. Unter ProDOS hat die Datei den Typ BIN und beginnt direkt mit dem Kopf.",
    )
    g = Svg(640, 96)
    x = 4
    for w, l, c in ((66, [L("header", "Kopf"), "76 Bytes" if de else "76 bytes"], T1), (260, [L("song data: tables and note lists", "Songdaten: Tabellen und Notenlisten"), L("compressed", "komprimiert")], T2), (106, [L("description", "Beschreibung"), "0 / 160 Bytes" if de else "0 / 160 bytes"], T1), (66, ["Sample 1", L("compressed", "kompr.") if de else "compr."], T3), (66, ["Sample 2", "kompr." if de else "compr."], T3), (62, ["…"], T3)):
        g.box(x, 20, w, 56, l, c, size=11.5)
        x += w
    d.fig(g, L("Parts of a song file.", "Teile einer Song-Datei."))
    d.table(
        ["Offset", L("Bytes", "Bytes"), L("Content", "Inhalt")],
        [
            ["0", "9", L("the text <code>MC16SONG8</code>", "der Text <code>MC16SONG8</code>")],
            ["9", "1", L("smallest computer that has room for the song: 0 = 48 KB, 1 = 64 KB, 2 = 128 KB", "kleinster Rechner, in den der Song passt: 0 = 48 KB, 1 = 64 KB, 2 = 128 KB")],
            ["10", "1", L("number of voices, 0 to 9", "Zahl der Stimmen, 0 bis 9")],
            ["11", "1", L("number of sample tracks, 0 to 2", "Zahl der Sample-Spuren, 0 bis 2")],
            ["12", "9", L("side of each voice, the most important voice first: 0 left, 1 middle, 2 right", "Seite jeder Stimme, die wichtigste zuerst: 0 links, 1 Mitte, 2 rechts")],
            ["21", "2", L("side of each sample track, the most important track last: if both share a DAC because cards are missing, and start together, the last one is heard", "Seite jeder Sample-Spur, die wichtigste zuletzt: Teilen sich beide einen DAC, weil Karten fehlen, und beginnen zugleich, ist die letzte zu hören")],
            ["23", "4", L("length as text, for example <code>1:16</code>", "Länge als Text, zum Beispiel <code>1:16</code>")],
            ["27", "1", L("pages of the unpacked song data", "Seiten der ausgepackten Songdaten")],
            ["28", "1", L("number of samples, 0 to 16", "Zahl der Samples, 0 bis 16")],
            ["29", "1", L("1 = a description follows the song data", "1 = auf die Songdaten folgt eine Beschreibung")],
            ["30", "30", L("title, filled up with spaces", "Titel, mit Leerzeichen aufgefüllt")],
            ["60", "16", L("pages of each unpacked sample", "Seiten jedes ausgepackten Samples")],
        ],
        L("The header. Offsets count from the first letter of the text MC16SONG8.", "Der Kopf. Die Offsets zählen vom ersten Buchstaben des Textes MC16SONG8."),
        num=(0, 1),
        widths=[10, 10, 80],
    )
    P(
        "Song data and samples are always whole pages of 256 bytes. The description has four lines of 40 characters in the screen code of the Apple (highest bit set) and is not compressed.",
        "Songdaten und Samples sind immer ganze Seiten zu 256 Bytes. Die Beschreibung hat vier Zeilen zu 40 Zeichen im Bildschirmcode des Apple (oberstes Bit gesetzt) und ist nicht komprimiert.",
    )
    H3("Compression", "Kompression")
    P(
        "The song data and every sample are compressed separately. A control byte says how it goes on:",
        "Die Songdaten und jedes Sample sind für sich komprimiert. Ein Steuerbyte sagt, wie es weitergeht:",
    )
    d.table(
        [L("Control byte", "Steuerbyte"), L("Followed by", "Danach"), L("Meaning", "Bedeutung")],
        [
            ["<code>00</code>–<code>7F</code>: n", L("n + 1 bytes", "n + 1 Bytes"), L("take over these bytes unchanged", "diese Bytes unverändert übernehmen")],
            ["<code>80</code>–<code>FF</code>: 80 + n", L("distance, 2 bytes, low byte first", "Abstand, 2 Bytes, niederes zuerst"), L("copy n + 3 bytes that were already unpacked; the distance is negative, <code>FFFF</code> is the byte directly before", "n + 3 schon ausgepackte Bytes kopieren; der Abstand ist negativ, <code>FFFF</code> ist das Byte direkt davor")],
        ],
        None,
        widths=[24, 30, 46],
    )
    P(
        "The player unpacks while it loads and needs no additional memory for it: it reads the part to copy from the place where it has just stored it.",
        "Der Player packt beim Laden aus und braucht dafür keinen zusätzlichen Speicher: Was er kopieren soll, liest er dort, wo er es gerade abgelegt hat.",
    )
    H3("The unpacked song data", "Die ausgepackten Songdaten")
    g = Svg(640, 236)
    for i, (n, t_) in enumerate((("NEX", L("next entry", "nächster Eintrag")), ("LEV", L("level", "Pegel")), ("DUR", L("duration", "Dauer")), ("TLO", L("divisor, low", "Teiler, unten")), ("THI", L("divisor, high", "Teiler, oben")))):
        c = T3 if i < 3 else T7
        g.box(4 + 88 * i, 28, 86, 44, [n, t_], c, size=11 if de else 12)
    g.text(4, 18, L("page 0 to 2: envelopes", "Seite 0 bis 2: Hüllkurven"), 11.5, color=SUB)
    g.text(270, 18, L("page 3, 4: tones", "Seite 3, 4: Töne"), 11.5, color=SUB)
    g.box(446, 28, 190, 44, [L("from page 5: note lists", "ab Seite 5: Notenlisten"), L("(drawn below)", "(unten gezeichnet)")], T2)
    g.arrow((540, 74), (540, 90), (60, 90), (60, 104))
    g.box(4, 106, 118, 40, [L("number of addresses", "Zahl der Adressen"), "2 Bytes" if de else "2 bytes"], T0, size=11)
    g.box(126, 106, 150, 40, [L("start of the section lists", "Beginn der Listen"), L("one address for each track", "eine Adresse je Spur")], T0, size=11)
    g.box(280, 106, 200, 40, [L("section lists: A A B A C 0 …", "Abschnittslisten: A A B A C 0 …"), L("one address for each section", "eine Adresse je Abschnitt")], T1, size=11)
    for i, n in enumerate("ABC"):
        g.box(280 + 118 * i, 184, 112, 40, [L("section ", "Abschnitt ") + n, L("entries, then 0", "Einträge, dann 0")], T2, size=11)
    g.arrow((210, 148), (210, 164), (300, 164), (300, 148))
    g.arrow((330, 148), (330, 182))
    g.arrow((372, 148), (372, 166), (450, 166), (450, 182))
    g.arrow((416, 148), (416, 160), (566, 160), (566, 182))
    d.fig(g, L("The song data in memory. In the player they begin at $2A00.", "Die Songdaten im Speicher. Im Player beginnen sie bei $2A00."))
    P(
        "All addresses have two bytes, low byte first, and count from the beginning of the song data. After loading, the player adds the place in memory. An address 0 ends a section list; the song ends when the first track is at its end. The tracks come in this order: always two sample tracks (unused ones contain only rests), then the voices.",
        "Alle Adressen haben zwei Bytes, das niedere zuerst, und zählen vom Anfang der Songdaten. Nach dem Laden addiert der Player den Platz im Speicher. Die Adresse 0 beendet eine Abschnittsliste; der Song endet, sobald die erste Spur am Ende ist. Reihenfolge der Spuren: immer zwei Sample-Spuren (unbenutzte enthalten nur Pausen), dann die Stimmen.",
    )
    P(
        "Equal sections are stored once, no matter in which track they appear. Because each track has its own list, a drum pattern can repeat while the melody goes on.",
        "Gleiche Abschnitte werden einmal gespeichert, egal in welcher Spur sie vorkommen. Weil jede Spur ihre eigene Liste hat, kann sich ein Schlagzeugmuster wiederholen, während die Melodie weiterläuft.",
    )

    # ---------- 4 ----------
    H("The note lists", "Die Notenlisten")
    P(
        "Every entry has two bytes: a code and a value. Codes from 8 on take time, and their value is a duration in ticks. A <b>tick</b> has 128 sample values, that is 8.03 ms.",
        "Jeder Eintrag hat zwei Bytes: einen Code und einen Wert. Codes ab 8 brauchen Zeit, ihr Wert ist eine Dauer in Takten. Ein <b>Takt</b> hat 128 Samplewerte, das sind 8,03 ms.",
    )
    d.table(
        ["Code", L("Value", "Wert"), L("Meaning", "Bedeutung")],
        [
            ["<code>00</code>", "–", L("end of the section; it is filled up to an even number of bytes", "Ende des Abschnitts; er wird auf eine gerade Zahl von Bytes aufgefüllt")],
            ["<code>01</code>", L("position", "Lage"), L("instrument: the next notes start their envelope at this position of the tables", "Instrument: Die nächsten Noten beginnen ihre Hüllkurve an dieser Stelle der Tabellen")],
            ["<code>03</code>", "0–127", L("loudness of the next notes, 127 = full; steps of 0.4 dB", "Lautstärke der nächsten Noten, 127 = voll; Schritte von 0,4 dB")],
            ["<code>04</code>", L("position", "Lage"), L("go on in the envelope tables at this position: a note is released, or 0 = silent", "in den Hüllkurven an dieser Stelle weitermachen: Die Note klingt aus, oder 0 = still")],
            ["<code>08</code>", L("duration", "Dauer"), L("rest: just wait, a sounding tone goes on", "Pause: nur warten, ein klingender Ton klingt weiter")],
            ["<code>09</code>–<code>FF</code>", L("duration", "Dauer"), L("voices: tone with this number, its divisor is in TLO and THI. Sample tracks: sample 1 has the code 9, sample 2 the code 10 …", "Stimmen: Ton mit dieser Nummer, sein Teiler steht in TLO und THI. Sample-Spuren: Sample 1 hat den Code 9, Sample 2 den Code 10 …")],
        ],
        L("Entries of the note lists. Codes 2 and 5 to 7 are not used.", "Einträge der Notenlisten. Die Codes 2 und 5 bis 7 sind unbenutzt."),
        widths=[14, 14, 72],
    )
    UL(
        ("<b>Duration.</b> 1 to 127 ticks, up to 1.02 s. Longer notes go on with a rest.", "<b>Dauer.</b> 1 bis 127 Takte, also bis 1,02 s. Längere Noten gehen mit einer Pause weiter."),
        ("<b>Tie.</b> If the highest bit of a duration is set, only the tone changes and the envelope goes on. This makes arpeggios, slides and vibrato with two bytes per change.", "<b>Bindung.</b> Ist das oberste Bit einer Dauer gesetzt, wechselt nur der Ton, die Hüllkurve läuft weiter. So entstehen Arpeggio, Gleiten und Vibrato mit zwei Bytes je Wechsel."),
        ("<b>Section start.</b> Instrument and loudness are repeated before the first note, so that a section sounds the same after any other.", "<b>Anfang eines Abschnitts.</b> Instrument und Lautstärke stehen vor der ersten Note noch einmal, damit ein Abschnitt nach jedem anderen gleich klingt."),
    )
    H3("Example", "Beispiel")
    f, s = beispiel()
    P(
        f"One second of music: two notes of a voice, the second one with a change of the tone, and two strokes of a bass drum. The file has {zahl(len(f) - 4)} bytes, most of them for the sample. These are the note lists of both tracks:",
        f"Eine Sekunde Musik: zwei Noten einer Stimme, die zweite mit einem Tonwechsel, und zwei Schläge einer Bassdrum. Die Datei hat {zahl(len(f) - 4)} Bytes, die meisten davon für das Sample. Das sind die Notenlisten der beiden Spuren:",
    )
    R = []
    for nr, name in ((0, L("sample track 1", "Sample-Spur 1")), (m8.SPUREN, L("voice 1", "Stimme 1"))):
        for t, c, w in s.ereignisse(nr):
            w0 = w & 127
            if c == m8.INSTR:
                x = L(f"instrument: envelope from position {w}", f"Instrument: Hüllkurve ab Lage {w}")
            elif c == m8.LAUT:
                x = L(f"loudness {w} (–{komma((127 - w) * .4)} dB)", f"Lautstärke {w} (–{komma((127 - w) * .4)} dB)")
            elif c == m8.LAGE:
                x = L(f"release: go on at position {w}", f"Ausklingen: weiter ab Lage {w}")
            elif c == m8.RUHE:
                x = L(f"wait {w0} ticks", f"{w0} Takte warten")
            elif nr < m8.SPUREN:
                x = L(f"sample {c - 8}, then wait {w0} ticks", f"Sample {c - 8}, dann {w0} Takte warten")
            else:
                D = s.teiler[c]
                x = L(f"tone {c}: divisor {D} = {komma(m8.UHR / D)} Hz, {w0} ticks", f"Ton {c}: Teiler {D} = {komma(m8.UHR / D)} Hz, {w0} Takte") + (L(", tied", ", gebunden") if w & 128 else "")
            R.append([name, str(t), f"{c:02X} {w:02X}", x])
            name = ""
    d.table([L("Track", "Spur"), L("Tick", "Takt"), "Bytes", L("Meaning", "Bedeutung")], R, None, num=(1,), mono=(2,), widths=[20, 10, 14, 56])
    P(
        "<code>python3 mc16werkzeug.py text SONG.bin SONG.txt</code> prints the lists of any song like this.",
        "<code>python3 mc16werkzeug.py text SONG.bin SONG.txt</code> zeigt die Listen jedes Songs auf diese Weise.",
    )

    # ---------- 5 ----------
    H("From the song data to the sound", "Von den Songdaten zum Klang")
    P(
        "The card has three channels, each with a timer for the pitch and a DAC for the loudness. A voice needs two numbers from the player: the <b>divisor</b> of its timer and the <b>volume byte</b> of its DAC. A sample needs a new value for its DAC 15,945 times per second.",
        "Die Karte hat drei Kanäle, jeden mit einem Zeitgeber für die Tonhöhe und einem DAC für die Lautstärke. Eine Stimme braucht vom Player zwei Zahlen: den <b>Teiler</b> ihres Zeitgebers und das <b>Lautstärkebyte</b> ihres DAC. Ein Sample braucht 15.945-mal pro Sekunde einen neuen Wert für seinen DAC.",
    )
    g = Svg(640, 190)
    g.box(4, 14, 96, 38, [L("tone", "Ton"), L("from the list", "aus der Liste")], T2, size=11.5)
    g.box(150, 14, 116, 38, ["TLO, THI", L("table of divisors", "Tabelle der Teiler")], T7, size=11.5)
    g.box(510, 14, 126, 38, [L("timer 8253", "Zeitgeber 8253"), L("pitch", "Tonhöhe")], T0, size=11.5)
    g.arrow((100, 33), (148, 33)); g.arrow((266, 33), (508, 33))
    g.box(4, 74, 96, 38, ["Instrument", L("start position", "Startlage")], T2, size=11.5)
    g.box(150, 74, 116, 38, ["NEX, DUR, LEV", L("envelope", "Hüllkurve")], T3, size=11.5)
    g.box(4, 136, 96, 38, [L("loudness", "Lautstärke"), L("from the list", "aus der Liste")], T2, size=11.5)
    g.arrow((100, 93), (148, 93)); g.arrow((266, 93), (306, 93))
    g.box(308, 74, 38, 38, "+", "#fff", size=15)
    g.arrow((100, 155), (327, 155), (327, 114))
    g.box(386, 74, 88, 38, ["MAP", L("dB → byte", "dB → Byte")], T1, size=11.5)
    g.arrow((346, 93), (384, 93)); g.arrow((474, 93), (508, 93))
    g.box(510, 74, 126, 38, ["DAC-76", L("loudness", "Lautstärke")], T0, size=11.5)
    d.fig(g, L("The way of a note. Only additions and tables are needed; the 6502 has no time to multiply.", "Der Weg einer Note. Es genügen Additionen und Tabellen; zum Multiplizieren hätte der 6502 keine Zeit."))
    H3("Pitch", "Tonhöhe")
    P(
        "The timer of the card divides 1,782,000 Hz by the divisor and gives a square wave. The code of a tone is an index into the tables TLO and THI, which hold the divisors that this song uses. Example: divisor 4,050 gives 440 Hz. The player always sends both bytes together, 6 processor cycles apart (Document 3, section 6).",
        "Der Zeitgeber der Karte teilt 1.782.000 Hz durch den Teiler und liefert einen Rechteckton. Der Code eines Tons ist ein Index in die Tabellen TLO und THI. Sie enthalten die Teiler, die dieser Song benutzt. Beispiel: Der Teiler 4.050 ergibt 440 Hz. Der Player schickt immer beide Bytes zusammen, 6 Prozessortakte nacheinander (Dokument 3, Abschnitt 6).",
    )
    H3("Envelope", "Hüllkurve")
    P(
        "The envelopes of all instruments lie one after the other in three tables. An entry at position p says: hold the level LEV[p] for DUR[p] steps, then go on at position NEX[p]. One step is one tick, 8.03 ms. The last entry points to itself, so the level stays. A level is a number from 0 to 127 in steps of 0.4 dB; 127 is full, 0 is silent.",
        "Die Hüllkurven aller Instrumente liegen hintereinander in drei Tabellen. Ein Eintrag an der Stelle p sagt: Halte den Pegel LEV[p] für DUR[p] Schritte, dann geht es an der Stelle NEX[p] weiter. Ein Schritt ist ein Takt, also 8,03 ms. Der letzte Eintrag zeigt auf sich selbst, der Pegel bleibt also stehen. Ein Pegel ist eine Zahl von 0 bis 127 in Schritten von 0,4 dB; 127 ist voll, 0 ist still.",
    )
    H_ = m8.Huellen()
    T = m8.TICK * 1000
    i = vme.Instrument("X", 0, [[0, 1000], [60000, 1000], [240000, 450]], 0)
    pegel = [127 - 4 * round((127 - m8.einheit(i.pegel(k * 1000 * T) / 1000)) / 4) for k in range(36)]
    kette = []
    p_ = H_.lege(pegel)
    while True:
        kette.append((p_, H_.lev[p_], H_.dur[p_], H_.nex[p_]))
        if H_.nex[p_] == p_:
            break
        p_ = H_.nex[p_]
    g = Svg(640, 208)
    p = Plot(g, 46, 26, 330, 134, 0, 340, 104, 129)
    p.axes([0, 100, 200, 300], [107, 112, 117, 122, 127], L("time in ms", "Zeit in ms"), L("level", "Pegel"))
    xs = [k * 3.4 for k in range(101)]
    p.curve([(x, max(104, 127 + 20 * math.log10(i.pegel(x * 1000) / 1000) / .4)) for x in xs], LINE, 1.4, "4 3")
    t, pts = 0, []
    for a, l, dau, n in kette:
        e = 340 if n == a else t + dau * T
        pts += [(t, l), (min(e, 340), l)]
        t = e
    p.curve(pts, C3, 2.2)
    g.text(400, 26, L("tables", "Tabellen"), 12, weight=600)
    for j, h in enumerate((L("position", "Lage"), "LEV", "DUR", "NEX")):
        g.text(436 + 56 * j, 48, h, 11.5, "end", SUB)
    for z, (a, l, dau, n) in enumerate(kette):
        for j, v in enumerate((a, l, dau, n)):
            g.text(436 + 56 * j, 68 + 18 * z, v, 11.5, "end", mono=True)
    d.fig(g, L("An envelope: dashed as drawn in VMM Editor, solid as the player plays it, and its entries in the tables.", "Eine Hüllkurve: gestrichelt, wie sie im VMM Editor gezeichnet ist, durchgezogen, wie der Player sie spielt, und ihre Einträge in den Tabellen."))
    P(
        "Long steady parts need only one entry. Envelopes with the same end share it. For the end of a note there are chains of their own, which lead from a certain level to silence; the entry <code>04</code> in the note list jumps there.",
        "Lange gleichbleibende Teile brauchen nur einen Eintrag. Hüllkurven mit gleichem Ende teilen es sich. Für das Ende einer Note gibt es eigene Ketten, die von einem bestimmten Pegel zur Stille führen; dorthin springt der Eintrag <code>04</code> der Notenliste.",
    )
    H3("Loudness", "Lautstärke")
    P(
        "Levels are logarithmic, so “envelope times loudness” becomes an addition: sum = level + loudness. The table MAP turns the sum into the volume byte. The sum 254 is full; every step less is 0.4 dB softer; sums up to 127 are silent. MAP follows the curve of the DAC-76 (section 7).",
        "Pegel sind logarithmisch, deshalb wird aus „Hüllkurve mal Lautstärke“ eine Addition: Summe = Pegel + Lautstärke. Die Tabelle MAP macht aus der Summe das Lautstärkebyte. Die Summe 254 ist voll, jeder Schritt weniger ist 0,4 dB leiser, Summen bis 127 sind still. MAP folgt der Kennlinie des DAC-76 (Abschnitt 7).",
    )
    K = m8.lautstaerken()
    P(
        f"Example: level 112 in the envelope and loudness 116 of the note give 228. That is 26 steps or 10.4 dB below full, and MAP[228] = {K[228]} is written to the DAC.",
        f"Beispiel: Pegel 112 in der Hüllkurve und Lautstärke 116 der Note ergeben 228. Das sind 26 Schritte oder 10,4 dB unter voll, und MAP[228] = {K[228]} kommt in den DAC.",
    )
    H3("Samples", "Samples")
    P(
        "The entry of a sample track puts the first page of the sample into the pointers for the next tick. The sample therefore starts exactly at the beginning of the next tick; the converter places the entry one tick early. A table (NXT) names the following page for every page, and behind the last one comes a page of silence. So the sample plays to its end by itself. A new sample on the same track cuts off the old one.",
        "Der Eintrag einer Sample-Spur setzt die erste Seite des Samples in die Zeiger für den nächsten Takt. Das Sample beginnt also genau am Anfang des nächsten Taktes; der Konverter stellt den Eintrag dafür einen Takt früher. Eine Tabelle (NXT) nennt zu jeder Seite die folgende, nach der letzten kommt eine Seite Stille. So spielt das Sample von selbst bis zu seinem Ende. Ein neues Sample auf derselben Spur schneidet das alte ab.",
    )
    H3("One tick in the player", "Ein Takt im Player")
    P(
        "The processor has no timer and no interrupt here. The program consists of <b>time slots</b> of exactly 64 cycles. Each one sends a value to both sample DACs, which takes 42 cycles, and has 22 cycles left for one small step of the music (section 6). A tick has 128 slots:",
        "Der Prozessor hat hier weder Zeitgeber noch Interrupt. Das Programm besteht aus <b>Zeitscheiben</b> von genau 64 Prozessortakten. Jede schickt einen Wert an beide Sample-DACs, das dauert 42 Prozessortakte, und hat 22 übrig für einen kleinen Schritt der Musik (Abschnitt 6). Ein Takt hat 128 Zeitscheiben:",
    )
    g = Svg(640, 132)
    x = 4
    for w, l, c in ((84, [L("samples", "Samples"), L("next pages", "nächste Seiten")], T3), (112, [L("envelopes", "Hüllkurven"), L("of all voices", "aller Stimmen")], T3), (52, [L("clock", "Uhr"), L("key", "Taste")], T0), (66, [L("track 1", "Spur 1")], T2), (66, [L("track 2", "Spur 2")], T2), (120, [L("track 3: note", "Spur 3: Note"), L("new tone", "neuer Ton")], "#f9cdb5"), (54, ["…"], T2), (76, [L("wait", "warten")], "#fff")):
        g.box(x, 24, w, 50, l, c, size=11)
        x += w
    g.line([(4, 82), (4, 90), (634, 90), (634, 82)])
    g.text(319, 108, L("1 tick = 128 slots = 8.03 ms; every slot also sends one value to each sample DAC", "1 Takt = 128 Zeitscheiben = 8,03 ms; jede schickt nebenbei einen Wert an jeden Sample-DAC"), 11.5, "middle", weight=600)
    d.fig(g, L("Work during one tick.", "Die Arbeit in einem Takt."))
    UL(
        ("<b>Beginning of a tick.</b> The program changes to the other set of pointers for the samples, which was prepared before. Then it serves the envelopes of all voices. For each voice it counts DUR down; only when it reaches zero does it fetch the next entry, add the loudness, look into MAP and write to the DAC. A voice whose level stays costs half a slot, a new level two more.", "<b>Anfang eines Taktes.</b> Das Programm wechselt auf den zweiten, vorher vorbereiteten Satz Zeiger für die Samples. Dann bedient es die Hüllkurven aller Stimmen. Für jede zählt es DUR herunter. Erst wenn es bei null ist, holt es den nächsten Eintrag, addiert die Lautstärke, schaut in MAP nach und schreibt in den DAC. Eine Stimme, deren Pegel bleibt, kostet eine halbe Zeitscheibe, ein neuer Pegel zwei weitere."),
        ("<b>All tracks in turn.</b> Each has a counter for its duration. If it has run out, the program reads entries until one of them takes time again.", "<b>Alle Spuren der Reihe nach.</b> Jede hat einen Zähler für ihre Dauer. Ist er abgelaufen, liest das Programm Einträge, bis wieder einer Zeit braucht."),
        ("<b>A new tone</b> takes 13 slots or 0.8 ms: read code and duration, look up the divisor, write it, calculate the first volume and write it. Changing instrument or loudness takes 5 slots, a rest 6. Looking at a track that is still waiting takes 2.", "<b>Ein neuer Ton</b> braucht 13 Zeitscheiben oder 0,8 ms: Code und Dauer lesen, Teiler nachschlagen und schreiben, erste Lautstärke berechnen und schreiben. Ein Wechsel von Instrument oder Lautstärke braucht 5, eine Pause 6. Eine Spur, die noch wartet, kostet 2."),
        ("<b>If there is more to do</b> than fits into a tick, the rest is done in the next one, and the program catches up.", "<b>Ist mehr zu tun</b>, als in einen Takt passt, folgt der Rest im nächsten, und das Programm holt wieder auf."),
    )
    P(
        "The sample output never waits for the music. In the emulator, every test song sent all its values exactly 64 cycles apart, with one, two and three cards.",
        "Die Ausgabe der Samples wartet nie auf die Musik. Im Emulator kamen bei jedem Testsong alle Werte in genau 64 Prozessortakten Abstand, mit einer, zwei und drei Karten.",
    )

    # ---------- 6 ----------
    H("Why 15,945 Hz and two sample DACs?", "Warum 15.945 Hz und zwei Sample-DACs?")
    H3("1. The processor sets the timing", "1. Der Prozessor gibt den Takt vor")
    P(
        "The MC16 has no buffer and no interrupt. The 6502 must write every sample value at exactly the right moment, and it can only count its own cycles, 1,020,484 per second on average. One value for one DAC takes <b>19 cycles</b>: fetch it (5), copy it (2), look up the sign (4), write the magnitude (4), write the sign (4). Counting and testing for the end of a block takes <b>4 cycles</b>, the rest is for one small step of the music.",
        "Die MC16 hat weder Puffer noch Interrupt. Der 6502 muss jeden Samplewert im richtigen Moment schreiben, und er kann nur seine eigenen Takte zählen, im Mittel 1.020.484 pro Sekunde. Ein Wert für einen DAC braucht <b>19 Prozessortakte</b>: holen (5), kopieren (2), Vorzeichen nachschlagen (4), Betrag schreiben (4), Vorzeichen schreiben (4). Zählen und Prüfen auf das Blockende brauchen <b>4</b>, der Rest bleibt für einen kleinen Schritt der Musik.",
    )
    g = Svg(640, 124)
    x = 60
    for n, w, c in (("DAC 1", 19, T3), ("DAC 2", 19, T3), ("4", 4, T0), (L("music", "Musik"), 22, T2)):
        g.box(x, 14, w * 8.2, 40, n if w < 5 else [n, f"{w} " + L("cycles", "Takte")], c)
        x += w * 8.2
    g.line([(60, 62), (60, 70), (x, 70), (x, 62)])
    g.text((60 + x) / 2, 92, L("one slot = 2 × 19 + 4 + 22 = 64 cycles → 1,020,484 / 64 = 15,945 values per second", "eine Zeitscheibe = 2 × 19 + 4 + 22 = 64 → 1.020.484 / 64 = 15.945 Werte pro Sekunde"), 12, "middle", weight=600)
    d.fig(g, L("Use of the 64 cycles.", "Verwendung der 64 Prozessortakte."))
    R = []
    for k, m in ((3, 13), (2, 13), (2, 22)):
        n = 19 * k + 4 + m
        b = "<b>%s</b>" if m == 22 else "%s"
        R.append([b % x for x in (k, 9 - k, n, zahl(round(1020484 / n)), m, komma(m / n / (13 / 74), 2))])
    d.table(
        [L("Sample DACs", "Sample-DACs"), L("Voices left", "Stimmen übrig"), L("Cycles", "Prozessortakte"), L("Rate in Hz", "Rate in Hz"), L("for the music", "davon Musik"), L("Speed of the music", "Tempo der Musik")],
        R,
        L("The choice: three DACs as in the earlier player, two DACs as fast as possible, and the present division. Speed of the music: computing time for notes and envelopes per second, compared with the first line.", "Die Auswahl: drei DACs wie im früheren Player, zwei DACs so schnell wie möglich und die jetzige Aufteilung. Tempo der Musik: Rechenzeit für Noten und Hüllkurven pro Sekunde, verglichen mit der ersten Zeile."),
        num=(0, 1, 2, 3, 4, 5),
    )
    P(
        "Two DACs could run at 18,554 Hz. The present division gives a part of this gain to the music instead: with 22 cycles, steps that needed two slots before fit into one. The player therefore starts a tone in 13 slots instead of 29, serves all envelopes 125 times per second, and is so short that the memory of the third DAC and more goes to the songs. 64 is not a magic number: 62 or 66 cycles would work as well, but no step of the present program needs more than 22 cycles.",
        "Zwei DACs könnten mit 18.554 Hz laufen. Die jetzige Aufteilung gibt einen Teil dieses Gewinns an die Musik: Mit 22 Prozessortakten passen Schritte in eine Zeitscheibe, die vorher zwei brauchten. Der Player beginnt einen Ton deshalb in 13 statt 29 Zeitscheiben, bedient alle Hüllkurven 125-mal pro Sekunde und ist so kurz, dass den Songs mehr Speicher bleibt. Die 64 ist keine magische Zahl: Mit 62 oder 66 ginge es auch, aber kein Schritt des jetzigen Programms braucht mehr als 22 Prozessortakte.",
    )
    H3("2. Lower rates cost quality", "2. Niedrigere Raten kosten Qualität")
    P(
        "Seven short pieces were played through a model of the card at different rates and compared with the original at 44.1 kHz. The figure shows the distance between the signal and all errors together, weighted like human hearing.",
        "Sieben kurze Stücke liefen mit verschiedenen Raten durch ein Modell der Karte und wurden mit dem Original bei 44,1 kHz verglichen. Das Bild zeigt den Abstand zwischen dem Signal und allen Fehlern zusammen, bewertet wie das menschliche Gehör.",
    )
    G = {
        36: (33.4, 26.9, 32.2, 34.5, 21.6, 24.0, 19.4), 41: (33.0, 26.6, 31.4, 34.2, 19.4, 23.1, 16.3), 47: (32.5, 26.2, 30.7, 33.3, 15.5, 21.4, 12.9),
        51: (32.4, 25.9, 29.8, 33.4, 13.4, 20.0, 11.2), 55: (31.5, 25.3, 27.4, 32.8, 11.6, 18.5, 10.0), 60: (29.1, 24.3, 24.9, 30.0, 10.4, 17.1, 8.6),
        64: (27.2, 23.4, 23.5, 27.9, 9.1, 16.3, 7.7), 69: (25.3, 22.3, 21.8, 25.7, 7.8, 14.7, 6.7), 74: (23.9, 21.2, 20.5, 24.3, 6.4, 13.6, 5.5),
        80: (22.5, 20.1, 18.8, 22.9, 5.1, 12.9, 4.3), 85: (21.5, 19.3, 17.8, 21.9, 4.9, 11.9, 3.9), 110: (16.6, 15.3, 12.8, 17.3, 2.2, 8.7, 1.8),
        128: (15.3, 13.8, 11.3, 15.7, 0.8, 7.0, -0.2),
    }
    Q = sorted((1020484 / n / 1000, sum(v[:4]) / 4, sum(v[4:]) / 3) for n, v in G.items())
    g = Svg(640, 300)
    p = Plot(g, 60, 50, 480, 195, 7, 29, 0, 35)
    p.axes([8, 10, 13.79, 15.95, 18.55, 24, 28.35], [0, 10, 20, 30], L("sample rate in kHz", "Abtastrate in kHz"), L("signal-to-error distance in dB", "Abstand zwischen Signal und Fehler in dB"), xf=lambda v: komma(v) if v in (13.79, 15.95, 18.55, 28.35) else str(v), dy=32)
    for v, t_ in ((13.79, L("before", "früher")), (15.95, L("now", "jetzt"))):
        g.line([(p.X(v), 50), (p.X(v), 245)], LINE, 1, dash="4 3")
        g.text(p.X(v), 43, t_, 11, "middle", SUB)
    p.curve([(a, b) for a, b, c in Q], C1)
    p.curve([(a, c) for a, b, c in Q], C2)
    for a, b, c in Q:
        if min(abs(a - 13.79), abs(a - 15.95)) < 0.01:
            for q, cl in ((b, C1), (c, C2)):
                g.raw(f'<circle cx="{p.X(a)}" cy="{p.Y(q)}" r="4.5" fill="{cl}" stroke="#fff" stroke-width="2"/>')
                g.text(p.X(a) + 9, p.Y(q) + 14, komma(q), 11.5)
    g.text(p.X(28.35) + 8, p.Y(Q[-1][1]) + 4, L("piano, guitar,", "Klavier, Gitarre,"), 11.5)
    g.text(p.X(28.35) + 8, p.Y(Q[-1][1]) + 18, L("trombone", "Posaune"), 11.5)
    g.text(p.X(28.35) + 8, p.Y(Q[-1][2]) + 4, L("drums", "Schlagzeug"), 11.5)
    d.fig(g, L("Quality over the sample rate (simulation of one DAC).", "Qualität über der Abtastrate (Simulation eines DAC)."))
    P(
        "At 8 kHz drums lose most of their brightness. From 13.8 to 15.9 kHz the distance grows by 3 dB for melodic instruments and 2.5 dB for drums, and the frequency range from 6.9 to 8 kHz.",
        "Bei 8 kHz verliert das Schlagzeug seine Höhen fast ganz. Von 13,8 auf 15,9 kHz wächst der Abstand bei Melodieinstrumenten um 3 dB und beim Schlagzeug um 2,5 dB, der Frequenzbereich von 6,9 auf 8 kHz.",
    )
    H3("3. One rate for all", "3. Eine Rate für alle")
    P(
        "One second of a sample needs 62 pages or 15.6 KB. With one card a higher rate would be possible, but then every sample would have to exist in several versions. The format therefore uses 64 cycles everywhere. On European Apple II models the processor is slower by about half a percent, and samples and tempo follow it; the square waves keep their pitch, because the card has its own crystal.",
        "Eine Sekunde Sample braucht 62 Seiten oder 15,6 KB. Mit einer Karte wäre eine höhere Rate möglich, dann müsste es aber jedes Sample in mehreren Fassungen geben. Das Format verwendet deshalb überall 64 Prozessortakte. Bei europäischen Apple II ist der Prozessor etwa ein halbes Prozent langsamer, Samples und Tempo folgen ihm; die Rechtecktöne behalten ihre Höhe, weil die Karte einen eigenen Quarz hat.",
    )
    P(
        "Document 6 explains which other ways were examined and why they were rejected: three DACs, samples without a sign, and samples that the player adds up for one DAC.",
        "Welche anderen Wege geprüft und warum sie verworfen wurden, erklärt Dokument 6: drei DACs, Samples ohne Vorzeichen und Samples, die der Player für einen DAC zusammenrechnet.",
    )

    # ---------- 7 ----------
    H("Sample values and the card", "Samplewerte und die Karte")
    P(
        "A sample value has one byte v. <b>Bit 0 is the sign</b>: even values are positive, odd ones negative. The complete byte is also the <b>magnitude</b> on the exponential curve of the DAC-76:",
        "Ein Samplewert hat ein Byte v. <b>Bit 0 ist das Vorzeichen</b>: Gerade Werte sind positiv, ungerade negativ. Das ganze Byte ist zugleich der <b>Betrag</b> auf der exponentiellen Kennlinie des DAC-76:",
    )
    d.p(L("magnitude", "Betrag") + " = 2<sup>⌊v/32⌋</sup> × (v mod 32 + 33) – 33&emsp;(" + L("0 to 8,159", "0 bis 8.159") + ")")
    g = Svg(640, 236)
    p = Plot(g, 60, 28, 560, 150, 0, 255, -8159, 8159)
    p.axes([0, 64, 128, 192, 255], [-8159, -4000, 0, 4000, 8159], L("sample value v", "Samplewert v"), L("level", "Pegel"), yf=lambda v: zahl(v).replace("-", "–"))
    p.curve([(v, m8.PEGEL[v]) for v in range(0, 256, 2)], C1)
    p.curve([(v, -m8.PEGEL[v]) for v in range(1, 256, 2)], C2)
    g.text(p.X(196), p.Y(4900), L("even: positive", "gerade: positiv"), 11.5, "end")
    g.text(p.X(196), p.Y(-5900), L("odd: negative", "ungerade: negativ"), 11.5, "end")
    d.fig(g, L("Meaning of the sample values. The steps are fine near silence and coarse at high levels. The volume bytes of the voices follow the same curve.", "Bedeutung der Samplewerte. Die Stufen sind bei Stille fein und bei hohen Pegeln grob. Auch die Lautstärkebytes der Stimmen folgen dieser Kennlinie."))
    P(
        "The MC16 was made for square waves: the timer of a channel switches the sign of its DAC, and a register sets the loudness. For samples the timer is stopped. A control word without a divisor holds its output high (positive) or low (negative). One value needs two writes: the magnitude goes to the loudness register as it is, and 4 cycles later the control word for the sign follows, looked up in a table. This works with an unmodified card (Document 3).",
        "Die MC16 wurde für Rechtecktöne gebaut: Der Zeitgeber eines Kanals schaltet das Vorzeichen seines DAC um, ein Register stellt die Lautstärke ein. Für Samples wird der Zeitgeber angehalten. Ein Steuerwort ohne Teiler hält seinen Ausgang auf hoch (positiv) oder niedrig (negativ). Ein Wert braucht zwei Schreibzugriffe: Der Betrag geht unverändert in das Lautstärkeregister, 4 Prozessortakte später folgt das Steuerwort für das Vorzeichen aus einer Tabelle. Das geht mit einer unveränderten Karte (Dokument 3).",
    )

    # ---------- 8 ----------
    H("Limits", "Grenzen")
    d.table(
        [L("Property", "Eigenschaft"), L("Limit", "Grenze")],
        [
            [L("voices and sample tracks", "Stimmen und Sample-Spuren"), L("3 channels per card; at most 9 voices and 2 sample tracks, together 9", "3 Kanäle je Karte; höchstens 9 Stimmen und 2 Sample-Spuren, zusammen 9")],
            [L("samples", "Samples"), L("16 different ones", "16 verschiedene")],
            [L("tones", "Töne"), L("247 different divisors", "247 verschiedene Teiler")],
            [L("envelopes", "Hüllkurven"), L("256 entries for all instruments together, including the releases", "256 Einträge für alle Instrumente zusammen, mit dem Ausklingen")],
            [L("song data and samples", "Songdaten und Samples"), L(f"{sum(m8.SPEICHER[48])} pages (31 KB) with 48 KB; {sum(m8.SPEICHER[64])} pages (44 KB) from 64 KB on, 33 of them in the language card for samples only", f"{sum(m8.SPEICHER[48])} Seiten (31 KB) bei 48 KB; {sum(m8.SPEICHER[64])} Seiten (44 KB) ab 64 KB, davon 33 in der Language Card nur für Samples")],
            [L("start of tones and samples", "Beginn von Tönen und Samples"), L("grid of 8.03 ms", "Raster von 8,03 ms")],
            [L("envelope steps", "Schritte der Hüllkurven"), "8,03 ms" if de else "8.03 ms"],
        ],
        None,
        widths=[34, 66],
    )
    P(
        "The library for this format is <code>PC Tools/mp8song.py</code>; the player is described in Document 4, the converter and the format <code>.VME</code> of the editor in Document 5. Songs in the formats MC16SONG3 to 6 and their documentation are in the folder <code>Archiv</code>.",
        "Die Bibliothek für dieses Format ist <code>PC Tools/mp8song.py</code>. Den Player beschreibt Dokument 4, den Konverter und das Format <code>.VME</code> des Editors Dokument 5. Die Formate MC16SONG3 bis 6 und ihre Dokumentation liegen im Ordner <code>Archiv</code>.",
    )
    return d.fn, d.html(lang)
