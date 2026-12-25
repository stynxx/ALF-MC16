# (2026) VMM - Vintage Micro Music
"""All texts of the user interface: key -> (German, English), and the translation of the converter's messages"""
import re

T = {
    "titel": ("VMM Studio", "VMM Studio"),
    "sprache": ("Sprache", "Language"),
    "m_datei": ("Ablage", "File"),
    "m_bearb": ("Bearbeiten", "Edit"),
    "m_hilfe": ("Hilfe", "Help"),
    "kopf_musik": ("1 · Import", "1 · Import"),
    "kopf_bearb": ("2 · Bearbeitung", "2 · Edit"),
    "kopf_disk": ("3 · Speicherung", "3 · Save"),
    "leer": ("Links ein Stück auswählen,\num es zu bearbeiten", "Select a piece on the left\nto edit it"),
    "original": ("▶  Original anhören", "▶  Listen to the original"),
    "original_kurz": ("Original", "original"),
    "t_original": (
        "Spielt die Datei vor der Umwandlung. MIDI-Dateien enthalten nur Noten, ihr Klang ist hier vereinfacht.",
        "Plays the file before the conversion. MIDI files contain only notes, their sound is simplified here.",
    ),
    "f_teil": ("Ausschnitt:", "Part:"),
    "bis": ("bis", "to"),
    "ende": ("Ende", "end"),
    "hier": ("hier", "here"),
    "t_hier": ("Nimmt die Stelle, die gerade gespielt wird", "Takes the position that is being played"),
    "gm_trommel": ("Schlagzeug", "Drums"),
    "gm": (
        "Klavier,Glocken,Orgel,Gitarre,Bass,Streicher,Ensemble,Blech,Rohrblatt,Flöte,Synth-Solo,Synth-Fläche,Synth-Effekt,Ethno,Perkussion,Effekte",
        "Piano,Mallets,Organ,Guitar,Bass,Strings,Ensemble,Brass,Reed,Pipe,Synth lead,Synth pad,Synth effect,Ethnic,Percussive,Effects",
    ),
    "hierher": (
        "MIDI-, MOD-, S3M- oder\nALF-Dateien hierher ziehen",
        "Drop MIDI, MOD, S3M\nor ALF files here",
    ),
    "hierher_disk": (
        "Diskettenabbild (.dsk) hierher ziehen\noder „Neu“ wählen",
        "Drop a disk image (.dsk) here\nor choose “New”",
    ),
    "waehlen": ("Musik öffnen …", "Open music …"),
    "entfernen": ("Entfernen", "Remove"),
    "sp_titel": ("Titel", "Title"),
    "sp_art": ("Art", "Type"),
    "sp_ergebnis": ("Dauer", "Length"),
    "sp_sektoren": ("Sektoren", "Sectors"),
    "sp_hinweis": ("Hinweis", "Note"),
    "einst": ("Einstellungen", "Settings"),
    "f_titel": ("Titel:", "Title:"),
    "f_klang": ("Klang:", "Sound:"),
    "f_oktave": ("Tonlage:", "Pitch:"),
    "okt_0": ("wie erkannt", "as detected"),
    "okt_1": ("{n} Oktave", "{n} octave"),
    "okt_n": ("{n} Oktaven", "{n} octaves"),
    "f_fuelle": ("Klangfülle:", "Fullness:"),
    "f_huelle": ("Hüllkurve:", "Envelope:"),
    "hu_auto": ("automatisch", "automatic"),
    "hu_sample": ("wie im Sample", "as in the sample"),
    "hu_adsr": ("betonter Anschlag (ADSR)", "accented start (ADSR)"),
    "t_huelle": (
        "Lautstärkeverlauf der Töne. „Betonter Anschlag“ ersetzt gleichmäßig laute Samples durch eine klassische Hüllkurve, damit wiederholte Töne nicht verschmelzen. Automatisch: bei S3M betont, bei MOD wie im Sample.",
        "Loudness curve of the tones. “Accented start” replaces samples of even loudness by a classic envelope, so that repeated notes do not merge. Automatic: accented for S3M, as in the sample for MOD.",
    ),
    "einst_allg": ("Allgemein (für alle Stücke)", "General (for all pieces)"),
    "f_karten": ("Karten:", "Cards:"),
    "spaeter": ("noch nicht verfügbar", "not available yet"),
    "t_karten": (
        "Der Konverter teilt Stimmen und Schlagzeug für diese Zahl von Karten ein: 3, 6 oder 9 Kanäle.",
        "The converter arranges voices and drums for this number of cards: 3, 6 or 9 channels.",
    ),
    "fu_": ("automatisch", "automatic"),
    "fu_voller": ("voller (Song evtl. kürzer)", "fuller (song may get shorter)"),
    "fu_einfach": ("einfach", "simple"),
    "f_kanaele": ("Kanäle:", "Channels:"),
    "f_text": ("Beschreibung:", "Description:"),
    "psprache": ("Player-Sprache:", "Player language:"),
    "f_ziel": ("Zielsystem:", "Computer:"),
    "t_ziel": (
        "Speicher des Apple II. Mehr Speicher erlaubt längere Stücke und Samples.",
        "Memory of the Apple II. More memory allows longer pieces and samples.",
    ),
    "k_samples": ("Töne und Samples", "Tones and samples"),
    "k_toene": ("nur Töne, ohne Samples", "tones only, no samples"),
    "k_alf": ("klassischer ALF-Song", "classic ALF song"),
    "instr": ("Instrumente des Moduls:", "Instruments of the module:"),
    "i_auto": ("automatisch", "automatic"),
    "i_sample": ("Sample", "sample"),
    "i_ton": ("Ton", "tone"),
    "i_weg": ("weglassen", "leave out"),
    "ohne_namen": ("ohne Namen", "unnamed"),
    "hoeren": ("▶  Anhören", "▶  Listen"),
    "stopp": ("■  Stopp", "■  Stop"),
    "auf_disk": ("Auf die Diskette  →", "Add to disk  →"),
    "neu": ("Neu", "New"),
    "oeffnen": ("Öffnen …", "Open …"),
    "sichern": ("Sichern", "Save"),
    "sichern_als": ("Sichern als …", "Save as …"),
    "umbenennen": ("Umbenennen …", "Rename …"),
    "export": ("Exportieren …", "Export …"),
    "loeschen": ("Löschen", "Delete"),
    "widerruf": ("Widerrufen", "Undo"),
    "beenden": ("Beenden", "Quit"),
    "ueber": ("Über VMM Studio", "About VMM Studio"),
    "samples_zeigen": ("Samples und andere Dateien anzeigen", "Show samples and other files"),
    "unbenannt": ("Neue Diskette", "New disk"),
    "geaendert": ("geändert", "edited"),
    "frei": ("{frei} von {alle} Sektoren frei", "{frei} of {alle} sectors free"),
    "keine_disk": ("Keine Diskette geöffnet", "No disk open"),
    "start_aktuell": ("startet mit MP8", "boots with MP8"),
    "start_anders": ("startet mit einer anderen Player-Fassung", "boots with another version of the player"),
    "start_48": ("startet mit Player 8 für 48 KB", "boots with Player 8 for 48K"),
    "start_dos": ("ohne eigenen Player, für Laufwerk 2 geeignet", "no player of its own, usable in drive 2"),
    "alt": (
        "Diese Diskette hat noch einen älteren Player. Der neue kennt 48K und 128K und lässt den Controller-Slot wählen.",
        "This disk still has an earlier player. The new one knows 48K and 128K and lets you choose the controller slot.",
    ),
    "alt_knopf": ("Player erneuern", "Update player"),
    "alt_ok": ("Player erneuert. Bitte noch sichern.", "Player updated. Please save the disk."),
    "a_song": ("Song", "Song"),
    "a_alf": ("ALF-Song", "ALF song"),
    "a_sample": ("Sample", "Sample"),
    "a_test": ("Testlied", "Test song"),
    "a_bild": ("Titelbild", "Title picture"),
    "a_andere": ("Datei", "File"),
    "wartet": ("wartet …", "waiting …"),
    "rechnet": ("wird umgewandelt …", "converting …"),
    "fehler": ("Fehler", "Error"),
    "erg_song": ("{dauer} · Speicher {seiten} von {max}", "{dauer} · memory {seiten} of {max}"),
    "erg_alf": ("{dauer} · {kb} KB", "{dauer} · {kb} KB"),
    "fehlt": ("Sample fehlt: {namen}", "missing sample: {namen}"),
    "gesperrt": ("gesperrt", "locked"),
    "bereit": ("Bereit", "Ready"),
    "spielt": ("Klangvorschau: {titel}", "Preview: {titel}"),
    "vorbereiten": ("Klangvorschau wird berechnet: {titel}", "Calculating preview: {titel}"),
    "kein_ton": (
        "Auf diesem Rechner wurde kein Programm zum Abspielen gefunden.",
        "No program for playing sound was found on this computer.",
    ),
    "zugefuegt": ("Auf die Diskette gelegt: {namen}. Bitte noch sichern.", "Added to the disk: {namen}. Please save it."),
    "gesichert": ("Gesichert: {pfad}", "Saved: {pfad}"),
    "gesichert_bak": (
        "Gesichert: {pfad} (die vorherige Fassung liegt daneben als .bak)",
        "Saved: {pfad} (the previous version is next to it as .bak)",
    ),
    "geloescht": ("Gelöscht: {namen}", "Deleted: {namen}"),
    "exportiert": ("Exportiert nach {pfad}", "Exported to {pfad}"),
    "f_sichern": (
        "Die Änderungen an „{name}“ sind noch nicht gesichert.",
        "The changes to “{name}” have not been saved.",
    ),
    "verwerfen": ("Nicht sichern", "Don’t save"),
    "abbrechen": ("Abbrechen", "Cancel"),
    "ok": ("OK", "OK"),
    "ersetzen": ("Ersetzen", "Replace"),
    "f_ersetzen": (
        "„{name}“ ist schon auf der Diskette. Ersetzen?",
        "“{name}” is already on the disk. Replace it?",
    ),
    "f_ersetzen_datei": ("„{name}“ gibt es in diesem Ordner schon. Ersetzen?", "“{name}” already exists in this folder. Replace it?"),
    "f_loeschen": ("{namen} von der Diskette löschen?", "Delete {namen} from the disk?"),
    "f_mit_samples": (
        "Samples, die dann kein Song mehr braucht, werden mitgelöscht: {namen}",
        "Samples that no other song needs will be deleted too: {namen}",
    ),
    "f_benutzt": (
        "Achtung: Diese Samples werden noch von Songs gebraucht: {namen}",
        "Attention: songs still need these samples: {namen}",
    ),
    "f_titelmusik": (
        "Diese Diskette hat ein Titelbild. Der erste Song ist ihre Titelmusik; ohne ihn oder mit einem anderen "
        "Song startet die Demo nicht mehr richtig.",
        "This disk has a title picture. The first song is its title music; without it, or with a different song, "
        "the demo no longer starts correctly.",
    ),
    "trotzdem": ("Trotzdem", "Continue"),
    "f_neuername": ("Neuer Name (höchstens {n} Zeichen):", "New name (at most {n} characters):"),
    "f_name_da": ("Diesen Namen gibt es schon auf der Diskette.", "This name already exists on the disk."),
    "f_name_leer": ("Bitte einen Namen eingeben.", "Please enter a name."),
    "f_player": (
        "Songs für 48K oder 128K zeigt erst der neue Player MP8. Den Player auf dieser Diskette erneuern?",
        "Only the new player MP8 shows songs for 48K or 128K. Update the player on this disk?",
    ),
    "nicht48": (
        "Diese Diskette hat einen eigenen 48-KB-Player, der nur Songs mit dem Ziel 64K kennt.",
        "This disk has its own 48K player, which knows only songs made for 64K.",
    ),
    "zu_gross48": (
        "Der Song braucht {seiten} Speicherseiten, der 48-KB-Player dieser Diskette hat nur {max}.",
        "The song needs {seiten} pages of memory; the 48K player on this disk has only {max}.",
    ),
    "streit": (
        "Auf der Diskette gibt es schon andere Samples mit denselben Namen: {namen}. Nimm für diesen Song eine andere Diskette.",
        "The disk already has different samples with the same names: {namen}. Use another disk for this song.",
    ),
    "voll": (
        "Die Diskette ist zu voll: {noetig} Sektoren nötig, {frei} frei. Lösche zuerst etwas oder nimm eine neue Diskette.",
        "The disk is too full: {noetig} sectors needed, {frei} free. Delete something first or use a new disk.",
    ),
    "wahl_songs": ("ALF-Songs auswählen", "Select ALF songs"),
    "wahl_text": ("Songs auf {name}:", "Songs on {name}:"),
    "alle": ("Alle", "All"),
    "keine_songs": ("Auf {name} sind keine ALF-Songs.", "There are no ALF songs on {name}."),
    "unbekannt": ("Unbekannter Dateityp: {name}", "Unknown file type: {name}"),
    "filter_musik": ("Musik und ALF-Disketten", "Music and ALF disks"),
    "filter_disk": ("Diskettenabbild", "Disk image"),
    "e_160": (
        "Kein DOS-3.3-Abbild mit 140 KB in DOS-Sektorfolge (.dsk oder .do).",
        "Not a 140K DOS 3.3 image in DOS sector order (.dsk or .do).",
    ),
    "e_kaputt": ("Das Verzeichnis der Diskette ist beschädigt.", "The catalog of the disk is damaged."),
    "e_unklar": ("Unerwarteter Fehler", "Unexpected error"),
    "ueber_text": (
        "Wandelt MIDI-, MOD-, S3M- und ALF-Musik für die ALF MC16 um und bearbeitet Disketten für den Player MP8.\n\n"
        "Die Klangvorschau ist berechnet. Auf den echten Karten kann es etwas anders klingen.",
        "Converts MIDI, MOD, S3M and ALF music for the ALF MC16 and edits disks for the player MP8.\n\n"
        "The preview is calculated. The real cards can sound slightly different.",
    ),
}

