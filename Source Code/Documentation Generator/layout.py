# (2026) VMM - Vintage Micro Music
"""Layout for the documentation: SVG drawing (Svg), charts (Plot), text elements (Doc) and the style sheet."""

import html

INK = "#191919"
SUB = "#595959"
LINE = "#8a8f98"
GRID = "#e3e5e8"
C1 = "#257de0"
C2 = "#f47230"
C3 = "#00b894"
C7 = "#6a4ce2"
T1 = "#e6f0fc"
T2 = "#fdebe1"
T3 = "#dcf6f0"
T7 = "#eae6fb"
T0 = "#f3f4f6"


class Svg:
    """A figure made of boxes, arrows and texts; w and h are the size of the drawing area"""

    def __init__(s, w, h):
        s.w, s.h = w, h
        s.o = []

    def raw(s, x):
        s.o.append(x)
        return s

    def rect(s, x, y, w, h, fill=T0, stroke=LINE, rx=4, sw=1):
        return s.raw(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )

    def text(s, x, y, t, size=12, anchor="start", color=INK, weight=400, mono=False, rot=None):
        r = f' transform="rotate({rot} {x} {y})"' if rot is not None else ""
        return s.raw(
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}"{" class=mono" if mono else ""}{r}>{html.escape(str(t))}</text>'
        )

    def box(s, x, y, w, h, lines, fill=T0, stroke=LINE, size=12, bold=True, rx=4, mono=False):
        s.rect(x, y, w, h, fill, stroke, rx)
        lines = [lines] if isinstance(lines, str) else lines
        lh = size * 1.3
        y0 = y + h / 2 - lh * (len(lines) - 1) / 2 + size * 0.36
        for i, l in enumerate(lines):
            s.text(
                x + w / 2,
                round(y0 + i * lh, 1),
                l,
                size if i == 0 else size - 1,
                "middle",
                INK if i == 0 else SUB,
                600 if (bold and i == 0) else 400,
                mono,
            )
        return s

    def line(s, pts, color=LINE, sw=1.4, arrow=False, dash=None, fill="none"):
        p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        return s.raw(
            f'<polyline points="{p}" fill="{fill}" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round"{' marker-end="url(#a)"' if arrow else ""}{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>'
        )

    def arrow(s, *pts, **k):
        return s.line(pts, SUB, 1.4, True, **k)

    def diamond(s, cx, cy, w, h, lines, fill=T2):
        s.raw(
            f'<polygon points="{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}" fill="{fill}" stroke="{LINE}"/>'
        )
        for i, l in enumerate(lines):
            s.text(cx, cy + 4 + (i - (len(lines) - 1) / 2) * 14, l, 11, "middle")
        return s

    def out(s):
        return f'<svg viewBox="0 0 {s.w} {s.h}" width="100%"><defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L8,4 L0,8 z" fill="{SUB}"/></marker></defs>{"".join(s.o)}</svg>'


