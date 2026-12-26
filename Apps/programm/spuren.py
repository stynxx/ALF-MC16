# (2026) VMM - Vintage Micro Music
"""Track view of the VMM Editor: every voice is a horizontal lane, notes are bars with name and envelope, below them the sample
tracks. The view changes nothing by itself: it reports what the user wants, and editor.py does it."""
import re
from bisect import bisect_left, bisect_right

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QAbstractScrollArea, QToolTip

import texte
import vme
from texte import tr

KOPF, LINEAL, STIMME, SPUR, KENN = 142, 24, 58, 32, 46  # width of the lane heads, heights of ruler, voice, sample track and volume curve
FARBEN = ("#3b82c4", "#c4713b", "#3f9a5c", "#a855a8", "#b8963a", "#3a9a9a", "#c2556b", "#6d6bc9", "#7f8b3f", "#8a6d5a")
RAND = 6  # pixels at the end of a bar that change its length


def zeittext(t):
    z = max(0, t) / 1e6
    return f"{int(z) // 60}:{int(z) % 60:02d}"


def farbe(i):
    """Colour of an instrument"""
    return QColor(i.f if isinstance(i.f, str) else FARBEN[i.f % len(FARBEN)])


def prozent(k):
    return f"{100 * k / vme.VOLL:.0f} %"


