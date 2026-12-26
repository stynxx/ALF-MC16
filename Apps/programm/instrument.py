# (2026) VMM - Vintage Micro Music
"""Window of the VMM Editor for one instrument: name, colour, envelope, and the sample it plays"""
from PySide6.QtWidgets import QColorDialog, QComboBox, QDialog, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout

import vme
from spuren import Kurve, farbe
from texte import tr

ZEITEN = (0.25, 0.5, 1, 2, 4, 8)  # seconds shown for tones


class InstrumentFenster(QDialog):
    """Stays open beside the main window. editor: Fenster of editor.py, which makes the changes"""

    def __init__(s, editor):
        super().__init__(editor)
        s.e, s.q, s.zeigt = editor, None, False
        s.fest = False  # has the user chosen the time shown?
        s.schilder = []
        T = lambda w, k: (s.schilder.append((w, k)), w)[1]

        def K(k, f):
            b = T(QPushButton(autoDefault=False), k)
            b.clicked.connect(lambda: f())
            return b

        l = QVBoxLayout(s)
        z = QHBoxLayout()
        s.b_farbe = QPushButton(autoDefault=False, fixedWidth=34)
        s.b_farbe.clicked.connect(s.waehle_farbe)
        s.f_name = QLineEdit(maxLength=40)
        s.f_name.editingFinished.connect(lambda: s.setze(n=s.f_name.text().strip() or s.instr().n) if s.instr() and s.f_name.text() != s.instr().n else None)
        s.b_hoer = K("note_hoeren", s.hoere)
        z.addWidget(s.b_farbe)
        z.addWidget(s.f_name, 1)
        z.addWidget(s.b_hoer)
        l.addLayout(z)
        z = QHBoxLayout()
        s.l_sample, s.f_sample = T(QLabel(), "f_sample"), QComboBox(minimumContentsLength=16)
        s.f_sample.activated.connect(s.sample_gesetzt)
        s.l_art = QLabel(wordWrap=True, enabled=False)
        z.addWidget(s.l_sample)
        z.addWidget(s.f_sample)
        z.addWidget(s.l_art, 1)
        l.addLayout(z)
        s.kurve = Kurve()
        s.kurve.geaendert.connect(lambda P: s.setze(h=[list(x) for x in P], eigen=True))
        l.addWidget(s.kurve, 1)
        z = QHBoxLayout()
        s.l_zeit, s.f_zeit = T(QLabel(), "i_zeit"), QComboBox()
        s.f_zeit.addItems([f"{x:g} s" for x in ZEITEN])
        s.f_zeit.activated.connect(lambda _: (setattr(s, "fest", True), s.zeige()))
        s.f_aus = QSpinBox(maximum=4000, singleStep=10, suffix=" ms", keyboardTracking=False)
        s.f_aus.valueChanged.connect(lambda x: None if s.zeigt else s.setze(aus=x * 1000, eigen=True))
        for w in (s.l_zeit, s.f_zeit, 20, T(QLabel(), "i_aus"), s.f_aus):
            z.addSpacing(w) if isinstance(w, int) else z.addWidget(w)
        z.addStretch()
        s.b_orig = K("i_original", s.original)
        s.b_glatt = K("i_flach", lambda: s.setze(h=[[0, vme.VOLL]], aus=0, eigen=True))
        z.addWidget(s.b_glatt)
        z.addWidget(s.b_orig)
        l.addLayout(z)
        s.k_adsr = QGroupBox()
        g = QHBoxLayout(s.k_adsr)
        s.a = {}
        for k, wert, hoch in (("a_an", 0, 1000), ("a_ab", 90, 4000), ("a_halten", 60, 100), ("a_aus", 40, 4000)):
            g.addWidget(T(QLabel(), k))
            s.a[k] = QSpinBox(maximum=hoch, value=wert, singleStep=10)
            g.addWidget(s.a[k])
        g.addStretch()
        g.addWidget(K("setzen", s.klassisch))
        l.addWidget(s.k_adsr)
        s.l_hilfe = T(QLabel(wordWrap=True, enabled=False), "t_huelle_e")
        l.addWidget(s.l_hilfe)
        s.resize(720, 520)

    def instr(s):
        return s.e.song.instr.get(s.q) if s.e.song else None

    def setze(s, **neu):
        if s.instr():
            s.e.aendere_instrument(s.q, **neu)

    def oeffne(s, q):
        s.fest = s.fest and q == s.q
        s.q = q
        s.zeige()
        s.show()
        s.raise_()
        s.activateWindow()

    def zeige(s):
        """the instrument or the language has changed"""
        i = s.instr()
        if not i:
            return s.hide()
        s.zeigt = True
        for w, k in s.schilder:
            w.setText(tr(k))
        s.setWindowTitle(tr("instrument") + ": " + i.n)
        s.k_adsr.setTitle(tr("adsr"))
        if not s.f_name.hasFocus() or s.f_name.text().strip() == "":
            s.f_name.setText(i.n)
        c = farbe(i)
        s.b_farbe.setStyleSheet(f"background:{c.name()};border:1px solid palette(mid);border-radius:4px;min-height:20px;")
        zahl = s.e.anzahl().get(s.q, 0)
        welle = ()
        for w in (s.l_sample, s.f_sample):
            w.setVisible(i.s is not None)
        for w in (s.l_zeit, s.f_zeit):
            w.setVisible(i.s is None)
        s.b_orig.setVisible(i.orig is not None)
        s.b_orig.setEnabled(i.eigen)
        if i.s is None:
            s.l_art.setText(tr("i_noten", n=zahl) + ("  ·  " + tr("i_importiert") if not i.eigen else "") + ("  ·  " + tr("i_zusatz") if i.x else ""))
            if not s.fest:
                lang = max(i.h[-1][0] * 1.25, 250000)
                s.f_zeit.setCurrentIndex(next((j for j, x in enumerate(ZEITEN) if x * 1e6 >= lang), len(ZEITEN) - 1))
            d = round(ZEITEN[s.f_zeit.currentIndex()] * 1e6)
        else:
            X = vme.pegelwerte(s.e.song.samples[i.s])
            d = vme.us(len(X) / vme.RATE)
            n = max(1, len(X) // 400)
            form = lambda X: [(min(X[a : a + n]) / vme.PEGEL[255], max(X[a : a + n]) / vme.PEGEL[255]) for a in range(0, len(X), n)]
            gebacken = vme.pegelwerte(s.e.song.klangdatei(s.q))
            welle = (form(X), form(gebacken)) if len(gebacken) != len(X) or gebacken != X else ((), form(X))
            welle = welle if welle[0] else (welle[1], welle[1])
            s.e.fuelle_samples(s.f_sample, i.s)
            s.l_art.setText(tr("i_schlaege", n=zahl) + "  ·  " + tr("i_laenge", ms=d // 1000, seiten=-(-len(gebacken) // 256)))
        s.kurve.setze(i.h, d, i.aus, c, welle)
        s.f_aus.setValue(i.aus // 1000)
        s.zeigt = False

    def waehle_farbe(s):
        c = QColorDialog.getColor(farbe(s.instr()), s, tr("instrument"))
        if c.isValid():
            s.setze(f=c.name())

    def sample_gesetzt(s, _):
        n = s.f_sample.currentText()
        if n and s.instr() and n != s.instr().s:
            s.setze(s=n)

    def klassisch(s):
        a = {k: w.value() for k, w in s.a.items()}
        s.setze(h=vme.adsr(a["a_an"] / 1000, a["a_ab"] / 1000, a["a_halten"] / 100), aus=a["a_aus"] * 1000, eigen=True)

    def original(s):
        h, aus = s.instr().orig
        s.setze(h=h, aus=aus, eigen=False)

    def hoere(s):
        s.e.hoere_instrument(s.q)
