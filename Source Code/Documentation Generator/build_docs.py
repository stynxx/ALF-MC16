"""Creates the five PDF files in "Dokumentation".

    python3 build_docs.py

Needs the package playwright and Google Chrome or Chromium, and the fonts Liberation Sans and DejaVu Sans Mono.
The path of the browser can be given in the environment variable CHROME.
"""

import glob
import importlib
import os
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Dokumentation")
sys.path.insert(0, HERE)


def main():
    names = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "doc[1-9]_*.py")))
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
        for n in names:
            doc = importlib.import_module(n).d
            page_file = os.path.join(tmp, n + ".html")
            with open(page_file, "w", encoding="utf-8") as f:
                f.write(doc.html())
            page = browser.new_page()
            page.goto("file://" + page_file)
            target = os.path.join(OUT, doc.fn + ".pdf")
            page.pdf(path=target, prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            page.close()
            print(doc.fn + ".pdf")
        browser.close()


if __name__ == "__main__":
    main()