class Doc:
    """Collects headings, paragraphs, tables and figures, numbers them and returns HTML; nr: number of the document, or a text for the line above the title"""

    def __init__(s, fn, title, sub, nr):
        s.fn, s.title, s.sub, s.nr = fn, title, sub, nr
        s.b = []
        s.f = s.t = 0
        s.h = 0

    def add(s, x):
        s.b.append(x)

    def h2(s, t, brk=False):
        s.h += 1
        s.k = 0
        s.add(f'<h2{" class=brk" if brk else ""}>{s.h}&ensp;{t}</h2>')

    def h3(s, t):
        s.add(f"<h3>{t}</h3>")

    def p(s, *t):
        for x in t:
            s.add(f"<p>{x}</p>")

    def ul(s, *t, ol=False):
        g = "ol" if ol else "ul"
        s.add(f"<{g}>" + "".join(f"<li>{x}</li>" for x in t) + f"</{g}>")

    def fig(s, svg, cap, width=None):
        s.f += 1
        s.add(
            f'<figure{f" style=width:{width}" if width else ""}>{svg.out() if isinstance(svg,Svg) else svg}<figcaption><b>Figure {s.f}.</b> {cap}</figcaption></figure>'
        )

    def screen(s, rows, inverse, cap, width=None):
        """A text screen of the Apple II; inverse: number of the line shown in inverse, or -1"""
        g = Svg(640, 22 + 15 * len(rows))
        g.rect(112, 2, 416, 18 + 15 * len(rows), "#14181c", "#14181c", 10)
        for i, r in enumerate(rows):
            y = 24 + 15 * i
            if i == inverse:
                g.rect(140, y - 11.8, 360, 15, "#9df0b0", "none", 0)
            if r:
                g.raw(
                    f'<text x="144" y="{y}" class="mono" font-size="12.8" textLength="{len(r)*8.8:.1f}" xml:space="preserve" '
                    f'fill="{"#14181c" if i == inverse else "#9df0b0"}">{html.escape(r)}</text>'
                )
        s.fig(g, cap, width)

    def table(s, head, rows, cap=None, num=(), widths=None, mono=(), w=None):
        s.t += 1 if cap else 0
        c = lambda i: (
            ' class="' + " ".join((["n"] if i in num else []) + (["mono"] if i in mono else [])) + '"'
            if i in num or i in mono
            else ""
        )
        col = (
            "<colgroup>" + "".join(f'<col style="width:{w}%">' for w in widths) + "</colgroup>"
            if widths
            else ""
        )
        s.add(
            f'<div class="tab"{f" style=width:{w}" if w else ""}>'
            + (f'<div class="cap"><b>Table {s.t}.</b> {cap}</div>' if cap else "")
            + f"<table>{col}<thead><tr>"
            + "".join(f'<th{c(i) if i in num else ""}>{h}</th>' for i, h in enumerate(head))
            + "</tr></thead><tbody>"
            + "".join(
                "<tr>" + "".join(f"<td{c(i)}>{v}</td>" for i, v in enumerate(r)) + "</tr>" for r in rows
            )
            + "</tbody></table></div>"
        )

    def pre(s, t, small=False):
        s.add(f'<pre{" class=small" if small else ""}>{html.escape(t.strip(chr(10)))}</pre>')

    def note(s, t):
        s.add(f'<div class="note">{t}</div>')

    def html(s, lang="en"):
        return s.eindeutschen(s._html()) if lang == "de" else s._html()

    def eindeutschen(s, h):
        """The words that this module adds, in German"""
        for a, b in (
            ('<html lang="en">', '<html lang="de">'),
            ("<b>Figure ", "<b>Abbildung "),
            ("<b>Table ", "<b>Tabelle "),
            ('content:"Page "', 'content:"Seite "'),
            ('" of "', '" von "'),
            ("ALF MC16 on the Apple II &nbsp", "ALF MC16 am Apple II &nbsp"),
            (f"Document {s.nr} of 6", f"Dokument {s.nr} von 6"),
        ):
            h = h.replace(a, b)
        return h

    def _html(s):
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{s.title}</title><style>{CSS.replace("@@T",s.title)}</style></head><body><header><div class="ser">ALF MC16 on the Apple II &nbsp;·&nbsp; {f"Document {s.nr} of 6" if isinstance(s.nr, int) else s.nr}</div><h1>{s.title}</h1><p class="sub">{s.sub}</p></header>{"".join(s.b)}</body></html>"""


CSS = """
@page{size:A4;margin:20mm 20mm 20mm 20mm;@bottom-left{content:"@@T";font:9pt "Liberation Sans";color:#595959}@bottom-right{content:"Page " counter(page) " of " counter(pages);font:9pt "Liberation Sans";color:#595959}}
*{box-sizing:border-box}html{font:11pt/1.5 "Liberation Sans",sans-serif;color:#191919}body{margin:0}
header{border-bottom:2px solid #191919;padding-bottom:4mm;margin-bottom:6mm}.ser{font-size:9.5pt;color:#595959;font-weight:500}
h1{font:700 23pt/1.15 "Liberation Sans";margin:2mm 0 2mm}.sub{font-size:12pt;color:#595959;margin:0;line-height:1.4}
h2{font:700 15pt/1.25 "Liberation Sans";margin:8mm 0 2.5mm;break-after:avoid}h2.brk{break-before:page;margin-top:0}h3{font:600 11.5pt/1.3 "Liberation Sans";margin:5mm 0 1.5mm;break-after:avoid}
p{margin:0 0 2.8mm;orphans:3;widows:3}ul,ol{margin:0 0 3mm;padding-left:6mm}li{margin-bottom:1.2mm;break-inside:avoid}
code,.mono,pre{font-family:"DejaVu Sans Mono",monospace;font-variant-ligatures:none}code{font-size:.86em}
pre{font-size:8.8pt;line-height:1.45;background:#f3f4f6;padding:3mm 4mm;margin:0 0 4mm;white-space:pre-wrap;break-inside:avoid;border-radius:3px}pre.small{font-size:8pt}
figure{margin:4mm 0 5mm;break-inside:avoid}figcaption,.cap{font-size:9.5pt;line-height:1.4;color:#404040}figcaption{margin-top:2mm}.cap{margin-bottom:1.5mm;break-after:avoid;break-inside:avoid}
svg{display:block;font-family:"Liberation Sans",sans-serif}
.tab{margin:3mm 0 5mm}table{border-collapse:collapse;width:100%;font-size:9.5pt;line-height:1.38}th{text-align:left;font-weight:600;border-bottom:1.3px solid #191919;padding:1.3mm 2mm 1.3mm 0;vertical-align:bottom}td{border-bottom:.6px solid #d5d8dc;padding:1.3mm 2mm 1.3mm 0;vertical-align:top}tr{break-inside:avoid}thead{display:table-header-group}td.mono{font-size:8.6pt}.n{text-align:right;padding-right:4mm}
.note{border:1px solid #c9cdd3;border-radius:4px;padding:3mm 4mm;margin:3mm 0 4mm;break-inside:avoid;background:#fafafa}
.hex{font:8.4pt/1.6 "DejaVu Sans Mono";margin:0 0 3mm;break-inside:avoid}.hex span{padding:.4mm 0}
"""


# ---- plot helper ----
class Plot:
    """Coordinate system inside a figure"""

    def __init__(s, g, x, y, w, h, x0, x1, y0, y1):
        s.g, s.x, s.y, s.w, s.h, s.x0, s.x1, s.y0, s.y1 = g, x, y, w, h, x0, x1, y0, y1

    def X(s, v):
        return s.x + (v - s.x0) / (s.x1 - s.x0) * s.w

    def Y(s, v):
        return s.y + s.h - (v - s.y0) / (s.y1 - s.y0) * s.h

    def axes(s, xt, yt, xl="", yl="", xf=str, yf=str, dy=10):
        for v in yt:
            s.g.line([(s.x, s.Y(v)), (s.x + s.w, s.Y(v))], GRID, 1)
            s.g.text(s.x - 7, s.Y(v) + 4, yf(v), 11, "end", SUB)
        for v in xt:
            s.g.text(s.X(v), s.y + s.h + 16, xf(v), 11, "middle", SUB)
        s.g.line([(s.x, s.y + s.h), (s.x + s.w, s.y + s.h)], LINE, 1)
        if xl:
            s.g.text(s.x + s.w / 2, s.y + s.h + 33, xl, 11.5, "middle", SUB)
        if yl:
            s.g.text(s.x - 7, s.y - dy, yl, 11.5, "start", SUB)

    def curve(s, pts, c, sw=2, dash=None):
        s.g.line([(s.X(a), s.Y(b)) for a, b in pts], c, sw, dash=dash)
