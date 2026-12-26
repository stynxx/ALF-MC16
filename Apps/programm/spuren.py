# (2026) VMM - Vintage Micro Music
"""Track view of the VMM Editor: every voice is a horizontal lane, notes are bars with name and envelope, below them the sample
tracks. The view changes nothing by itself: it reports what the user wants, and editor.py does it."""
from bisect import bisect_left, bisect_right

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QAbstractScrollArea, QToolTip

import texte
import vme
from texte import tr

KOPF, LINEAL, STIMME, SPUR = 118, 24, 58, 32  # width of the lane heads, heights of ruler, voice and sample track
FARBEN = ("#3b82c4", "#c4713b", "#3f9a5c", "#a855a8", "#b8963a", "#3a9a9a", "#c2556b", "#6d6bc9", "#7f8b3f", "#8a6d5a")
RAND = 6  # pixels at the end of a bar that change its length


def zeittext(t, genau=False):
    z = max(0, t) / 1e6
    return f"{int(z) // 60}:{z % 60:06.3f}" if genau else f"{int(z) // 60}:{int(z) % 60:02d}"


class Spuren(QAbstractScrollArea):
    gewaehlt = Signal()  # the selection has changed
    zeiger = Signal(int)  # the user has set the cursor
    bewegt = Signal(int, int)  # move the selection by microseconds and lanes
    laenge = Signal(int)  # make the selected notes longer by microseconds
    neu = Signal(str, int, int)  # new note: "v" or "k", number of the lane, time
    kopf = Signal(str, str, int)  # click in a lane head: "stumm", "solo" or "seite"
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
        s.farbe = {}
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
            s.VT = [[n.t for n, _ in N] for N in s.V]
            s.K = [sorted((x for x in song.schlaege if x.k == k), key=lambda x: x.t) for k in range(len(song.spuren))]
            s.KT = [[x.t for x in L] for L in s.K]
            for n in song.noten:
                if n.q not in s.farbe:
                    s.farbe[n.q] = QColor(FARBEN[len(s.farbe) % len(FARBEN)])
        s.leisten()
        s.male_neu()

    def spuren(s):
        """[(kind, number, y, height)] of all lanes"""
        y, L = LINEAL, []
        if s.song:
            for v in range(len(s.song.stereo)):
                L.append(("v", v, y, STIMME))
                y += STIMME
            y += 6
            for k in range(len(s.song.spuren)):
                L.append(("k", k, y, SPUR))
                y += SPUR
        return L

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
        s.verticalScrollBar().setRange(0, max(0, (L[-1][2] + L[-1][3] if L else 0) - h))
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
            unten = L[-1][2] + L[-1][3] - s.verticalScrollBar().value() if L else LINEAL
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
        unten = L[-1][2] + L[-1][3] if L else h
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

    def male_note(s, p, n, e, dt, y, hoch, still):
        x0, x1 = s.x(n.t + dt), s.x(max(e, n.t + 1000) + dt)
        w = max(2.0, x1 - x0 - 1)
        f = QColor(s.farbe.get(n.q) or FARBEN[0])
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
            q, u = r.height() / 255, r.bottom()
            P = [QPointF(x0, u)]
            letzt = None
            for a, l in n.laut:
                xa = s.x(n.t + dt + a)
                if xa > x1:
                    break
                if letzt is not None:
                    if xa - P[-1].x() < 0.7 and l:
                        letzt = l
                        continue
                    P.append(QPointF(xa, u - letzt * q))
                P.append(QPointF(xa, u - l * q))
                letzt = l
            P += [QPointF(x0 + w, u - letzt * q), QPointF(x0 + w, u)]
            p.drawPolygon(QPolygonF(P))
        if wahl:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(s.palette().text().color(), 1.6))
            p.drawRoundedRect(r, 3, 3)
        if w > 20:
            t = vme.tonname(n.hauptton(), texte.sprache) + ("~" if len(n.ton) > 1 else "")
            p.setFont(s.klein)
            m = QFontMetrics(s.klein)
            if m.horizontalAdvance(t) < w - 5:
                b = QRectF(x0 + 2, y + 5, m.horizontalAdvance(t) + 4, m.height())
                hell = QColor(s.palette().base().color())
                hell.setAlpha(190)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(hell)
                p.drawRoundedRect(b, 2, 2)
                p.setPen(s.palette().text().color())
                p.drawText(b, Qt.AlignmentFlag.AlignCenter, t)

    def schlagende(s, x):
        """end of a sample: its length, or the next one on the track"""
        L, T = s.K[x.k], s.KT[x.k]
        i = bisect_right(T, x.t)
        e = x.t + vme.us((len(s.song.samples[x.n]) - 16) / vme.RATE)
        return min(e, L[i].t) if i < len(L) else e

    def male_spur(s, p, k, y, hoch, a, b):
        dt, dv, _ = s.zugversatz()
        L = s.K[k][max(0, bisect_right(s.KT[k], a) - 1) : bisect_right(s.KT[k], b)]
        L = [(x, 0) for x in L if not (x in s.wahl and (dt or dv))]
        L += [(x, dt) for M in s.K for x in M if x in s.wahl and x.k + dv == k and (dt or dv)]
        namen = list(s.song.samples)
        m = QFontMetrics(s.klein)
        p.setFont(s.klein)
        for x, d in L:
            r = QRectF(s.x(x.t + d), y + 4, 0, hoch - 8)
            r.setRight(max(r.left() + 3, s.x(s.schlagende(x) + d) - 1))
            c = QColor(FARBEN[-1 - namen.index(x.n) % len(FARBEN)])
            c.setAlpha(60 if s.still("k", k) else 170)
            p.setPen(QPen(s.palette().text().color(), 1.6) if x in s.wahl else Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(r, 2, 2)
            if r.width() > 24:
                p.setPen(s.palette().text().color())
                p.drawText(r.adjusted(3, 0, -2, 0), Qt.AlignmentFlag.AlignVCenter, m.elidedText(x.n, Qt.TextElideMode.ElideRight, int(r.width() - 5)))

    def kopffelder(s, y, hoch):
        """buttons of a lane head: side, mute, solo"""
        u = y + hoch - 24 if hoch > 40 else y + 5
        x = KOPF - 72
        return {k: QRectF(x + 23 * i, u, 21, 19) for i, k in enumerate(("seite", "stumm", "solo"))}

    def male_koepfe(s, p, L):
        f = s.palette()
        p.fillRect(QRectF(0, 0, KOPF, max(s.viewport().height(), 2000)), f.window())
        for art, n, y, hoch in L:
            p.setFont(s.font() if art == "v" else s.klein)
            p.setPen(f.text().color())
            t = tr("stimme" if art == "v" else "spur", n=n + 1)
            p.drawText(QRectF(8, y + 4, KOPF - 12, 22) if art == "v" else QRectF(8, y, 40, hoch), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, t)
            seite = (s.song.stereo if art == "v" else s.song.spuren)[n]
            for k, r in s.kopffelder(y, hoch).items():
                an = k == "stumm" and (art, n) in s.stumm or k == "solo" and (art, n) in s.solo
                p.setPen(QPen(f.mid().color(), 1))
                p.setBrush(QColor("#c2556b" if k == "stumm" else "#b8963a") if an else f.button())
                p.drawRoundedRect(r, 3, 3)
                p.setFont(s.klein)
                p.setPen(QColor("white") if an else f.buttonText().color())
                if k != "seite":
                    p.drawText(r, Qt.AlignmentFlag.AlignCenter, tr("kopf_" + k))
                    continue
                p.drawLine(QPointF(r.left() + 4, r.center().y()), QPointF(r.right() - 4, r.center().y()))  # left, middle or right
                p.setBrush(f.highlight())
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(r.left() + 4 + (r.width() - 8) * "LMR".index(seite) / 2, r.center().y()), 3.5, 3.5)
            p.setPen(QPen(f.mid().color(), 1))
            p.drawLine(QPointF(0, y + hoch), QPointF(KOPF, y + hoch))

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
        if not s.song or e.button() != Qt.MouseButton.LeftButton:
            return
        s.setFocus()
        pos = e.position()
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
        if not s.song or e.position().x() < KOPF or e.position().y() < LINEAL:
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
            QToolTip.showText(e.globalPos(), tr("t_kopf") if s.song and e.pos().x() > KOPF - 74 and e.pos().x() < KOPF and s.spur_bei(e.pos().y()) else "", s)
            return True
        if e.type() == e.Type.NativeGesture and e.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:  # two fingers on a Mac
            s.zoome(1 + e.value(), e.position().x())
            return True
        return super().viewportEvent(e)


