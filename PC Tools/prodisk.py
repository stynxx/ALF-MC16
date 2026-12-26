# (2026) VMM - Vintage Micro Music
"""ProDOS volumes with MP8 songs. ProDiskette behaves like dos33.Diskette, so that the converter, mc16werkzeug.py and
VMM Disk Studio treat both kinds alike. Documentation: "4 MP8 Manual and Internals.pdf", section 7.

On the volume                                      name here (as on DOS 3.3 disks)
BIN file that starts with MC16SONG                 SONG, SONG48 or SONG128 and its title (from the line TITEL=)
INT file                                           M: and its name with spaces instead of periods
other file, directory                              its ProDOS name
In front of the name there may be directories: ALF/M:SAINTS. Song files lie on the volume without the DOS header of 4 bytes,
ALF songs without their length. Only compressed songs are possible."""

import os
import re
import struct

import mc16werkzeug as mw
import prodos
from dos33 import Fehler

HIER = os.path.dirname(os.path.abspath(__file__))
START = "STARTUP"
SYSTEM = ("PRODOS", "BASIC.SYSTEM", START, *(n + ".SYSTEM" for n in (*mw.SPIELER, mw.ALT)))  # the files a volume starts with
VORLAGE = "MP8.po"  # the volume in Binaries that ProDOS is taken from


class Datei:
    """File or directory with its name as described above"""

    def __init__(s, e, name, ordner):
        s.eintrag, s.name = e, name
        s.ordner = ordner  # directory it is in
        s.typ = {prodos.BIN: 4, prodos.INT: 1, prodos.BAS: 2, prodos.TXT: 0}.get(e.typ, 4)
        s.ist_ordner, s.gesperrt, s.bloecke = e.ordner, e.gesperrt, e.bloecke


def ist_prodos(d):
    try:
        prodos.Volume(d)
        return True
    except (Fehler, struct.error, IndexError):
        return False


