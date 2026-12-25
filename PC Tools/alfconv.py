#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
# Converter for the original ALF format, for single files and batches: ALF -> MIDI, MIDI -> ALF, MP3 previews.
#
# Documentation: "5 Converters and Tools.pdf", section 9; format: "1 ALF Music File Format.pdf"
# Commands: nach-midi = to MIDI, nach-alf = to ALF, nach-mp3 = to MP3, liste = list.
# MP3 needs numpy, scipy and ffmpeg; the sound of MIDI files also FluidSynth and a SoundFont.
# The text below is the help shown by the program (German).
"""(2026) VMM - ALF Music Card: zentrales Werkzeug fuer alle Umwandlungen (einzeln oder als Stapel).

  python3 alfconv.py nach-midi  QUELLE... [-o ORDNER]                    ALF -> MIDI
  python3 alfconv.py nach-alf   QUELLE... [-o ORDNER] [--karte mc1|mc16|beide]   MIDI -> ALF
  python3 alfconv.py nach-mp3   QUELLE... [-o ORDNER] [--karte ...]      Kartensimulation bzw. MIDI-Klang
  python3 alfconv.py liste      QUELLE... [--csv DATEI]                  Songs anzeigen

QUELLE: einzelne Datei, Ordner (mit Unterordnern) oder Muster wie "*.mid", beliebig viele.
  ALF-Songs: .alf, Disketten .dsk/.do (DOS 3.3) und .po (ProDOS).  MIDI: .mid/.midi
Aus Disketten waehlt --song "toccata" die passenden Songs (Name oder Titeltext; mehrfach moeglich)."""

import sys
import os
import re
import glob
import argparse
import csv
import subprocess
import shutil
import tempfile
import multiprocessing
import alf
import midi2alf
import alfdrums
import dos33

DISK = (".dsk", ".do", ".po")
MIDI = (".mid", ".midi")


def collect(sources, ext):
    out = []
    for s in sources:
        hits = [s] if os.path.exists(s) else sorted(glob.glob(s, recursive=True))
        if not hits:
            print(f"Nicht gefunden: {s}")
        for h in hits:
            if os.path.isdir(h):
                for root, ds, fs in os.walk(h):
                    ds.sort()
                    out += [os.path.join(root, f) for f in sorted(fs) if f.lower().endswith(ext)]
            elif h.lower().endswith(ext):
                out.append(h)
            else:
                print(f"Uebersprungen (falscher Typ): {h}")
    return list(dict.fromkeys(out))


def load(path):
    """[(name, data)] from .alf or a disk image."""
    if path.lower().endswith(".alf"):
        return [(os.path.splitext(os.path.basename(path))[0], open(path, "rb").read())]
    return list(alf.songs(path))


def wanted(name, titles, pats):
    return not pats or any(p.lower() in (name + " " + " ".join(titles)).lower() for p in pats)


def base(name):
    return re.sub(r" - (nur MC1|MC1|MC16)$", "", alf.safe(name)) or "SONG"


# ---------------- MP3/WAV ----------------
def to_mp3(wav, dest):
    if shutil.which("ffmpeg"):
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                wav,
                "-af",
                "loudnorm=I=-16:TP=-1.5",
                "-ar",
                "44100",
                "-b:a",
                "192k",
                dest + ".mp3",
            ],
            check=True,
        )
        os.remove(wav)
        return dest + ".mp3"
    shutil.move(wav, dest + ".wav")
    return dest + ".wav"


