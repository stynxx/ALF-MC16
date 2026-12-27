# (2026) VMM - Vintage Micro Music
"""Creates the PDF files in "Dokumentation", six documents in English and German, the step-by-step guides in "HOW-TO" and the next goals in "TODO".

    python3 build_docs.py

Needs the package playwright and Google Chrome or Chromium, and the fonts Liberation Sans and DejaVu Sans Mono.
The path of the browser can be given in the environment variable CHROME. Arguments: only documents whose names begin with them.
"""

import glob
import importlib
import os
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
import translate


def main():
    names = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "doc[1-9]_*.py")))
    pages = []  # (folder, file name, HTML)
    for n in names:
        m = importlib.import_module(n)
        if hasattr(m, "make"):  # in two languages
            pages += [("Dokumentation", *m.make(lang)) for lang in ("en", "de")]
        else:
            pages.append(("Dokumentation", m.d.fn, m.d.html()))
            pages.append(("Dokumentation", *translate.deutsch(n, m.d)))
    for lang in ("en", "de"):
        pages.append(("HOW-TO", *importlib.import_module("howto_midi_mod").make(lang)))
        pages.append(("TODO", *importlib.import_module("todo").make(lang)))
    pages = [x for x in pages if not sys.argv[1:] or x[1].startswith(tuple(sys.argv[1:]))]
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
        for folder, name, html in pages:
            page_file = os.path.join(tmp, "page.html")
            with open(page_file, "w", encoding="utf-8") as f:
                f.write(html)
            page = browser.new_page()
            page.goto("file://" + page_file)
            target = os.path.join(ROOT, folder, name + ".pdf")
            page.pdf(path=target, prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            page.close()
            print(name + ".pdf")
        browser.close()


if __name__ == "__main__":
    main()
