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

ARTEN = (("SONG ", "song"), ("SONG48 ", "song"), ("SONG128 ", "song"), ("M:", "alf"), ("SAMPLE ", "sample"), ("TEST ", "test"), ("BILD ", "bild"))
SYSTEM = ("HELLO", *mw.SPIELER, mw.ALT, "INTRO", "INTRO DATA")  # start menu, players, title of the demo disks
SEITEN48 = 122  # player of the demo disk "Sternenflug 48K"


class Datei:
    def __init__(s, e):
        s.name = mw.Diskette.name(e)
        s.typ = e[2] & 127
        s.gesperrt = bool(e[2] & 128)
        s.sektoren = e[33] | e[34] << 8
        s.vor, s.art = next(((v, a) for v, a in ARTEN if s.name.startswith(v)), ("", "andere"))
        s.titel = s.name[len(s.vor) :].strip()


class DateiP(Datei):
    """File or directory of a ProDOS volume"""

    def __init__(s, e):
        s.name, s.typ, s.gesperrt, s.sektoren = e.name, e.typ, e.gesperrt, e.bloecke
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
        return len(s.D.freie())

    def alle(s):
        """sectors for music and other files, without the start menu and the player"""
        return s.frei() + sum(f.sektoren for f in s.dateien() if f.name not in SYSTEM)

    def lies(s, name):
        return s.D.lies(name)

    def rohdaten(s, name):
        """content for the export; other file types than the ones of the player as whole sectors"""
        e = s.D.finde(name)
        if e[2] & 127 in (1, 2, 4):
            return s.D.inhalt(e)
        return s.D.roh(e)

    def braucht(s, name):
        """names of the samples that a song needs from the disk; a compressed song has its own"""
        try:
            f = s.lies(name)
            return [] if mw.gepackt(f) else mw.song_lesen(f)["samples"]
        except (Fehler, ValueError, IndexError, KeyError, struct.error):
            return []

    def bedarf(s, ohne=()):
        n = set()
        for f in s.dateien():
            if f.art in ("song", "test") and f.name not in ohne:
                n |= set(s.braucht(f.name))
        return n

    def ueberfluessig(s, namen):
        """samples of these songs that nothing needs any more when the songs are gone (ready-made mixtures included)"""
        weg = set()
        for n in namen:
            weg |= set(s.braucht(n))
        bleibt = s.bedarf(namen)
        da = {f.titel for f in s.dateien() if f.art == "sample"}
        weg = (weg & da) - bleibt
        weg |= {x for x in da - bleibt if "+" in x and set(x.split("+")) & weg}
        return sorted("SAMPLE " + x for x in weg if "SAMPLE " + x not in namen)

    def kann_gepackt(s):
        return mw.kann_gepackt(s.D)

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
        if b"\xa9\x3c\xc9\x40\xd0" in bytes(s.D.d[:256]):
            return "48"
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

    def lege_ab(s, song, daten, samples, packen=False):
        """song: name on the disk; daten: content of the file; samples {name: content}; packen: all in one file"""
        with s.aenderung(True):
            if packen and not song.startswith("M:"):
                if song in (f.name for f in s.dateien()):
                    for n in s.ueberfluessig([song]):
                        s.D.loesche(n)
                return s._schreibe({song: (mw.packe_datei(daten, samples), 4)}, song, mw.SCHRITT_GEPACKT)
            weg = s.ueberfluessig([song]) if song in (f.name for f in s.dateien()) else []
            for n in weg:  # samples of the song that is replaced
                if n[7:] not in samples:
                    s.D.loesche(n)
            if song.startswith("M:"):
                return s._schreibe({song: (daten, 1)}, song)
            daten, samples = s._eindeutig(song, daten, samples)
            return s._schreibe({song: (daten, 4), **{"SAMPLE " + n: (b, 4) for n, b in samples.items()}}, song)

    def _schreibe(s, F, song, schritt=mw.SCHRITT):
        da = {f.name: f for f in s.dateien()}
        noetig = sum(-(-len(b) // 256) + -(-(-(-len(b) // 256)) // 122) for b, _ in F.values())
        frei = s.frei() + sum(da[n].sektoren for n in F if n in da)
        if noetig > frei:
            raise Fehler(texte.tr("voll", noetig=noetig, frei=frei))
        for n, (b, t) in F.items():
            s.D.schreibe(n, b, t, schritt if t == 4 else None)

    def _eindeutig(s, song, daten, samples):
        """MOD samples are called after the first three letters of the module (6BE01 ...). When another song on the disk already
        uses such a name for a different sound, the new song gets other names of the same length."""
        da = {f.titel: f.name for f in s.dateien() if f.art == "sample"}
        fremd = s.bedarf([song])
        streit = [n for n in samples if n in da and n in fremd and s.lies(da[n]) != samples[n]]
        if not streit:
            return daten, samples
        if not all(re.fullmatch(r"...\d\d", n) for n in samples):
            raise Fehler(texte.tr("streit", namen=", ".join(streit)))
        for z in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
            um = {n: n[:2] + z + n[3:] for n in samples}
            if not any(x in da for x in um.values()):
                e = daten.index(b"\rDATEN\r")
                k = daten[:e]
                for a, b in um.items():
                    k = k.replace(b"\rSAMPLE=" + a.encode(), b"\rSAMPLE=" + b.encode())
                return k + daten[e:], {um[n]: b for n, b in samples.items()}
        raise Fehler(texte.tr("streit", namen=", ".join(streit)))

    def lade(s, pfad, packen=True, darf=lambda name: True):
        """Put a file of this computer on the disk as it is: a song or sample for MP8, or an ALF song. darf(name) is asked before
        a file is replaced. Returns the name on the disk, None if it was not allowed"""
        import mc16konv

        with open(pfad, "rb") as f:
            b = f.read()
        ordner, n = os.path.split(pfad)
        n = os.path.splitext(n)[0]
        S = {}
        if b[:8] in (b"MC16SONG", b"MC16SMP1"):  # copied from a ProDOS volume with another program
            b = mw.dos(b)
        try:
            if pfad.lower().endswith(".alf"):
                import alf

                alf.analyse(alf.repair(b))
                name, b = "M:" + mc16konv.sauber(n)[:25].strip(), struct.pack("<H", len(b)) + b
            elif b[4:12] == b"MC16SONG":
                k = mw.song_lesen(b)
                m = re.match(r"SONG(48|128)? (.+)", n.upper())  # exported by this program
                name = mw.SYSTEME[k["bedarf"] or 64][2] + (mc16konv.sauber(m[2]) if m else k["titel"])[:21].strip()
                packen = packen or mw.gepackt(b)
                b, S = mw.entpacke_datei(b)
                if S is None:
                    S = {}
                    for x in k["samples"]:
                        p = os.path.join(ordner, mw.dateiname("SAMPLE " + x) + ".bin")
                        if not os.path.exists(p):
                            raise Fehler(f"Sample-Datei fehlt: SAMPLE {x}.bin")
                        with open(p, "rb") as f:
                            S[x] = f.read()
            elif b[4:11] == b"MC16SMP":
                mw.sample_lesen(b)
                name = "SAMPLE " + mc16konv.sauber(re.sub(r"^SAMPLE ", "", n.upper()))[:23].strip()
            else:
                raise ValueError
        except Fehler:
            raise
        except Exception:  # damaged, or something else
            raise Fehler(texte.tr("e_datei", name=os.path.basename(pfad))) from None
        if name in (f.name for f in s.dateien()) and not darf(name):
            return None
        if name.startswith("SAMPLE "):
            if s.prodos:
                raise Fehler(texte.tr("e_sample"))
            with s.aenderung():
                s.D.schreibe(name, b, 4, mw.SCHRITT)
        else:
            s.lege_ab(name, b, S, packen and s.kann_gepackt())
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

    def alle(s):
        """blocks for music and other files, without ProDOS, start menu and player"""
        return s.frei() + sum(e.bloecke for e in s.D.v.alle() if e.pfad not in prodisk.SYSTEM)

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

    def lege_ab(s, song, daten, samples, packen=True):
        with s.aenderung(True):
            if song.startswith("M:"):
                return s.D.schreibe(song, daten, 1)
            s.D.schreibe(song, mw.packe_datei(daten, samples))

    def benenne(s, name, neu):
        with s.aenderung():
            s.D.benenne(name, neu)