def midi_wav(src, wav, sf):
    import ctypes as C
    import ctypes.util

    lib = ctypes.util.find_library("fluidsynth") or "libfluidsynth.so.3"
    L = C.CDLL(lib)
    P = C.c_void_p

    def fn(n, res, *a):
        f = getattr(L, n)
        f.restype = res
        f.argtypes = a
        return f

    st = fn("new_fluid_settings", P)()
    S = fn("fluid_settings_setstr", C.c_int, P, C.c_char_p, C.c_char_p)
    S(st, b"audio.file.name", wav.encode())
    S(st, b"player.timing-source", b"sample")
    S(st, b"audio.file.type", b"wav")
    fn("fluid_settings_setnum", C.c_int, P, C.c_char_p, C.c_double)(st, b"synth.gain", 0.3)
    fn("fluid_settings_setint", C.c_int, P, C.c_char_p, C.c_int)(st, b"synth.polyphony", 256)
    sy = fn("new_fluid_synth", P, P)(st)
    if fn("fluid_synth_sfload", C.c_int, P, C.c_char_p, C.c_int)(sy, sf.encode(), 1) < 0:
        raise RuntimeError(f"SoundFont nicht lesbar: {sf}")
    pl = fn("new_fluid_player", P, P)(sy)
    fn("fluid_player_add", C.c_int, P, C.c_char_p)(pl, src.encode())
    fn("fluid_player_play", C.c_int, P)(pl)
    r = fn("new_fluid_file_renderer", P, P)(sy)
    status = fn("fluid_player_get_status", C.c_int, P)
    blk = fn("fluid_file_renderer_process_block", C.c_int, P)
    while status(pl) == 1:
        if blk(r) != 0:
            break
    fn("delete_fluid_file_renderer", None, P)(r)


# ---------------- Jobs (one song each, also in parallel) ----------------
def prepare(d, limit):
    d = alf.repair(d)
    info = alf.analyse(d)
    secs = 0
    for dt, _, _ in alf.play(d, info):
        secs += dt
    info["endless"] = secs >= 1799
    if info["endless"]:
        info["maxsec"] = limit
    return d, info, min(secs, limit) if info["endless"] else secs


def render(d, info, card, dest, tausch=False):
    fd, wav = tempfile.mkstemp(".wav")
    os.close(fd)
    alf.audio(wav, d, dict(info, card=card, tausch=tausch))
    return to_mp3(wav, dest)


def job(a):
    kind, src, name, data, dest, o = a
    try:
        return True, name, globals()[kind](src, name, data, dest, o)
    except Exception as e:
        return False, name, f"{type(e).__name__}: {e}"


def do_midi(src, name, d, dest, o):
    d, info, secs = prepare(d, o.endlos)
    drums = not o.ohne_schlagzeug
    alf.midi(dest + ".mid", base(name), d, info, o.pitchbend, not o.ohne_tondrums, drums)
    msg = [f'{info["n"]} Parts, {secs:.0f} s'] + (["endlos, gekuerzt"] if info["endless"] else [])
    if drums:
        msg.append(
            f"{sum(v>0 for _,v in alfdrums.find_drums(d,info,not o.ohne_tondrums).values())} Schlagzeugnoten"
        )
    if o.listing:
        open(dest + ".txt", "w").write(
            "\n".join(
                [name, f'Parts: {info["n"]}  Speed: {info["speed"]}', "Titel: " + " | ".join(info["titles"])]
                + info["listing"]
            )
            + "\n"
        )
    if o.alf:
        open(dest + ".alf", "wb").write(d)
    if o.mp3:
        mid_mp3(dest + ".mid", dest + " - MIDI", o)
    return ", ".join(msg)


def mid_mp3(src, dest, o):
    fd, wav = tempfile.mkstemp(".wav")
    os.close(fd)
    midi_wav(src, wav, o.soundfont)
    return to_mp3(wav, dest)


def do_alf(src, name, card, dest, o):
    data, n, lines, info = midi2alf.convert(
        src, card, o.pitchbend, o.parts, o.tempo, o.titel, not o.ohne_schlagzeug
    )
    open(dest + ".alf", "wb").write(data)
    if o.mp3:
        d, i, _ = prepare(data, o.endlos)
        render(d, i, card, dest, o.kanaltausch)
    return data, f"{card.upper()}: {n} Parts, {len(data)} Bytes" + "".join("\n      " + x for x in info)


