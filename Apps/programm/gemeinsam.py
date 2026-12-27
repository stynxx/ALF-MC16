# (2026) VMM - Vintage Micro Music
"""Parts of the window that VMM Disk Studio (main.py) and VMM Editor (editor.py) share"""
import os
import re
import shutil
import sys
import tempfile
import wave

from PySide6.QtCore import QElapsedTimer, QProcess, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFontDatabase, QFontMetrics, QIcon, QPainter, QValidator
from PySide6.QtWidgets import (
    QApplication, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QPushButton, QSizePolicy, QStackedLayout, QWidget,
)

import arbeiter
from texte import tr

HIER = os.path.dirname(os.path.abspath(__file__))


def zeit(s):
    return f"{int(s + 0.5) // 60}:{int(s + 0.5) % 60:02d}"


def frage(eltern, text, knoepfe, zusatz="", haken=None):
    """Question with our own button texts; returns the number of the button. The last button means 'cancel'.
    haken: a tick box below the text; afterwards haken.an tells its state, because Qt deletes the box with the window"""
    m = QMessageBox(eltern)
    m.setIcon(QMessageBox.Icon.Question if len(knoepfe) > 1 else QMessageBox.Icon.Information)
    m.setWindowTitle(tr("titel"))
    m.setText(text)
    if zusatz:
        m.setInformativeText(zusatz)
    if haken:
        m.setCheckBox(haken)
    R = QMessageBox.ButtonRole
    B = [m.addButton(k, R.AcceptRole if i == 0 else R.RejectRole if i == len(knoepfe) - 1 else R.DestructiveRole)
         for i, k in enumerate(knoepfe)]
    m.setDefaultButton(B[0])
    m.setEscapeButton(B[-1])
    m.exec()
    if haken:
        haken.an = haken.isChecked()
    return B.index(m.clickedButton()) if m.clickedButton() in B else len(B) - 1


class Zeile(QLabel):
    """One line of any length: it is shortened to the space there is and never makes the window wider"""

    def setText(s, t):
        super().setText(t)
        s.setToolTip(t)

    def minimumSizeHint(s):
        return QSize(0, super().minimumSizeHint().height())

    def paintEvent(s, _):
        p = QPainter(s)
        p.setPen(s.palette().color(s.foregroundRole()))
        r = s.contentsRect()
        p.drawText(r, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, s.fontMetrics().elidedText(s.text(), Qt.TextElideMode.ElideMiddle, r.width()))


class Textfeld(QPlainTextEdit):
    """Four lines of 40 characters; reports a change when the user leaves the field"""

    fertig = Signal()

    def __init__(s):
        super().__init__(lineWrapMode=QPlainTextEdit.LineWrapMode.NoWrap, tabChangesFocus=True)
        s.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        s.setFixedHeight(4 * QFontMetrics(s.font()).lineSpacing() + 14)
        s.textChanged.connect(s.begrenze)

    def begrenze(s):
        t = s.toPlainText()
        n = "\n".join(z[:40] for z in t.split("\n")[:4])
        if n != t:
            c = s.textCursor().position()
            s.setPlainText(n)
            k = s.textCursor()
            k.setPosition(min(c, len(n)))
            s.setTextCursor(k)

    def focusOutEvent(s, e):
        super().focusOutEvent(e)
        s.fertig.emit()


def selbst(*a):
    """Program and arguments that run a command of arbeiter.py in a process of its own"""
    return sys.executable, [*([] if getattr(sys, "frozen", False) else [os.path.join(HIER, "arbeiter.py")]), "--worker", *a]


def starte(eltern, argumente, fertig):
    """Start the converter process; fertig(ok, log) is called at the end"""
    p = QProcess(eltern)
    fd, log = tempfile.mkstemp(".log")
    os.close(fd)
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
    p.start(*selbst(argumente[0], log, *argumente[1:]))
    return p


class Balken(QWidget):
    """Position in the piece; a click plays from there. The part to be converted is darker."""

    geklickt = Signal(float)

    def __init__(s):
        super().__init__(minimumWidth=200)
        s.setFixedHeight(16)
        s.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        s.setCursor(Qt.CursorShape.PointingHandCursor)
        s.wo, s.teil = 0.0, (0.0, 1.0)

    def setze(s, wo, teil):
        s.wo, s.teil = wo, teil
        s.update()

    def paintEvent(s, _):
        p = QPainter(s)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        f = s.palette()
        w, h = s.width(), s.height()
        p.setBrush(f.midlight())
        p.drawRoundedRect(QRectF(0, 4, w, h - 8), 4, 4)
        p.setBrush(f.mid())
        p.drawRoundedRect(QRectF(w * s.teil[0], 4, max(2, w * (s.teil[1] - s.teil[0])), h - 8), 4, 4)
        p.setBrush(f.highlight())
        p.drawRoundedRect(QRectF(min(w - 4, w * s.wo), 0, 4, h), 2, 2)

    def mousePressEvent(s, e):
        s.geklickt.emit(min(1, max(0, e.position().x() / s.width())))