class Spuren(QAbstractScrollArea):
    gewaehlt = Signal()  # the selection has changed
    zeiger = Signal(int)  # the user has set the cursor
    bewegt = Signal(int, int)  # move the selection by microseconds and lanes
    laenge = Signal(int)  # make the selected notes longer by microseconds
    neu = Signal(str, int, int)  # new note: "v" or "k", number of the lane, time
    kopf = Signal(str, str, int)  # click in a lane head: "stumm", "solo" or "seite"
    kennlinie = Signal(int, list)  # new points of the volume curve of a voice
    doppelt = Signal()  # double click on a note: hear it

    def __init__(s):
        super().__init__()
        s.bild = None  # the drawn content
        s.song = None
        s.wahl = set()
        s.massstab = 60.0  # pixels per second
        s.fang = "raster"
        s.wo = 0  # cursor in microseconds
        s.stumm, s.solo = set(), set()
        s.kenn = True  # show the volume curves
        s.griff = None  # point of a volume curve that is moved: [voice, points, number, y]
        s.verlaeufe = {}  # note -> (what it depends on, volume steps)
        s.voll = 1.0  # amplitude that fills the height of a voice
        s.V, s.K = [], []
        s.zug = None  # what the mouse does: [kind, start x, start lane, change in time, change in lanes, moved?]
        s.setMinimumSize(500, 260)
        s.setMouseTracking(True)
        s.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        s.viewport().setMouseTracking(True)
        s.klein = QFont(s.font())
        s.klein.setPointSizeF(max(8.0, s.font().pointSizeF() * 0.85))

    # ---- content ----
    def setze(s, song):
        s.song = song
        if song:
            s.V = song.stimmen()
            s.voll = max([vme.AMP[n.l] for n in song.noten] or [1]) * 1.05
            s.VT = [[n.t for n, _ in N] for N in s.V]
            s.K = [sorted((x for x in song.schlaege if x.k == k), key=lambda x: x.t) for k in range(len(song.spuren))]
            s.KT = [[x.t for x in L] for L in s.K]
        s.leisten()
        s.male_neu()

    def spuren(s):
        """[(kind, number, y, height)] of all lanes; the volume curve is below each voice"""
        kenn = KENN if s.kenn else 0
        y, L = LINEAL, []
        if s.song:
            for v in range(len(s.song.stereo)):
                L.append(("v", v, y, STIMME))
                y += STIMME + kenn
            y += 6
            for k in range(len(s.song.spuren)):
                L.append(("k", k, y, SPUR))
                y += SPUR
        return L

    def unten(s, L):
        return L[-1][2] + L[-1][3] + (KENN if s.kenn and L[-1][0] == "v" else 0) if L else LINEAL

    def x(s, t):
        return KOPF + t * s.massstab / 1e6 - s.horizontalScrollBar().value()

    def t(s, x):
        return round((x - KOPF + s.horizontalScrollBar().value()) * 1e6 / s.massstab)

    def leisten(s):
        w, h = s.viewport().width() - KOPF, s.viewport().height()
        lang = int(s.song.ende * s.massstab / 1e6) + 60 if s.song else 0
        s.horizontalScrollBar().setRange(0, max(0, lang - w))
        s.horizontalScrollBar().setPageStep(max(1, w))
        s.horizontalScrollBar().setSingleStep(40)
        L = s.spuren()
        s.verticalScrollBar().setRange(0, max(0, s.unten(L) - h))
        s.verticalScrollBar().setPageStep(h)

    def resizeEvent(s, e):
        super().resizeEvent(e)
        s.leisten()

    def scrollContentsBy(s, dx, dy):
        s.male_neu()

    def zoome(s, faktor, x=None):
        x = s.viewport().width() / 2 if x is None else x
        t = s.t(x)
        s.massstab = min(3000.0, max(4.0, s.massstab * faktor))
        s.leisten()
        s.horizontalScrollBar().setValue(round(KOPF + t * s.massstab / 1e6 - x))
        s.male_neu()

    def ganz(s):
        if s.song:
            s.massstab = max(4.0, (s.viewport().width() - KOPF - 20) * 1e6 / s.song.ende)
            s.leisten()
            s.male_neu()

    def zeige_zeit(s, t):
        """scroll so that time t is visible"""
        x, w = s.x(t), s.viewport().width()
        if not KOPF <= x <= w - 30:
            s.horizontalScrollBar().setValue(round(t * s.massstab / 1e6 - (w - KOPF) * 0.1))

    def setze_zeiger(s, t, folge=False):
        s.wo = max(0, min(t, s.song.ende if s.song else 0))
        if folge:
            s.zeige_zeit(s.wo)
        s.viewport().update()  # only the cursor has moved

    def fange(s, t):
        """time on the grid of the original"""
        R = s.song.raster
        if s.fang == "frei" or not R:
            return max(0, t)
        if s.fang == "takt":
            R = s.song.teile[0]
        i = bisect_left(R, t)
        return min(R[max(0, i - 1) : i + 1], key=lambda r: abs(r - t))

    def still(s, art, n):
        return (art, n) in s.stumm or bool(s.solo) and (art, n) not in s.solo

    # ---- drawing ----
    def male_neu(s):
        s.bild = None
        s.viewport().update()

    def changeEvent(s, e):  # colours of the system
        s.bild = None
        super().changeEvent(e)

    def paintEvent(s, _):
        """The picture without the cursor is kept, so that the cursor moves smoothly while the song plays"""
        if s.bild is None or s.bild.deviceIndependentSize().toSize() != s.viewport().size():
            d = s.viewport().devicePixelRatioF()
            s.bild = QPixmap(s.viewport().size() * d)
            s.bild.setDevicePixelRatio(d)
            s.male()
        p = QPainter(s.viewport())
        p.drawPixmap(0, 0, s.bild)
        x = s.x(s.wo)
        if s.song and x >= KOPF - 6:
            f = s.palette().highlight()
            L = s.spuren()
            unten = s.unten(L) - s.verticalScrollBar().value()
            p.setClipRect(QRectF(KOPF, 0, s.viewport().width(), s.viewport().height()))
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(f.color(), 2))
            p.drawLine(QPointF(x, 0), QPointF(x, unten))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(f)
            p.drawPolygon(QPolygonF([QPointF(x - 6, 0), QPointF(x + 6, 0), QPointF(x, 10)]))

    def male(s):
        p = QPainter(s.bild)
        f = s.palette()
        w, h = s.viewport().width(), s.viewport().height()
        p.fillRect(0, 0, w, h, f.base())
        if not s.song:
            return
        dy = s.verticalScrollBar().value()
        a, b = s.t(KOPF), s.t(w)
        linie = QColor(f.text().color())
        L = s.spuren()
        p.translate(0, -dy)
        for art, n, y, hoch in L:
            if n % 2 == 0:
                p.fillRect(QRectF(KOPF, y, w - KOPF, hoch), f.alternateBase())
        unten = s.unten(L)
        for R, stark, mind in ((s.song.raster, 22, 7), (s.song.teile[0], 70, 3)):  # fine grid and sections
            if len(R) < 2 or (R[-1] - R[0]) / (len(R) - 1) * s.massstab / 1e6 < mind:
                continue
            linie.setAlpha(stark)
            p.setPen(QPen(linie, 1))
            for t in R[bisect_left(R, a) : bisect_right(R, b)]:
                p.drawLine(QPointF(s.x(t), LINEAL), QPointF(s.x(t), unten))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipRect(QRectF(KOPF, 0, w - KOPF, unten + 200))
        for art, n, y, hoch in L:
            if y + hoch > dy and y < dy + h:
                (s.male_stimme if art == "v" else s.male_spur)(p, n, y, hoch, a, b)
            if s.kenn and art == "v":
                s.male_kennlinie(p, n, y + hoch)
        if s.zug and s.zug[0] == "rahmen":
            r = QRectF(s.zug[1], s.zug[2]).normalized()
            c = QColor(f.highlight().color())
            p.setPen(QPen(c, 1))
            c.setAlpha(50)
            p.fillRect(r, c)
            p.drawRect(r)
        p.setClipping(False)
        s.male_koepfe(p, L)
        p.resetTransform()
        s.male_lineal(p, w, a, b)

    def zugversatz(s):
        """(time, lanes, longer) by which the selection is drawn while the mouse moves it"""
        if s.zug and s.zug[0] == "bewege" and s.zug[5]:
            return s.zug[3], s.zug[4], 0
        return (0, 0, s.zug[3]) if s.zug and s.zug[0] == "laenge" and s.zug[5] else (0, 0, 0)

    def male_stimme(s, p, v, y, hoch, a, b):
        dt, dv, dl = s.zugversatz()
        still = s.still("v", v)
        i = max(0, bisect_right(s.VT[v], a) - 1)
        for n, e in s.V[v][i:]:
            if n.t > b:
                break
            if not (n in s.wahl and (dt or dv)):
                s.male_note(p, n, e + (dl if n in s.wahl else 0), 0, y, hoch, still)
        if dt or dv:
            for n, e in (x for N in s.V for x in N if x[0] in s.wahl and x[0].v + dv == v):
                s.male_note(p, n, e, dt, y, hoch, still)

    def verlauf(s, n, e):
        """volume steps of a note, calculated again only when something has changed"""
        k = (s.song.instr[n.q], s.song.kenn.get(n.v), e)
        alt = s.verlaeufe.get(n)
        if not alt or any(a is not b for a, b in zip(alt[0][:2], k)) or alt[0][2] != e:
            alt = s.verlaeufe[n] = (k, s.song.verlauf(n, e))
        return alt[1]

    def kenn_y(s, y, k):
        return y + 4 + (1 - k / vme.HOECHST) * (KENN - 8)

    def punkte(s, v):
        return s.griff[1] if s.griff and s.griff[0] == v else s.song.kenn.get(v) or []

    def male_kennlinie(s, p, v, y):
        f = s.palette()
        w = s.viewport().width()
        p.fillRect(QRectF(KOPF, y, w - KOPF, KENN), f.window())
        P = s.punkte(v)
        blau = f.highlight().color()
        Q = [QPointF(s.x(t), s.kenn_y(y, k)) for t, k in P or [[0, vme.VOLL]]]
        Q = [QPointF(KOPF, Q[0].y())] * (Q[0].x() > KOPF) + Q + [QPointF(max(w, Q[-1].x()), Q[-1].y())]
        blau.setAlpha(70 if P else 25)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(blau)
        u = s.kenn_y(y, 0)
        p.drawPolygon(QPolygonF([QPointF(Q[0].x(), u), *Q, QPointF(Q[-1].x(), u)]))
        c = QColor(f.text().color())
        c.setAlpha(70)
        p.setPen(QPen(c, 1, Qt.PenStyle.DotLine))
        p.drawLine(QPointF(KOPF, s.kenn_y(y, vme.VOLL)), QPointF(w, s.kenn_y(y, vme.VOLL)))
        blau.setAlpha(255 if P else 110)
        p.setPen(QPen(blau, 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline(QPolygonF(Q))
        p.setBrush(f.base())
        for t, k in P:
            p.drawEllipse(QPointF(s.x(t), s.kenn_y(y, k)), 4, 4)
        if s.griff and s.griff[0] == v:
            t, k = P[s.griff[2]]
            p.setPen(f.text().color())
            p.setFont(s.klein)
            p.drawText(QPointF(s.x(t) + 9, y + KENN / 2 + 4), prozent(k))

    def male_note(s, p, n, e, dt, y, hoch, still):
        x0, x1 = s.x(n.t + dt), s.x(max(e, n.t + 1000) + dt)
        w = max(2.0, x1 - x0 - 1)
        i = s.song.instr[n.q]
        f = farbe(i)
        wahl = n in s.wahl
        r = QRectF(x0, y + 4, w, hoch - 8)
        grund = QColor(f)
        grund.setAlpha(40 if still else 85 if not wahl else 130)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grund)
        p.drawRoundedRect(r, 3, 3) if w > 6 else p.drawRect(r)
        if w > 3:  # envelope
            f.setAlpha(70 if still else 210)
            p.setBrush(f)
            q, u = r.height() / s.voll, r.bottom()
            hoehe = lambda l: u - min(s.voll, vme.AMP[l]) * q  # linear
            P = [QPointF(x0, u)]
            letzt = None
            for a, l in s.verlauf(n, e):
                xa = s.x(n.t + dt + a)
                if xa > x1:
                    break
                if letzt is not None:
                    if xa - P[-1].x() < 0.7 and l:
                        letzt = l
                        continue
                    P.append(QPointF(xa, hoehe(letzt)))
                P.append(QPointF(xa, hoehe(l)))
                letzt = l
            P += [QPointF(x0 + w, hoehe(letzt)), QPointF(x0 + w, u)]
            p.drawPolygon(QPolygonF(P))
        if wahl:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(s.palette().text().color(), 1.6))
            p.drawRoundedRect(r, 3, 3)
        if w > 20:
            t = vme.tonname(n.hauptton(), texte.sprache) + ("~" if len(n.ton) > 1 else "")
            p.setFont(s.klein)
            m = QFontMetrics(s.klein)
            hell = QColor(s.palette().base().color())
            hell.setAlpha(190)
            name = re.sub(r"^\d+ (?=.)", "", i.n)  # below: the instrument, without its number
            for j, z in enumerate((t, m.elidedText(name, Qt.TextElideMode.ElideRight, int(w - 8)))):
                if m.horizontalAdvance(z) < w - 5 and len(z) > 1 + j:
                    b = QRectF(x0 + 2, y + 5 + j * (m.height() + 1), m.horizontalAdvance(z) + 4, m.height())
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(hell)
                    p.drawRoundedRect(b, 2, 2)
                    p.setPen(s.palette().text().color())
                    p.drawText(b, Qt.AlignmentFlag.AlignCenter, z)

    def schlagende(s, x):
        """end of a sample: its length, or the next one on the track"""
        L, T = s.K[x.k], s.KT[x.k]
        i = bisect_right(T, x.t)
        e = x.t + vme.us((len(s.song.samples[s.song.instr[x.q].s]) - 16) / vme.RATE)
        return min(e, L[i].t) if i < len(L) else e

    def male_spur(s, p, k, y, hoch, a, b):
        dt, dv, _ = s.zugversatz()
        L = s.K[k][max(0, bisect_right(s.KT[k], a) - 1) : bisect_right(s.KT[k], b)]
        L = [(x, 0) for x in L if not (x in s.wahl and (dt or dv))]
        L += [(x, dt) for M in s.K for x in M if x in s.wahl and x.k + dv == k and (dt or dv)]
        m = QFontMetrics(s.klein)
        p.setFont(s.klein)
        for x, d in L:
            r = QRectF(s.x(x.t + d), y + 4, 0, hoch - 8)
            r.setRight(max(r.left() + 3, s.x(s.schlagende(x) + d) - 1))
            c = farbe(s.song.instr[x.q])
            c.setAlpha(60 if s.still("k", k) else 170)
            p.setPen(QPen(s.palette().text().color(), 1.6) if x in s.wahl else Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(r, 2, 2)
            if r.width() > 24:
                p.setPen(s.palette().text().color())
                p.drawText(r.adjusted(3, 0, -2, 0), Qt.AlignmentFlag.AlignVCenter, m.elidedText(s.song.instr[x.q].n, Qt.TextElideMode.ElideRight, int(r.width() - 5)))

    def kopffelder(s, y, hoch):
        """buttons of a lane head: side in front of the title, loudspeaker, solo"""
        u = y + hoch - 25 if hoch > 40 else y + 6
        return dict(seite=QRectF(6, y + 6, 34, 20), stumm=QRectF(KOPF - 54, u, 24, 20), solo=QRectF(KOPF - 28, u, 22, 20))

    def male_koepfe(s, p, L):
        f = s.palette()
        p.fillRect(QRectF(0, 0, KOPF, max(s.viewport().height(), s.unten(L)) + 1), f.window())
        for art, n, y, hoch in L:
            F = s.kopffelder(y, hoch)
            p.setFont(s.font() if art == "v" else s.klein)
            p.setPen(f.text().color())
            r = F["seite"]
            p.drawText(QRectF(r.right() + 6, r.top(), KOPF - r.right() - 8, r.height()), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, tr("stimme" if art == "v" else "spur", n=n + 1))
            stumm, solo = (art, n) in s.stumm, (art, n) in s.solo
            for k, r in F.items():
                p.setPen(QPen(f.mid().color(), 1))
                p.setBrush(QColor("#c2556b") if k == "stumm" and stumm else QColor("#b8963a") if k == "solo" and solo else f.button())
                p.drawRoundedRect(r, 3, 3)
            p.setFont(s.klein)
            r = F["seite"]  # menu: letter and small arrow
            p.setPen(f.buttonText().color())
            p.drawText(r.adjusted(0, 0, -11, 0), Qt.AlignmentFlag.AlignCenter, (s.song.stereo if art == "v" else s.song.spuren)[n])
            x, m = r.right() - 9, r.center().y()
            p.setBrush(f.buttonText())
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPolygon(QPolygonF([QPointF(x - 3.5, m - 2), QPointF(x + 3.5, m - 2), QPointF(x, m + 2.5)]))
            p.setPen(QColor("white") if solo else f.buttonText().color())
            p.drawText(F["solo"], Qt.AlignmentFlag.AlignCenter, tr("kopf_solo"))
            s.male_lautsprecher(p, F["stumm"], stumm)
            kenn = s.kenn and art == "v"
            if kenn:
                p.setPen(f.placeholderText().color())
                p.setFont(s.klein)
                p.drawText(QRectF(8, y + hoch, KOPF - 14, KENN), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, tr("kennlinie"))
            u = y + hoch + (KENN if kenn else 0)
            p.setPen(QPen(f.mid().color(), 1))
            p.drawLine(QPointF(0, u), QPointF(KOPF, u))

    def male_lautsprecher(s, p, r, stumm):
        c = QColor("white") if stumm else s.palette().buttonText().color()
        x, y = r.left() + 5, r.center().y()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawPolygon(QPolygonF([QPointF(x, y - 2.5), QPointF(x + 3, y - 2.5), QPointF(x + 7, y - 6), QPointF(x + 7, y + 6), QPointF(x + 3, y + 2.5), QPointF(x, y + 2.5)]))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(c, 1.3))
        for q in (3, 6):
            p.drawArc(QRectF(x + 7 - q, y - q, 2 * q, 2 * q), -50 * 16, 100 * 16)
        if stumm:
            p.setPen(QPen(c, 2))
            p.drawLine(QPointF(r.left() + 4, r.bottom() - 3), QPointF(r.right() - 4, r.top() + 3))

    def male_lineal(s, p, w, a, b):
        f = s.palette()
        p.fillRect(QRectF(0, 0, w, LINEAL), f.window())
        p.setFont(s.klein)
        p.setPen(f.text().color())
        schritt = next((x for x in (0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300) if x * s.massstab > 60), 600)
        i = max(0, int(a / 1e6 / schritt))
        p.setClipRect(QRectF(KOPF, 0, w, LINEAL))
        while i * schritt * 1e6 <= b:
            t = round(i * schritt * 1e6)
            x = s.x(t)
            p.drawLine(QPointF(x, LINEAL - 6), QPointF(x, LINEAL))
            p.drawText(QPointF(x + 3, LINEAL - 8), zeittext(t) if schritt >= 1 else f"{t // 60000000}:{t / 1e6 % 60:05.2f}")
            i += 1
        p.setClipping(False)

    def keyPressEvent(s, e):
        e.ignore()  # the window moves the selection with the arrow keys

    # ---- mouse ----
    def kenn_bei(s, pos):
        """(voice, y of its volume curve) at this place"""
        y = pos.y() + s.verticalScrollBar().value()
        return next(((n, y0 + h) for art, n, y0, h in s.spuren() if s.kenn and art == "v" and y0 + h <= y < y0 + h + KENN), None)

    def kenn_wert(s, pos, y):
        k = (1 - (pos.y() + s.verticalScrollBar().value() - y - 4) / (KENN - 8)) * vme.HOECHST
        k = max(0, min(vme.HOECHST, round(k / 10) * 10))
        return vme.VOLL if abs(k - vme.VOLL) < 40 else k

    def greife(s, pos, rechts):
        """mouse button on a volume curve: take a point or make a new one; the right button removes one"""
        z = s.kenn_bei(pos)
        if not z or pos.x() < KOPF - 5 or pos.y() < LINEAL:
            return False
        v, y = z
        P = [list(q) for q in s.song.kenn.get(v) or []]
        y0 = pos.y() + s.verticalScrollBar().value()
        i = next((i for i, (t, k) in enumerate(P) if abs(s.x(t) - pos.x()) < 8 and abs(s.kenn_y(y, k) - y0) < 10), None)
        if rechts:
            if i is not None:
                del P[i]
                s.kennlinie.emit(v, P)
            return True
        if i is None:
            q = [max(0, s.fange(s.t(pos.x()))), s.kenn_wert(pos, y)]
            if not P and q[0] > 0:
                P.append([0, vme.VOLL])
            P = sorted([x for x in P if x[0] != q[0]] + [q])
            i = P.index(q)
        s.griff = [v, P, i, y]
        s.male_neu()
        return True

    def spur_bei(s, y):
        y += s.verticalScrollBar().value()
        return next(((art, n, y0, h) for art, n, y0, h in s.spuren() if y0 <= y < y0 + h), None)

    def bei(s, pos):
        """(note or sample, at its right end?) at this place"""
        z = s.spur_bei(pos.y())
        if not z or pos.x() < KOPF:
            return None, False
        t = s.t(pos.x())
        art, n, y, hoch = z
        if not y + 4 <= pos.y() + s.verticalScrollBar().value() < y + hoch - 4:  # between the lanes: a frame can start here
            return None, False
        T = (s.VT if art == "v" else s.KT)[n]
        i = bisect_right(T, t + round(2e6 / s.massstab)) - 1
        if i < 0:
            return None, False
        x, e = s.V[n][i] if art == "v" else (s.K[n][i], s.schlagende(s.K[n][i]))
        if s.x(max(e, x.t)) + 2 < pos.x() and pos.x() > s.x(x.t) + 4:
            return None, False
        return x, art == "v" and s.x(e) - s.x(x.t) > 3 * RAND and pos.x() > s.x(e) - RAND

    def mousePressEvent(s, e):
        if not s.song:
            return
        s.setFocus()
        pos = e.position()
        if s.greife(pos, e.button() == Qt.MouseButton.RightButton) or e.button() != Qt.MouseButton.LeftButton:
            return
        if pos.y() < LINEAL:
            s.zug = ["zeiger"]
            s.setze_zeiger(s.fange(s.t(pos.x())))
            s.zeiger.emit(s.wo)
            return
        z = s.spur_bei(pos.y())
        if pos.x() < KOPF:
            if z:
                q = QPointF(pos.x(), pos.y() + s.verticalScrollBar().value())
                for k, r in s.kopffelder(z[2], z[3]).items():
                    if r.contains(q):
                        s.kopf.emit(k, z[0], z[1])
            return
        n, rand = s.bei(pos)
        mehr = e.modifiers() & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier)
        if n is None:
            if not mehr:
                s.wahl = set()
            q = QPointF(pos.x(), pos.y() + s.verticalScrollBar().value())
            s.zug = ["rahmen", q, q, set(s.wahl), None, False]
            s.setze_zeiger(s.fange(s.t(pos.x())))
            s.zeiger.emit(s.wo)
        else:
            if mehr:
                s.wahl ^= {n}
            elif n not in s.wahl:
                s.wahl = {n}
            s.zug = ["laenge" if rand else "bewege", pos.x(), z, 0, 0, False, n] if n in s.wahl else None
        s.gewaehlt.emit()
        s.male_neu()

    def mouseMoveEvent(s, e):
        if not s.song:
            return
        pos = e.position()
        if s.griff:
            _, P, i, y = s.griff
            t = s.fange(s.t(pos.x()))
            P[i] = [max(P[i - 1][0] + 1000 if i else 0, min(P[i + 1][0] - 1000 if i + 1 < len(P) else s.song.ende, t)), s.kenn_wert(pos, y)]
            return s.male_neu()
        if not s.zug:
            n, rand = s.bei(pos) if pos.y() > LINEAL else (None, False)
            s.viewport().setCursor(Qt.CursorShape.SizeHorCursor if rand else Qt.CursorShape.ArrowCursor)
            return
        z = s.zug
        if z[0] == "zeiger":
            s.setze_zeiger(s.fange(s.t(pos.x())))
            return s.zeiger.emit(s.wo)
        if z[0] == "rahmen":
            z[2] = QPointF(pos.x(), pos.y() + s.verticalScrollBar().value())
            z[5] = z[5] or (z[2] - z[1]).manhattanLength() > 4
            r = QRectF(z[1], z[2]).normalized()
            a, b = s.t(r.left()), s.t(r.right())
            s.wahl = set(z[3])
            for art, n, y, h in s.spuren() if z[5] else ():
                if y + h > r.top() and y < r.bottom():
                    L = s.V[n] if art == "v" else [(x, s.schlagende(x)) for x in s.K[n]]
                    s.wahl |= {x for x, e in L if x.t < b and e > a}
            return s.male_neu()
        if not z[5] and abs(pos.x() - z[1]) < 4 and s.spur_bei(pos.y()) == z[2]:
            return
        z[5] = True
        n = z[6]
        d = round((pos.x() - z[1]) * 1e6 / s.massstab)
        if z[0] == "laenge":
            ende = n.t + n.d if n.v is None else next(e for x, e in s.V[n.v] if x is n)
            z[3] = max(vme.SCHRITT, s.fange(ende + d) - n.t) - (ende - n.t)
        else:
            z[3] = max(-min(x.t for x in s.wahl), s.fange(n.t + d) - n.t if abs(d) * s.massstab > 4e6 else 0)
            q = s.spur_bei(pos.y())
            if q and q[0] == z[2][0]:
                z[4] = q[1] - z[2][1]
        s.male_neu()

    def mouseReleaseEvent(s, e):
        if s.griff:
            v, P = s.griff[:2]
            s.griff = None
            return s.kennlinie.emit(v, P)
        z, s.zug = s.zug, None
        if z and z[0] in ("bewege", "laenge") and z[5]:
            if z[0] == "bewege" and (z[3] or z[4]):
                s.bewegt.emit(z[3], z[4])
            elif z[0] == "laenge" and z[3]:
                s.laenge.emit(z[3])
        elif z and z[0] == "rahmen" and z[5]:
            s.gewaehlt.emit()
        s.male_neu()

    def mouseDoubleClickEvent(s, e):
        if not s.song or e.position().x() < KOPF or e.position().y() < LINEAL or s.kenn_bei(e.position()):
            return
        z = s.spur_bei(e.position().y())
        if s.bei(e.position())[0] is not None:
            s.doppelt.emit()
        elif z:
            s.neu.emit(z[0], z[1], s.fange(s.t(e.position().x())))

    def wheelEvent(s, e):
        d = e.angleDelta()
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            s.zoome(1.0015 ** (d.y() or d.x()), e.position().x())
        elif e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            s.horizontalScrollBar().setValue(s.horizontalScrollBar().value() - (d.y() or d.x()))
        else:
            q = e.pixelDelta() if not e.pixelDelta().isNull() else d
            s.horizontalScrollBar().setValue(s.horizontalScrollBar().value() - q.x())
            s.verticalScrollBar().setValue(s.verticalScrollBar().value() - q.y())
        e.accept()

    def viewportEvent(s, e):
        if e.type() == e.Type.ToolTip:
            t = ""
            if s.song and e.pos().y() > LINEAL:
                t = tr("t_kennlinie") if s.kenn_bei(e.pos()) else tr("t_kopf") if e.pos().x() < KOPF and s.spur_bei(e.pos().y()) else ""
            QToolTip.showText(e.globalPos(), t, s)
            return True
        if e.type() == e.Type.NativeGesture and e.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:  # two fingers on a Mac
            s.zoome(1 + e.value(), e.position().x())
            return True
        return super().viewportEvent(e)


