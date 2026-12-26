#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""(2026) VMM - Builds the English DOS 3.3 disk with start menu, MIDI2ALF, player MP8, description and examples.

    python3 build_dos_disk.py ALFMUSIC.dsk --dos your_dos33_disk.dsk      bootable
    python3 build_dos_disk.py ALFMUSIC.dsk                                without DOS

DOS 3.3 belongs to Apple and is not part of this repository. With --dos its three tracks are copied from a
disk image of yours. Without it, boot any DOS 3.3 disk, insert this one and type RUN HELLO.

  HELLO        start menu (hello.bas.txt)          README    description (README.TXT)
  MIDI2ALF     converter, Applesoft part           MIDIKERN  converter, 6502 part
  MP8.MC, AMP  players, started with BRUN          *.MID     examples from midi_examples.py
  SONG/SAMPLE/M: files                             music for the players

Documentation: "5 Converters and Tools.pdf", section 10; "4 MP8 Manual and Internals.pdf", section 7
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("MP8", "../PC Tools", "Demo Songs", "MIDI2ALF", "Common"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import basictok
import build_midi2alf
import build_player
import demo_songs
import mc16werkzeug as mw
import midi_examples
import modbau

REM = lambda src: basictok.tokenize(re.sub(r"(?m)^(\d+\s+REM).*$", r"\1", src))  # leave out comment texts


HELLO = {
    "de": dict(
        titel="  MUSIK FUER DIE ALF MC16  ", mp8="MP8.MC - SONGS MIT SAMPLES", amp="AMP - ORIGINALE ALF-SONGS", karte="(ALF MC16, AB 48K)", inhalt="INHALT DER DISKETTE",
        basic="ZURUECK ZU BASIC", wahl="AUSWAHL (1-", wahl2=", RETURN = 1) ?", laden="LADE", taste="TASTE DRUECKEN", ende="ZURUECK ZUM MENUE:  RUN HELLO",
    ),
    "en": dict(
        titel="  MUSIC FOR THE ALF MC16  ", mp8="MP8.MC - SONGS WITH SAMPLES", amp="AMP - ORIGINAL ALF SONGS", karte="(ALF MC16, 48K OR MORE)", inhalt="CATALOG",
        basic="QUIT TO BASIC", wahl="YOUR CHOICE (1-", wahl2=", RETURN = 1) ?", laden="LOADING", taste="PRESS ANY KEY", ende="TYPE  RUN HELLO  TO RETURN TO THE MENU.",
    ),
}  # fmt: skip


SYSTEME = {
    "DOS": dict(start1="BRUN MP8.MC", start2="BRUN AMP", katalog="CATALOG"),
    "PRODOS": dict(start1="-MP8.MC.SYSTEM", start2="-AMP.SYSTEM", katalog="CAT"),
}


def hello_mp8(lang, system="DOS"):
    """Start menu of the song disks as program file for PC Tools/hello_xx.bin (DOS 3.3) and startup_xx.bin (ProDOS)"""
    src = open(os.path.join(HERE, "hello_mp8.bas.txt")).read()
    texte = {**HELLO[lang], **SYSTEME[system]}
    if system == "PRODOS":
        texte["karte"] = texte["karte"].replace("48K", "64K")
        texte["ende"] = texte["ende"].replace("RUN HELLO", "RUN STARTUP")
    for k, v in texte.items():
        src = src.replace("{" + k + "}", v.center(40) if k == "titel" else v)
    b = REM(src)
    return b if system == "PRODOS" else len(b).to_bytes(2, "little") + b


def hello_demo(gross):
    """Start menu of the demo disks (../Demo Disks), as file content; gross: the title needs 128K"""
    src = open(os.path.join(HERE, "hello_demo.bas.txt")).read()
    b = REM(src.replace("{karte}", "(3 CARDS IN SLOTS 2-4, " + ("128K)" if gross else "48K)")))
    return len(b).to_bytes(2, "little") + b


def convert(folder, *args):
    """Run mc16konv.py; returns {disk file name: (type, content)} read back from a temporary player disk"""
    disk = os.path.join(folder, "t.dsk")
    open(disk, "wb").write(mw.neue_diskette("en", dos=False, spieler=("MP8.MC",)).d)
    tool = os.path.join(HERE, "..", "..", "PC Tools", "mc16konv.py")
    subprocess.run(
        [sys.executable, tool, *args, "--getrennt", "--disk", disk, "-o", folder], check=True, stdout=subprocess.DEVNULL
    )
    d = mw.Diskette(open(disk, "rb").read())
    return {d.name(e): d.inhalt(e) for e in d.dateien()}


def build(dos=None):
    """Returns the disk; dos: content of a DOS 3.3 disk image or None"""
    d = mw.Diskette.neu(dos[: 3 * 4096] if dos else build_midi2alf.boot_message(), ab=3)
    d.basic("HELLO", REM(open(os.path.join(HERE, "hello.bas.txt")).read()))
    text = open(os.path.join(HERE, "README.TXT")).read()
    d.schreibe("README", bytes(ord(c) | 0x80 if c != "\n" else 0x8D for c in text) + b"\0", 0)

    kern, src = build_midi2alf.program(lang="en")
    end = "HIMEM: 38400: END"
    assert end in src
    d.basic("MIDI2ALF", REM(src.replace(end, 'HIMEM: 38400: PRINT D$;"RUN HELLO,D1"')))
    d.binaer("MIDIKERN", 0x2500, kern)
    for name, p in (("MP8.MC", "MP8"), ("AMP", "AMP")):
        d.binaer(name, 0x4000, build_player.dos_file("en", p))

    music = {}
    with tempfile.TemporaryDirectory() as tmp:
        midi = {n: os.path.join(tmp, n.lower() + ".mid") for n in midi_examples.all_files()}
        for n, data in midi_examples.all_files().items():
            d.binaer(n + ".MID", 0x2000, data)
            open(midi[n], "wb").write(data)
        mod = os.path.join(tmp, "sternenflug.mod")
        open(mod, "wb").write(modbau.bau())
        music.update(convert(tmp, mod))
        music.update(convert(tmp, midi["JINGLE BELLS"]))
        music.update(convert(tmp, midi["SILENT NIGHT"], "--alf"))
    music["TEST SAMPLES"] = demo_songs.test()
    for n in ("BASSDRUM+HIHAT", "SNARE+HIHAT"):  # mixtures for one or two cards (Document 4, section 5)
        music["SAMPLE " + n] = demo_songs.sample(n)
    for name in sorted(music, key=lambda n: (n.startswith(("SAMPLE", "TEST")), n)):
        d.schreibe(name, music[name], 1 if name.startswith("M:") else 4)
    return d


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("disk", help="disk image to create")
    a.add_argument("--dos", help="disk image with DOS 3.3")
    o = a.parse_args()
    d = build(open(o.dos, "rb").read() if o.dos else None)
    open(o.disk, "wb").write(d.d)
    for e in d.dateien():
        print(f'{ {0: "T", 1: "I", 2: "A", 4: "B"}[e[2]]} {e[33] | e[34] << 8:03d} {d.name(e)}')
    print(len(d.freie()), "sectors free")


if __name__ == "__main__":
    main()