class Spieler(QWidget):
    """Bar at the bottom: plays a WAV file with the player program of the system"""

    wechsel = Signal()  # started or stopped

    def __init__(s, melde):
        super().__init__()
        s.melde = melde
        s.p = None
        s.wav = None
        s.titel = ""
        s.stueck = None  # the piece that is played, and where its WAV starts in the original
        s.versatz = 0.0
        s.lang = 0
        s.ab = 0.0
        s.uhr = QElapsedTimer()
        s.takt = QTimer(s, interval=100)
        s.takt.timeout.connect(s.zeige)
        s.text = Zeile()
        s.balken = Balken()
        s.balken.geklickt.connect(lambda x: s.spiele(s.wav, s.titel, x * s.lang, s.stueck, s.versatz) if s.wav else None)
        s.zeit = QLabel()
        s.halt = QPushButton()
        s.halt.clicked.connect(s.stopp)
        l = QHBoxLayout(s)
        l.setContentsMargins(0, 0, 0, 0)
        l.addWidget(s.text, 2)
        l.addWidget(s.balken, 3)
        l.addWidget(s.zeit)
        l.addWidget(s.halt)
        s.schnitt = tempfile.TemporaryDirectory(prefix="mc16-")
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
            return selbst("ton", os.devnull, wav)
        return None

    def spiele(s, wav, titel, ab=0.0, stueck=None, versatz=0.0):
        """play from second ab"""
        s.stopp()
        with wave.open(wav) as w:
            s.lang = w.getnframes() / w.getframerate()
            q = wav
            if ab > 0.05:  # the system program always starts at the beginning
                q = os.path.join(s.schnitt.name, "ab.wav")
                w.setpos(min(w.getnframes() - 1, int(ab * w.getframerate())))
                with wave.open(q, "w") as z:
                    z.setparams(w.getparams())
                    z.writeframes(w.readframes(w.getnframes()))
        q = s.programm(q)
        if not q:
            s.melde(tr("kein_ton"))
            return
        s.wav, s.titel, s.ab, s.stueck, s.versatz = wav, titel, ab, stueck, versatz
        s.p = p = QProcess(s)
        p.finished.connect(lambda *_: s.stopp() if s.p is p else None)
        p.start(*q)
        s.uhr.start()
        s.balken.setVisible(True)
        s.halt.setEnabled(True)
        s.takt.start()
        s.zeige()
        s.melde(tr("spielt", titel=titel))
        s.wechsel.emit()

    def stelle(s):
        """seconds in the original file, None = nothing is played"""
        return min(s.ab + s.uhr.elapsed() / 1000, s.lang) + s.versatz if s.p else None

    def zeige(s):
        t = min(s.ab + s.uhr.elapsed() / 1000, s.lang)
        l = max(s.lang, 0.01)
        x = s.stueck
        s.balken.setze(t / l, (min(1, x.von / l), min(1, (x.bis or l) / l)) if x and not s.versatz and s.wav == x.original else (0, 1))
        s.zeit.setText(f"{zeit(t)} / {zeit(s.lang)}")

    def stopp(s):
        p, s.p = s.p, None
        if p:
            p.kill()
            p.waitForFinished(1000)
            p.deleteLater()
            s.melde(tr("bereit"))
        s.ruhe()
        s.wechsel.emit()


class Zeitfeld(QDoubleSpinBox):
    """Time in the piece as minutes:seconds"""

    def __init__(s):
        super().__init__(maximum=3600, singleStep=1, decimals=1, keyboardTracking=False)

    def textFromValue(s, v):
        z = round(v * 10)
        return f"{z // 600}:{z // 10 % 60:02d}" + (f".{z % 10}" if z % 10 else "")

    def valueFromText(s, t):
        try:
            m, _, x = t.strip().replace(",", ".").rpartition(":")
            return 60 * float(m or 0) + float(x or 0)
        except ValueError:
            return 0.0

    def validate(s, t, i):
        ok = re.fullmatch(r"[0-9:.,]*", t) or t == s.specialValueText()
        return (QValidator.State.Acceptable if ok else QValidator.State.Invalid), t, i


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


def anwendung(name, version, bild="symbol.png"):
    """The Qt application of a program"""
    app = QApplication(sys.argv)
    app.setApplicationName(name)
    app.setApplicationVersion(version)
    if sys.platform != "darwin":
        app.setStyle("Fusion")
        app.setWindowIcon(QIcon(os.path.join(arbeiter.WERKZEUGE if getattr(sys, "frozen", False) else HIER, bild)))
    return app
