"""MC16 Disk Studio: window for the converters and disk images of the ALF MC16 player"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
if HIER not in sys.path:
    sys.path.insert(0, HIER)

if len(sys.argv) > 1 and sys.argv[1] == "--worker":  # before Qt is loaded
    import arbeiter

    sys.exit(arbeiter.main(sys.argv[2:]))

import glob
import re
import shutil
import struct
import tempfile
import wave

from PySide6.QtCore import QElapsedTimer, QProcess, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QSpinBox, QSplitter, QStackedLayout, QTableWidget, QTableWidgetItem,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

import arbeiter
import disk as dk
import texte
from texte import meldung, tr

VERSION = "1.2"
MUSIK = (".mid", ".midi", ".mod", ".alf")
ABBILD = (".dsk", ".do", ".po")


def zeit(s):
    return f"{int(s + 0.5) // 60}:{int(s + 0.5) % 60:02d}"


def ist_mod(p):
    return p.lower().endswith(".mod") or os.path.basename(p).lower().startswith("mod.")


def frage(eltern, text, knoepfe, zusatz=""):
    """Question with our own button texts; returns the number of the button. The last button means 'cancel'."""
    m = QMessageBox(eltern)
    m.setIcon(QMessageBox.Icon.Question if len(knoepfe) > 1 else QMessageBox.Icon.Information)
    m.setWindowTitle(tr("titel"))
    m.setText(text)
    if zusatz:
        m.setInformativeText(zusatz)
    R = QMessageBox.ButtonRole
    B = [m.addButton(k, R.AcceptRole if i == 0 else R.RejectRole if i == len(knoepfe) - 1 else R.DestructiveRole)
         for i, k in enumerate(knoepfe)]
    m.setDefaultButton(B[0])
    m.setEscapeButton(B[-1])
    m.exec()
    return B.index(m.clickedButton()) if m.clickedButton() in B else len(B) - 1


class Stueck:
    """One music file in the left list with its settings and its result"""

    def __init__(s, pfad, name=None):
        s.pfad = pfad
        s.name = name or os.path.splitext(os.path.basename(pfad))[0]
        s.art = "MOD" if ist_mod(pfad) else "ALF" if pfad.lower().endswith(".alf") else "MIDI"
        s.titel = name or ""  # empty: the converter takes the title from the file
        s.klang = "alf" if s.art == "ALF" else "samples"
        s.sekunden = 0
        s.oktave = 0
        s.fuelle = ""  # "", "voller" or "einfach": option of the converter
        s.instr = {}  # number -> "sample"/"ton"/"weg"
        s.kanaele = 0  # channels of the module
        s.stumm = set()  # channels to leave out
        s.namen = {}
        s.vorgabe = {}
        s.ordner = None
        s.stand = "wartet"
        s.leeren()
        if s.art == "MOD":
            try:
                import mc16konv

                with open(pfad, "rb") as f:
                    m = mc16konv.lies_mod(f.read())
                s.namen = {i: x["name"].strip() for i, x in enumerate(m["ins"]) if x and x["pcm"]}
                s.kanaele = m["kan"]
            except Exception:  # the converter reports what is wrong with the file
                pass

    def leeren(s):
        s.info = []
        s.fehler = ""
        s.song = None  # name on the disk
        s.daten = b""
        s.samples = {}
        s.wav = None
        s.seiten = 0
        s.dauer = 0

    def argumente(s):
        a = [s.pfad]
        if s.titel.strip():
            a += ["--titel=" + s.titel.strip()]
        if s.klang == "alf":
            a += ["--alf"]
        elif s.klang == "toene":
            a += ["--ohne-samples"]
        if s.sekunden and not (s.klang == "alf"):
            a += ["--sekunden", str(s.sekunden)]
        if s.oktave and s.klang != "alf":
            a += [f"--oktave={s.oktave}"]
        if s.fuelle and s.art == "MOD":
            a += ["--" + s.fuelle]
        if s.stumm:
            a += ["--ohne-kanaele", ",".join(map(str, sorted(s.stumm)))]
        n = sorted(i for i, x in s.instr.items() if x == "weg")
        if n:
            a += ["--ohne-instrumente", ",".join(map(str, n))]
        for w, k in (("sample", "--samples"), ("ton", "--toene")):
            n = sorted(i for i, x in s.instr.items() if x == w)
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
        s.info = [z.strip() for z in Z if z.startswith("   ")]
        g = lambda m: sorted(glob.glob(os.path.join(glob.escape(ordner), m)))
        lies = arbeiter._lies
        kopf = next((z for z in Z if z.startswith(("SONG ", "M:"))), "")
        if g("*.song.bin"):
            s.song = kopf.rsplit(":", 1)[0] if ": " not in kopf else kopf[: kopf.index(": ")]
            s.daten = lies(g("*.song.bin")[0])
            s.samples = {os.path.basename(p)[7:-4]: lies(p) for p in g("SAMPLE *.bin")}
            s.samples = {n: s.samples[n] for n in dk.mw.song_lesen(s.daten)["samples"]}
            m = re.search(r"Speicher (\d+) von", kopf)
            s.seiten = int(m[1]) if m else 0
            for z in s.info:
                if z.startswith("Instrumente: "):
                    s.vorgabe = {int(a): b for a, b in re.findall(r"(\d+):(Sample|Ton)", z)}
        elif g("*.alf"):
            roh = lies(g("*.alf")[0])
            s.song = kopf[: kopf.rindex(": ")]
            s.daten = struct.pack("<H", len(roh)) + roh
        else:
            s.fehler = s.roh_fehler = log.strip()[-300:] or tr("e_unklar")
            return False
        w = g("*.wav")
        if w:
            s.wav = w[0]
            with wave.open(w[0]) as x:
                s.dauer = x.getnframes() / x.getframerate()
        return True

    def text(s):
        if s.stand == "fehler":
            return tr("fehler")
        if s.stand != "fertig":
            return tr(s.stand)
        if s.samples or s.song.startswith("SONG "):
            return tr("erg_song", dauer=zeit(s.dauer), seiten=s.seiten, max=dk.SEITEN)
        return tr("erg_alf", dauer=zeit(s.dauer), kb=f"{len(s.daten) / 1024:.1f}".replace(".", "." if texte.sprache == "en" else ","))


def starte(eltern, argumente, fertig):
    """Start the converter process; fertig(ok, log) is called at the end"""
    p = QProcess(eltern)
    fd, log = tempfile.mkstemp(".log")
    os.close(fd)
    a = ["--worker", argumente[0], log, *argumente[1:]]
    if not getattr(sys, "frozen", False):
        a = [os.path.join(HIER, "main.py"), *a]
    erledigt = []

    def ende(*_):
        if erledigt or getattr(p, "verworfen", False):
            if os.path.exists(log):
                os.remove(log)
            return
        erledigt.append(1)
        with open(log, encoding="utf-8", errors="replace") as f:
            t = f.read()
        os.remove(log)
        fertig(p.exitStatus() == QProcess.ExitStatus.NormalExit and p.error() == QProcess.ProcessError.UnknownError, t)
        p.deleteLater()

    p.finished.connect(ende)
    p.errorOccurred.connect(lambda e: ende() if e == QProcess.ProcessError.FailedToStart else None)
    p.start(sys.executable, a)
    return p


class Spieler(QWidget):
    """Bar at the bottom: plays a WAV file with the player program of the system"""

    def __init__(s, melde):
        super().__init__()
        s.melde = melde
        s.p = None
        s.titel = ""
        s.lang = 0
        s.uhr = QElapsedTimer()
        s.takt = QTimer(s, interval=200)
        s.takt.timeout.connect(s.zeige)
        s.text = QLabel()
        s.balken = QProgressBar(textVisible=False, maximumHeight=8, maximum=1000)
        s.zeit = QLabel()
        s.halt = QPushButton()
        s.halt.clicked.connect(s.stopp)
        l = QHBoxLayout(s)
        l.setContentsMargins(0, 0, 0, 0)
        l.addWidget(s.text, 3)
        l.addWidget(s.balken, 2)
        l.addWidget(s.zeit)
        l.addWidget(s.halt)
        s.ruhe()

    def ruhe(s):
        s.takt.stop()
        s.balken.setVisible(False)
        s.zeit.clear()
        s.halt.setEnabled(False)

    @staticmethod
    def programm(wav):
        for n, a in (("afplay", []), ("paplay", []), ("pw-play", []), ("aplay", ["-q"])):
            w = shutil.which(n) or (f"/usr/bin/{n}" if os.path.exists(f"/usr/bin/{n}") else None)
            if w:
                return w, [*a, wav]
        if sys.platform == "win32":
            return "powershell", ["-NoProfile", "-Command", "(New-Object Media.SoundPlayer $args[0]).PlaySync()", wav]
        return None

    def spiele(s, wav, titel):
        s.stopp()
        q = s.programm(wav)
        if not q:
            s.melde(tr("kein_ton"))
            return
        with wave.open(wav) as w:
            s.lang = w.getnframes() / w.getframerate()
        s.titel = titel
        s.p = p = QProcess(s)
        p.finished.connect(lambda *_: s.stopp() if s.p is p else None)
        p.start(*q)
        s.uhr.start()
        s.balken.setVisible(True)
        s.halt.setEnabled(True)
        s.takt.start()
        s.zeige()
        s.melde(tr("spielt", titel=titel))

    def zeige(s):
        t = min(s.uhr.elapsed() / 1000, s.lang)
        s.balken.setValue(int(1000 * t / max(s.lang, 0.01)))
        s.zeit.setText(f"{zeit(t)} / {zeit(s.lang)}")

    def stopp(s):
        p, s.p = s.p, None
        if p:
            p.kill()
            p.waitForFinished(1000)
            p.deleteLater()
            s.melde(tr("bereit"))
        s.ruhe()


class Ablage(QFrame):
    """Shows a hint while empty and accepts files that are dropped on it"""

    dateien = Signal(list)

    def __init__(s, inhalt):
        super().__init__()
        s.setAcceptDrops(True)
        inhalt.setAcceptDrops(False)
        s.hinweis = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        s.hinweis.setStyleSheet("QLabel{border:2px dashed palette(mid);border-radius:10px;color:palette(placeholder-text);font-size:15px;}")
        s.stapel = QStackedLayout(s)
        s.stapel.addWidget(s.hinweis)
        s.stapel.addWidget(inhalt)

    def leer(s, ja):
        s.stapel.setCurrentIndex(0 if ja else 1)

    def dragEnterEvent(s, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    dragMoveEvent = dragEnterEvent

    def dropEvent(s, e):
        L = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        e.acceptProposedAction()
        QTimer.singleShot(0, lambda: s.dateien.emit(L))


class Fenster(QMainWindow):
    def __init__(s):
        super().__init__()
        s.merk = QSettings("MC16", "MC16 Disk Studio")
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
        s.resize(1120, 720)

    # ---------------- layout ----------------
    def baue(s):
        K = lambda f: s.knopf(f)
        s.sprachwahl = QComboBox()
        s.sprachwahl.addItems(["Deutsch", "English"])
        s.sprachwahl.setCurrentIndex(texte.sprache == "en")
        s.sprachwahl.currentIndexChanged.connect(lambda i: s.setze_sprache(["de", "en"][i]))
        s.l_sprache = QLabel()
        s.kopf1, s.kopf2 = QLabel(), QLabel()
        for k in (s.kopf1, s.kopf2):
            k.setStyleSheet("font-size:18px;font-weight:600;")

        # left: music
        s.liste = QTreeWidget(rootIsDecorated=False, selectionMode=QAbstractItemView.SelectionMode.ExtendedSelection, alternatingRowColors=True)
        s.liste.setColumnCount(3)
        s.liste.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        s.liste.header().setStretchLastSection(False)
        for i in (1, 2):
            s.liste.header().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        s.liste.itemSelectionChanged.connect(s.gewaehlt)
        s.liste.itemDoubleClicked.connect(lambda *_: s.hoere_stueck())
        s.ablage1 = Ablage(s.liste)
        s.ablage1.dateien.connect(s.nimm_musik)
        s.b_wahl, s.b_weg = K(s.waehle_musik), K(s.entferne)
        z1 = QHBoxLayout()
        z1.addWidget(s.b_wahl)
        z1.addWidget(s.b_weg)
        z1.addStretch()

        s.kasten = QGroupBox()
        s.f_titel = QLineEdit(maxLength=21)
        s.f_titel.editingFinished.connect(s.einstellung)
        s.f_klang = QComboBox()
        s.f_klang.activated.connect(s.einstellung)
        s.f_oktave = QComboBox()
        s.f_oktave.activated.connect(s.einstellung)
        s.f_fuelle = QComboBox()
        s.f_fuelle.activated.connect(s.einstellung)
        s.l_oktave, s.l_fuelle, s.l_kanaele = QLabel(), QLabel(), QLabel()
        s.f_kanaele = QWidget()  # one tick box for each channel, filled by zeige_einstellungen
        s.gitter = QGridLayout(s.f_kanaele)
        s.gitter.setContentsMargins(0, 0, 0, 0)
        s.kanalknoepfe = []
        s.f_dauer = QSpinBox(maximum=420, singleStep=10, suffix=" s")
        s.f_dauer.editingFinished.connect(s.einstellung)
        s.f_dauer.setMinimumWidth(140)
        s.f_dauer.setMinimumWidth(140)
        s.l_titel, s.l_klang, s.l_dauer, s.l_instr = QLabel(), QLabel(), QLabel(), QLabel()
        s.instr = QTableWidget(0, 2, showGrid=False, selectionMode=QAbstractItemView.SelectionMode.NoSelection)
        s.instr.verticalHeader().hide()
        s.instr.horizontalHeader().hide()
        s.instr.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        s.instr.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        s.instr.setFixedHeight(130)
        s.info = QLabel(wordWrap=True, textInteractionFlags=Qt.TextInteractionFlag.TextSelectableByMouse)
        f = QFormLayout(s.kasten)
        f.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        f.addRow(s.l_titel, s.f_titel)
        f.addRow(s.l_klang, s.f_klang)
        f.addRow(s.l_oktave, s.f_oktave)
        f.addRow(s.l_fuelle, s.f_fuelle)
        f.addRow(s.l_kanaele, s.f_kanaele)
        f.addRow(s.l_dauer, s.f_dauer)
        f.addRow(s.l_instr)
        f.addRow(s.instr)
        f.addRow(s.info)
        s.b_hoer1, s.b_auf = K(s.hoere_stueck), K(s.auf_disk)
        s.b_auf.setDefault(True)
        z2 = QHBoxLayout()
        z2.addWidget(s.b_hoer1)
        z2.addStretch()
        z2.addWidget(s.b_auf)
        links = QWidget()
        l = QVBoxLayout(links)
        l.addWidget(s.kopf1)
        l.addWidget(s.ablage1, 1)
        l.addLayout(z1)
        l.addWidget(s.kasten)
        l.addLayout(z2)

        # right: disk
        s.b_neu, s.b_oeffnen, s.b_sichern, s.b_als = K(s.neu), K(s.waehle_disk), K(s.sichere), K(s.sichere_als)
        z3 = QHBoxLayout()
        for b in (s.b_neu, s.b_oeffnen, s.b_sichern, s.b_als):
            z3.addWidget(b)
        z3.addStretch()
        s.l_disk, s.l_start = QLabel(), QLabel()
        s.l_disk.setStyleSheet("font-weight:600;")
        s.warnung = QFrame()
        s.warnung.setStyleSheet("QFrame#w{background:rgba(255,170,0,45);border-radius:6px;}")
        s.warnung.setObjectName("w")
        s.l_warn, s.b_warn = QLabel(wordWrap=True), K(s.erneuere)
        w = QHBoxLayout(s.warnung)
        w.addWidget(s.l_warn, 1)
        w.addWidget(s.b_warn)
        s.inhalt = QTreeWidget(rootIsDecorated=False, selectionMode=QAbstractItemView.SelectionMode.ExtendedSelection, alternatingRowColors=True)
        s.inhalt.setColumnCount(4)
        s.inhalt.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        s.inhalt.header().setStretchLastSection(False)
        for i in (1, 2, 3):
            s.inhalt.header().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        s.inhalt.itemSelectionChanged.connect(s.knoepfe)
        s.inhalt.itemDoubleClicked.connect(lambda *_: s.hoere_datei())
        s.ablage2 = Ablage(s.inhalt)
        s.ablage2.dateien.connect(s.nimm_disk)
        s.alles = QCheckBox()
        s.alles.toggled.connect(s.zeige_disk)
        s.platz = QProgressBar(textVisible=False, maximum=dk.ALLE, maximumHeight=10)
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
        r.addWidget(s.l_start)
        r.addWidget(s.warnung)
        r.addWidget(s.ablage2, 1)
        r.addWidget(s.alles)
        r.addLayout(z4)
        r.addLayout(z5)

        teiler = QSplitter(childrenCollapsible=False)
        teiler.addWidget(links)
        teiler.addWidget(rechts)
        teiler.setSizes([540, 580])
        s.spieler = Spieler(s.melde)
        s.spieler.setContentsMargins(12, 0, 12, 6)
        oben = QHBoxLayout()
        oben.setContentsMargins(12, 6, 12, 0)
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
            (1, "widerruf", s.widerrufe, S.Undo, R.NoRole),
            (1, "umbenennen", s.benenne, None, R.NoRole),
            (1, "loeschen", s.loesche, "Ctrl+Backspace", R.NoRole),
            (3, "ueber", lambda: frage(s, tr("titel") + " " + VERSION, [tr("ok")], tr("ueber_text")), None, R.AboutRole),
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
            (s.l_sprache, "sprache"), (s.kopf1, "kopf_musik"), (s.kopf2, "kopf_disk"), (s.b_wahl, "waehlen"), (s.b_weg, "entfernen"),
            (s.l_titel, "f_titel"), (s.l_klang, "f_klang"), (s.l_dauer, "f_dauer"), (s.l_oktave, "f_oktave"), (s.l_fuelle, "f_fuelle"), (s.l_kanaele, "f_kanaele"), (s.l_instr, "instr"), (s.b_hoer1, "hoeren"),
            (s.b_auf, "auf_disk"), (s.b_neu, "neu"), (s.b_oeffnen, "oeffnen"), (s.b_sichern, "sichern"), (s.b_als, "sichern_als"),
            (s.l_warn, "alt"), (s.b_warn, "alt_knopf"), (s.alles, "samples_zeigen"), (s.b_hoer2, "hoeren"), (s.b_name, "umbenennen"),
            (s.b_export, "export"), (s.b_loesch, "loeschen"), (s.spieler.halt, "stopp"), (s.ablage1.hinweis, "hierher"),
            (s.ablage2.hinweis, "hierher_disk"),
        ):
            w.setText(tr(k))
        s.kasten.setTitle(tr("einst"))
        s.f_dauer.setSpecialValueText(tr("sek_ganz"))
        s.liste.setHeaderLabels([tr("sp_titel"), tr("sp_art"), tr("sp_ergebnis")])
        s.inhalt.setHeaderLabels([tr("sp_titel"), tr("sp_art"), tr("sp_sektoren"), tr("sp_hinweis")])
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
        L, _ = QFileDialog.getOpenFileNames(s, tr("waehlen"), s.ordner(), f"{tr('filter_musik')} (*.mid *.midi *.mod mod.* *.alf *.dsk *.do *.po)")
        if L:
            s.merk.setValue("ordner", os.path.dirname(L[0]))
            s.nimm_musik(L)

    def nimm_musik(s, L):
        for p in L:
            e = os.path.splitext(p)[1].lower()
            if e in MUSIK or ist_mod(p):
                s.stuecke.append(Stueck(p))
            elif e in ABBILD:
                s.importiere(p)
            else:
                s.hinweis(tr("unbekannt", name=os.path.basename(p)))
        s.zeige_stuecke(neu=True)
        s.weiter()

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
            s.stuecke.append(Stueck(q, L[i][0].strip()))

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
            t = x.song.split(" ", 1)[-1] if x.song and x.song.startswith("SONG ") else x.song[2:] if x.song else x.titel or x.name
            i = QTreeWidgetItem([t, x.art, x.text()])
            i.setToolTip(0, x.pfad)
            if x.stand == "fehler":
                i.setToolTip(2, x.fehler)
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
        if x:
            s.f_titel.setText(x.titel)
            s.f_titel.setPlaceholderText(re.sub(r"^(SONG |M:)", "", x.song) if x.song else x.name)
            s.f_klang.clear()
            for k in ("samples", "toene", "alf") if x.art != "MOD" else ("samples", "toene"):
                s.f_klang.addItem(tr("k_" + k), k)
            s.f_klang.setCurrentIndex(max(0, s.f_klang.findData(x.klang)))
            s.f_dauer.setValue(x.sekunden)
            s.f_oktave.clear()
            for n in (3, 2, 1, 0, -1, -2):
                s.f_oktave.addItem(tr("okt_0") if n == 0 else tr("okt_1" if abs(n) == 1 else "okt_n", n=f"{n:+d}".replace("-", "−")), n)
            s.f_oktave.setCurrentIndex(s.f_oktave.findData(x.oktave))
            s.f_fuelle.clear()
            for k in ("", "voller", "einfach"):
                s.f_fuelle.addItem(tr("fu_" + k), k)
            s.f_fuelle.setCurrentIndex(s.f_fuelle.findData(x.fuelle))
            while len(s.kanalknoepfe) < x.kanaele:
                n = len(s.kanalknoepfe)
                c = QCheckBox(str(n + 1))
                c.clicked.connect(lambda an, n=n: s.kanal(n + 1, an))
                s.gitter.addWidget(c, n // 8, n % 8)
                s.kanalknoepfe.append(c)
            for n, c in enumerate(s.kanalknoepfe):
                c.setVisible(n < x.kanaele)
                c.setChecked(n + 1 not in x.stumm)
            for w in (s.f_oktave, s.l_oktave):
                w.setVisible(x.klang != "alf")
            for w in (s.f_kanaele, s.l_kanaele):
                w.setVisible(x.kanaele > 0)
            for w in (s.f_fuelle, s.l_fuelle):
                w.setVisible(x.art == "MOD")
            for w in (s.f_dauer, s.l_dauer):  # the converter knows this limit for modules and ALF songs only
                w.setVisible(x.art != "MIDI" and x.klang != "alf")
            I = sorted(set(x.vorgabe) | {i for i, w in x.instr.items() if w == "weg"})  # left out: must stay in the list
            s.instr.setRowCount(len(I))
            for z, i in enumerate(I):
                it = QTableWidgetItem(f"{i}  {x.namen.get(i) or tr('ohne_namen')}")
                it.setFlags(Qt.ItemFlag.ItemIsEnabled)
                s.instr.setItem(z, 0, it)
                c = QComboBox()
                v = tr("i_sample") if x.vorgabe.get(i) == "Sample" else tr("i_ton")
                c.addItem(tr("i_auto") + ("" if i in x.instr else f" ({v})"), None)
                for k in ("sample", "ton", "weg") if x.klang == "samples" else ("weg",):
                    c.addItem(tr("i_" + k), k)
                c.setCurrentIndex(max(0, c.findData(x.instr[i])) if i in x.instr else 0)
                c.activated.connect(lambda _, i=i, c=c, x=x: s.instrument(x, i, c.currentData()))
                s.instr.setCellWidget(z, 1, c)
            for w in (s.instr, s.l_instr):
                w.setVisible(bool(I))
            s.info.setText(x.fehler if x.stand == "fehler" else "\n".join("• " + meldung(z) for z in x.info if not z.startswith("Instrumente:")))
            if x.stand == "fehler":
                s.info.setText("⚠︎ " + meldung(x.roh_fehler))
            s.info.setVisible(bool(s.info.text()))
        s.still = False
        s.knoepfe()

    def instrument(s, x, i, wert):
        if wert:
            x.instr[i] = wert
        else:
            x.instr.pop(i, None)
        s.nochmal(x)

    def kanal(s, n, an):
        A = s.auswahl()
        if s.still or len(A) != 1:
            return
        (A[0].stumm.discard if an else A[0].stumm.add)(n)
        s.nochmal(A[0])

    def einstellung(s, *_):
        A = s.auswahl()
        if s.still or len(A) != 1:
            return
        x = A[0]
        neu = (s.f_titel.text().strip(), s.f_klang.currentData(), s.f_dauer.value(), s.f_oktave.currentData(), s.f_fuelle.currentData())
        if neu != (x.titel, x.klang, x.sekunden, x.oktave, x.fuelle):
            x.titel, x.klang, x.sekunden, x.oktave, x.fuelle = neu
            s.nochmal(x)

    def nochmal(s, x):
        if s.arbeit and s.arbeit[1] is x:
            s.brich_ab()
        x.stand = "wartet"
        x.leeren()
        s.zeige_stuecke()
        QTimer.singleShot(0, s.gewaehlt)  # not while the widget that was used still handles its signal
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

    def hoere_stueck(s):
        A = [x for x in s.auswahl() if x.wav]
        if A:
            s.verwirf_vorschau()
            s.spieler.spiele(A[0].wav, re.sub(r"^(SONG |M:)", "", A[0].song))

    def auf_disk(s):
        A = [x for x in s.auswahl() if x.stand == "fertig"]
        if not A:
            return
        if not s.disk:
            s.setze_disk(dk.Disk.neu())
        gut = []
        for x in A:
            da = {f.name for f in s.disk.dateien()}
            if x.song in da:
                if frage(s, tr("f_ersetzen", name=x.song), [tr("ersetzen"), tr("abbrechen")]):
                    continue
                if x.song == s.disk.titelmusik() and frage(s, tr("f_titelmusik"), [tr("trotzdem"), tr("abbrechen")]):
                    continue
            if s.disk.startart() == "48" and x.seiten > dk.SEITEN48:
                s.hinweis(tr("zu_gross48", seiten=x.seiten, max=dk.SEITEN48))
                continue
            try:
                s.disk.lege_ab(x.song, x.daten, x.samples)
                gut.append(x.song)
            except dk.Fehler as f:
                s.hinweis(meldung(str(f)))
                break
        s.zeige_disk()
        if gut:
            s.melde(tr("zugefuegt", namen=", ".join(gut)))

    # ---------------- disk ----------------
    def setze_disk(s, d):
        s.disk = d
        s.zeige_disk()

    def darf_weg(s):
        """ask before unsaved changes are lost"""
        if not s.disk or not s.disk.geaendert:
            return True
        w = frage(s, tr("f_sichern", name=s.disk.name), [tr("sichern"), tr("verwerfen"), tr("abbrechen")])
        return s.sichere() if w == 0 else w == 1

    def neu(s):
        if s.darf_weg():
            s.setze_disk(dk.Disk.neu())

    def waehle_disk(s):
        p, _ = QFileDialog.getOpenFileName(s, tr("oeffnen"), s.ordner("diskordner"), f"{tr('filter_disk')} (*.dsk *.do)")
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
        """files dropped on the disk side: images are opened, music goes to the list"""
        B = [p for p in L if p.lower().endswith(ABBILD)]
        if B:
            s.oeffne(B[0])
        M = [p for p in L if p not in B]
        if M:
            s.nimm_musik(M)

    def sichere(s):
        if not s.disk:
            return False
        return s.schreibe(s.disk.pfad) if s.disk.pfad else s.sichere_als()

    def sichere_als(s):
        if not s.disk:
            return False
        v = s.disk.pfad or os.path.join(s.ordner("diskordner"), "MC16.dsk")
        p, _ = QFileDialog.getSaveFileName(s, tr("sichern_als"), v, f"{tr('filter_disk')} (*.dsk)")
        if not p:
            return False
        s.merk.setValue("diskordner", os.path.dirname(p))
        return s.schreibe(p if p.lower().endswith((".dsk", ".do")) else p + ".dsk")

    def schreibe(s, p):
        try:
            bak = s.disk.sichere(p)
        except OSError as f:
            s.hinweis(str(f))
            return False
        s.zeige_disk()
        s.melde(tr("gesichert_bak" if bak else "gesichert", pfad=p))
        return True

    def erneuere(s):
        s.disk.erneuere()
        s.zeige_disk()
        s.melde(tr("alt_ok"))

    def widerrufe(s):
        w = QApplication.focusWidget()
        if isinstance(w, QLineEdit) and w.isUndoAvailable():
            w.undo()
        elif s.disk:
            s.disk.widerrufe()
            s.zeige_disk()

    def zeige_disk(s, *_):
        d = s.disk
        gewaehlt = {i.data(0, Qt.ItemDataRole.UserRole) for i in s.inhalt.selectedItems()}
        s.inhalt.blockSignals(True)
        s.inhalt.clear()
        s.ablage2.leer(d is None)
        art = d.startart() if d else ""
        s.warnung.setVisible(art == "alt")
        s.alles.setEnabled(d is not None)
        if d:
            F = d.dateien()
            da = {f.titel for f in F if f.art == "sample"}
            for f in F:
                if not s.alles.isChecked() and f.art not in ("song", "alf", "test"):
                    continue
                h = [tr("gesperrt")] if f.gesperrt else []
                if f.art in ("song", "test"):
                    x = [n for n in d.braucht(f.name) if n not in da]
                    if x:
                        h.append("⚠︎ " + tr("fehlt", namen=", ".join(x)))
                i = QTreeWidgetItem([f.titel, tr("a_" + f.art), str(f.sektoren), ", ".join(h)])
                i.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                i.setData(0, Qt.ItemDataRole.UserRole, f.name)
                i.setData(1, Qt.ItemDataRole.UserRole, f.art)
                s.inhalt.addTopLevelItem(i)
                i.setSelected(f.name in gewaehlt)
            s.l_disk.setText(d.name + (f"  —  {tr('geaendert')}" if d.geaendert else ""))
            s.l_start.setText(tr({"aktuell": "start_aktuell", "alt": "start_anders", "anders": "start_anders", "48": "start_48", "dos": "start_dos"}[art]))
            s.platz.setValue(min(dk.ALLE, max(0, dk.ALLE - d.frei())))
            s.l_platz.setText(tr("frei", frei=d.frei(), alle=dk.ALLE))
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
        return [(i.data(0, U), i.data(1, U)) for i in s.inhalt.selectedItems()]

    def knoepfe(s):
        A, B = s.auswahl(), s.markiert()
        s.b_weg.setEnabled(bool(A))
        s.b_hoer1.setEnabled(any(x.wav for x in A))
        s.b_auf.setEnabled(any(x.stand == "fertig" for x in A))
        d = s.disk
        for b, ja in (
            (s.b_sichern, bool(d and (d.geaendert or not d.pfad))), (s.b_als, bool(d)),
            (s.b_hoer2, len(B) == 1 and B[0][1] in ("song", "alf", "sample", "test")),
            (s.b_name, len(B) == 1 and B[0][1] in ("song", "alf")), (s.b_export, bool(B)), (s.b_loesch, bool(B)),
        ):
            b.setEnabled(ja)
        z = dict(sichern=s.b_sichern.isEnabled(), sichern_als=bool(d), umbenennen=s.b_name.isEnabled(), loeschen=bool(B))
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
            elif art == "sample":
                a = ["sample", q, w]
            else:
                a = ["song", q, o, w]
                for i, n in enumerate(s.disk.braucht(name)):
                    with open(os.path.join(o, f"SAMPLE {n}.bin"), "wb") as f:
                        f.write(s.disk.lies("SAMPLE " + n))
            with open(q, "wb") as f:
                f.write(b)
        except (dk.Fehler, OSError, struct.error) as f:
            return s.hinweis(str(f))
        titel = re.sub(r"^(SONG |M:|SAMPLE |TEST )", "", name)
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
        vor = {"song": "SONG ", "alf": "M:"}[art]
        n = 21 if art == "song" else 25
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
        s.disk.benenne(name, vor + t)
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
                n = re.sub(r"^M:", "", name).replace("/", "-").replace(":", "-")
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
        mit = s.disk.ueberfluessig(N)
        z = [tr("f_mit_samples", namen=", ".join(x[7:] for x in mit))] if mit else []
        b = sorted(s.disk.bedarf(N) & {n[7:] for n in N if n.startswith("SAMPLE ")})
        if b:
            z.append(tr("f_benutzt", namen=", ".join(b)))
        if s.disk.titelmusik() in N:
            z.append(tr("f_titelmusik"))
        if frage(s, tr("f_loeschen", namen=", ".join(N)), [tr("loeschen"), tr("abbrechen")], "\n\n".join(z)):
            return
        s.disk.loesche(N + mit)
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
    app = QApplication(sys.argv)
    app.setApplicationName("MC16 Disk Studio")
    app.setApplicationVersion(VERSION)
    if sys.platform != "darwin":
        app.setStyle("Fusion")
        app.setWindowIcon(QIcon(os.path.join(arbeiter.WERKZEUGE if getattr(sys, "frozen", False) else HIER, "symbol.png")))
    f = Fenster()
    f.show()
    P = [a for a in sys.argv[1:] if os.path.isfile(a)]
    if P:
        f.nimm_disk(P)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