# messages of the converters (German) -> English
M = [
    (r"zu lang fuer (\d+)K: auf (\d+) von (\d+) s gekuerzt", r"too long for \1K: shortened to \2 of \3 s"),
    (r"passt nicht in den Speicher", "does not fit into the memory"),
    (r"(\d+) gleichzeitige Schlaege ohne freie Spur weggelassen", r"\1 simultaneous drum hits left out (no free track)"),
    (r"(\d+) Schlaege ohne passendes Sample weggelassen \(Tasten (.*)\)", r"\1 drum hits without a suitable sample left out (keys \2)"),
    (r"keine Noten", "no notes"),
    (r"keine Noten in diesem Ausschnitt", "no notes in this part"),
    (r"der Ausschnitt beginnt hinter dem Ende", "the part starts behind the end"),
    (r"doppelte Kanaele entfallen: (.*)", r"duplicate channels dropped: \1"),
    (r"(\d+) verdoppelte Noten zusammengefasst", r"\1 doubled notes merged"),
    (r"Stimmen reichen nicht ueberall: (\d+) von (\d+) Noten weggelassen, (\d+) gekuerzt", r"not enough voices everywhere: \1 of \2 notes left out, \3 shortened"),
    (r"Stimmen reichen nicht: (\d+) Noten weggelassen, (\d+) gekuerzt", r"not enough voices: \1 notes left out, \2 shortened"),
    (r"keine MOD-Datei oder gepackt", "not a MOD file, or packed"),
    (r"keine MOD-Datei, gepackt oder beschaedigt", "not a MOD file, packed or damaged"),
    (r"S3M-Datei beschaedigt", "the S3M file is damaged"),
    (r"S3M mit gepackten Samples wird nicht unterstuetzt", "S3M files with packed samples are not supported"),
    (r"(\d+) von (\d+) Toenen weggelassen, davon (\d+) Echos; (\d+) gekuerzt", r"\1 of \2 notes left out, \3 of them echoes; \4 shortened"),
    (r"(\d+) leise Sample-Echos weggelassen", r"\1 quiet echoes of samples left out"),
    (r"Huellkurve mit betontem Anschlag: Instrument (.*)", r"envelope with accented start: instrument \1"),
    (r"FLT8-Module werden nicht unterstuetzt", "FLT8 modules are not supported"),
    (r"leeres Modul", "empty module"),
    (r"(\d+) von (\d+) Zusatzstimmen, sonst waere der Song kuerzer", r"\1 of \2 extra voices, otherwise the song would be shorter"),
    (r"ohne Zusatzwellen, sonst waere der Song kuerzer", "without extra waves, otherwise the song would be shorter"),
    (r"alle Instrumente oder Kanaele sind weggelassen", "all instruments or channels are left out"),
    (r"Instrumente aneinander angepasst \(Cent\): (.*)", r"instruments tuned to each other (cents): \1"),
    (r"sehr tiefe Instrumente um Oktaven gehoben: (.*)", r"very low instruments raised by octaves: \1"),
    (r"(\d+) seltene Sample/Tonhoehe-Paare weggelassen", r"\1 rare sample/pitch pairs left out"),
    (r"(\d+) Samples ohne freie Spur weggelassen", r"\1 samples left out (no free track)"),
    (r"(\d+) Kanaele, (\d+) Samples uebernommen, (\d+) Rechteckstimmen", r"\1 channels, \2 samples used, \3 square-wave voices"),
    (r"(\d+) leise Parts entfallen zugunsten der Samples", r"\1 quiet parts dropped in favour of the samples"),
    (r"(\d+) Bytes: zu gross fuer den Player \(hoechstens 37 KB\)", r"\1 bytes: too large for the player (at most 37 KB)"),
    (r"(\d+) Schlagzeugnoten weggelassen \(ohne Rauschen nicht spielbar\)", r"\1 drum notes left out (not playable without noise)"),
    (r"(\d+) Schlagzeugnoten weggelassen(.*)", r"\1 drum notes left out\2"),
    (r"Stimmen knapp: Trommeltoene als gestimmtes Rauschen", "few voices: drum tones as tuned noise"),
    (r"(\d+) Noten in den Tonumfang oktaviert", r"\1 notes moved by octaves into the range"),
    (r"braucht (\d+) MC16-Karten", r"needs \1 MC16 cards"),
    (r"(\d+) KB: zu gross fuer PLAY \(max. 28 KB\)", r"\1 KB: too large for the original PLAY program (28 KB)"),
    (r"dichter Satz: groeberes Zeitraster, damit der Player das Tempo haelt", "dense piece: coarser time grid so that the player keeps the tempo"),
    (r"keine MIDI-Datei", "not a MIDI file"),
    (r"nur Format 0/1 mit Viertel-Teilung", "only MIDI format 0 or 1 with quarter-note timing"),
    (r"Song zu lang.*", "song too long"),
    (r"Hoechstens 16 Samples", "at most 16 samples"),
    (r"Songdaten zu gross.*", "song data too large"),
    (r"Songkopf zu lang.*", "song header too long: use shorter names"),
    (r"Sample-Datei fehlt: (.*)", r"sample file missing: \1"),
    (r"Verzeichnis voll", "the catalog is full"),
    (r"Endlosschleife ohne Dauer", "endless loop in the song"),
]
UML = [("fuer", "für"), ("zusaetzlich", "zusätzlich"), ("ueber", "über"), ("Schlaege", "Schläge"), ("schlaege", "schläge"), ("Kanaele", "Kanäle"), ("gekuerzt", "gekürzt"), ("kuerzer", "kürzer"), ("waere", "wäre"),
       ("gross", "groß"), ("Tonhoehe", "Tonhöhe"), ("hoechstens", "höchstens"), ("Hoechstens", "Höchstens"), ("groeber", "gröber"), ("Huellkurve", "Hüllkurve"), ("Toenen", "Tönen"),
       ("haelt", "hält"), ("toene", "töne"), ("beschaedigt", "beschädigt"), ("unterstuetzt", "unterstützt"), ("laenge", "länge"), ("kuerzere", "kürzere")]

sprache = "de"


def tr(k, **w):
    t = T[k][sprache == "en"]
    return t.format(**w) if w else t


def meldung(z):
    """One message of the converter in the current language"""
    if sprache == "en":
        for a, b in M:
            m = re.fullmatch(a, z)
            if m:
                return m.expand(b)
        return z
    for a, b in UML:
        z = z.replace(a, b)
    return z
