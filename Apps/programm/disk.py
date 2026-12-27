# (2026) VMM - Vintage Micro Music
"""Disk image with everything the user interface needs; reading and writing files is done by mc16werkzeug.Diskette"""
import contextlib
import os
import re
import shutil
import struct

import arbeiter  # noqa: F401 - sets the path to the tools
import mc16werkzeug as mw
import prodisk
import texte
from mc16werkzeug import Fehler

ARTEN = (("SONG ", "song"), ("SONG48 ", "song"), ("SONG128 ", "song"), ("M:", "alf"), ("BILD ", "bild"))
SYSTEM = ("HELLO", *mw.SPIELER, mw.ALT, "INTRO", "INTRO DATA")  # start menu, players, title of the demo disks


class Datei:
    def __init__(s, e):
        s.name = mw.Diskette.name(e)
        s.typ = e[2] & 127
        s.gesperrt = bool(e[2] & 128)
        s.groesse = 256 * (e[33] | e[34] << 8)  # bytes on the disk
        s.vor, s.art = next(((v, a) for v, a in ARTEN if s.name.startswith(v)), ("", "andere"))
        s.titel = s.name[len(s.vor) :].strip()


class DateiP(Datei):
    """File or directory of a ProDOS volume"""

    def __init__(s, e):
        s.name, s.typ, s.gesperrt, s.groesse = e.name, e.typ, e.gesperrt, 512 * e.bloecke
        s.vor, s.art = next(((v, a) for v, a in ARTEN if s.name.startswith(v)), ("", "ordner" if e.ist_ordner else "andere"))
        s.titel = s.name[len(s.vor) :].strip()
        s.pfad = e.eintrag.pfad