class Kurve(QAbstractScrollArea):
    """Envelope of an instrument with corner points: drag them, double click adds one, right click removes one. d: time shown;
    welle: waveforms of a sample behind it: [[(lowest, highest)]], -1 to 1, first the original, then with its envelope"""

    geaendert = Signal(list)

    def __init__(s):
        super().__init__()
        s.setMinimumSize(420, 220)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.P, s.d, s.aus, s.farbe, s.welle, s.zug, s.anders = [], 1, 0, QColor(FARBEN[0]), [], None, False

    def setze(s, punkte, d, aus, farbe, welle=()):
        s.P, s.d, s.aus, s.farbe, s.welle = [list(x) for x in punkte], max(1, d), aus, farbe, welle
        s.viewport().update()

    def ort(s, x):
        w, h = s.viewport().width() - 20, s.viewport().height() - 34
        return QPointF(10 + x[0] / s.d * w, 10 + (1 - x[1] / vme.VOLL) * h)

    def wert(s, q):
        w, h = s.viewport().width() - 20, s.viewport().height() - 34
        return [round(min(1, max(0, (q.x() - 10) / w)) * s.d), round(min(1, max(0, 1 - (q.y() - 10) / h)) * vme.VOLL)]

    def paintEvent(s, _):
        p = QPainter(s.viewport())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(s.palette().text().color())
        c.setAlpha(28)
        p.setPen(QPen(c, 1))
        for l in range(0, 101, 25):
            p.setPen(QPen(c, 1))
            q = s.ort((s.d, l * vme.VOLL / 100))
            p.drawLine(s.ort((0, l * vme.VOLL / 100)), q)
            p.setPen(s.palette().placeholderText().color())
            if l:
                p.drawText(QPointF(q.x() - 34, q.y() + 13), f"{l} %")
        schritt = next(x for x in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000) if s.d / 1000 / x < 9)
        for i in range(int(s.d / 1000 / schritt) + 1):
            x = s.ort((i * schritt * 1000, 0))
            p.setPen(QPen(c, 1))
            p.drawLine(QPointF(x.x(), 10), x)
            p.setPen(s.palette().placeholderText().color())
            p.drawText(QPointF(x.x() + 2, x.y() + 16), f"{i * schritt} ms" if schritt < 1000 else f"{i * schritt // 1000} s")
        for welle, stark in zip(s.welle, (45, 170)):
            c.setAlpha(stark)
            p.setPen(QPen(c, 1))
            m, h = (s.ort((0, vme.VOLL)).y() + s.ort((0, 0)).y()) / 2, (s.ort((0, 0)).y() - s.ort((0, vme.VOLL)).y()) / 2
            for i, (a, b) in enumerate(welle):
                x = 10 + (i + 0.5) / len(s.welle[0]) * (s.viewport().width() - 20)
                p.drawLine(QPointF(x, m - a * h), QPointF(x, m - b * h - 0.5))
        if not s.P:
            return
        p.setClipRect(QRectF(4, 0, s.viewport().width() - 8, s.viewport().height()))
        Q = [s.ort(x) for x in s.P]
        ende = s.ort((max(s.d, s.P[-1][0]), s.P[-1][1]))
        f = QColor(s.farbe)
        f.setAlpha(80)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(f)
        p.drawPolygon(QPolygonF([s.ort((0, 0)), *Q, ende, s.ort((max(s.d, s.P[-1][0]), 0))]))
        p.setPen(QPen(s.farbe, 2))
        p.drawPolyline(QPolygonF(Q))
        p.setPen(QPen(s.farbe, 2, Qt.PenStyle.DashLine))  # held until the end of the note
        p.drawLine(Q[-1], ende)
        p.setPen(QPen(s.farbe, 2))
        p.setBrush(s.palette().base())
        for q in Q:
            p.drawEllipse(q, 5, 5)

    def nah(s, q):
        L = [((s.ort(x) - q).manhattanLength(), i) for i, x in enumerate(s.P)]
        return min(L)[1] if L and min(L)[0] < 15 else None

    def mousePressEvent(s, e):
        i = s.nah(e.position())
        if e.button() == Qt.MouseButton.RightButton:
            if i:
                del s.P[i]
                s.geaendert.emit(s.P)
        else:
            s.zug, s.anders = i, False
        s.viewport().update()

    def mouseMoveEvent(s, e):
        i = s.zug
        if i is None:
            return
        t, l = s.wert(e.position())
        t = 0 if i == 0 else max(s.P[i - 1][0] + 1000, min(t, s.P[i + 1][0] - 1000) if i + 1 < len(s.P) else t)
        s.P[i], s.anders = [t, l], True
        s.viewport().update()

    def mouseReleaseEvent(s, _):
        if s.zug is not None and s.anders:
            s.geaendert.emit(s.P)
        s.zug = None

    def mouseDoubleClickEvent(s, e):
        if s.P and s.nah(e.position()) is None:
            x = s.wert(e.position())
            if x[0] > 0:
                s.P = sorted(s.P + [x])
                s.geaendert.emit(s.P)
                s.viewport().update()
