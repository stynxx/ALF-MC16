# (2026) VMM - Vintage Micro Music
"""German versions of the documents 1, 3, 4 and 5, which are written in English.

The file <module>.de.txt has one line for every text of the document: a number that is calculated from the English text, a bar, and
the German text (\\n = new line). The first two lines are the file name and the title. If an English text changes, its number
changes, too: build_docs.py then stops and prints the lines that have to be translated again.

    python3 translate.py doc4_mp8        print all texts without a translation"""

import importlib
import os
import re
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = re.compile(r'(<(h1|h2|h3|p|li|td|th|figcaption|text|pre|div class="cap"|div class="note")(?: [^>]*)?>)(.*?)(</(?:h1|h2|h3|p|li|td|th|figcaption|text|pre|div)>)', re.S)
NUMMER = re.compile(r"(\d+&ensp;|<b>(?:Figure|Table) \d+\.</b> )(.*)", re.S)
OHNE = re.compile(r"<code>.*?</code>|&\w+;|<[^>]*>|\$[0-9A-F–]+|\b(?:MP8|MC|AMP|DOS|ProDOS|SONG\w*|MIDI\w*|DAC\w*|ALF|KB|Hz|ms|cents?)\b", re.S)


def zahl(x):
    return "%08x" % zlib.crc32(x.encode())


def texte(html):
    """[(number, English text)] that need a translation"""
    aus = {}
    for m in TEXT.finditer(html[html.index("<body>") :]):
        x = m[3]
        n = NUMMER.fullmatch(x)
        x = n[2] if n else x
        if re.search(r"[A-Za-z]{2}", OHNE.sub("", x)):
            aus.setdefault(zahl(x), x)
    return list(aus.items())


def deutsch(modul, doc):
    """(file name, HTML) of the German version"""
    with open(os.path.join(HERE, modul + ".de.txt"), encoding="utf-8") as f:
        datei, titel, *Z = f.read().rstrip("\n").split("\n")
    T = dict(z.split("|", 1) for z in Z)
    html = doc.html()
    fehlt = [(n, x) for n, x in texte(html) if n not in T]
    if fehlt:
        sys.exit(f"{modul}.de.txt: not translated\n" + "\n".join(f"{n}|{x}" for n, x in fehlt).replace("\n", "\\n"))
    zuviel = set(T) - {n for n, _ in texte(html)}
    if zuviel:
        print(f"{modul}.de.txt: no longer used: {' '.join(sorted(zuviel))}")

    def neu(m):
        n = NUMMER.fullmatch(m[3])
        vorn, x = (n[1], n[2]) if n else ("", m[3])
        y = T.get(zahl(x), x).replace("\\n", "\n")
        # a line of an Apple screen: 8.8 units for every character
        tag = re.sub(r'textLength="[^"]*"', f'textLength="{len(y) * 8.8:.1f}"', m[1])
        return tag + vorn + y + m[4]

    kopf, rumpf = html.split("<body>", 1)
    kopf = kopf.replace(doc.title, titel)
    return datei, doc.eindeutschen(kopf + "<body>" + TEXT.sub(neu, rumpf).replace("title filled with A0 up to 0126", "Titel, aufgefüllt mit A0 bis 0126"))


if __name__ == "__main__":
    for modul in sys.argv[1:]:
        p = os.path.join(HERE, modul + ".de.txt")
        T = set(z.split("|", 1)[0] for z in open(p, encoding="utf-8").read().split("\n")[2:]) if os.path.exists(p) else set()
        for n, x in texte(importlib.import_module(modul).d.html()):
            if n not in T:
                print(n + "|" + x.replace("\n", "\\n"))
