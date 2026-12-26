# (2026) VMM - Vintage Micro Music
"""VMM Editor: edits the notes, envelopes and samples of songs for the ALF MC16. Model and file format: PC Tools/vme.py,
track view: spuren.py"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
if HIER not in sys.path:
    sys.path.insert(0, HIER)

if len(sys.argv) > 1 and sys.argv[1] == "--worker":  # before Qt is loaded
    import arbeiter

    sys.exit(arbeiter.main(sys.argv[2:]))

import glob
import json
import tempfile

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QKeySequence
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QPushButton, QRadioButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter, QStackedWidget, QVBoxLayout, QWidget,
)

import arbeiter
import texte
import texte_vme  # noqa: F401 - adds its texts
import tracker
import vme
from gemeinsam import Ablage, Spieler, Textfeld, Zeitfeld, anwendung, frage, starte, zeit
from spuren import FARBEN, Kurve, Spuren
from texte import meldung, tr
from vme import Fehler, Note, Schlag

VERSION = "1.0"
MUSIK = (".mid", ".midi", ".alf", *tracker.ENDUNGEN)
SYSTEME = (48, 64, 128)
MAX_ALT = 200  # steps of undo


class Fenster(QMainWindow):
    def __init__(s):
        super().__init__()
        s.merk = QSettings("VMM", "VMM Editor")
        texte.sprache = s.merk.value("sprache", texte.sprache)
        s.tmp = tempfile.TemporaryDirectory(prefix="vme-")
        s.song = None
        s.pfad = None
        s.alt, s.vor = [], []  # states for undo and redo; notes are never changed, only replaced
        s.gesichert = None
        s.stand = 0  # number of the current state
        s.zaehler = 0
        s.ablage = []  # copied notes and samples
        s.klang = None  # (state, mute, file) of the calculated preview
        s.lauft = None  # process
        s.passt = {}
        s.zeigt = False  # fields are being filled
        s.setAcceptDrops(True)
        s.baue()
        s.uebersetze()
        s.resize(1320, 780)

    # ---------------- window ----------------
    def baue(s):
        def K(f, zusatz=None):
            b = QPushButton(autoDefault=False)
            b.clicked.connect(lambda: f())
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            return b

        s.texte = []  # (widget, key)
        T = lambda w, k: (s.texte.append((w, k)), w)[1]
        s.spuren = Spuren()
        s.feld = Ablage(s.spuren)
        s.feld.dateien.connect(s.nimm)
        s.spieler = Spieler(s.melde)
        s.spieler.setContentsMargins(12, 0, 12, 6)
        s.spieler.balken.geklickt.connect(lambda x: s.spuren.setze_zeiger(round(x * s.spieler.lang * 1e6), True))
        s.spieler.wechsel.connect(s.knoepfe)
        s.lauf = QTimer(s, interval=40)
        s.lauf.timeout.connect(s.folge)

        oben = QHBoxLayout()
        oben.setContentsMargins(12, 8, 12, 2)
        s.b_oeffnen, s.b_sichern, s.b_export = T(K(s.waehle), "oeffnen"), T(K(s.sichere), "sichern"), T(K(s.exportiere), "exportieren")
        s.b_vorn, s.b_spiel = T(K(s.von_vorn), "von_vorn"), T(K(s.spiele), "spielen")
        s.b_vorn.setFixedWidth(40)
        s.b_klein, s.b_gross, s.b_ganz = K(lambda: s.spuren.zoome(1 / 1.5)), K(lambda: s.spuren.zoome(1.5)), T(K(s.spuren.ganz), "ganz")
        s.b_klein.setText("−")
        s.b_gross.setText("+")
        for b in (s.b_klein, s.b_gross):
            b.setFixedWidth(34)
        s.f_fang = QComboBox(focusPolicy=Qt.FocusPolicy.NoFocus)
        s.f_fang.activated.connect(lambda i: setattr(s.spuren, "fang", ("raster", "takt", "frei")[i]))
        s.sprachwahl = QComboBox(focusPolicy=Qt.FocusPolicy.NoFocus)
        s.sprachwahl.addItems(["Deutsch", "English"])
        s.sprachwahl.setCurrentIndex(texte.sprache == "en")
        s.sprachwahl.currentIndexChanged.connect(lambda i: s.setze_sprache(("de", "en")[i]))
        for w in (s.b_oeffnen, s.b_sichern, s.b_export, 16, s.b_vorn, s.b_spiel, 16, T(QLabel(), "fang"), s.f_fang, 16, s.b_klein, s.b_gross, s.b_ganz, None, s.sprachwahl):
            oben.addStretch() if w is None else oben.addSpacing(w) if isinstance(w, int) else oben.addWidget(w)

        s.speicher = {}
        unten = QHBoxLayout()
        unten.setContentsMargins(12, 0, 12, 0)
        unten.addWidget(T(QLabel(), "speicher"))
        for z in SYSTEME:
            l = s.speicher[z] = QLabel()
            unten.addSpacing(10)
            unten.addWidget(l)
        unten.addStretch()
        unten.addWidget(QLabel(f"VMM Editor {VERSION}  ·  (2026) VMM", enabled=False))
        s.warte = QTimer(s, singleShot=True, interval=1200)  # the memory is calculated when nothing has changed for a moment
        s.warte.timeout.connect(s.rechne_speicher)

        teiler = QSplitter(childrenCollapsible=False)
        links = QWidget()
        l = QVBoxLayout(links)
        l.setContentsMargins(12, 4, 0, 0)
        l.addWidget(s.feld)
        teiler.addWidget(links)
        teiler.addWidget(s.baue_seite(K, T))
        teiler.setStretchFactor(0, 1)
        teiler.setSizes([980, 330])
        s.l_hilfe = T(QLabel(wordWrap=True, enabled=False), "hilfe")
        s.l_hilfe.setContentsMargins(12, 0, 12, 0)
        mitte = QWidget()
        m = QVBoxLayout(mitte)
        m.setContentsMargins(0, 0, 0, 4)
        m.addLayout(oben)
        m.addWidget(teiler, 1)
        m.addWidget(s.l_hilfe)
        m.addLayout(unten)
        m.addWidget(s.spieler)
        s.setCentralWidget(mitte)

        S = s.spuren
        S.gewaehlt.connect(s.zeige_wahl)
        S.zeiger.connect(lambda t: s.spiele(True) if s.spieler.p else None)
        S.bewegt.connect(s.bewege)
        S.laenge.connect(lambda d: s.ersetze({n: n.kopie(d=max(vme.SCHRITT, s.dauer(n) + d)) for n in s.noten()}))
        S.neu.connect(s.neue_note)
        S.kopf.connect(s.kopf)
        S.doppelt.connect(s.hoere_note)
        s.baue_menues()

    def baue_seite(s, K, T):
        """right side: properties of the song or of the selection"""
        s.seite = QStackedWidget()
        s.l_kopf = QLabel()
        s.l_kopf.setStyleSheet("font-size:16px;font-weight:600;")
        F = lambda f, k, w: (f.addRow(T(QLabel(), k), w), w)[1]
        # song
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(0, 0, 0, 0)
        f.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        s.f_titel = F(f, "f_titel", QLineEdit(maxLength=21))
        s.f_titel.editingFinished.connect(s.songfelder)
        s.f_text = F(f, "f_text", Textfeld())
        s.f_text.fertig.connect(s.songfelder)
        s.l_song = QLabel(wordWrap=True)
        f.addRow(s.l_song)
        s.l_info = QLabel(wordWrap=True, enabled=False)
        f.addRow(s.l_info)
        s.seite.addWidget(w)
        # notes
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        f = QFormLayout()
        z = QHBoxLayout()
        s.f_ton = QLineEdit(maximumWidth=60)
        s.f_ton.editingFinished.connect(s.ton_gesetzt)
        z.addWidget(s.f_ton)
        for t, n in (("−", -1), ("+", 1)):
            b = K(lambda n=n: s.transponiere(n))
            b.setText(t)
            b.setFixedWidth(34)
            z.addWidget(b)
        z.addStretch()
        f.addRow(T(QLabel(), "f_ton"), z)
        z = QHBoxLayout()
        z.addWidget(T(K(lambda: s.transponiere(-12)), "oktave_tief"))
        z.addWidget(T(K(lambda: s.transponiere(12)), "oktave_hoch"))
        f.addRow("", z)
        s.gleit = QWidget()
        z = QHBoxLayout(s.gleit)
        z.setContentsMargins(0, 0, 0, 0)
        s.l_gleit = QLabel(wordWrap=True)
        z.addWidget(s.l_gleit, 1)
        z.addWidget(T(K(lambda: s.ersetze({n: n.kopie(ton=[[0, n.hauptton()]]) for n in s.noten()})), "glaetten"))
        f.addRow("", s.gleit)
        z.setSpacing(6)
        s.f_start, s.f_dauer = (QDoubleSpinBox(decimals=3, maximum=3600, singleStep=0.011, suffix=" s", keyboardTracking=False) for _ in "ab")
        s.f_start.valueChanged.connect(s.zeit_gesetzt)
        s.f_dauer.valueChanged.connect(s.dauer_gesetzt)
        F(f, "f_start", s.f_start)
        F(f, "f_dauer", s.f_dauer)
        s.l_quelle = F(f, "f_quelle", QLabel(wordWrap=True))
        z = QHBoxLayout()
        z.addWidget(T(K(lambda: s.lauter(-8)), "leiser"))
        z.addWidget(T(K(lambda: s.lauter(8)), "lauter"))
        f.addRow(T(QLabel(), "f_laut"), z)
        f.addRow("", T(K(s.hoere_note), "note_hoeren"))
        v.addLayout(f)
        s.k_huelle = QGroupBox()
        h = QVBoxLayout(s.k_huelle)
        s.kurve = Kurve()
        s.kurve.geaendert.connect(lambda P: s.setze_huelle(lambda n, d: s.passe_an(P, s.kurve.d, d)))
        h.addWidget(s.kurve)
        g = QGridLayout()
        s.a = {}
        for i, (k, wert, hoch) in enumerate((("a_an", 0, 500), ("a_ab", 90, 3000), ("a_halten", 60, 100), ("a_aus", 40, 2000))):
            x = s.a[k] = QSpinBox(maximum=hoch, value=wert, singleStep=10)
            g.addWidget(T(QLabel(), k), i // 2 * 2, i % 2)
            g.addWidget(x, i // 2 * 2 + 1, i % 2)
        h.addWidget(T(QLabel(), "adsr"))
        h.addLayout(g)
        h.addWidget(T(K(s.klassisch), "setzen"))
        h.addWidget(T(QLabel(), "gilt"))
        s.f_gilt = QComboBox()
        h.addWidget(s.f_gilt)
        v.addWidget(s.k_huelle)
        v.addStretch()
        s.seite.addWidget(w)
        # samples
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(0, 0, 0, 0)
        s.f_sample = F(f, "f_sample", QComboBox(minimumContentsLength=14, sizeAdjustPolicy=QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon))
        s.f_sample.activated.connect(s.sample_gesetzt)
        s.f_start2 = F(f, "f_start", QDoubleSpinBox(decimals=3, maximum=3600, singleStep=0.011, suffix=" s", keyboardTracking=False))
        s.f_start2.valueChanged.connect(s.zeit_gesetzt)
        f.addRow(T(K(s.hoere_note), "note_hoeren"))
        s.seite.addWidget(w)
        s.seite.addWidget(QWidget())  # several kinds
        q = QWidget()
        l = QVBoxLayout(q)
        l.setContentsMargins(8, 4, 12, 0)
        l.addWidget(s.l_kopf)
        l.addWidget(s.seite)
        r = QScrollArea(widgetResizable=True, frameShape=QScrollArea.Shape.NoFrame)
        r.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        r.setWidget(q)
        r.setMinimumWidth(350)
        r.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        return r

    def baue_menues(s):
        s.menues = [s.menuBar().addMenu("") for _ in range(4)]
        S, R = QKeySequence.StandardKey, QAction.MenuRole
        s.aktionen = {}
        for m, k, f, taste, rolle in (
            (0, "oeffnen", s.waehle, S.Open, R.NoRole),
            (0, "sichern", s.sichere, S.Save, R.NoRole),
            (0, "sichern_als", s.sichere_als, "Ctrl+Shift+S", R.NoRole),
            (0, None, None, None, None),
            (0, "exportieren", s.exportiere, "Ctrl+E", R.NoRole),
            (0, "beenden", s.close, S.Quit, R.QuitRole),
            (1, "widerruf", s.widerrufe, S.Undo, R.NoRole),
            (1, "wiederholen", s.wiederhole, S.Redo, R.NoRole),
            (1, None, None, None, None),
            (1, "ausschneiden", lambda: (s.kopiere(), s.loesche()), S.Cut, R.NoRole),
            (1, "kopieren", s.kopiere, S.Copy, R.NoRole),
            (1, "einfuegen", s.fuege_ein, S.Paste, R.NoRole),
            (1, "loeschen", s.loesche, None, R.NoRole),
            (1, None, None, None, None),
            (1, "alles_waehlen", lambda: s.waehle_aus({*s.song.noten, *s.song.schlaege}), S.SelectAll, R.NoRole),
            (1, "gleiche", s.waehle_gleiche, "Ctrl+I", R.NoRole),
            (1, None, None, None, None),
            (1, "stimme_dazu", lambda: s.spur_dazu("v"), None, R.NoRole),
            (1, "spur_dazu", lambda: s.spur_dazu("k"), None, R.NoRole),
            (1, "stimme_weg", s.spuren_weg, None, R.NoRole),
            (2, "groesser", lambda: s.spuren.zoome(1.5), S.ZoomIn, R.NoRole),
            (2, "kleiner", lambda: s.spuren.zoome(1 / 1.5), S.ZoomOut, R.NoRole),
            (2, "ganz", s.spuren.ganz, "Ctrl+0", R.NoRole),
            (3, "ueber", lambda: frage(s, tr("titel") + " " + VERSION + "  (2026) VMM", [tr("ok")], tr("ueber_text")), None, R.AboutRole),
        ):
            if k is None:
                s.menues[m].addSeparator()
                continue
            a = s.aktionen[k] = QAction(s)
            a.triggered.connect(lambda _=False, f=f: f())
            a.setMenuRole(rolle)
            if taste:
                a.setShortcut(QKeySequence(taste))
            s.menues[m].addAction(a)

    def setze_sprache(s, n):
        texte.sprache = n
        s.merk.setValue("sprache", n)
        s.uebersetze()

    def uebersetze(s):
        for w, k in s.texte:
            w.setText(tr(k))
        for a, k in ((a, k) for k, a in s.aktionen.items()):
            a.setText(tr(k))
        for m, k in zip(s.menues, ("m_datei", "m_bearb", "m_ansicht", "m_hilfe")):
            m.setTitle(tr(k))
        for f, L in ((s.f_fang, ("fang_raster", "fang_takt", "fang_frei")), (s.f_gilt, ("gilt_wahl", "gilt_quelle", "gilt_stimme"))):
            i = max(0, f.currentIndex())
            f.clear()
            f.addItems([tr(k) for k in L])
            f.setCurrentIndex(i)
        s.feld.hinweis.setText(tr("leer"))
        s.spieler.halt.setText(tr("stopp"))
        s.k_huelle.setTitle(tr("huelle"))
        s.kurve.setToolTip(tr("t_huelle_e"))
        s.b_vorn.setToolTip(tr("t_von_vorn"))
        s.spuren.setToolTip("")
        s.melde(tr("bereit"))
        s.zeige()

    def melde(s, t):
        s.spieler.text.setText(t)

    def hinweis(s, t, zusatz=""):
        frage(s, t, [tr("ok")], zusatz)

    # ---------------- state ----------------
    def zustand(s):
        x = s.song
        return list(x.noten), list(x.schlaege), list(x.stereo), list(x.spuren), dict(x.samples), x.titel, list(x.text), s.stand

    def setze_zustand(s, z):
        x = s.song
        x.noten, x.schlaege, x.stereo, x.spuren, x.samples, x.titel, x.text, s.stand = *(type(y)(y) if isinstance(y, (list, dict)) else y for y in z[:7]), z[7]

    def aendere(s, f, wahl=None):
        """Every change goes through here: f changes s.song; wahl: the new selection"""
        z = s.zustand()
        try:
            f(s.song)
        except Fehler as e:
            s.setze_zustand(z)
            return s.hinweis(meldung(str(e)))
        s.alt.append(z)
        del s.alt[:-MAX_ALT]
        s.vor.clear()
        s.zaehler += 1
        s.stand = s.zaehler
        s.nach_aenderung(wahl)

    def nach_aenderung(s, wahl=None):
        da = {*s.song.noten, *s.song.schlaege}
        s.spuren.wahl = (s.spuren.wahl if wahl is None else set(wahl)) & da
        s.zeige()
        s.warte.start()

    def widerrufe(s, von=None, nach=None):
        von, nach = (s.alt, s.vor) if von is None else (von, nach)
        w = s.focusWidget()
        if von is s.alt and isinstance(w, QLineEdit) and w.isUndoAvailable() and w.isModified():
            return w.undo()
        if s.song and von:
            nach.append(s.zustand())
            s.setze_zustand(von.pop())
            s.nach_aenderung()

    def wiederhole(s):
        s.widerrufe(s.vor, s.alt)

    @property
    def geaendert(s):
        return s.song is not None and s.stand != s.gesichert

    def name(s):
        return os.path.basename(s.pfad) if s.pfad else s.song.titel if s.song else ""

    def setze_song(s, song, pfad=None, neu=False):
        """neu: not saved as .VME yet"""
        s.halte_an()
        s.song, s.pfad = song, pfad
        s.alt, s.vor, s.ablage, s.klang, s.passt = [], [], [], None, {}
        s.zaehler += 1
        s.stand = s.zaehler
        s.gesichert = None if neu else s.stand
        S = s.spuren
        S.wahl, S.stumm, S.solo, S.wo = set(), set(), set(), 0
        S.farbe = {q: QColor(FARBEN[i % len(FARBEN)]) for i, q in enumerate(song.quellen)}
        s.zeige()
        S.massstab = 60
        S.leisten()
        S.horizontalScrollBar().setValue(0)
        s.rechne_speicher()

    def zeige(s):
        s.feld.leer(s.song is None)
        s.spuren.setze(s.song)
        s.setWindowTitle((s.name() + "[*]  –  " if s.song else "") + tr("titel"))
        s.setWindowModified(s.geaendert)
        s.zeige_wahl()
        s.zeige_speicher()

    # ---------------- files ----------------
    def ordner(s, k="ordner"):
        o = s.merk.value(k)
        return o if o and os.path.isdir(o) else os.path.expanduser("~")

    def darf_weg(s):
        if not s.geaendert:
            return True
        w = frage(s, tr("f_sichern", name=s.name()), [tr("sichern"), tr("verwerfen"), tr("abbrechen")])
        return s.sichere() if w == 0 else w == 1

    def waehle(s):
        p, _ = QFileDialog.getOpenFileName(
            s, tr("oeffnen"), s.ordner(), f"{tr('filter_alles')} (*.vme *.bin *.mid *.midi *.mod mod.* *.s3m *.xm *.med *.8med med.* *.mmd? mmd?.* *.alf);;VMM Editor (*.vme)"
        )
        if p:
            s.nimm([p])

    def nimm(s, L):
        """open the first of these files"""
        p = L[0]
        n = os.path.basename(p)
        e = os.path.splitext(p)[1].lower()
        if s.lauft or not s.darf_weg():
            return
        try:
            if e == ".vme":
                s.setze_song(vme.Song.lies(p), p)
            elif e == ".bin":
                s.setze_song(s.lies_mp8(p), None, True)
                s.hinweis(tr("verlust"))
            elif e in MUSIK or tracker.ist_modul(n):
                return s.importiere(p)
            else:
                return s.hinweis(tr("unbekannt", name=n))
        except (Fehler, OSError) as x:
            return s.hinweis(meldung(str(x)))
        s.merk.setValue("ordner", os.path.dirname(p))

    @staticmethod
    def lies_mp8(p):
        S = {}
        for q in glob.glob(os.path.join(glob.escape(os.path.dirname(p) or "."), "SAMPLE *.bin")):
            S[os.path.basename(q)[7:-4]] = arbeiter._lies(q)
        try:
            return vme.Song.aus_datei(arbeiter._lies(p), S)
        except Fehler:
            raise
        except Exception:  # not a song
            raise Fehler("Keine Song-Datei der Version 3") from None

    def importiere(s, p):
        """settings of the import, then the converter in a process of its own"""
        d = QDialog(s, windowTitle=tr("titel"))
        f = QFormLayout(d)
        f.addRow(QLabel(tr("imp_titel", name=os.path.basename(p)), styleSheet="font-weight:600;"))
        modul = tracker.ist_modul(os.path.basename(p))

        def wahl(k, L, standard=0):
            c = QComboBox()
            for t, x in L:
                c.addItem(t, x)
            c.setCurrentIndex(standard)
            f.addRow(tr(k), c)
            return c

        ziel = wahl("f_ziel", [("48K", "48"), ("64K", "64"), ("128K", "128")], int(s.merk.value("ziel", 1)))
        ziel.setToolTip(tr("t_ziel_e"))
        karten = wahl("f_karten", [(f"{n} × ALF MC16", str(n)) for n in (1, 2, 3)], int(s.merk.value("karten", 2)))
        klang = wahl("f_klang", [(tr("k_samples"), []), (tr("k_toene"), ["--ohne-samples"])])
        von, bis = Zeitfeld(), Zeitfeld()
        bis.setSpecialValueText(tr("ende"))
        z = QHBoxLayout()
        z.addWidget(von)
        z.addWidget(QLabel(tr("bis")))
        z.addWidget(bis)
        f.addRow(tr("f_teil"), z)
        mehr = []
        if modul:
            mehr.append(wahl("f_fuelle", [(tr("fu_"), []), (tr("fu_voller"), ["--voller"]), (tr("fu_einfach"), ["--einfach"])]))
            mehr.append(wahl("f_huelle", [(tr("hu_" + k), ["--huelle", k]) for k in ("auto", "sample", "adsr")]))
        b = QDialogButtonBox()
        b.addButton(tr("imp_ok"), QDialogButtonBox.ButtonRole.AcceptRole).clicked.connect(d.accept)
        b.addButton(tr("abbrechen"), QDialogButtonBox.ButtonRole.RejectRole).clicked.connect(d.reject)
        f.addRow(b)
        if not d.exec():
            return
        s.merk.setValue("ziel", ziel.currentIndex())
        s.merk.setValue("karten", karten.currentIndex())
        s.merk.setValue("ordner", os.path.dirname(p))
        a = [p, "--ziel", ziel.currentData(), "--karten", karten.currentData(), *klang.currentData(), *(x for w in mehr for x in w.currentData())]
        a += ["--von", f"{von.value():.1f}"] if von.value() else []
        a += ["--bis", f"{bis.value():.1f}"] if bis.value() else []
        aus = os.path.join(s.tmp.name, "import.vme")
        s.arbeite(["vme", aus, *a], tr("laedt", name=os.path.basename(p)), lambda _: s.setze_song(vme.Song.lies(aus), None, True))

    def arbeite(s, a, text, fertig):
        """run a command of arbeiter.py; fertig(log) if there was no error"""
        s.halte_an()
        s.stoppe_speicher()
        s.melde(text)
        s.centralWidget().setEnabled(False)

        def ende(ok, log):
            s.lauft = None
            s.centralWidget().setEnabled(True)
            s.melde(tr("bereit"))
            f = next((z[8:] for z in log.splitlines() if z.startswith("Fehler: ")), None if ok else log[-300:] or tr("e_unklar"))
            if f:
                s.hinweis(meldung(f))
            else:
                try:
                    fertig(log)
                except (Fehler, OSError, StopIteration, ValueError) as x:
                    s.hinweis(meldung(str(x)))
            s.warte.start()

        s.lauft = starte(s, a, ende)

    def sichere(s):
        s.nimm_felder()
        return s.schreibe(s.pfad) if s.pfad else s.sichere_als()

    def sichere_als(s):
        if not s.song:
            return False
        s.nimm_felder()
        v = s.pfad or os.path.join(s.ordner("vmeordner"), vme.mw.dateiname(s.song.titel) + ".VME")
        p, _ = QFileDialog.getSaveFileName(s, tr("sichern_als"), v, "VMM Editor (*.VME *.vme)")
        if not p:
            return False
        s.merk.setValue("vmeordner", os.path.dirname(p))
        return s.schreibe(p if p.lower().endswith(".vme") else p + ".VME")

    def schreibe(s, p):
        try:
            s.song.sichere(p)
        except OSError as x:
            s.hinweis(str(x))
            return False
        s.pfad, s.gesichert = p, s.stand
        s.zeige()
        s.melde(tr("gesichert", pfad=p))
        return True

    def exportiere(s):
        if not s.song or s.lauft:
            return
        s.nimm_felder()
        d = QDialog(s, windowTitle=tr("titel"))
        l = QVBoxLayout(d)
        l.addWidget(QLabel(tr("exp_titel"), styleSheet="font-weight:600;"))
        l.addWidget(QLabel(tr("exp_fuer")))
        Z = {}
        for z in SYSTEME:
            Z[z] = QCheckBox(s.speicher[z].text(), checked=z == s.song.system)
            l.addWidget(Z[z])
        g = QButtonGroup(d)
        c, e = QRadioButton(tr("exp_c"), checked=True), QRadioButton(tr("exp_s"))
        for w in (c, e):
            g.addButton(w)
            l.addWidget(w)
        b = QDialogButtonBox()
        ok = b.addButton(tr("exportieren"), QDialogButtonBox.ButtonRole.AcceptRole)
        ok.clicked.connect(d.accept)
        b.addButton(tr("abbrechen"), QDialogButtonBox.ButtonRole.RejectRole).clicked.connect(d.reject)
        for w in Z.values():
            w.toggled.connect(lambda _: ok.setEnabled(any(x.isChecked() for x in Z.values())))
        l.addWidget(b)
        if not d.exec():
            return
        o = QFileDialog.getExistingDirectory(s, tr("exportieren"), s.ordner("export"))
        if o:
            s.merk.setValue("export", o)
            s.exportiere_nach(o, [z for z, w in Z.items() if w.isChecked()], c.isChecked())

    def exportiere_nach(s, o, systeme, packen):
        aus = os.path.join(s.tmp.name, "export.vme")
        s.song.sichere(aus)

        def fertig(log):
            N, R = json.loads(next(z for z in log.splitlines() if z.startswith("EXPORT "))[7:])
            L = [tr("exp_kurz", z=r["system"], t=zeit(r["ende"])) for r in R if r["gekuerzt"]] + [tr("exp_spart", z=r["system"]) for r in R if r["gespart"]]
            s.hinweis(tr("exportiert", pfad=o), "\n".join([tr("exp_fertig"), *(os.path.basename(n) for n in N), *([""] + L if L else [])]))

        s.arbeite(["export", aus, o, ",".join(map(str, systeme)), "1" if packen else "0"], tr("exp_laeuft"), fertig)

    # ---------------- memory ----------------
    def stoppe_speicher(s):
        s.warte.stop()
        p = getattr(s, "rechner", None)
        if p:
            p.verworfen = True
            p.kill()
            p.waitForFinished(2000)
        s.rechner = None

    def rechne_speicher(s, offen=None):
        """one computer after the other, the one of the import first"""
        if s.lauft:
            return
        if offen is None:
            s.stoppe_speicher()
            if not s.song:
                return
            s.passt = {}
            s.song.sichere(os.path.join(s.tmp.name, "passt.vme"))
            offen = sorted(SYSTEME, key=lambda z: z != s.song.system)
        s.zeige_speicher()
        if not offen:
            return
        z, aus = offen[0], os.path.join(s.tmp.name, "passt.json")

        def fertig(ok, log):
            s.rechner = None
            try:
                with open(aus) as f:
                    s.passt[z] = json.load(f)
                os.remove(aus)
            except (OSError, ValueError):
                s.passt[z] = None
            s.rechne_speicher(offen[1:])

        s.rechner = starte(s, ["passt", os.path.join(s.tmp.name, "passt.vme"), str(z), aus], fertig)

    def zeige_speicher(s):
        for z, l in s.speicher.items():
            l.setVisible(s.song is not None)
            r = s.passt.get(z)
            l.setToolTip("")
            l.setStyleSheet("")
            if z not in s.passt:
                l.setText(tr("sp_rechnet", z=z))
            elif r is None:
                l.setText("⚠︎ " + tr("sp_nicht", z=z))
            else:
                l.setText("⚠︎ " + tr("sp_kurz", z=z, t=zeit(r["ende"])) if r["gekuerzt"] else ("⚠︎ " if r["gespart"] else "✓ ") + tr("sp_passt", z=z, seiten=r["seiten"], alle=r["alle"]))
                l.setToolTip(tr("t_passt", seiten=r["seiten"], alle=r["alle"], samples=r["samples"], raster=round(r["raster"] * 1000)) + ("\n" + tr("t_gespart") if r["gespart"] else ""))

    # ---------------- sound ----------------
    def halte_an(s):
        s.lauf.stop()
        s.spieler.stopp()

    def still(s):
        S = s.spuren
        return frozenset((a, n) for a, L in (("v", s.song.stereo), ("k", s.song.spuren)) for n in range(len(L)) if S.still(a, n))

    def spiele(s, weiter=False):
        """from the cursor; a second call stops, unless weiter"""
        if not s.song or s.lauft:
            return
        if s.spieler.p and not weiter:
            return s.halte_an()
        k = (s.stand, s.still())
        if not s.klang or s.klang[0] != k:
            s.melde(tr("vorbereiten", titel=s.song.titel))
            s.spieler.text.repaint()
            p = os.path.join(s.tmp.name, "klang.wav")
            s.spieler.stopp()
            s.song.hoere(p, k[1])
            s.klang = (k, p)
        t = s.spuren.wo if s.spuren.wo < s.song.ende - 100000 else 0
        s.spieler.spiele(s.klang[1], s.song.titel, t / 1e6)
        s.lauf.start()

    def folge(s):
        t = s.spieler.stelle()
        if t is None:
            return s.lauf.stop()
        s.spuren.setze_zeiger(round(t * 1e6), True)

    def von_vorn(s):
        s.spuren.setze_zeiger(0, True)
        if s.spieler.p:
            s.spiele(True)

    def hoere_note(s):
        W = sorted(s.spuren.wahl, key=lambda x: x.t)
        if W and not s.lauft:
            s.halte_an()
            p = os.path.join(s.tmp.name, "note.wav")
            n = W[0]
            s.song.hoere_note(n.kopie(d=s.dauer(n)) if isinstance(n, Note) else n, p)
            s.spieler.spiele(p, vme.tonname(n.hauptton(), texte.sprache) if isinstance(n, Note) else n.n)

    # ---------------- selection ----------------
    def noten(s):
        return [x for x in s.spuren.wahl if isinstance(x, Note)]

    def schlaege(s):
        return [x for x in s.spuren.wahl if isinstance(x, Schlag)]

    def dauer(s, n):
        """audible length: a note ends at the latest where the next one starts"""
        return next((e - n.t for x, e in s.spuren.V[n.v] if x is n), n.d)

    def waehle_aus(s, W):
        s.spuren.wahl = set(W)
        s.spuren.viewport().update()
        s.zeige_wahl()

    def waehle_gleiche(s):
        Q, N = {n.q for n in s.noten()}, {x.n for x in s.schlaege()}
        s.waehle_aus([n for n in s.song.noten if n.q in Q] + [x for x in s.song.schlaege if x.n in N])

    def zeige_wahl(s):
        """fill the fields on the right side"""
        s.zeigt = True
        N, K = s.noten(), s.schlaege()
        song = s.song
        s.seite.setVisible(song is not None)
        if not song:
            s.l_kopf.clear()
        elif not N and not K:
            s.l_kopf.setText(tr("k_song"))
            s.seite.setCurrentIndex(0)
            s.f_titel.setText(song.titel)
            t = "\n".join(song.text)
            if s.f_text.toPlainText() != t:
                s.f_text.setPlainText(t)
            s.l_song.setText(" · ".join([zeit(song.ende / 1e6), tr("karten_n", n=song.karten), tr("k_noten", n=len(song.noten)), tr("k_schlaege", n=len(song.schlaege))]))
            s.l_info.setText("\n".join([tr("info_import"), *("• " + meldung(x) for x in song.info)]) if song.info else "")
        elif N and K:
            s.l_kopf.setText(tr("k_gemischt", n=len(N) + len(K)))
            s.seite.setCurrentIndex(3)
        elif N:
            n = min(N, key=lambda n: n.t)
            d = s.dauer(n)
            s.l_kopf.setText(tr("k_note") if len(N) == 1 else tr("k_noten", n=len(N)))
            s.seite.setCurrentIndex(1)
            T = {vme.tonname(x.hauptton(), texte.sprache) for x in N}
            s.f_ton.setText(T.pop() if len(T) == 1 else "")
            s.gleit.setVisible(any(len(x.ton) > 1 for x in N))
            s.l_gleit.setText(tr("gleitet", n=max(len(x.ton) for x in N)))
            s.f_start.setValue(n.t / 1e6)
            s.f_dauer.setValue(d / 1e6)
            Q = {x.q for x in N}
            s.l_quelle.setText(" / ".join(f"{q} {texte_quelle(song.quellen.get(q, ''))}".strip() for q in sorted(Q, key=str)[:4]) + (" …" if len(Q) > 4 else ""))
            s.kurve.setze(vme.ecken(n.laut, d), d, s.spuren.farbe.get(n.q) or QColor(FARBEN[0]))
        else:
            x = min(K, key=lambda x: x.t)
            s.l_kopf.setText(tr("k_schlag") if len(K) == 1 else tr("k_schlaege", n=len(K)))
            s.seite.setCurrentIndex(2)
            s.fuelle_samples(x.n if len({y.n for y in K}) == 1 else None)
            s.f_start2.setValue(x.t / 1e6)
        s.zeigt = False
        s.knoepfe()

    def fuelle_samples(s, name=None):
        s.f_sample.clear()
        s.f_sample.addItems(list(s.song.samples))
        eigene = [os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(arbeiter.WERKZEUGE, "Samples", "*.bin")))]
        eigene = [n for n in eigene if n not in s.song.samples]
        if eigene:
            s.f_sample.insertSeparator(s.f_sample.count())
            s.f_sample.addItems(eigene)
        s.f_sample.setCurrentIndex(s.f_sample.findText(name) if name else -1)

    def knoepfe(s):
        da, W = s.song is not None and not s.lauft, bool(s.spuren.wahl)
        for b in (s.b_export, s.b_vorn, s.b_spiel, s.b_klein, s.b_gross, s.b_ganz):
            b.setEnabled(da)
        s.b_sichern.setEnabled(da and s.geaendert)
        s.b_spiel.setText(tr("stopp" if s.spieler.p else "spielen"))
        z = dict(sichern=da and s.geaendert, sichern_als=da, exportieren=da, widerruf=bool(s.alt), wiederholen=bool(s.vor), einfuegen=da and bool(s.ablage))
        z |= {k: da and W for k in ("ausschneiden", "kopieren", "loeschen", "gleiche")} | {k: da for k in ("alles_waehlen", "stimme_dazu", "spur_dazu", "stimme_weg", "groesser", "kleiner", "ganz")}
        for k, an in z.items():
            s.aktionen[k].setEnabled(an)

    # ---------------- changes ----------------
    def ersetze(s, D, f=None):
        """D: old note or sample -> new one; f(song): further changes"""
        if not D:
            return

        def tu(x):
            if f:
                f(x)
            x.noten = [D.get(n, n) for n in x.noten]
            x.schlaege = [D.get(n, n) for n in x.schlaege]

        s.aendere(tu, [D.get(x, x) for x in s.spuren.wahl])

    def transponiere(s, n):
        def hoch(x):
            y = x.kopie()
            y.transponiere(n)
            return y

        s.ersetze({x: hoch(x) for x in s.noten()})

    def ton_gesetzt(s):
        if s.zeigt or not s.f_ton.isModified():
            return
        s.f_ton.setModified(False)
        n = vme.nummer_von(s.f_ton.text())
        if n is None:
            s.zeige_wahl()
            return s.hinweis(tr("ungueltig"))
        s.ersetze({x: x.kopie(ton=[[a, vme.teiler_von(vme.tonnummer(d) + n - round(vme.tonnummer(x.hauptton())))] for a, d in x.ton]) for x in s.noten()})

    def zeit_gesetzt(s, t):
        W = s.spuren.wahl
        if not s.zeigt and W:
            d = vme.us(t) - min(x.t for x in W)
            if d:
                s.ersetze({x: x.kopie(t=x.t + d) for x in W})

    def dauer_gesetzt(s, d):
        if not s.zeigt and s.noten():
            s.ersetze({x: x.kopie(d=max(vme.SCHRITT, vme.us(d))) for x in s.noten()})

    def bewege(s, dt, dv):
        N, K = s.noten(), s.schlaege()
        if dv and N and K:
            dv = 0
        grenze = lambda x, n: min(max(0, x + dv), n - 1)
        s.ersetze({**{n: n.kopie(t=n.t + dt, v=grenze(n.v, len(s.song.stereo))) for n in N}, **{x: x.kopie(t=x.t + dt, k=grenze(x.k, len(s.song.spuren))) for x in K}})

    def lauter(s, n):
        s.ersetze({x: x.kopie(laut=[[a, max(1, min(255, l + n)) if l else 0] for a, l in x.laut]) for x in s.noten()})

    def fuer_huelle(s):
        """the notes an envelope is meant for"""
        N = s.noten()
        i = s.f_gilt.currentIndex()
        Q, V = {n.q for n in N}, {n.v for n in N}
        return N if i == 0 else [n for n in s.song.noten if (n.q in Q if i == 1 else n.v in V)]

    @staticmethod
    def passe_an(P, d0, d):
        """corner points of a note of length d0 for one of length d: times from the start stay, a fade at the end stays there"""
        if d == d0:
            return P
        schluss = [x for x in P if x[0] >= d0]
        aus = P[-2:-1] if len(P) > 2 and P[-1][1] < 8 and P[-1][0] - P[-2][0] < 0.5 * d else []
        davor = [x for x in P if x not in schluss and x not in aus and x[0] < d]
        return sorted([*davor, *([max(1, x[0] - d0 + d), x[1]] for x in aus), *([d, x[1]] for x in schluss)] or [[0, P[0][1]]])

    def setze_huelle(s, f):
        """f(note, length) -> corner points"""
        D = {n: s.dauer(n) for n in s.fuer_huelle()}
        s.ersetze({n: n.kopie(d=d, laut=vme.stufen(f(n, d), d)) for n, d in D.items()})

    def klassisch(s):
        a = {k: w.value() for k, w in s.a.items()}
        s.setze_huelle(lambda n, d: vme.adsr(max(l for _, l in n.laut), d, a["a_an"] / 1000, a["a_ab"] / 1000, a["a_halten"] / 100, a["a_aus"] / 1000))

    def neue_note(s, art, n, t):
        """at time t; like the selected note, or the nearest one of the voice"""
        x = s.song
        if art == "k":
            name = next((y.n for y in s.schlaege()), None) or next((y.n for y in x.schlaege if y.k == n), None) or next(iter(x.samples), None)
            if name is None:
                name = "BASSDRUM"
            neu = Schlag(n, t, name)
            return s.aendere(lambda y: (s.nimm_sample(y, name), y.schlaege.append(neu)), [neu])
        V = s.noten() or sorted((y for y in x.noten if y.v == n), key=lambda y: abs(y.t - t))[:1] or x.noten[:1]
        d = s.dauer(V[0]) if V else 250000
        neu = V[0].kopie(v=n, t=t, d=d, w=5) if V else Note(n, t, d, [[0, vme.teiler_von(60)]], vme.stufen(vme.adsr(200, d), d))
        if V:  # one tone, no slide
            neu.ton = [[0, V[0].hauptton()]]
        s.aendere(lambda y: s.lege(y, neu), [neu])

    @staticmethod
    def lege(song, neu):
        """a note that starts where another one starts takes its place"""
        song.noten = [n for n in song.noten if not (n.v == neu.v and abs(n.t - neu.t) < 2000)] + [neu]

    def loesche(s):
        W = s.spuren.wahl
        if W and s.song:

            def tu(x):
                x.noten = [n for n in x.noten if n not in W]
                x.schlaege = [n for n in x.schlaege if n not in W]

            s.aendere(tu, [])

    def kopiere(s):
        W = sorted(s.spuren.wahl, key=lambda x: x.t)
        s.ablage = [x.kopie(d=s.dauer(x)) if isinstance(x, Note) else x.kopie() for x in W]
        s.knoepfe()

    def fuege_ein(s):
        """at the cursor"""
        if not s.ablage:
            return
        d = s.spuren.wo - s.ablage[0].t
        L = [x.kopie(t=x.t + d) for x in s.ablage]

        def tu(y):
            for x in L:
                if isinstance(x, Note) and x.v < len(y.stereo):
                    s.lege(y, x)
                elif isinstance(x, Schlag) and x.k < len(y.spuren):
                    s.nimm_sample(y, x.n)
                    y.schlaege.append(x)

        s.aendere(tu, L)

    @staticmethod
    def nimm_sample(song, name):
        """a supplied sample becomes one of the song"""
        if name not in song.samples:
            song.samples[name] = vme.mk.lib(name)

    def sample_gesetzt(s, _):
        n = s.f_sample.currentText()
        if n and s.schlaege():
            s.ersetze({x: x.kopie(n=n) for x in s.schlaege()}, lambda song: s.nimm_sample(song, n))

    def songfelder(s):
        if s.zeigt or not s.song:
            return
        t = vme.mk.sauber(s.f_titel.text())[:21] or s.song.titel
        T = [vme.mk.zeile(z)[:40] for z in s.f_text.toPlainText().split("\n")][:4]
        T = T if any(T) else []
        if (t, T) != (s.song.titel, s.song.text):
            s.aendere(lambda x: (setattr(x, "titel", t), setattr(x, "text", T)))

    def nimm_felder(s):
        """take over a field that still has the focus"""
        if s.song and s.seite.currentIndex() == 0:
            s.songfelder()

    # ---------------- lanes ----------------
    def kopf(s, k, art, n):
        S = s.spuren
        if k == "seite":
            L = "LMR" if s.song.karten == 3 else vme.mk.SEITEN[s.song.karten]
            f = s.song.stereo if art == "v" else s.song.spuren
            neu = L[(L.find(f[n]) + 1) % len(L)]
            return s.aendere(lambda x: (x.stereo if art == "v" else x.spuren).__setitem__(n, neu))
        M = S.stumm if k == "stumm" else S.solo
        M ^= {(art, n)}
        S.viewport().update()
        if s.spieler.p:
            s.spiele(True)

    def spur_dazu(s, art):
        x = s.song
        if len(x.stereo) + len(x.spuren) >= 3 * x.karten or art == "k" and len(x.spuren) >= x.karten:
            return s.hinweis(tr("voll_spuren", n=x.karten))
        L = "MLR" if x.karten == 3 else vme.mk.SEITEN[x.karten]
        f = x.stereo if art == "v" else x.spuren
        neu = min(L, key=f.count)
        s.aendere(lambda y: (y.stereo if art == "v" else y.spuren).append(neu))

    def spuren_weg(s):
        """remove lanes without content and renumber the others"""
        x = s.song
        V, K = (sorted({a for a in L}) for L in ((n.v for n in x.noten), (y.k for y in x.schlaege)))
        if len(V) == len(x.stereo) and len(K) == len(x.spuren):
            return

        def tu(y):
            y.stereo, y.spuren = [y.stereo[v] for v in V], [y.spuren[k] for k in K]
            y.noten = [n.kopie(v=V.index(n.v)) for n in y.noten]
            y.schlaege = [z.kopie(k=K.index(z.k)) for z in y.schlaege]

        s.spuren.stumm, s.spuren.solo = set(), set()
        s.aendere(tu, [])

    # ---------------- events ----------------
    def keyPressEvent(s, e):
        if not s.song or s.lauft:
            return super().keyPressEvent(e)
        k, um = e.key(), e.modifiers() & Qt.KeyboardModifier.ShiftModifier
        Q = Qt.Key
        if k == Q.Key_Space:
            s.spiele()
        elif k in (Q.Key_Delete, Q.Key_Backspace):
            s.loesche()
        elif k in (Q.Key_Up, Q.Key_Down) and s.noten():
            s.transponiere((12 if um else 1) * (1 if k == Q.Key_Up else -1))
        elif k in (Q.Key_Left, Q.Key_Right) and s.spuren.wahl:
            r = 1 if k == Q.Key_Right else -1
            t = min(x.t for x in s.spuren.wahl)
            R = s.song.raster
            if s.spuren.fang == "raster" and R and not um:  # next line of the grid
                z = next((x for x in (R if r > 0 else reversed(R)) if (x - t) * r > 2000), t)
            else:
                z = t + r * vme.SCHRITT
            s.bewege(max(-t, z - t), 0)
        elif k == Q.Key_Escape:
            s.waehle_aus([])
        else:
            super().keyPressEvent(e)

    def dragEnterEvent(s, e):
        s.feld.dragEnterEvent(e)

    def dropEvent(s, e):
        s.feld.dropEvent(e)

    def closeEvent(s, e):
        if not s.darf_weg():
            return e.ignore()
        s.halte_an()
        s.stoppe_speicher()
        if s.lauft:
            s.lauft.verworfen = True
            s.lauft.kill()
            s.lauft.waitForFinished(2000)
        s.tmp.cleanup()
        e.accept()


def texte_quelle(n):
    """name of an instrument; for MIDI it is the number of the program"""
    return tr("gm").split(",")[int(n) // 8] if n.isdigit() and int(n) < 128 else n


def main():
    app = anwendung("VMM Editor", VERSION, "editor.png")
    f = Fenster()
    f.show()
    P = [a for a in sys.argv[1:] if os.path.isfile(a)]
    if P:
        QTimer.singleShot(0, lambda: f.nimm(P))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