class Kurve(QAbstractScrollArea):
    """Envelope of a note with corner points: drag them, double click adds one, right click removes one"""

    geaendert = Signal(list)

    def __init__(s):
        super().__init__()
        s.setFixedHeight(150)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.P, s.d, s.farbe, s.zug, s.anders = [], 1, QColor(FARBEN[0]), None, False

    def setze(s, punkte, d, farbe):
        s.P, s.d, s.farbe = [list(x) for x in punkte], max(1, d), farbe
        s.viewport().update()

    def ort(s, x):
        w, h = s.viewport().width() - 16, s.viewport().height() - 16
        return QPointF(8 + x[0] / s.d * w, 8 + (1 - x[1] / 255) * h)

    def wert(s, q):
        w, h = s.viewport().width() - 16, s.viewport().height() - 16
        return [round(min(1, max(0, (q.x() - 8) / w)) * s.d), round(min(1, max(0, 1 - (q.y() - 8) / h)) * 255)]

    def paintEvent(s, _):
        p = QPainter(s.viewport())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(s.palette().text().color())
        c.setAlpha(30)
        p.setPen(QPen(c, 1))
        for l in range(32, 255, 32):  # 32 steps: half as loud
            p.drawLine(s.ort((0, l)), s.ort((s.d, l)))
        if not s.P:
            return
        Q = [s.ort(x) for x in s.P]
        f = QColor(s.farbe)
        f.setAlpha(90)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(f)
        p.drawPolygon(QPolygonF([s.ort((s.P[0][0], 0)), *Q, s.ort((s.P[-1][0], 0))]))
        p.setPen(QPen(s.farbe, 2))
        p.drawPolyline(QPolygonF(Q))
        p.setBrush(s.palette().base())
        for q in Q:
            p.drawEllipse(q, 4.5, 4.5)

    def nah(s, q):
        L = [((s.ort(x) - q).manhattanLength(), i) for i, x in enumerate(s.P)]
        return min(L)[1] if L and min(L)[0] < 14 else None

    def mousePressEvent(s, e):
        i = s.nah(e.position())
        if e.button() == Qt.MouseButton.RightButton:
            if i is not None and 0 < i < len(s.P) - 1:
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
        if i in (0, len(s.P) - 1):  # start and end stay in their places
            t = s.P[i][0]
        else:
            t = min(s.P[i + 1][0] - 1, max(s.P[i - 1][0] + 1, t))
        s.P[i], s.anders = [t, l], True
        s.viewport().update()

    def mouseReleaseEvent(s, _):
        if s.zug is not None and s.anders:
            s.geaendert.emit(s.P)
        s.zug = None

    def mouseDoubleClickEvent(s, e):
        if s.P and s.nah(e.position()) is None:
            x = s.wert(e.position())
            if 0 < x[0] < s.d:
                s.P = sorted(s.P + [x])
                s.geaendert.emit(s.P)
                s.viewport().update()