class ProDiskette:
    EINHEIT = 512  # bytes of a block

    def __init__(s, daten):
        s.v = prodos.Volume(daten)
        s.ordner = ""  # directory for names without one

    @property
    def d(s):
        return s.v.d

    def abbild(s):
        return s.v.abbild()

    def _pfad(s, name):
        """(directory, name) of a name; the title behind SONG or M: may contain a /"""
        m = re.match(r"((?:[A-Za-z][A-Za-z0-9.]{0,14}/)*)(.*)$", name)
        return (m[1].rstrip("/").upper() or s.ordner), m[2]

    def dateien(s, ordner=None):
        """Files and directories in one directory"""
        o = s.ordner if ordner is None else ordner
        L, da = [], set()
        for e in s.v.eintraege(o):
            n = e.name
            if e.typ == prodos.INT:
                n = "M:" + n.replace(".", " ")
            elif e.typ == prodos.BIN and e.art in (1, 2):
                k = s.v.block(s.v._bloecke(e)[0][0])
                m = re.match(rb"MC16SONG([56])\r", k)
                t = re.search(rb"\rTITEL=([^\r]*)\r", k)
                if m and t:
                    n = "SONG128 " if m[1] == b"6" else "SONG48 " if b"\rBEDARF=48\r" in k[: k.find(b"\rDATEN\r") + 1] else "SONG "
                    n += t[1].decode("ascii", "replace")
            if n in da:  # two files with the same title
                n += f" ({e.name})"
            da.add(n)
            L.append(Datei(e, n, o))
        return L

    @staticmethod
    def name(e):
        return e.name

    def finde(s, name):
        o, n = s._pfad(name)
        for e in s.dateien(o):
            if n.upper() in (e.name.upper(), e.eintrag.name):
                return e
        raise Fehler(f"Datei nicht gefunden: {name}")

    def roh(s, e):
        return s.v.inhalt(e.eintrag)

    def inhalt(s, e):
        """Content with the header that the file has on a DOS disk"""
        b = s.roh(e)
        if e.name.startswith("M:"):
            return struct.pack("<H", len(b)) + b
        return mw.dos(b) if e.name.startswith("SONG") and b[:8] == b"MC16SONG" else b

    def lies(s, name):
        return s.inhalt(s.finde(name))

    def freie(s, schritt=None):
        return s.v.freie()

    def loesche(s, name):
        s.v.loesche(s.finde(name).eintrag.pfad)

    def neuer_ordner(s, name):
        o, n = s._pfad(name)
        n = prodos.prodos_name(n)
        s.v.ordner(f"{o}/{n}" if o else n)
        return n

    def benenne(s, name, neu):
        """New name; a song also gets the new title"""
        e = s.finde(name)
        if e.name.startswith("SONG"):
            s.schreibe(neu, s.inhalt(e), ersetzt=e)
        else:
            andere = [x.eintrag.name for x in s.dateien(e.ordner) if x.eintrag.name != e.eintrag.name]
            n = prodos.prodos_name(neu[2:] if e.name.startswith("M:") else neu, andere)
            if n != e.eintrag.name:
                s.v.benenne(e.eintrag.pfad, n)

    def verschiebe(s, name, ordner):
        s.v.verschiebe(s.finde(name).eintrag.pfad, ordner)

    def schreibe(s, name, daten, typ=4, schritt=None, ersetzt=None):
        """daten: as on a DOS disk. A file with the same name is replaced"""
        o, n = s._pfad(name)
        try:
            ersetzt = ersetzt or s.finde(name)
        except Fehler:
            pass
        t, aux = prodos.BIN, 0
        m = re.match(r"SONG(48|128)? (.*)", n)
        if n.startswith("M:"):
            titel, t, daten = n[2:], prodos.INT, daten[2:]
        elif m:
            if not mw.gepackt(daten):
                raise Fehler("Unter ProDOS gehen nur komprimierte Songs, ohne --getrennt")
            titel = m[2] + (f".{m[1]}" if m[1] else "")
            daten = re.sub(rb"\rTITEL=[^\r]*\r", lambda _: b"\rTITEL=" + m[2][:21].encode("ascii") + b"\r", daten[4:], count=1)
        elif n.startswith(("SAMPLE ", "TEST ")):
            raise Fehler("Unter ProDOS gehen nur komprimierte Songs, ohne --getrennt")
        else:
            titel = n
        with s.v.ganz():
            if ersetzt:
                s.v.loesche(ersetzt.eintrag.pfad)
            zu = re.sub(r"\.(48|128)$", "", titel)
            belegt = [e.name for e in s.v.eintraege(o)]
            f = prodos.prodos_name(titel, belegt)
            if m and m[1] and not f.endswith("." + m[1]):  # keep the memory size at the end of a long name
                f = prodos.prodos_name(prodos.prodos_name(zu, (), 14 - len(m[1])) + "." + m[1], belegt)
            s.v.schreibe(f"{o}/{f}" if o else f, bytes(daten), t, aux)

    def alf(s, name, roh):
        s.schreibe(name, struct.pack("<H", len(roh)) + roh, 1)

    def alle_dateien(s, ordner=""):
        """Files and directories of the whole volume"""
        for e in s.dateien(ordner):
            yield e
            if e.ist_ordner:
                yield from s.alle_dateien(e.eintrag.pfad)

    def player(s):
        """The players on the volume: {name: program}, see mc16werkzeug.player_auf"""
        return {n: s.v.lies(n + ".SYSTEM") for n in (*mw.SPIELER, mw.ALT) if s.v.gibt_es(n + ".SYSTEM")}

    def setze_player(s, spieler, sprache):
        with s.v.ganz():
            for n in s.player():
                s.v.loesche(n + ".SYSTEM")
            menue = not s.v.gibt_es(START) or bool(re.search(rb"-(MP8|AMP)[.A-Z]*SYSTEM", s.v.lies(START)))
            if not spieler:
                return s._ohne_start() if menue else None
            if not s.v.gibt_es("PRODOS"):  # a volume for songs only becomes bootable
                q = vorlage()
                s.v.d[:1024] = q.d[:1024]
                for n in ("PRODOS", "BASIC.SYSTEM"):  # BASIC first: ProDOS starts the first system program
                    if not s.v.gibt_es(n):
                        s.v.schreibe(n, q.lies(n), prodos.SYS, 0)
            for n in spieler:
                s.v.schreibe(n + ".SYSTEM", mw.player_datei(n, sprache, "prodos"), prodos.SYS, 0x2000)
            if menue:
                s.v.schreibe(START, mw.hello(sprache, spieler, "prodos"), prodos.BAS, 0x801)

    def _ohne_start(s):
        """Remove our start menu. ProDOS goes too, if it is the one of new volumes and no other program needs it"""
        if s.v.gibt_es(START):
            s.v.loesche(START)
        start = ("PRODOS", "BASIC.SYSTEM")
        if any(e.typ in (prodos.SYS, prodos.BAS, prodos.TXT) and e.pfad not in start for e in s.v.alle()):
            return
        q = vorlage()
        if all(s.v.gibt_es(n) and s.v.lies(n) == q.lies(n) for n in start):
            for n in start:
                s.v.loesche(n)


def vorlage():
    """Volume with ProDOS. It belongs to Apple; in this project it is only on the volume MP8.po"""
    for p in (os.path.join(HIER, VORLAGE), os.path.join(HIER, "..", "Binaries", VORLAGE)):
        if os.path.exists(p):
            with open(p, "rb") as f:
                return prodos.Volume(f.read())
    raise Fehler(f"{VORLAGE} fehlt (ProDOS): bitte aus dem Ordner Binaries neben die Programme legen")


def neue_diskette(sprache="de", name="MP8", bloecke=1600, quelle=None, spieler=tuple(mw.SPIELER)):
    """Empty bootable volume with ProDOS, start menu and these players; quelle: volume with ProDOS.
    Without players only a volume for songs, without ProDOS"""
    q = quelle or vorlage()
    v = prodos.Volume.neu(prodos.prodos_name(name), bloecke, bytes(q.d[:1024]))
    if not spieler:
        return ProDiskette(v.abbild())
    v.schreibe("PRODOS", q.lies("PRODOS"), prodos.SYS, 0)
    v.schreibe("BASIC.SYSTEM", q.lies("BASIC.SYSTEM"), prodos.SYS, 0)
    D = ProDiskette(v.abbild())
    D.setze_player(spieler, sprache)
    return D
