# (2026) VMM - Vintage Micro Music
"""Uses the window of VMM Editor without a screen: memory a song needs, export without shortening.
Called by check_app.py with the environment of the apps; needs PySide6 and numpy.

    python3 check_editor.py [PICTURE.png]"""
import os
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "Apps", "programm"), os.path.join(ROOT, "PC Tools")]
import editor
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

import mc16werkzeug as mw
import mp8song
import vme

tmp = tempfile.mkdtemp()
QSettings.setDefaultFormat(QSettings.Format.IniFormat)  # leaves the settings of the user alone
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, tmp)
app = QApplication([])
w = editor.Fenster()
w.show()
editor.texte.sprache = "de"
errors, messages = [], []
sys.excepthook = lambda *e: (errors.append(e[1]), sys.__excepthook__(*e))
w.hinweis = lambda *t: messages.append(t)


def wait(ready, seconds=100):
    end = time.time() + seconds
    while not ready():
        assert time.time() < end, "time is up"
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()


def export(song, system):
    """system: the smallest computer that has room for the song, None = too large"""
    w.setze_song(song, None, True)
    wait(lambda: w.passt)
    print(*(l.text() for l in w.speicher.values()), "|", w.l_system.text())
    assert w.system() == system, w.passt
    o = tempfile.mkdtemp(dir=tmp)
    messages.clear()
    w.exportiere_nach(o)
    wait(lambda: messages)
    if system is None:
        assert not os.listdir(o) and "zu groß" in messages[0][0], messages
        return
    (n,) = os.listdir(o)
    assert n.startswith(mw.songname("", system).strip() + " "), n
    with open(os.path.join(o, n), "rb") as f:
        k = mp8song.lies(f.read())
    X = song.samplewerte()[1]
    assert k.system == system and [len(x) for x in k.samples] == [-(-len(x) // 256) * 256 for x in X], "samples are not complete"
    assert abs(k.ende * mp8song.TICK - song.ende / 1e6) < 0.1, "the song is not complete"


def song(kb=0):
    """kb: longer samples, so many kilobytes together"""
    s = vme.Song.importiere([os.path.join(ROOT, "Binaries", "Examples", "sternenflug.mod")])
    L = sorted({s.instr[x.q].s for x in s.schlaege})
    for n in L if kb else ():
        s.samples[n] = mw.sample_datei((bytes([90 + L.index(n)]) * (kb * 1024 // len(L)))[:0x9000])
    return s


export(song(), 48)
export(song(30), 64)
export(song(36), 128)
if len(sys.argv) > 1:
    w.resize(1300, 800)
    app.processEvents()
    w.grab().save(sys.argv[1])
export(song(70), None)
assert not errors
print("editor: ok")
