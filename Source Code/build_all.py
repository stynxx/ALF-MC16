#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
"""Builds everything in "Binaries" from "Source Code" and "PC Tools". Needs only Python 3.

  python3 build_all.py [--check]          --check: only compare, write nothing to "Binaries"

Binaries/MP8.dsk    bootable MP8 with demo songs         Document 4
Binaries/MC16SONGS.dsk      second disk: songs made by the converter  Document 5
Binaries/MIDI2ALF.dsk       MIDI converter for the Apple II (no DOS)  Document 5, section 10
Binaries/ALFMUSIC.dsk       English menu, MIDI2ALF, MP8 (no DOS)  Document 5, section 10
Binaries/ALFMP8.dsk         the same with DOS 3.3, bootable           Document 5, section 10
PC Tools/player_system*.bin the player for new disks                  Document 4
Binaries/MP8.po             ProDOS volume of 800 KB with MP8 and songs  Document 4, section 7
Demos/                      demo disks with title picture and music   Document 4, section 7
Binaries/Examples/          MIDI, MOD and ALF files to try
"""

import contextlib
import filecmp
import io
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "PC Tools")
sys.path[:0] = [
    os.path.join(HERE, d)
    for d in ("MP8", "../PC Tools", "Demo Songs", "MIDI2ALF", "Common", "DOS 3.3 Disk", "Demo Disks")
]
sys.dont_write_bytecode = True


def build(out):
    import build_player
    import demo_songs
    import mc16werkzeug as mw
    import modbau
    import ode_to_joy

    path = lambda *p: os.path.join(out, *p)
    save = lambda p, data: open(p, "wb").write(data)

    # 1. The player itself (tracks 0-3). mc16werkzeug.py needs the file for new disks.
    save(os.path.join(TOOLS, "player_system_en.bin"), build_player.system("en")[0])
    save(os.path.join(TOOLS, "player_system.bin"), build_player.system()[0])
    save(os.path.join(TOOLS, "player_prodos_en.bin"), build_player.prodos_file("en"))
    save(os.path.join(TOOLS, "player_prodos.bin"), build_player.prodos_file("de"))

    import build_dos_disk

    for lang in ("de", "en"):  # start menu of the disks with DOS 3.3
        save(os.path.join(TOOLS, f"hello_{lang}.bin"), build_dos_disk.hello_mp8(lang))
        save(os.path.join(TOOLS, f"startup_{lang}.bin"), build_dos_disk.hello_mp8(lang, "PRODOS"))

    # 2. Examples
    os.makedirs(path("Examples"))
    save(path("Examples", "ode to joy.mid"), ode_to_joy.ode_to_joy_midi())
    save(path("Examples", "sternenflug.mod"), modbau.bau())
    save(path("Examples", "ode example.alf"), ode_to_joy.ode_example())

    # 3. Demo disk
    disk = mw.neue_diskette()
    for name, content in demo_songs.all_files().items():
        disk.schreibe(name, content)
    ode = ode_to_joy.ode_example()
    disk.alf("M:ODE EXAMPLE", ode)
    save(path("MP8.dsk"), disk.d)

    # 4. Song disk, made with the converter exactly as a user would do it
    save(path("MC16SONGS.dsk"), mw.neue_diskette().d)
    tmp = tempfile.mkdtemp()
    for args in (["ode to joy.mid"], ["sternenflug.mod"], ["ode to joy.mid", "--alf"]):
        run(
            [os.path.join(TOOLS, "mc16konv.py"), path("Examples", args[0]), *args[1:]]
            + ["--disk", path("MC16SONGS.dsk"), "-o", tmp]
        )
    shutil.rmtree(tmp)

    # 5. MIDI2ALF as data disk without DOS
    run(
        [
            os.path.join(HERE, "MIDI2ALF", "diskette.py"),
            path("MIDI2ALF.dsk"),
            path("Examples", "ode to joy.mid"),
        ]
    )

    # 6. English disk with menu, converter and player; build_dos_disk.py --dos makes it bootable
    save(path("ALFMUSIC.dsk"), build_dos_disk.build().d)
    with open(os.path.join(HERE, "..", "Binaries", "ALFMP8.dsk"), "rb") as f:  # the same with the DOS that is on it
        save(path("ALFMP8.dsk"), build_dos_disk.build(f.read()).d)

    # 7. ProDOS volume of 800 KB with the songs of all disks; ProDOS itself is taken from the volume that is there
    import prodisk

    P = prodisk.neue_diskette("en")
    songs = lambda D: [(D.name(e), D.lies(D.name(e))) for e in D.dateien() if D.name(e).startswith(("SONG", "M:"))]
    for quelle in (disk, mw.Diskette(open(path("MC16SONGS.dsk"), "rb").read())):
        for name, inhalt in songs(quelle):
            if not name.startswith("M:") and not mw.gepackt(inhalt):
                S = {n: quelle.lies("SAMPLE " + n) for n in mw.song_lesen(inhalt)["samples"]}
                inhalt = mw.packe_datei(inhalt, S)
            P.schreibe(name, inhalt)
    P.neuer_ordner("ALF.SONGS")
    with open(os.path.join(HERE, "..", "Demos", "STERNENPLUS.DSK"), "rb") as f:
        for name, inhalt in songs(mw.Diskette(f.read())):
            if name.startswith("M:"):
                P.schreibe("ALF.SONGS/" + name, inhalt)
    save(path("MP8.po"), P.abbild())



def run(args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True, env=env)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)


def files(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, F in os.walk(root) for f in F)


def main():
    import build_demos

    target = os.path.join(HERE, "..", "Binaries")
    new = os.path.join(tempfile.mkdtemp(), "Binaries")
    os.makedirs(new)
    with contextlib.redirect_stdout(io.StringIO()):
        build(new)
    different = 0
    os.makedirs(os.path.join(new, "..", "Demos"))
    with contextlib.redirect_stdout(io.StringIO()):
        demos = build_demos.bauen()
    for name, content in demos.items():
        with open(os.path.join(new, "..", "Demos", name), "wb") as f:
            f.write(content)
    for f in files(new) + [os.path.join("..", "Demos", name) for name in demos]:
        old = os.path.join(target, f)
        same = os.path.exists(old) and filecmp.cmp(old, os.path.join(new, f), shallow=False)
        different += not same
        if "--check" not in sys.argv and not same:
            os.makedirs(os.path.dirname(old), exist_ok=True)
            shutil.copyfile(os.path.join(new, f), old)
        print("unchanged" if same else "different" if "--check" in sys.argv else "written  ", f)
    shutil.rmtree(os.path.dirname(new))
    return 1 if different and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