def do_mp3(src, name, x, dest, o):
    if x is None:
        return os.path.basename(mid_mp3(src, dest, o))
    d, card = x
    d, info, _ = prepare(d, o.endlos)
    return os.path.basename(render(d, info, card, dest, o.kanaltausch))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def cmd(n, h):
        q = sub.add_parser(n, help=h, description=h)
        q.add_argument("quelle", nargs="+")
        if n != "nach-alf":
            q.add_argument(
                "--song", action="append", help="nur Songs, deren Name oder Titeltext das enthaelt"
            )
        if n != "liste":
            q.add_argument("-o", "--ordner", default=".")
            q.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallele Prozesse")
            q.add_argument(
                "--endlos",
                type=int,
                default=60,
                metavar="S",
                help="Laenge fuer Songs ohne Ende (Standard 60 s)",
            )
            q.add_argument(
                "--kanaltausch", action="store_true", help="links/rechts in der Kartensimulation tauschen"
            )
            q.add_argument(
                "--soundfont",
                default="/usr/share/sounds/sf2/default-GM.sf2",
                help="SoundFont fuer MIDI-Klang",
            )
        return q

    a = cmd("nach-midi", "ALF-Songs in MIDI umwandeln")
    b = cmd("nach-alf", "MIDI in ALF-Songs umwandeln")
    c = cmd("nach-mp3", "Songs als MP3 rendern")
    l = cmd("liste", "Songs auflisten")
    for q in (a, b):
        q.add_argument(
            "--ohne-pitchbend",
            dest="pitchbend",
            action="store_false",
            help="Vierteltoene auf Halbtoene runden",
        )
        q.add_argument("--pitchbend", action="store_true", help=argparse.SUPPRESS, default=True)
        q.add_argument("--ohne-schlagzeug", action="store_true", help="Schlagzeug ganz weglassen")
        q.add_argument("--mp3", action="store_true", help="Ergebnis gleich als MP3 rendern")
    a.add_argument("--ohne-tondrums", action="store_true", help="nur Rauschen als Schlagzeug deuten")
    a.add_argument("--listing", action="store_true", help="Befehlsliste schreiben")
    a.add_argument("--alf", action="store_true", help="Rohdaten .alf mitschreiben")
    a.add_argument(
        "--ohne-dubletten",
        action="store_true",
        help="gleiche Songs (Klang und Titeltext) nur einmal; langsamer",
    )
    b.add_argument("--parts", type=int, default=9, choices=range(1, 10))
    b.add_argument("--tempo", type=int, default=190, help="Taktlaenge 100-255 (Standard 190)")
    b.add_argument("--titel", action="append", help="Titelzeile, bis zu 4-mal")
    b.add_argument("--ohne-diskette", action="store_true", help="kein DOS-3.3-Abbild schreiben")
    for q in (b, c):
        q.add_argument("--karte", choices=["mc1", "mc16", "beide"], default="mc1")
    l.add_argument("--csv")
    o = p.parse_args()
    cards = ["mc1", "mc16"] if getattr(o, "karte", "") == "beide" else [getattr(o, "karte", "mc1")]
    if o.cmd == "nach-alf" and not 100 <= o.tempo <= 255:
        p.error("--tempo: 100 bis 255")
    ext = MIDI if o.cmd == "nach-alf" else DISK + (".alf",) + (MIDI if o.cmd == "nach-mp3" else ())
    paths = collect(o.quelle, ext)
    used = set()
    jobs = []
    errors = 0
    rows = []
    seen = {}
    if o.cmd != "liste":
        os.makedirs(o.ordner, exist_ok=True)

    def dest(name, suffix=""):
        k = 1
        n = name
        while (n + suffix).upper() in used:
            k += 1
            n = f"{name} {k}"
        used.add((n + suffix).upper())
        return os.path.join(o.ordner, n + suffix)

    for path in paths:
        if path.lower().endswith(MIDI):
            nm = base(os.path.splitext(os.path.basename(path))[0])
            if o.cmd == "nach-alf":
                jobs += [("do_alf", path, nm, card, dest(nm, " - " + card.upper()), o) for card in cards]
            elif wanted(nm, [], o.song):
                jobs.append(("do_mp3", path, nm, None, dest(nm, " - MIDI"), o))
            continue
        try:
            S = load(path)
        except Exception as e:
            print(f"FEHLER {path}: {e}")
            errors += 1
            continue
        for name, d in S:
            try:
                d = alf.repair(d)
                info = alf.analyse(d)
            except Exception as e:
                print(f"FEHLER {name} ({path}): {e}")
                errors += 1
                continue
            if not wanted(name, info["titles"], o.song):
                continue
            noise = any(k == 0xCD for k in info["ops"]) and any(
                "FUZZ/RATE 0 96" in x for x in info["listing"]
            )
            if o.cmd == "liste":
                rows.append(
                    [
                        name,
                        os.path.basename(path),
                        info["n"],
                        len(d),
                        "ja" if noise else "",
                        " / ".join(info["titles"]),
                    ]
                )
                continue
            if getattr(o, "ohne_dubletten", False):
                k = alf.fingerprint(d, info)
                if k in seen:
                    print(f"Dublette: {name} = {seen[k]}")
                    continue
                seen[k] = name
            nm = base(name)
            if o.cmd == "nach-midi":
                jobs.append(("do_midi", path, nm, d, dest(nm, " - nur MC1" if noise else ""), o))
            else:
                jobs += [("do_mp3", path, nm, (d, card), dest(nm, " - " + card.upper()), o) for card in cards]
    if o.cmd == "liste":
        for r in rows:
            print(f'{r[0]:30} {r[1][-24:]:24} {r[2]} Parts {r[3]:6} B {"Rauschen" if r[4] else "":8} {r[5]}')
        if o.csv:
            with open(o.csv, "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f, delimiter=";").writerows(
                    [["Name", "Quelle", "Parts", "Bytes", "Rauschen", "Titeltext"]] + rows
                )
        print(len(rows), "Songs")
        return 1 if errors else 0
    if not jobs:
        print("Nichts zu tun.")
        return 1
    done = 0
    disks = {}
    pool = multiprocessing.Pool(min(o.jobs, len(jobs))) if o.jobs > 1 and len(jobs) > 1 else None
    for (kind, _, _, x, target, _), (ok, name, res) in zip(jobs, (pool.imap if pool else map)(job, jobs)):
        if not ok:
            errors += 1
            print(f"  FEHLER {name}: {res}")
            continue
        done += 1
        if kind == "do_alf":
            disks.setdefault(x, []).append((name, res[0]))
            res = res[1]
        print(f"  {os.path.basename(target)}: {res}")
    if pool:
        pool.close()
    if o.cmd == "nach-alf" and not o.ohne_diskette:
        for card, files in disks.items():
            names = set()
            todo = []
            for name, data in files:
                s = "M:" + midi2alf.clean(name)[:28].replace(",", " ")
                k = 1
                while s in names:
                    k += 1
                    s = "M:" + midi2alf.clean(name)[:25].replace(",", " ") + f" {k}"
                names.add(s)
                todo.append((s, data))
            nr = 1
            while todo:
                f = os.path.join(o.ordner, f"ALF_SONGS_{card.upper()}_{nr}.dsk")
                D = dos33.Diskette.neu(ab=1)
                left = []
                for name, data in todo:
                    try:
                        D.alf(name, data)
                    except dos33.Fehler:
                        left.append(name)
                open(f, "wb").write(D.d)
                if len(left) == len(todo):
                    print("Zu gross fuer eine Diskette:", ", ".join(left))
                    os.remove(f)
                    break
                print("  Diskette", os.path.basename(f))
                todo = [t for t in todo if t[0] in left]
                nr += 1
    print(f"Fertig: {done} erzeugt, {errors} Fehler")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
