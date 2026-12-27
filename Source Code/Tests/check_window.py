# (2026) VMM - Vintage Micro Music
"""Uses the window of VMM Disk Studio without a screen: new disks of both kinds, instruments of a module, long texts.
Called by check_app.py with the environment of the apps; needs PySide6 and numpy.

    python3 check_window.py [PICTURE.png]"""
import os
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "Apps", "programm"), os.path.join(ROOT, "PC Tools")]
import main
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QCheckBox

tmp = tempfile.mkdtemp()
QSettings.setDefaultFormat(QSettings.Format.IniFormat)  # leaves the settings of the user alone
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, tmp)
app = QApplication([])
w = main.Fenster()
w.show()
main.texte.sprache = "de"
w.uebersetze()
errors = []
sys.excepthook = lambda *e: (errors.append(e[1]), sys.__excepthook__(*e))
tr = main.tr


def wait(ready, seconds=120):
    end = time.time() + seconds
    while not ready():
        assert time.time() < end, "time is up"
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()


def new_disk(kind, player):
    def click():
        m = app.activeModalWidget()
        m.checkBox().setChecked(player)
        next(b for b in m.buttons() if b.text() == tr(kind)).click()

    w.disk = None
    QTimer.singleShot(100, click)
    w.neu()
    assert w.disk, "no new disk"
    assert w.disk.prodos == (kind == "neu_prodos") and bool(w.disk.player()) == player
    assert w.b_sichern.isEnabled()
    p = os.path.join(tmp, f"{kind}{player}" + (".po" if w.disk.prodos else ".dsk"))
    assert w.schreibe(p)
    assert os.path.getsize(p) == (819200 if w.disk.prodos else 143360)
    print("new disk:", tr(kind), "with player" if player else "songs only", main.dk.Disk.oeffne(p).frei(), "free")


for kind in ("neu_dos", "neu_prodos"):
    for player in (True, False):
        new_disk(kind, player)

# ---- a module: sides of the instruments, mute, same widths all the time ----
w.nimm_musik([sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "Binaries", "Examples", "sternenflug.mod")])
x = w.stuecke[0]
widths = set()


def convert():
    w.wandle()
    wait(lambda: widths.add(w.liste.header().sectionSize(2)) or x.stand in ("fertig", "fehler"))
    assert x.stand == "fertig", x.fehler


convert()
rows = range(w.instr.rowCount())
print("instruments:", *(f"{w.instr.item(z, 0).text()}: {w.instr.item(z, 1).text()}" for z in rows), sep="\n   ")
assert rows and all(x.lagen.get(i) for i in x.vorgabe)
i = next(iter(x.vorgabe))
x.instr[i] = "ton"
box = lambda: w.instr.cellWidget(sorted(set(x.vorgabe) | x.ohne).index(i), 3).findChild(QCheckBox)
box().click()
assert x.ohne == {i} and x.stand == "alt"
wait(lambda: box().isChecked())
convert()
assert i not in x.vorgabe and box().isChecked()
box().click()
assert not x.ohne and x.instr == {i: "ton"}, "the choice of the sound is lost"
convert()
assert x.vorgabe[i] == "Ton" and len(widths) == 1, widths

# ---- priority and memory: options of the converter ----
w.f_gewicht.setCurrentIndex(w.f_gewicht.findData("laenge"))
w.einstellung()
w.allgemein(ziel=128)
assert x.stand == "alt" and {"--gewicht", "laenge", "128"} <= set(x.argumente()), x.argumente()
convert()
print(x.text())
assert " K" in x.text()

# ---- a module of 16 minutes, and one that does not fit into the memory ----
with open(os.path.join(ROOT, "Binaries", "Examples", "sternenflug.mod"), "rb") as f:
    m = bytearray(f.read())
m[952:1080] = bytes((list(m[952 : 952 + m[950]]) * 128)[:128])
m[950] = 128
with open(os.path.join(tmp, "long.mod"), "wb") as f:
    f.write(m)
w.nimm_musik([os.path.join(tmp, "long.mod")])
kurz, x = x, w.stuecke[1]
convert()
assert x.dauer > 960 and x.kurz() == main.zeit(x.dauer), x.kurz()
x.fassungen[-1].ganz = "20:00"
assert x.kurz().startswith("⚠︎") and "20:00" in x.text()
w.entferne()
w.liste.topLevelItem(0).setSelected(True)
x = kurz

# ---- songs in the list of the disk, long texts ----
w.auf_disk()
assert w.inhalt.topLevelItem(0).text(1) in ("MP8  48K", "MP8  64K"), w.inhalt.topLevelItem(0).text(1)
app.processEvents()
least = w.minimumSizeHint()
for t in (w.spieler.text, w.l_disk, w.l_start, w.l_ergebnis):
    t.setText("a very long text " * 40)
app.processEvents()
assert w.minimumSizeHint().width() == least.width(), "a long text makes the window wider"
print("smallest window:", least.width(), "x", least.height())
if len(sys.argv) > 1 and sys.argv[1]:
    w.resize(1300, 1050)
    w.melde("Gesichert")
    w.zeige_disk()
    w.gewaehlt()
    app.processEvents()
    w.grab().save(sys.argv[1])
assert not errors
print("window: ok")