class Disk:
    prodos = False

    def __init__(s, daten, pfad=None):
        s.pfad = pfad
        s.D = mw.oeffne(daten) if s.prodos else mw.Diskette(daten)
        s.pruefe()
        s.alt = []  # earlier states for undo
        s.auto = False  # new disk: its players follow its songs, until the user chooses them
        s.ohne = set()  # players that the user does not want on this disk
        s.gesichert = bytes(s.D.d) if pfad else None

    @staticmethod
    def neu(sprache="de", player=True):
        """player=False: a disk for songs only"""
        d = Disk(mw.neue_diskette(sprache, spieler=("MP8.MC",) if player else ()).d)
        d.auto = player
        return d

    @staticmethod
    def oeffne(pfad):
        with open(pfad, "rb") as f:
            d = f.read()
        if prodisk.ist_prodos(d):
            return DiskP(d, pfad)
        if len(d) != 143360 or pfad.lower().endswith(".po"):
            raise Fehler(texte.tr("e_160"))
        return Disk(d, pfad)

    def pruefe(s):
        d = s.D.d
        v = 17 * 4096
        if d[v + 1] != 17 or d[v + 0x34] != 35 or d[v + 0x35] != 16:
            raise Fehler(texte.tr("e_160"))
        try:
            gut = lambda t, k: t < 35 and k < 16
            t, k, n = d[v + 1], d[v + 2], 0
            while t:
                c = s.D.sek(t, k)
                n += 1
                t, k = c[1], c[2]
                if n > 15 or not gut(t, k) or t not in (0, 17):
                    raise ValueError
            for e in s.D.dateien():
                t, k, n = e[0], e[1], 0
                while t:
                    n += 1
                    if n > 10 or not gut(t, k):
                        raise ValueError
                    c = s.D.sek(t, k)
                    if any(not gut(c[i], c[i + 1]) for i in range(12, 256, 2)):
                        raise ValueError
                    t, k = c[1], c[2]
        except (ValueError, IndexError):
            raise Fehler(texte.tr("e_kaputt")) from None

    # ---- content ----
    @property
    def geaendert(s):
        return bytes(s.D.d) != s.gesichert if s.gesichert is not None else bool(s.alt)

    @property
    def name(s):
        return os.path.basename(s.pfad) if s.pfad else texte.tr("unbenannt")

    def dateien(s):
        return [Datei(e) for e in s.D.dateien()]

    def frei(s):
        """bytes"""
        return 256 * len(s.D.freie())

    def alle(s):
        """bytes for music and other files, without the start menu and the player"""
        return s.frei() + sum(f.groesse for f in s.dateien() if f.name not in SYSTEM)

    def lies(s, name):
        return s.D.lies(name)

    def rohdaten(s, name):
        """content for the export; other file types than the ones of the player as whole sectors"""
        e = s.D.finde(name)
        if e[2] & 127 in (1, 2, 4):
            return s.D.inhalt(e)
        return s.D.roh(e)

    def alte_songs(s):
        """names of the songs in an earlier format, which the present player does not know"""
        N = []
        for f in s.dateien():
            if f.art == "song":
                try:
                    if not mw.ist_song(s.lies(f.name)):
                        N.append(f.name)
                except (Fehler, IndexError, struct.error):
                    N.append(f.name)
        return N

    def alter_player(s):
        """is there a player that does not know the present song format?"""
        return mw.alter_player(s.D)

    def version(s):
        """names and versions of the players as text, "" if unknown"""
        V = [(n, mw.player_version(s.D, n)) for n in s.player()]
        return ", ".join("%s V%d.%d" % (n, *v) for n, v in V if v)

    def mit_dos(s):
        """does DOS 3.3 start from this disk, with the player as a file?"""
        return not mw.hat_startplayer(s.D)

    def player(s):
        """names of the players on this disk; mw.ALT = the earlier MP8 for all songs"""
        return list(mw.player_auf(s.D))

    def fehlt(s):
        """players that are missing for the songs"""
        return mw.fehlt(s.D)

    def eigenes_menue(s):
        return mw.eigenes_menue(s.D)

    def startart(s):
        P = mw.player_auf(s.D)
        if not P:
            return "dos"
        if s.sprache():
            return "aktuell"
        if s.eigenes_menue():
            return "anders"  # demo disks and the one with MIDI2ALF keep their players
        if s.mit_dos():
            return "alt"
        # an earlier MP8 or Player 8; disks with a title picture have their own version
        t = bytes(b & 127 for b in b"".join(P.values()))
        if re.search(rb"ALF MC16 PLAYER 8|(MP8|MP8\.MC|AMP) V", t) and not s.hat_bild():
            return "alt"
        return "anders"

    def _aktuell(s, name, sprache):
        """program of the current version as it is on this kind of disk"""
        if mw.hat_startplayer(s.D) and not any(f.name == name for f in s.dateien()):
            return mw.spuren_lesen(mw.player_spuren(name, sprache))
        return mw.player_datei(name, sprache)

    def sprache(s):
        """language of the current players, None = there are others"""
        P = mw.player_auf(s.D)
        if not P or mw.ALT in P:
            return None
        return next((x for x in ("de", "en") if all(b == s._aktuell(n, x) for n, b in P.items())), None)

    def hat_bild(s):
        return any(f.art == "bild" for f in s.dateien())

    def titelmusik(s):
        """the first song of a disk with a title picture is played at the start"""
        return next((f.name for f in s.dateien() if f.art == "song"), None) if s.hat_bild() else None

    # ---- changes; every method either changes everything or nothing ----
    @contextlib.contextmanager
    def aenderung(s, songs=False):
        """songs: the players follow the songs, see passe_an"""
        vor = bytes(s.D.d)
        try:
            yield
            if songs:
                s.passe_an(texte.sprache)
        except Exception:
            s.D.d[:] = vor
            raise
        if bytes(s.D.d) != vor:
            s.alt.append(vor)
            del s.alt[:-50]

    def widerrufe(s):
        if s.alt:
            s.D.d[:] = s.alt.pop()

    def erneuere(s, sprache="de"):
        with s.aenderung():
            mw.erneuere(s.D, sprache)

    def waehle_player(s, spieler, sprache="de"):
        """exactly these players, chosen by the user; none: disk for songs only"""
        with s.aenderung():
            mw.setze_player(s.D, spieler, s.sprache() or sprache)
        s.auto = False
        s.ohne = set(mw.SPIELER) - set(spieler)

    def passe_an(s, sprache="de"):
        """after a change of the songs: put the players on the disk that they need. Only on a new disk others are removed"""
        P, N = set(s.player()), set(mw.noetig(s.D))
        if not P or mw.ALT in P or s.eigenes_menue():
            return
        soll = N or {"MP8.MC"} if s.auto else P | N - s.ohne
        if soll != P:
            mw.setze_player(s.D, soll, s.sprache() or sprache)

    def zu_dos(s, sprache="de"):
        """the same files on a disk with DOS 3.3 and start menu"""
        with s.aenderung():
            s.D.d[:] = mw.zu_dos(s.D, sprache).d

    def lege_ab(s, song, daten):
        """song: name on the disk; daten: content of the file"""
        with s.aenderung(True):
            alt = next((f.groesse for f in s.dateien() if f.name == song), 0)
            n = -(-len(daten) // 256)
            noetig, frei = 256 * (n + -(-n // 122)), s.frei() + alt
            if noetig > frei:
                raise Fehler(texte.tr("voll", noetig=texte.kb(noetig), frei=texte.kb(frei)))
            alf = song.startswith("M:")
            s.D.schreibe(song, daten, 1 if alf else 4, None if alf else mw.SCHRITT)

    def lade(s, pfad, darf=lambda name: True):
        """Put a file of this computer on the disk as it is: a song for MP8.MC or an ALF song. darf(name) is asked before
        a file is replaced. Returns the name on the disk, None if it was not allowed"""
        import mc16konv
        import mp8song

        with open(pfad, "rb") as f:
            b = f.read()
        n = os.path.splitext(os.path.basename(pfad))[0]
        try:
            if pfad.lower().endswith(".alf"):
                import alf

                alf.analyse(alf.repair(b))
                name, b = "M:" + mc16konv.sauber(n)[:25].strip(), struct.pack("<H", len(b)) + b
            else:
                k = mp8song.lies(b)
                m = re.match(r"SONG(48|128)? (.+)", n.upper())  # exported by this program
                name = mw.songname((mc16konv.sauber(m[2]) if m else k.titel)[:21].strip(), k.system)
                if b[:4] == b"MC16":  # copied from a ProDOS volume with another program
                    b = mw.dos(b)
        except Fehler:
            raise
        except Exception:  # damaged, or something else
            raise Fehler(texte.tr("e_datei", name=os.path.basename(pfad))) from None
        if name in (f.name for f in s.dateien()) and not darf(name):
            return None
        s.lege_ab(name, b)
        return name

    def loesche(s, namen):
        weg = {n.removesuffix(".SYSTEM") for n in namen} & set(mw.SPIELER)
        if weg:  # also changes the start menu
            s.waehle_player([n for n in s.player() if n not in weg])
            namen = [n for n in namen if n.removesuffix(".SYSTEM") not in weg]
        with s.aenderung(True):
            for n in namen:
                s.D.loesche(n)

    def uebernimm(s, pfad):
        """all songs of another disk; returns their names"""
        with open(pfad, "rb") as f:
            d = f.read()
        if len(d) != 143360 and not prodisk.ist_prodos(d):
            raise Fehler(texte.tr("e_160"))
        with s.aenderung(True):
            return mw.uebernimm(s.D, mw.oeffne(d))

    def benenne(s, name, neu):
        with s.aenderung():
            e = s.D.finde(name)
            e[3:33] = bytes(ord(c) | 128 for c in neu.ljust(30)[:30])

    def sichere(s, pfad):
        """returns True when the previous version was kept as .bak"""
        bak = False
        if os.path.exists(pfad) and not os.path.exists(pfad + ".bak"):
            shutil.copyfile(pfad, pfad + ".bak")
            bak = True
        with open(pfad + ".neu", "wb") as f:
            f.write(s.D.abbild())
        os.replace(pfad + ".neu", pfad)
        s.pfad = pfad
        s.gesichert = bytes(s.D.d)
        return bak


class DiskP(Disk):
    """ProDOS volume. The list shows one directory, s.D.ordner"""

    prodos = True

    @staticmethod
    def neu(sprache="de", player=True):
        d = DiskP(prodisk.neue_diskette(sprache, spieler=("MP8.MC",) if player else ()).abbild())
        d.auto = player
        return d

    def pruefe(s):
        try:
            for e in s.D.v.alle():
                if not e.ordner and e.art < 4 and any(b >= s.D.v.anzahl for L in s.D.v._bloecke(e) for b in L):
                    raise ValueError
        except (Fehler, ValueError, IndexError, struct.error):
            raise Fehler(texte.tr("e_kaputt")) from None

    @property
    def ordner(s):
        return s.D.ordner

    def oeffne_ordner(s, name):
        """name of a directory in the list, ".." = back"""
        s.D.ordner = s.D.ordner.rpartition("/")[0] if name == ".." else s.D.finde(name).eintrag.pfad

    def neuer_ordner(s, name):
        with s.aenderung():
            s.D.neuer_ordner(name)

    def alle_ordner(s):
        return [e.pfad for e in s.D.v.alle() if e.ordner]

    def verschiebe(s, namen, ziel):
        """files and folders of the current directory to the directory ziel, "" = main directory"""
        with s.aenderung():
            for n in namen:
                s.D.verschiebe(n, ziel)

    def dateien(s):
        return [DateiP(e) for e in s.D.dateien()]

    def frei(s):
        return 512 * len(s.D.freie())

    def alle(s):
        """bytes for music and other files, without ProDOS, start menu and player"""
        return s.frei() + 512 * sum(e.bloecke for e in s.D.v.alle() if e.pfad not in prodisk.SYSTEM)

    def rohdaten(s, name):
        return s.lies(name)

    def _aktuell(s, name, sprache):
        return mw.player_datei(name, sprache, "prodos")

    def hat_bild(s):
        return False

    def widerrufe(s):
        super().widerrufe()
        while s.D.ordner and not s.D.v.gibt_es(s.D.ordner):  # the directory was new
            s.D.ordner = s.D.ordner.rpartition("/")[0]

    def lege_ab(s, song, daten):
        with s.aenderung(True):
            s.D.schreibe(song, daten, 1 if song.startswith("M:") else 4)

    def benenne(s, name, neu):
        with s.aenderung():
            s.D.benenne(name, neu)
