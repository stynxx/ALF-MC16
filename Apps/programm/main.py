# (2026) VMM - Vintage Micro Music
"""VMM Disk Studio: window for the converters and disk images of the ALF MC16 player"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
if HIER not in sys.path:
    sys.path.insert(0, HIER)

if len(sys.argv) > 1 and sys.argv[1] == "--worker":  # before Qt is loaded
    import arbeiter

    sys.exit(arbeiter.main(sys.argv[2:]))

import re
import struct
import tempfile
import wave

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QProgressBar, QPushButton, QRadioButton, QScrollArea, QSplitter, QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

import arbeiter
import disk as dk
import texte
import tracker
from gemeinsam import Ablage, Spieler, Textfeld, Zeitfeld, anwendung, Zeile, frage, starte, zeit
from texte import meldung, tr

VERSION = "4.4"
MUSIK = (".mid", ".midi", ".alf", *tracker.ENDUNGEN)
# the first three can be chosen; the others need converters and players of their own
KARTEN = ("1 × ALF MC16", "2 × ALF MC16", "3 × ALF MC16", "ALF MC1", "AE Super Music Synthesizer", "1 × Mockingboard", "2 × Mockingboard")
ZIELE = (48, 64, 128)  # memory of the computers
FERTIG = (".bin", ".alf")  # files that go on the disk without a conversion
ABBILD = (".dsk", ".do", ".po", ".hdv", ".2mg")


VOR = re.compile(r"^(SONG(48|128)? |M:)")  # first word of the names of songs on the disk


def titel_von(name):
    return re.sub(r"^(SONG(48|128)? |M:)", "", name)


class Fassung:
    """One song made by the converter; system: the smallest computer that has room for it"""

    def __init__(s, kopf):
        """kopf: headline of the converter, NAME: duration, ..."""
        s.song = kopf[: kopf.rindex(": ") if kopf.startswith("M:") else re.search(r": \d+ s, ", kopf).start()]
        s.system = int(VOR.match(kopf)[2] or 64)
        m = re.search(r"Speicher ([\d,]+) von ([\d,]+) K", kopf)
        s.belegt, s.alle = (float(x.replace(",", ".")) * 1024 for x in m.groups()) if m else (0, 0)  # bytes
        s.datei = dk.mw.dateiname(titel_von(s.song))
        s.daten, s.wav, s.dauer = b"", None, 0
        s.ganz = ""  # length of the piece as text, if the end had to be left out


def art_von(x):
    """Kind of the file for the list"""
    m = re.search(r"\.8?(s3m|xm|med|mmd)\d?$|^8?(med|mmd)\d?\.", os.path.basename(x.pfad).lower())
    return (m[1] or m[2]).upper().replace("MMD", "MED") if m else x.art


class Stueck:
    """One music file in the left list with its settings and its result"""

    def __init__(s, pfad, name=None):
        s.pfad = pfad
        s.name = name or os.path.splitext(os.path.basename(pfad))[0]
        s.art = "MOD" if tracker.ist_modul(os.path.basename(pfad)) else "ALF" if pfad.lower().endswith(".alf") else "MIDI"
        s.titel = name or ""  # empty: the converter takes the title from the file
        s.klang = "alf" if s.art == "ALF" else "samples"
        s.von = 0.0  # part of the piece in seconds; bis 0 = to the end
        s.bis = 0.0
        s.original = None  # WAV of the file itself, made when it is heard for the first time
        s.oktave = 0
        s.fuelle = ""  # "" or "einfach": option of the converter
        s.instr = {}  # number -> "sample"/"ton"
        s.ohne = set()  # instruments to leave out
        s.lagen = {}  # number -> sides where it is heard, such as "L+R"
        s.kanaele = {}  # channels of the file: number -> name
        s.stumm = set()  # channels to leave out
        s.notiz = None  # description changed by the user; None: from the file
        s.beschreibung = ""  # the description in the result
        s.gewicht = "mitte"  # what matters most if the memory is too small: "klang", "mitte" or "laenge"
        s.ziele = {64}  # memory of the computer: 48, 64 or 128; the same for all pieces, like the number of cards
        s.karten = 3
        s.huelle = "auto"  # loudness curve of the tones of a module: "auto", "sample" or "adsr"
        s.namen = {}
        s.vorgabe = {}
        s.ordner = None
        s.stand = "offen"  # "offen", "wartet", "rechnet", "fertig", "fehler"; "alt": the settings have changed since the conversion
        s.leeren()
        if s.art == "MOD":
            try:
                with open(pfad, "rb") as f:
                    m = tracker.lies(f.read())
                s.namen = {i: x["name"].strip() for i, x in enumerate(m["ins"]) if x and x["pcm"] and "folgt" not in x}
                s.kanaele = {i + 1: "" for i in m["an"]}
            except Exception:  # the converter reports what is wrong with the file
                pass
        elif s.art == "MIDI":
            try:
                import original

                s.kanaele = {k: (n, p) for k, (n, p) in original.kanaele(pfad).items()}
            except Exception:
                pass

    def kanalname(s, k):
        """Text of the tick box for a channel"""
        x = s.kanaele[k]
        if not x:
            return str(k)
        n = tr("gm_trommel") if k == 10 else x[0] or tr("gm").split(",")[x[1] // 8]
        return f"{k}  {n if len(n) < 16 else n[:14] + '…'}"

    def leeren(s):
        s.info = []
        s.fehler = ""
        s.fassungen = []  # one Fassung for each memory size, smallest first; the values below are those of the last one
        s.song = None  # name on the disk
        s.daten = b""
        s.wav = None
        s.belegt = 0
        s.alle = 0  # memory the player has, in bytes
        s.dauer = 0

    def argumente(s):
        a = [s.pfad]
        if s.titel.strip():
            a += ["--titel=" + s.titel.strip()]
        if s.klang == "alf":
            a += ["--alf"]
        elif s.klang == "toene":
            a += ["--ohne-samples"]
        if s.von:
            a += ["--von", f"{s.von:.1f}"]
        if s.bis:
            a += ["--bis", f"{s.bis:.1f}"]
        if s.oktave and s.klang != "alf":
            a += [f"--oktave={s.oktave}"]
        if s.fuelle and s.art == "MOD":
            a += ["--" + s.fuelle]
        if s.huelle != "auto" and s.art == "MOD":
            a += ["--huelle", s.huelle]
        if s.karten != 3:
            a += ["--karten", str(s.karten)]
        if s.klang != "alf":
            a += ["--ziel", ",".join(map(str, sorted(s.ziele)))]
            if s.gewicht != "mitte":
                a += ["--gewicht", s.gewicht]
        if s.notiz is not None:
            a += ["--text", "|".join(s.notiz.split("\n"))]
        if s.stumm:
            a += ["--ohne-kanaele", ",".join(map(str, sorted(s.stumm)))]
        n = sorted(s.ohne)
        if n:
            a += ["--ohne-instrumente", ",".join(map(str, n))]
        for w, k in (("sample", "--samples"), ("ton", "--toene")):
            n = sorted(i for i, x in s.instr.items() if x == w and i not in s.ohne)
            if n and s.klang == "samples":
                a += [k, ",".join(map(str, n))]
        return a

    def ergebnis(s, ordner, log):
        """read the files that the converter has written"""
        Z = [z.rstrip() for z in log.splitlines() if z.strip()]
        f = next((z for z in Z if z.startswith("Fehler")), None)
        if f:
            s.fehler = meldung(re.sub(r"^Fehler( bei .*?)?: ", "", f, count=1)) if ": " in f else f
            s.roh_fehler = re.sub(r"^Fehler( bei .*?)?: ", "", f, count=1)
            return False
        lies = arbeiter._lies
        s.fassungen = []
        info = []
        s.beschreibung = next((z.strip()[6:] for z in Z if z.startswith("   Text: ")), "").replace("|", "\n")
        Z = [z for z in Z if not z.startswith("   Text: ")]
        for z in Z:  # a headline for each version, followed by its messages
            if VOR.match(z):
                s.fassungen.append(Fassung(z))
                info.append([])
            elif z.startswith("   ") and info:
                info[-1].append(z.strip())
            elif z.startswith("   "):
                s.info.append(z.strip())
        for f in s.fassungen:
            p = os.path.join(ordner, f.datei)
            if f.song.startswith("M:"):
                roh = lies(p + ".alf")
                f.daten = struct.pack("<H", len(roh)) + roh
            else:
                f.daten = lies(p + ".song.bin")
            if os.path.exists(p + ".wav"):
                f.wav = p + ".wav"
                with wave.open(f.wav) as x:
                    f.dauer = x.getnframes() / x.getframerate()
        if not s.fassungen:
            s.fehler = s.roh_fehler = log.strip()[-300:] or tr("e_unklar")
            return False
        f = s.fassungen[-1]
        s.song, s.daten, s.wav, s.dauer, s.belegt, s.alle = f.song, f.daten, f.wav, f.dauer, f.belegt, f.alle
        for i, (f, L) in enumerate(zip(s.fassungen, info)):
            for z in L:
                k = re.match(r"zu lang fuer \d+K: auf [\d:]+ von ([\d:]+) ", z)
                if k:
                    f.ganz = k[1]
                if z.startswith("Instrumente: "):
                    I = re.findall(r"(\d+):(Sample|Ton)(?: ([LMR+]+))?", z)
                    s.vorgabe = {int(a): b for a, b, _ in I}
                    s.lagen = {i: q for i, q in s.lagen.items() if i in s.ohne} | {int(a): q for a, _, q in I}
                elif all(z in M for M in info):
                    if i == 0:
                        s.info.append(z)
                else:
                    s.info.append((f.system, z))
        return True

    def kurz(s):
        """text for the list"""
        return ("⚠︎ " if s.fassungen and s.fassungen[-1].ganz else "") + zeit(s.dauer) if s.stand == "fertig" else tr("fehler" if s.stand == "fehler" else s.stand + "_kurz")

    def text(s):
        if s.stand == "fehler":
            return tr("fehler")
        if s.stand != "fertig":
            return tr("alt_lang" if s.stand == "alt" else s.stand)
        if len(s.fassungen) > 1:
            return " · ".join(f"{f.system}K {zeit(f.dauer)}" for f in s.fassungen)
        if s.song.startswith("SONG"):
            g = s.fassungen[-1].ganz
            return tr("erg_song", dauer=tr("erg_kurz", dauer=zeit(s.dauer), ganz=g) if g else zeit(s.dauer), seiten=texte.kb(s.belegt), max=texte.kb(s.alle))
        return tr("erg_alf", dauer=zeit(s.dauer), kb=texte.kb(len(s.daten)))


class Fenster(QMainWindow):
    def __init__(s):
        super().__init__()
        s.merk = QSettings("VMM", "VMM Studio")  # the earlier name, so that the settings stay
        if not s.merk.allKeys():  # the program was called MC16 Disk Studio up to version 1.7: take over its settings
            alt = QSettings("MC16", "MC16 Disk Studio")
            for k in ("sprache", "ordner", "diskordner", "export", "ziel", "karten"):
                if alt.value(k) is not None:
                    s.merk.setValue(k, alt.value(k))
        texte.sprache = "en" if s.merk.value("sprache") == "en" else "de"
        s.tmp = tempfile.TemporaryDirectory(prefix="mc16-", ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory(prefix="mc16-")
        s.stuecke = []
        s.disk = None
        s.arbeit = None  # (process, piece)
        s.vorschau = None
        s.nr = 0
        s.still = False  # while the program itself fills the settings
        s.baue()
        s.uebersetze()
        s.resize(1300, 760)

    # ---------------- layout ----------------
    def baue(s):
        K = lambda f: s.knopf(f)
        s.sprachwahl = QComboBox()
        s.sprachwahl.addItems(["Deutsch", "English"])
        s.sprachwahl.setCurrentIndex(texte.sprache == "en")
        s.sprachwahl.currentIndexChanged.connect(lambda i: s.setze_sprache(["de", "en"][i]))
        s.l_sprache = QLabel()
        s.kopf1, s.kopf2, s.kopf3 = QLabel(), QLabel(), QLabel()
        for k in (s.kopf1, s.kopf2, s.kopf3):
            k.setStyleSheet("font-size:18px;font-weight:600;")

        # left: music
        s.liste = QTreeWidget(rootIsDecorated=False, selectionMode=QAbstractItemView.SelectionMode.ExtendedSelection, alternatingRowColors=True)
        s.liste.setColumnCount(3)
        s.liste.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        s.liste.header().setStretchLastSection(False)
        s.liste.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        s.liste.header().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        s.liste.itemSelectionChanged.connect(s.gewaehlt)
        s.liste.itemDoubleClicked.connect(lambda *_: s.hoere_stueck())
        s.ablage1 = Ablage(s.liste)
        s.ablage1.dateien.connect(s.nimm_musik)
        s.b_wahl, s.b_weg = K(s.waehle_musik), K(s.entferne)
        z1 = QHBoxLayout()
        z1.addWidget(s.b_wahl)
        z1.addWidget(s.b_weg)
        z1.addStretch()

        s.instr_von = None  # the piece whose instruments are shown
        s.kasten = QGroupBox()
        s.f_titel = QLineEdit(maxLength=21)
        s.f_titel.editingFinished.connect(s.einstellung)
        s.f_text = Textfeld()  # four lines that the player shows below the list
        s.f_text.fertig.connect(s.beschreibe)
        s.l_text = QLabel()
        s.f_klang = QComboBox()
        s.f_klang.activated.connect(s.einstellung)
        s.f_oktave = QComboBox()
        s.f_oktave.activated.connect(s.einstellung)
        s.f_fuelle = QComboBox()
        s.f_fuelle.activated.connect(s.einstellung)
        s.f_huelle = QComboBox()
        s.f_huelle.activated.connect(s.einstellung)
        s.f_huelle.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        s.l_oktave, s.l_fuelle, s.l_kanaele, s.l_huelle, s.l_gewicht = QLabel(), QLabel(), QLabel(), QLabel(), QLabel()
        s.f_gewicht = QComboBox()
        s.f_gewicht.activated.connect(s.einstellung)
        s.f_gewicht.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        s.f_karten = QComboBox()  # general settings, for all pieces: sound cards and memory
        for n, k in enumerate(KARTEN):
            s.f_karten.addItem(k, n + 1 if n < 3 else None)
            s.f_karten.model().item(n).setEnabled(n < 3)
        s.l_karten = QLabel()
        s.f_ziel = QWidget()
        z = QHBoxLayout(s.f_ziel)
        z.setContentsMargins(0, 0, 0, 0)
        s.zielknoepfe = {}
        try:
            s.zielwahl, s.kartenwahl = int(s.merk.value("ziel") or 64), int(s.merk.value("karten") or 3)
        except ValueError:
            s.zielwahl, s.kartenwahl = 64, 3
        s.zielwahl, s.kartenwahl = s.zielwahl if s.zielwahl in ZIELE else 64, min(3, max(1, s.kartenwahl))
        s.f_karten.setCurrentIndex(s.kartenwahl - 1)
        s.f_karten.activated.connect(lambda i: s.allgemein(karten=i + 1))
        for n in ZIELE:
            c = s.zielknoepfe[n] = QRadioButton()
            c.setChecked(n == s.zielwahl)
            c.clicked.connect(lambda an, n=n: an and s.allgemein(ziel=n))
            z.addWidget(c)
        z.addStretch()
        s.l_ziel = QLabel()
        s.f_kanaele = QWidget()  # one tick box for each channel, filled by zeige_einstellungen
        s.gitter = QGridLayout(s.f_kanaele)
        s.gitter.setContentsMargins(0, 0, 0, 0)
        s.kanalknoepfe = []
        s.f_von, s.f_bis = Zeitfeld(), Zeitfeld()  # part of the piece; the buttons take the position that is played
        s.f_teil = QWidget()
        z = QHBoxLayout(s.f_teil)
        z.setContentsMargins(0, 0, 0, 0)
        s.b_von, s.b_bis, s.l_bis = K(lambda: s.hier("von")), K(lambda: s.hier("bis")), QLabel()
        for w in (s.f_von, s.b_von, s.l_bis, s.f_bis, s.b_bis):
            z.addWidget(w)
        z.addStretch()
        for w in (s.f_von, s.f_bis):
            w.editingFinished.connect(s.einstellung)
            w.setMinimumWidth(80)
        s.l_titel, s.l_klang, s.l_teil, s.l_instr = QLabel(), QLabel(), QLabel(), QLabel()
        s.instr = QTableWidget(0, 4, showGrid=False, selectionMode=QAbstractItemView.SelectionMode.NoSelection)
        s.instr.verticalHeader().hide()
        s.instr.horizontalHeader().setSectionsClickable(False)
        s.instr.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in (1, 2, 3):
            s.instr.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        s.instr.setMinimumHeight(110)
        s.info = QLabel(wordWrap=True, textInteractionFlags=Qt.TextInteractionFlag.TextSelectableByMouse)
        k = QVBoxLayout(s.kasten)
        f = QFormLayout()
        k.addLayout(f)
        f.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        f.addRow(s.l_titel, s.f_titel)
        f.addRow(s.l_text, s.f_text)
        f.addRow(s.l_teil, s.f_teil)
        f.addRow(s.l_klang, s.f_klang)
        f.addRow(s.l_oktave, s.f_oktave)
        f.addRow(s.l_fuelle, s.f_fuelle)
        f.addRow(s.l_huelle, s.f_huelle)
        f.addRow(s.l_gewicht, s.f_gewicht)
        f.addRow(s.l_kanaele, s.f_kanaele)
        k.addWidget(s.l_instr)
        k.addWidget(s.instr, 3)  # the list and the messages share the free height
        s.meldungen = QScrollArea(widgetResizable=True)  # several versions have many messages
        s.meldungen.setWidget(s.info)
        s.info.setAlignment(Qt.AlignmentFlag.AlignTop)
        s.info.setMargin(4)
        k.addWidget(s.meldungen, 2)
        s.b_wandel, s.b_alle = K(s.wandle), K(lambda: s.wandle(s.stuecke))
        s.b_hoer1, s.b_auf = K(s.hoere_stueck), K(s.auf_disk)
        s.b_auf.setDefault(True)
        z2 = QHBoxLayout()
        z2.addWidget(s.b_wandel)
        z2.addWidget(s.b_hoer1)
        z2.addStretch()
        z2.addWidget(s.b_auf)
        s.b_orig = K(s.hoere_original)
        z0 = QHBoxLayout()
        z0.addWidget(s.b_orig)
        z0.addStretch()
        z0.addWidget(s.b_alle)
        links = QWidget()
        l = QVBoxLayout(links)
        l.addWidget(s.kopf1)
        l.addLayout(z1)
        l.addWidget(s.ablage1, 1)
        l.addLayout(z0)
        mitte_ = QWidget()
        l = QVBoxLayout(mitte_)
        s.l_ergebnis = Zeile()  # result of the conversion
        s.l_ergebnis.setStyleSheet("font-weight:600;")
        s.l_leer = QLabel(alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True)
        s.l_leer.setStyleSheet("color:palette(placeholder-text);font-size:15px;")
        l.addWidget(s.kopf3)
        s.kasten_allg = QGroupBox()
        g = QFormLayout(s.kasten_allg)
        g.addRow(s.l_karten, s.f_karten)
        g.addRow(s.l_ziel, s.f_ziel)
        l.addWidget(s.kasten_allg)
        l.addWidget(s.l_ergebnis)
        l.addWidget(s.l_leer, 1)
        l.addWidget(s.kasten)
        l.addStretch()
        s.mitte = l
        l.addLayout(z2)

        # right: disk
        s.b_neu, s.b_oeffnen, s.b_sichern, s.b_als = K(s.neu), K(s.waehle_disk), K(s.sichere), K(s.sichere_als)
        z3 = QHBoxLayout()
        for b in (s.b_neu, s.b_oeffnen, s.b_sichern, s.b_als):
            z3.addWidget(b)
        z3.addStretch()
        s.l_disk, s.l_start = Zeile(), Zeile()
        s.l_disk.setStyleSheet("font-weight:600;")
        s.warnung = QFrame()
        s.warnung.setStyleSheet("QFrame#w{background:rgba(255,170,0,45);border-radius:6px;}")
        s.warnung.setObjectName("w")
        s.l_warn, s.b_warn = QLabel(wordWrap=True), K(s.warnknopf)
        w = QHBoxLayout(s.warnung)
        w.addWidget(s.l_warn, 1)
        w.addWidget(s.b_warn)
        s.inhalt = QTreeWidget(rootIsDecorated=False, selectionMode=QAbstractItemView.SelectionMode.ExtendedSelection, alternatingRowColors=True)
        s.inhalt.setColumnCount(4)
        s.inhalt.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        s.inhalt.header().setStretchLastSection(False)
        for i in (1, 2):
            s.inhalt.header().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        s.inhalt.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        s.inhalt.itemSelectionChanged.connect(s.knoepfe)
        s.inhalt.itemDoubleClicked.connect(lambda i, _: s.oeffne_eintrag(i))
        s.ablage2 = Ablage(s.inhalt)
        s.ablage2.dateien.connect(s.nimm_disk)
        s.alles = QCheckBox()
        s.alles.toggled.connect(s.zeige_disk)
        s.platz = QProgressBar(textVisible=False, maximumHeight=10)
        s.l_platz = QLabel()
        z4 = QHBoxLayout()
        z4.addWidget(s.platz, 1)
        z4.addWidget(s.l_platz)
        s.b_hoer2, s.b_name, s.b_export, s.b_loesch = K(s.hoere_datei), K(s.benenne), K(s.exportiere), K(s.loesche)
        z5 = QHBoxLayout()
        z5.addWidget(s.b_hoer2)
        z5.addStretch()
        for b in (s.b_name, s.b_export, s.b_loesch):
            z5.addWidget(b)
        rechts = QWidget()
        r = QVBoxLayout(rechts)
        r.addWidget(s.kopf2)
        r.addLayout(z3)
        r.addWidget(s.l_disk)
        z6 = QHBoxLayout()
        z6.addWidget(s.l_start, 1)
        s.l_psprache, s.f_psprache = QLabel(), QComboBox()  # language of the player on the disk
        s.f_psprache.addItems(["Deutsch", "English"])
        s.f_psprache.activated.connect(lambda i: s.erneuere(["de", "en"][i]))
        z6.addWidget(s.l_psprache)
        z6.addWidget(s.f_psprache)
        r.addLayout(z6)
        z7 = QHBoxLayout()
        s.l_player = QLabel()  # which players are on the disk
        z7.addWidget(s.l_player)
        s.playerknoepfe = {}
        for n in dk.mw.SPIELER:
            b = s.playerknoepfe[n] = QCheckBox(n)
            b.clicked.connect(lambda _=False: s.waehle_player())
            z7.addWidget(b)
        z7.addStretch()
        r.addLayout(z7)
        r.addWidget(s.warnung)
        r.addWidget(s.ablage2, 1)
        r.addWidget(s.alles)
        r.addLayout(z4)
        s.b_laden, s.b_versch, s.b_ordner = K(s.waehle_dateien), K(s.verschiebe), K(s.neuer_ordner)
        z8 = QHBoxLayout()
        z8.addWidget(s.b_laden)
        z8.addStretch()
        z8.addWidget(s.b_ordner)
        z8.addWidget(s.b_versch)
        r.addLayout(z8)
        r.addLayout(z5)

        teiler = QSplitter(childrenCollapsible=False)
        teiler.addWidget(links)
        teiler.addWidget(mitte_)
        teiler.addWidget(rechts)
        teiler.setSizes([300, 510, 490])
        s.spieler = Spieler(s.melde)
        s.spieler.wechsel.connect(s.knoepfe)
        s.spieler.setContentsMargins(12, 0, 12, 6)
        oben = QHBoxLayout()
        oben.setContentsMargins(12, 6, 12, 0)
        oben.addWidget(QLabel(f"VMM Disk Studio {VERSION}  ·  (2026) VMM", enabled=False))
        oben.addStretch()
        oben.addWidget(s.l_sprache)
        oben.addWidget(s.sprachwahl)
        mitte = QWidget()
        m = QVBoxLayout(mitte)
        m.setContentsMargins(0, 0, 0, 4)
        m.addLayout(oben)
        m.addWidget(teiler, 1)
        m.addWidget(s.spieler)
        s.setCentralWidget(mitte)

        # menus
        s.menues = [s.menuBar().addMenu("") for _ in range(4)]
        S = QKeySequence.StandardKey
        R = QAction.MenuRole
        s.aktionen = []
        for menue, k, f, taste, rolle in (
            (0, "waehlen", s.waehle_musik, "Ctrl+I", R.NoRole),
            (0, None, None, None, None),
            (0, "neu", s.neu, S.New, R.NoRole),
            (0, "oeffnen", s.waehle_disk, S.Open, R.NoRole),
            (0, "sichern", s.sichere, S.Save, R.NoRole),
            (0, "sichern_als", s.sichere_als, "Ctrl+Shift+S", R.NoRole),
            (0, "beenden", s.close, S.Quit, R.QuitRole),
            (1, "wandeln", s.wandle, "Ctrl+U", R.NoRole),
            (1, None, None, None, None),
            (1, "widerruf", s.widerrufe, S.Undo, R.NoRole),
            (1, "umbenennen", s.benenne, None, R.NoRole),
            (1, "neuer_ordner", s.neuer_ordner, None, R.NoRole),
            (1, "verschieben", s.verschiebe, None, R.NoRole),
            (1, "laden", s.waehle_dateien, None, R.NoRole),
            (1, "uebernimm", s.uebernimm, None, R.NoRole),
            (1, "zu_dos", s.zu_dos, None, R.NoRole),
            (1, "loeschen", s.loesche, "Ctrl+Backspace", R.NoRole),
            (3, "ueber", lambda: frage(s, tr("titel") + " " + VERSION + "  (2026) VMM", [tr("ok")], tr("ueber_text")), None, R.AboutRole),
        ):
            if k is None:
                s.menues[menue].addSeparator()
                continue
            a = QAction(s)
            a.triggered.connect(lambda _=False, f=f: f())
            a.setMenuRole(rolle)
            if taste:
                a.setShortcut(QKeySequence(taste))
            s.menues[menue].addAction(a)
            s.aktionen.append((a, k))
        for i, n in enumerate(("Deutsch", "English")):
            a = s.menues[2].addAction(n)
            a.triggered.connect(lambda _=False, i=i: s.sprachwahl.setCurrentIndex(i))

    def knopf(s, f):
        b = QPushButton(autoDefault=False)
        b.clicked.connect(lambda: f())
        return b

    # ---------------- language ----------------
    def setze_sprache(s, n):
        if n != texte.sprache:
            texte.sprache = n
            s.merk.setValue("sprache", n)
            s.uebersetze()

    def uebersetze(s):
        s.setWindowTitle(tr("titel") + "[*]")
        for w, k in (
            (s.l_sprache, "sprache"), (s.kopf1, "kopf_musik"), (s.kopf2, "kopf_disk"), (s.kopf3, "kopf_bearb"), (s.l_leer, "leer"), (s.b_orig, "original"), (s.l_teil, "f_teil"), (s.l_bis, "bis"), (s.b_von, "hier"), (s.b_bis, "hier"), (s.b_wahl, "waehlen"), (s.b_weg, "entfernen"),
            (s.l_titel, "f_titel"), (s.l_klang, "f_klang"), (s.l_text, "f_text"), (s.l_oktave, "f_oktave"), (s.l_fuelle, "f_fuelle"), (s.l_huelle, "f_huelle"), (s.l_gewicht, "f_gewicht"), (s.l_karten, "f_karten"), (s.l_kanaele, "f_kanaele"), (s.l_ziel, "f_ziel"), (s.l_instr, "instr"), (s.b_hoer1, "hoeren"), (s.b_wandel, "wandeln"), (s.b_alle, "alle_wandeln"),
            (s.b_auf, "auf_disk"), (s.b_neu, "neu"), (s.b_oeffnen, "oeffnen"), (s.b_sichern, "sichern"), (s.b_als, "sichern_als"),
            (s.l_psprache, "psprache"), (s.l_player, "l_player"), (s.alles, "samples_zeigen"), (s.b_hoer2, "hoeren"), (s.b_name, "umbenennen"),
            (s.b_export, "export"), (s.b_loesch, "loeschen"), (s.b_laden, "laden"), (s.b_versch, "verschieben"), (s.b_ordner, "neuer_ordner"), (s.spieler.halt, "stopp"), (s.ablage1.hinweis, "hierher"),
            (s.ablage2.hinweis, "hierher_disk"),
        ):
            w.setText(tr(k))
        s.kasten.setTitle(tr("einst"))
        s.kasten_allg.setTitle(tr("einst_allg"))
        s.f_karten.setToolTip(tr("t_karten"))
        for n, c in s.zielknoepfe.items():
            c.setText(tr(f"ziel_{n}"))
        s.b_laden.setToolTip(tr("t_laden"))
        for n in range(3, len(KARTEN)):
            s.f_karten.setItemText(n, f"{KARTEN[n]} – {tr('spaeter')}")
        s.f_huelle.setToolTip(tr("t_huelle"))
        s.f_gewicht.setToolTip(tr("t_gewicht"))
        s.f_ziel.setToolTip(tr("t_ziel"))
        s.f_bis.setSpecialValueText(tr("ende"))
        s.f_bis.setValue(s.f_bis.value())
        for w in (s.b_von, s.b_bis):
            w.setToolTip(tr("t_hier"))
        s.b_orig.setToolTip(tr("t_original"))
        s.b_wandel.setToolTip(tr("t_wandeln"))
        s.b_alle.setToolTip(tr("t_alle_wandeln"))
        s.f_text.setPlaceholderText(tr("text_leer"))
        s.liste.setHeaderLabels([tr("sp_titel"), tr("sp_art"), tr("sp_ergebnis")])
        s.inhalt.setHeaderLabels([tr("sp_titel"), tr("sp_art"), tr("sp_groesse"), tr("sp_hinweis")])
        s.instr.setHorizontalHeaderLabels([tr("i_name"), tr("i_seite"), tr("i_klang"), tr("i_stumm")])
        s.instr.horizontalHeaderItem(0).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        s.instr.horizontalHeaderItem(1).setToolTip(tr("t_i_seite"))
        s.instr.horizontalHeaderItem(3).setToolTip(tr("t_i_stumm"))
        # columns with changing texts keep their width; longer texts are in the tool tip
        for w, i, T in (
            (s.liste, 2, [tr("sp_ergebnis"), "⚠︎ 00:00", tr("fehler")] + [tr(k + "_kurz") for k in ("alt", "offen", "wartet", "rechnet")]),
            (s.inhalt, 3, [tr("sp_hinweis"), "⚠︎ " + tr("altes_kurz"), tr("gesperrt")]),
        ):
            w.header().resizeSection(i, max(map(w.fontMetrics().horizontalAdvance, T)) + 18)
        for m, k in zip(s.menues, ("m_datei", "m_bearb", "sprache", "m_hilfe")):
            m.setTitle(tr(k))
        for a, k in s.aktionen:
            a.setText(tr(k))
        s.melde(tr("spielt", titel=s.spieler.titel) if s.spieler.p else tr("bereit"))
        s.zeige_stuecke()
        s.gewaehlt()
        s.zeige_disk()

    def melde(s, t):
        s.spieler.text.setText(t)

    def hinweis(s, t, zusatz=""):
        frage(s, t, [tr("ok")], zusatz)

    # ---------------- music ----------------
    def ordner(s, k="ordner"):
        o = s.merk.value(k)
        return o if o and os.path.isdir(o) else os.path.expanduser("~")

    def waehle_musik(s):
        L, _ = QFileDialog.getOpenFileNames(s, tr("waehlen"), s.ordner(), f"{tr('filter_musik')} (*.mid *.midi *.mod mod.* *.s3m *.xm *.med *.8med med.* *.mmd? mmd?.* *.alf *.dsk *.do *.po *.hdv *.2mg)")
        if L:
            s.merk.setValue("ordner", os.path.dirname(L[0]))
            s.nimm_musik(L)

    def still_sein(s):
        """new music or another disk: stop playing"""
        s.verwirf_vorschau()
        s.spieler.stopp()

    def nimm_musik(s, L):
        s.still_sein()
        for p in L:
            e = os.path.splitext(p)[1].lower()
            if e in MUSIK or tracker.ist_modul(os.path.basename(p)):
                s.fuege_an(Stueck(p))
            elif e in ABBILD:
                s.importiere(p)
            else:
                s.hinweis(tr("unbekannt", name=os.path.basename(p)))
        s.zeige_stuecke(neu=True)

    def importiere(s, pfad):
        """ALF songs from a disk image"""
        import alf

        try:
            L = list(alf.songs(pfad))
        except Exception:  # not a disk that the ALF tools can read
            L = []
        n = os.path.basename(pfad)
        if not L:
            return s.hinweis(tr("keine_songs", name=n))
        for i in s.waehle_songs(n, [x[0] for x in L]):
            s.nr += 1
            o = os.path.join(s.tmp.name, f"alf{s.nr}")
            os.makedirs(o)
            q = os.path.join(o, "song.alf")
            with open(q, "wb") as f:
                f.write(L[i][1])
            s.fuege_an(Stueck(q, L[i][0].strip()))

    def waehle_songs(s, name, L):
        d = QDialog(s, windowTitle=tr("wahl_songs"))
        l = QVBoxLayout(d)
        l.addWidget(QLabel(tr("wahl_text", name=name)))
        w = QListWidget(selectionMode=QAbstractItemView.SelectionMode.ExtendedSelection)
        for x in L:
            w.addItem(QListWidgetItem(x))
        l.addWidget(w)
        b = QDialogButtonBox()
        a = b.addButton(tr("alle"), QDialogButtonBox.ButtonRole.ActionRole)
        a.clicked.connect(w.selectAll)
        b.addButton(tr("ok"), QDialogButtonBox.ButtonRole.AcceptRole).clicked.connect(d.accept)
        b.addButton(tr("abbrechen"), QDialogButtonBox.ButtonRole.RejectRole).clicked.connect(d.reject)
        l.addWidget(b)
        d.resize(380, 460)
        return sorted(w.row(i) for i in w.selectedItems()) if d.exec() else []

    def auswahl(s):
        return [s.stuecke[s.liste.indexOfTopLevelItem(i)] for i in s.liste.selectedItems()]

    def zeige_stuecke(s, neu=False):
        w = [id(x) for x in s.auswahl()] if s.liste.topLevelItemCount() <= len(s.stuecke) else []
        s.liste.blockSignals(True)
        s.liste.clear()
        for x in s.stuecke:
            t = titel_von(x.song) if x.song else x.titel or x.name
            i = QTreeWidgetItem([t, art_von(x), x.kurz()])
            i.setToolTip(0, x.pfad)
            i.setToolTip(2, x.fehler if x.stand == "fehler" else x.text())
            s.liste.addTopLevelItem(i)
            i.setSelected(id(x) in w)
        if neu and s.stuecke:
            s.liste.clearSelection()
            s.liste.topLevelItem(len(s.stuecke) - 1).setSelected(True)
        s.liste.blockSignals(False)
        s.ablage1.leer(not s.stuecke)
        if neu:
            s.gewaehlt()
        s.knoepfe()

    def gewaehlt(s):
        """show the settings of the selected piece"""
        A = s.auswahl()
        x = A[0] if len(A) == 1 else None
        s.still = True
        s.kasten.setVisible(x is not None)
        s.l_leer.setVisible(x is None)
        s.l_ergebnis.setText(x.text() if x and x.stand != "fehler" else "")
        if x:
            s.f_titel.setText(x.titel)
            s.f_titel.setPlaceholderText(titel_von(x.song) if x.song else x.name)
            s.f_klang.clear()
            for k in ("samples", "toene", "alf") if x.art != "MOD" else ("samples", "toene"):
                s.f_klang.addItem(tr("k_" + k), k)
            s.f_klang.setCurrentIndex(max(0, s.f_klang.findData(x.klang)))
            s.f_von.setValue(x.von)
            s.f_bis.setValue(x.bis)
            s.f_oktave.clear()
            for n in (3, 2, 1, 0, -1, -2):
                s.f_oktave.addItem(tr("okt_0") if n == 0 else tr("okt_1" if abs(n) == 1 else "okt_n", n=f"{n:+d}".replace("-", "−")), n)
            s.f_oktave.setCurrentIndex(s.f_oktave.findData(x.oktave))
            s.f_fuelle.clear()
            for k in ("", "einfach"):
                s.f_fuelle.addItem(tr("fu_" + k), k)
            s.f_fuelle.setCurrentIndex(s.f_fuelle.findData(x.fuelle))
            for c in s.kanalknoepfe:
                s.gitter.removeWidget(c)
                c.hide()
                c.deleteLater()
            s.kanalknoepfe = []
            breit = 3 if x.art == "MIDI" else 8
            for n, k in enumerate(x.kanaele):
                c = QCheckBox(x.kanalname(k), checked=k not in x.stumm)
                c.clicked.connect(lambda an, k=k: s.kanal(k, an))
                s.gitter.addWidget(c, n // breit, n % breit)
                s.kanalknoepfe.append(c)
            s.f_text.setPlainText(x.beschreibung if x.notiz is None else x.notiz)
            for w in (s.f_text, s.l_text):
                w.setVisible(x.art != "ALF" or x.klang != "alf")  # an ALF song keeps its own title lines
            s.f_huelle.clear()
            for k in ("auto", "sample", "adsr"):
                s.f_huelle.addItem(tr("hu_" + k), k)
            s.f_huelle.setCurrentIndex(s.f_huelle.findData(x.huelle))
            s.f_gewicht.clear()
            for k in ("klang", "mitte", "laenge"):
                s.f_gewicht.addItem(tr("ge_" + k), k)
            s.f_gewicht.setCurrentIndex(s.f_gewicht.findData(x.gewicht))
            for w in (s.f_oktave, s.l_oktave, s.f_gewicht, s.l_gewicht):
                w.setVisible(x.klang != "alf")
            for w in (s.f_kanaele, s.l_kanaele):
                w.setVisible(bool(x.kanaele))
            for w in (s.f_fuelle, s.l_fuelle, s.f_huelle, s.l_huelle):
                w.setVisible(x.art == "MOD")
            for w in (s.f_teil, s.l_teil):  # an ALF song is taken over unchanged
                w.setVisible(x.art != "ALF" or x.klang != "alf")
            I = sorted(set(x.vorgabe or x.namen) | x.ohne)  # left out: must stay in the list
            rolle = s.instr.verticalScrollBar().value() if s.instr_von is x else 0
            s.instr_von = x
            for z in range(s.instr.rowCount()):
                for n in (2, 3):
                    s.instr.cellWidget(z, n).hide()  # they are deleted a little later
            s.instr.setRowCount(0)
            s.instr.setRowCount(len(I))
            for z, i in enumerate(I):
                it = QTableWidgetItem(f"{i}  {x.namen.get(i) or tr('ohne_namen')}")
                it.setFlags(Qt.ItemFlag.ItemIsEnabled)
                it.setToolTip(it.text())
                s.instr.setItem(z, 0, it)
                q = QTableWidgetItem(x.lagen.get(i) or "–")
                q.setFlags(Qt.ItemFlag.ItemIsEnabled if i not in x.ohne else Qt.ItemFlag.NoItemFlags)
                q.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                q.setToolTip(tr("t_i_seite"))
                s.instr.setItem(z, 1, q)
                if i in x.ohne:
                    it.setFlags(Qt.ItemFlag.NoItemFlags)
                c = QComboBox()
                v = tr("i_sample") if x.vorgabe.get(i) == "Sample" else tr("i_ton")
                c.addItem(tr("i_auto") + (f" ({v})" if i in x.vorgabe and i not in x.instr else ""), None)
                for k in ("sample", "ton") if x.klang == "samples" else ():
                    c.addItem(tr("i_" + k), k)
                c.setCurrentIndex(max(0, c.findData(x.instr[i])) if i in x.instr else 0)
                c.activated.connect(lambda _, i=i, c=c, x=x: s.instrument(x, i, c.currentData()))
                c.setEnabled(i not in x.ohne and x.klang == "samples")
                s.instr.setCellWidget(z, 2, c)
                h = QCheckBox(checked=i in x.ohne)
                h.setToolTip(tr("t_i_stumm"))
                h.clicked.connect(lambda an, i=i, x=x: s.stumm(x, i, an))
                w = QWidget()  # centres the box
                m = QHBoxLayout(w)
                m.setContentsMargins(0, 0, 0, 0)
                m.addWidget(h, 0, Qt.AlignmentFlag.AlignCenter)
                s.instr.setCellWidget(z, 3, w)
            s.instr.verticalScrollBar().setValue(rolle)
            for w in (s.instr, s.l_instr):
                w.setVisible(bool(I))
            s.info.setText(x.fehler if x.stand == "fehler" else "\n".join("• " + (meldung(z) if isinstance(z, str) else f"{z[0]}K: {meldung(z[1])}") for z in x.info))
            if x.stand == "fehler":
                s.info.setText("⚠︎ " + meldung(x.roh_fehler))
            s.meldungen.setVisible(bool(s.info.text()))
            h = s.info.heightForWidth(max(200, s.kasten.width() - 60)) + 8
            s.meldungen.setMinimumHeight(min(60 if I else 200, h))
            s.meldungen.setMaximumHeight(h if I else min(200, h))
            s.mitte.setStretchFactor(s.kasten, 1 if I else 0)  # a list of instruments takes all the height
        s.still = False
        s.knoepfe()

    def instrument(s, x, i, wert):
        if wert:
            x.instr[i] = wert
        else:
            x.instr.pop(i, None)
        s.nochmal(x)

    def stumm(s, x, i, an):
        (x.ohne.add if an else x.ohne.discard)(i)
        s.nochmal(x)

    def kanal(s, n, an):
        A = s.auswahl()
        if s.still or len(A) != 1:
            return
        (A[0].stumm.discard if an else A[0].stumm.add)(n)
        s.nochmal(A[0])

    def beschreibe(s):
        A = s.auswahl()
        if s.still or len(A) != 1:
            return
        x = A[0]
        t = s.f_text.toPlainText().rstrip()
        if t != (x.beschreibung if x.notiz is None else x.notiz):
            x.notiz = t
            s.nochmal(x)

    def allgemein(s, ziel=None, karten=None):
        """cards and memory: for all pieces, remembered for the next start"""
        ziel, karten = ziel or s.zielwahl, karten or s.kartenwahl
        if (ziel, karten) == (s.zielwahl, s.kartenwahl):
            return
        nur_ziel = karten == s.kartenwahl
        s.zielwahl, s.kartenwahl = ziel, karten
        s.merk.setValue("ziel", ziel)
        s.merk.setValue("karten", karten)
        s.still_sein()
        for x in s.stuecke:
            x.ziele, x.karten = {ziel}, karten
            if x.klang == "alf" and (nur_ziel or x.art == "ALF"):  # an ALF song has one version for every memory
                continue
            s.veraltet(x)
        s.zeige_stuecke()
        QTimer.singleShot(0, s.gewaehlt)
        s.weiter()

    def fuege_an(s, x):
        x.ziele, x.karten = {s.zielwahl}, s.kartenwahl
        s.stuecke.append(x)

    def hier(s, was):
        """take the position that is played as start or end of the part"""
        A = s.auswahl()
        t = s.spieler.stelle()
        if t is None or len(A) != 1 or s.spieler.stueck is not A[0]:
            return
        (s.f_von if was == "von" else s.f_bis).setValue(t)
        s.einstellung()

    def einstellung(s, *_):
        A = s.auswahl()
        if s.still or len(A) != 1:
            return
        x = A[0]
        von, bis = round(s.f_von.value(), 1), round(s.f_bis.value(), 1)
        if bis and bis <= von:
            bis = 0.0  # to the end
        neu = (s.f_titel.text().strip(), s.f_klang.currentData(), von, bis, s.f_oktave.currentData(), s.f_fuelle.currentData(), s.f_huelle.currentData(), s.f_gewicht.currentData())
        if neu != (x.titel, x.klang, x.von, x.bis, x.oktave, x.fuelle, x.huelle, x.gewicht):
            x.titel, x.klang, x.von, x.bis, x.oktave, x.fuelle, x.huelle, x.gewicht = neu
            s.nochmal(x)

    def veraltet(s, x):
        """The settings have changed: the last result can still be heard, but no longer be put on the disk"""
        if s.arbeit and s.arbeit[1] is x:
            s.brich_ab()
        if x.stand != "wartet":  # a waiting piece will be converted with the new settings
            x.stand = "alt" if x.wav else "offen"

    def nochmal(s, x):
        """after a change of the settings; the conversion waits for the button"""
        s.veraltet(x)
        s.zeige_stuecke()
        QTimer.singleShot(0, s.gewaehlt)  # not while the widget that was used still handles its signal
        s.weiter()

    def wandle(s, A=None):
        """Button: convert the selected pieces, or those in A"""
        s.f_von.interpretText()  # a field that is still being edited counts as well
        s.f_bis.interpretText()
        s.einstellung()
        s.beschreibe()
        for x in s.auswahl() if A is None else A:
            if x.stand in ("offen", "alt", "fehler"):
                x.stand = "wartet"
        s.zeige_stuecke()
        s.gewaehlt()
        s.weiter()

    def brich_ab(s):
        p, _ = s.arbeit
        s.arbeit = None
        p.verworfen = True
        p.kill()
        p.waitForFinished(2000)

    def weiter(s):
        """convert the next waiting piece"""
        if s.arbeit:
            return
        x = next((x for x in s.stuecke if x.stand == "wartet"), None)
        if not x:
            return
        s.nr += 1
        o = os.path.join(s.tmp.name, f"konv{s.nr}")
        os.makedirs(o)
        x.leeren()
        x.ordner = o
        x.stand = "rechnet"

        def fertig(ok, log):
            s.arbeit = None
            try:
                gut = x.ergebnis(o, log) if ok else False
            except Exception as f:  # damaged output is shown at the piece instead of ending the program
                x.roh_fehler = x.fehler = f"{tr('e_unklar')}: {f}"
                gut = False
            if not ok and not x.fehler:
                x.roh_fehler = x.fehler = tr("e_unklar") + ": " + log.strip()[-200:]
            x.stand = "fertig" if gut else "fehler"
            s.zeige_stuecke()
            if x in s.auswahl():
                s.gewaehlt()
            s.weiter()

        s.arbeit = (starte(s, ["konv", o, *x.argumente()], fertig), x)
        s.zeige_stuecke()

    def entferne(s):
        for x in s.auswahl():
            if s.arbeit and s.arbeit[1] is x:
                s.brich_ab()
            s.stuecke.remove(x)
        s.liste.clearSelection()
        s.zeige_stuecke(neu=True)
        s.weiter()

    def hoere_original(s):
        """the file itself; it is rendered when it is heard for the first time"""
        A = s.auswahl()
        if len(A) != 1:
            return
        x = A[0]
        s.spieler.stopp()
        s.verwirf_vorschau()
        titel = f"{titel_von(x.song) if x.song else x.titel or x.name} ({tr('original_kurz')})"
        if x.original:
            return s.spieler.spiele(x.original, titel, x.von, x)
        s.nr += 1
        w = os.path.join(s.tmp.name, f"original{s.nr}.wav")
        s.melde(tr("vorbereiten", titel=titel))

        def fertig(ok, log):
            s.vorschau = None
            if ok and os.path.exists(w) and "Fehler" not in log:
                x.original = w
                s.spieler.spiele(w, titel, x.von, x)
                s.knoepfe()
            else:
                s.melde(tr("bereit"))
                s.hinweis(tr("fehler"), meldung(log.strip().removeprefix("Fehler: ")[-300:]))

        s.vorschau = starte(s, ["original", x.pfad, w], fertig)

    def hoere_stueck(s):
        A = [x for x in s.auswahl() if x.wav]
        if A:
            s.verwirf_vorschau()
            s.spieler.spiele(A[0].wav, titel_von(A[0].song), 0.0, A[0], A[0].von)

    def auf_disk(s):
        A = [x for x in s.auswahl() if x.stand == "fertig"]
        if not A:
            return
        if not s.disk:
            s.setze_disk(dk.Disk.neu(texte.sprache))
        gut = []
        F = [f for x in A for f in x.fassungen]
        if any(f.song.startswith("SONG") for f in F) and s.disk.alter_player():
            if frage(s, tr("f_player"), [tr("alt_knopf"), tr("trotzdem")]) == 0:
                try:
                    s.disk.erneuere(texte.sprache)
                except dk.Fehler as e:
                    return s.hinweis(meldung(str(e)))
        for f in F:
            da = {d.name for d in s.disk.dateien()}
            if f.song in da:
                if frage(s, tr("f_ersetzen", name=f.song), [tr("ersetzen"), tr("abbrechen")]):
                    continue
                if f.song == s.disk.titelmusik() and frage(s, tr("f_titelmusik"), [tr("trotzdem"), tr("abbrechen")]):
                    continue
            try:
                s.disk.lege_ab(f.song, f.daten)
                gut.append(f.song)
            except dk.Fehler as e:
                s.hinweis(meldung(str(e)))
                break
        s.zeige_disk()
        if gut:
            s.melde(tr("zugefuegt", namen=", ".join(gut)))

    # ---------------- disk ----------------
    def setze_disk(s, d):
        s.still_sein()
        s.disk = d
        s.zeige_disk()

    def darf_weg(s):
        """ask before unsaved changes are lost"""
        if not s.disk or not s.disk.geaendert:
            return True
        w = frage(s, tr("f_sichern", name=s.disk.name), [tr("sichern"), tr("verwerfen"), tr("abbrechen")])
        return s.sichere() if w == 0 else w == 1

    def neu(s):
        if not s.darf_weg():
            return
        mit = QCheckBox(tr("mit_player"), checked=True)
        mit.setToolTip(tr("t_mit_player"))
        w = frage(s, tr("f_neu"), [tr("neu_dos"), tr("neu_prodos"), tr("abbrechen")], tr("f_neu_text") + "\n\n" + tr("t_mit_player"), haken=mit)
        if w == 2:
            return
        try:
            s.setze_disk((dk.DiskP if w else dk.Disk).neu(texte.sprache, mit.an))
        except dk.Fehler as e:
            s.hinweis(meldung(str(e)))

    def waehle_disk(s):
        p, _ = QFileDialog.getOpenFileName(s, tr("oeffnen"), s.ordner("diskordner"), f"{tr('filter_disk')} (*.dsk *.do *.po *.hdv *.2mg)")
        if p:
            s.oeffne(p)

    def oeffne(s, p):
        try:
            d = dk.Disk.oeffne(p)
        except (dk.Fehler, OSError) as f:
            return s.hinweis(meldung(str(f)))
        if s.darf_weg():
            s.merk.setValue("diskordner", os.path.dirname(p))
            s.setze_disk(d)

    def nimm_disk(s, L):
        """files dropped on the disk side: images are opened, finished songs go on the disk, other music to the list"""
        B = [p for p in L if p.lower().endswith(ABBILD)]
        if B:
            s.oeffne(B[0])
        F = [p for p in L if p.lower().endswith(FERTIG)]
        if F:
            s.lade(F)
        M = [p for p in L if p not in B + F]
        if M:
            s.nimm_musik(M)

    def waehle_dateien(s):
        L, _ = QFileDialog.getOpenFileNames(s, tr("laden"), s.ordner("export"), f"{tr('filter_laden')} (*{' *'.join(FERTIG)})")
        if L:
            s.merk.setValue("export", os.path.dirname(L[0]))
            s.lade(L)

    def lade(s, L):
        """put finished files on the disk"""
        if not s.disk:
            s.setze_disk(dk.Disk.neu(texte.sprache))
        darf = lambda n: frage(s, tr("f_ersetzen", name=n), [tr("ersetzen"), tr("abbrechen")]) == 0
        gut = []
        for p in L:
            try:
                n = s.disk.lade(p, darf)
                gut += [n] if n else []
            except (dk.Fehler, OSError) as e:
                s.hinweis(meldung(str(e)))
        s.zeige_disk()
        if gut:
            s.melde(tr("zugefuegt", namen=", ".join(gut)))

    def verschiebe(s):
        """move the selected files to another folder"""
        N = [n for n, _ in s.markiert()]
        if not s.b_versch.isEnabled():
            return
        d = s.disk
        selbst = {d.D.finde(n).eintrag.pfad for n, a in s.markiert() if a == "ordner"}
        O = [o for o in ["", *d.alle_ordner()] if o != d.ordner and not any((o + "/").startswith(x + "/") for x in selbst)]
        if not O:
            return s.neuer_ordner()  # there is no folder yet
        T = [("/" + o) if o else tr("hauptordner") for o in O]
        t, ok = QInputDialog.getItem(s, tr("verschieben"), tr("f_verschieben"), T, 0, False)
        if not ok:
            return
        try:
            d.verschiebe(N, O[T.index(t)])
            s.melde(tr("verschoben", namen=", ".join(N)))
        except dk.Fehler as e:
            s.hinweis(meldung(str(e)))
        s.zeige_disk()

    def sichere(s):
        if not s.disk:
            return False
        return s.schreibe(s.disk.pfad) if s.disk.pfad else s.sichere_als()

    def sichere_als(s):
        if not s.disk:
            return False
        E = (".po", ".hdv", ".2mg") if s.disk.prodos else (".dsk", ".do")
        v = s.disk.pfad or os.path.join(s.ordner("diskordner"), "MC16" + E[0])
        p, _ = QFileDialog.getSaveFileName(s, tr("sichern_als"), v, f"{tr('filter_disk')} (*{' *'.join(E)})")
        if not p:
            return False
        s.merk.setValue("diskordner", os.path.dirname(p))
        return s.schreibe(p if p.lower().endswith(E) else p + E[0])

    def schreibe(s, p):
        try:
            bak = s.disk.sichere(p)
        except OSError as f:
            s.hinweis(str(f))
            return False
        s.zeige_disk()
        s.melde(tr("gesichert_bak" if bak else "gesichert", pfad=p))
        return True

    def zu_dos(s):
        """menu: disk with DOS 3.3 and start menu from one that starts MP8 directly"""
        if not s.disk or s.disk.mit_dos() or s.disk.hat_bild():
            return
        try:
            s.disk.zu_dos(s.disk.sprache() or texte.sprache)
        except dk.Fehler as e:
            return s.hinweis(meldung(str(e)))
        s.zeige_disk()
        s.melde(tr("dos_ok"))

    def erneuere(s, sprache=None):
        if sprache is None and not s.disk.mit_dos() and not s.disk.hat_bild():
            w = frage(s, tr("f_dos"), [tr("dos_knopf"), tr("alt_knopf"), tr("abbrechen")], tr("f_dos_text"))
            if w != 1:
                return s.zu_dos() if w == 0 else None
        try:
            s.disk.erneuere(sprache or texte.sprache)
        except dk.Fehler as e:
            return s.hinweis(meldung(str(e)))
        s.zeige_disk()
        s.melde(tr("alt_ok"))

    def waehle_player(s):
        """the user has clicked one of the players"""
        N = [n for n, b in s.playerknoepfe.items() if b.isChecked()]
        try:
            s.disk.waehle_player(N, texte.sprache)
            s.melde(tr("player_ok", namen=", ".join(N)) if N else tr("player_keiner"))
        except dk.Fehler as e:
            s.hinweis(meldung(str(e)))
        s.zeige_disk()

    def warnknopf(s):
        """button of the yellow field: add the missing players, or replace an earlier one"""
        if s.disk.startart() == "alt":
            return s.erneuere()
        for n in s.disk.fehlt():
            s.playerknoepfe[n].setChecked(True)
        s.waehle_player()

    def widerrufe(s):
        w = QApplication.focusWidget()
        if isinstance(w, QLineEdit) and w.isUndoAvailable():
            w.undo()
        elif s.disk:
            s.disk.widerrufe()
            s.zeige_disk()

    def oeffne_eintrag(s, i):
        """double click: open a folder, play a song"""
        if i.data(1, Qt.ItemDataRole.UserRole) != "ordner":
            return s.hoere_datei()
        s.disk.oeffne_ordner(i.data(0, Qt.ItemDataRole.UserRole))
        s.zeige_disk()

    def neuer_ordner(s):
        if not s.disk or not s.disk.prodos:
            return
        t, ok = QInputDialog.getText(s, tr("neuer_ordner"), tr("f_ordner"))
        if not ok or not t.strip():
            return
        try:
            s.disk.neuer_ordner(t.strip())
        except dk.Fehler as e:
            s.hinweis(meldung(str(e)))
        s.zeige_disk()

    def uebernimm(s):
        """menu: all songs of another disk"""
        if not s.disk:
            return
        p, _ = QFileDialog.getOpenFileName(s, tr("uebernimm"), s.ordner("diskordner"), f"{tr('filter_disk')} (*.dsk *.do *.po *.hdv *.2mg)")
        if not p:
            return
        try:
            N = s.disk.uebernimm(p)
        except (dk.Fehler, OSError, ValueError, IndexError, KeyError, struct.error) as e:
            return s.hinweis(meldung(str(e)))
        s.zeige_disk()
        s.melde(tr("uebernommen", n=len(N)))

    def zeige_disk(s, *_):
        d = s.disk
        gewaehlt = {i.data(0, Qt.ItemDataRole.UserRole) for i in s.inhalt.selectedItems()}
        s.inhalt.blockSignals(True)
        s.inhalt.clear()
        s.ablage2.leer(d is None)
        art = d.startart() if d else ""
        P, fehlt = (d.player(), d.fehlt()) if d else ([], ())
        s.warnung.setVisible(art == "alt" or bool(fehlt))
        s.l_warn.setText(tr("alt" if dk.mw.ALT in P else "alt2") if art == "alt" or not fehlt else tr("player_fehlt", namen=", ".join(fehlt)))
        s.b_warn.setText(tr("alt_knopf") if art == "alt" or not fehlt else tr("player_dazu"))
        s.l_player.setVisible(d is not None)
        for n, b in s.playerknoepfe.items():
            b.setVisible(d is not None)
            b.setChecked(n in P or dk.mw.ALT in P)
            b.setEnabled(d is not None and dk.mw.ALT not in P and art in ("aktuell", "dos") and not d.eigenes_menue())
            b.setToolTip(tr("t_" + n))
        for w in (s.l_psprache, s.f_psprache):
            w.setVisible(art == "aktuell")
        if art == "aktuell":
            s.f_psprache.setCurrentIndex(d.sprache() == "en")
        s.alles.setEnabled(d is not None)
        if d:
            F = d.dateien()
            alt = d.alte_songs()
            if d.prodos and d.ordner:
                i = QTreeWidgetItem(["..", tr("a_ordner"), "", "/" + d.ordner])
                i.setData(0, Qt.ItemDataRole.UserRole, "..")
                i.setData(1, Qt.ItemDataRole.UserRole, "ordner")
                s.inhalt.addTopLevelItem(i)
            for f in F:
                if not s.alles.isChecked() and f.art not in ("song", "alf", "ordner"):
                    continue
                h = [tr("gesperrt")] if f.gesperrt else []
                marke = "MP8  " + (f.vor[4:].strip() or "64") + "K" if f.art == "song" else tr("a_" + f.art)
                if f.name in alt:
                    marke = "MP8"
                    h.insert(0, "⚠︎ " + tr("altes_kurz"))
                i = QTreeWidgetItem([f.titel, marke, texte.kb(f.groesse) + " K", ", ".join(h)])
                i.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                i.setToolTip(3, f"{tr('altes_format')}: {tr('t_altes_format')}" if f.name in alt else ", ".join(h))
                i.setData(0, Qt.ItemDataRole.UserRole, f.name)
                i.setData(1, Qt.ItemDataRole.UserRole, f.art)
                s.inhalt.addTopLevelItem(i)
                i.setSelected(f.name in gewaehlt)
            s.l_disk.setText(d.name + (f"  —  {tr('geaendert')}" if d.geaendert else ""))
            v = d.version() if art in ("aktuell", "alt", "anders") else ""
            if d.prodos:
                s.l_start.setText(tr("start_prodos", v=v) if v else tr("start_prodos_ohne"))
            else:
                s.l_start.setText(tr("start_mit_dos" if d.mit_dos() else "start_version", v=v) if v else tr({"aktuell": "start_aktuell", "alt": "start_anders", "anders": "start_anders", "dos": "start_dos"}[art]))
            s.platz.setMaximum(max(1, d.alle() // 256))
            s.platz.setValue((d.alle() - d.frei()) // 256)
            s.l_platz.setText(tr("frei", frei=texte.kb(d.frei()), alle=texte.kb(d.alle())))
        else:
            s.l_disk.setText(tr("keine_disk"))
            s.l_start.clear()
            s.platz.setValue(0)
            s.l_platz.clear()
        s.inhalt.blockSignals(False)
        s.setWindowModified(bool(d and d.geaendert))
        s.knoepfe()

    def markiert(s):
        U = Qt.ItemDataRole.UserRole
        return [(i.data(0, U), i.data(1, U)) for i in s.inhalt.selectedItems() if i.data(0, U) != ".."]

    def knoepfe(s):
        A, B = s.auswahl(), s.markiert()
        s.b_weg.setEnabled(bool(A))
        s.b_orig.setEnabled(len(A) == 1)
        for w in (s.b_von, s.b_bis):
            w.setEnabled(len(A) == 1 and s.spieler.p is not None and s.spieler.stueck is A[0])
        s.b_hoer1.setEnabled(any(x.wav for x in A))
        s.b_auf.setEnabled(any(x.stand == "fertig" for x in A))
        s.b_auf.setToolTip(tr("t_erst_wandeln") if A and not s.b_auf.isEnabled() else "")
        s.b_wandel.setEnabled(any(x.stand in ("offen", "alt", "fehler") for x in A))
        s.b_wandel.setDefault(s.b_wandel.isEnabled())  # emphasis on the next step
        s.b_auf.setDefault(not s.b_wandel.isEnabled())
        s.b_alle.setEnabled(any(x.stand in ("offen", "alt") for x in s.stuecke))
        d = s.disk
        for b, ja in (
            (s.b_sichern, bool(d and (d.geaendert or not d.pfad))), (s.b_als, bool(d)),
            (s.b_hoer2, len(B) == 1 and B[0][1] in ("song", "alf")),
            (s.b_name, len(B) == 1 and B[0][1] in ("song", "alf", "ordner") and B[0][0] != ".."), (s.b_export, bool(B) and all(a != "ordner" for _, a in B)),
            (s.b_loesch, bool(B)), (s.b_ordner, bool(d and d.prodos)),
            (s.b_versch, bool(d and d.prodos and B) and all(n not in dk.prodisk.SYSTEM for n, _ in B)),
        ):
            b.setEnabled(ja)
        for b in (s.b_ordner, s.b_versch):
            b.setToolTip("" if d and d.prodos else tr("nur_prodos"))
        z = dict(verschieben=s.b_versch.isEnabled(), wandeln=s.b_wandel.isEnabled(), sichern=s.b_sichern.isEnabled(), sichern_als=bool(d), umbenennen=s.b_name.isEnabled(), zu_dos=bool(d and not d.mit_dos() and not d.hat_bild()), loeschen=bool(B), neuer_ordner=bool(d and d.prodos), uebernimm=bool(d))
        for a, k in s.aktionen:
            if k in z:
                a.setEnabled(z[k])

    def verwirf_vorschau(s):
        if s.vorschau:
            s.vorschau.verworfen = True
            s.vorschau.kill()
            s.vorschau.waitForFinished(2000)
            s.vorschau = None

    def hoere_datei(s):
        B = s.markiert()
        if len(B) != 1 or not s.b_hoer2.isEnabled():
            return
        name, art = B[0]
        s.nr += 1
        o = os.path.join(s.tmp.name, f"hoer{s.nr}")
        os.makedirs(o)
        q, w = os.path.join(o, "datei"), os.path.join(o, "ton.wav")
        try:
            b = s.disk.lies(name)
            if art == "alf":
                b = b[2:]
                a = ["alf", q, w]
            else:
                a = ["song", q, w]
            with open(q, "wb") as f:
                f.write(b)
        except (dk.Fehler, OSError, struct.error) as f:
            return s.hinweis(str(f))
        titel = titel_von(name)
        s.spieler.stopp()
        s.verwirf_vorschau()
        s.melde(tr("vorbereiten", titel=titel))

        def fertig(ok, log):
            s.vorschau = None
            if ok and os.path.exists(w) and "Fehler" not in log:
                s.spieler.spiele(w, titel)
            else:
                s.melde(tr("bereit"))
                s.hinweis(tr("fehler"), meldung(log.strip().removeprefix("Fehler: ")[-300:]))

        s.vorschau = starte(s, a, fertig)

    def benenne(s):
        if not s.b_name.isEnabled():
            return
        name, art = s.markiert()[0]
        vor = "" if art == "ordner" else VOR.match(name)[0]
        n = 21 if art == "song" else 15 if s.disk.prodos else 25
        t, ok = QInputDialog.getText(s, tr("umbenennen"), tr("f_neuername", n=n), text=name[len(vor) :])
        if not ok:
            return
        import mc16konv

        t = mc16konv.sauber(t)[:n].strip()
        if not t:
            return s.hinweis(tr("f_name_leer"))
        if vor + t == name:
            return
        if vor + t in {f.name for f in s.disk.dateien()}:
            return s.hinweis(tr("f_name_da"))
        try:
            s.disk.benenne(name, vor + t)
        except dk.Fehler as e:
            s.hinweis(meldung(str(e)))
        s.zeige_disk()

    def exportiere(s):
        B = s.markiert()
        o = QFileDialog.getExistingDirectory(s, tr("export"), s.ordner("export"))
        if not o:
            return
        s.merk.setValue("export", o)
        try:
            for name, art in B:
                b = s.disk.rohdaten(name)
                n = dk.mw.dateiname(re.sub(r"^M:", "", name))
                ziel = os.path.join(o, n + (".alf" if art == "alf" else ".bin"))
                if os.path.exists(ziel) and frage(s, tr("f_ersetzen_datei", name=os.path.basename(ziel)), [tr("ersetzen"), tr("abbrechen")]):
                    continue
                with open(ziel, "wb") as f:
                    f.write(b[2:] if art == "alf" else b)
        except (dk.Fehler, OSError, struct.error) as f:
            return s.hinweis(str(f))
        s.melde(tr("exportiert", pfad=o))

    def loesche(s):
        N = [n for n, _ in s.markiert()]
        if not N:
            return
        z = []
        if any(a == "ordner" for _, a in s.markiert()):
            z.append(tr("f_ordner_weg"))
        if s.disk.titelmusik() in N:
            z.append(tr("f_titelmusik"))
        if frage(s, tr("f_loeschen", namen=", ".join(N)), [tr("loeschen"), tr("abbrechen")], "\n\n".join(z)):
            return
        try:
            s.disk.loesche(N)
        except dk.Fehler as e:
            return s.hinweis(meldung(str(e)))
        s.zeige_disk()
        s.melde(tr("geloescht", namen=", ".join(N)))

    def closeEvent(s, e):
        if not s.darf_weg():
            return e.ignore()
        s.spieler.stopp()
        s.verwirf_vorschau()
        if s.arbeit:
            s.brich_ab()
        s.tmp.cleanup()
        e.accept()


def main():
    app = anwendung("VMM Disk Studio", VERSION)
    f = Fenster()
    f.show()
    P = [a for a in sys.argv[1:] if os.path.isfile(a)]
    if P:
        f.nimm_disk(P)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
