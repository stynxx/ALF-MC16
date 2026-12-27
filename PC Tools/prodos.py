# (2026) VMM - Vintage Micro Music
"""ProDOS volumes: read and write disk images with 512-byte blocks (.po, .hdv, .2mg), for example 800K disks.

Documentation: "4 MP8 Manual and Internals.pdf", section 7; "5 Converters and Tools.pdf", section 8.
ALF songs are files of type INT ($FA), see Document 1 ("1 ALF Music File Format.pdf"), section 1."""

import re
import struct

from dos33 import Fehler

TXT, BIN, DIR, INT, BAS, SYS = 0x04, 0x06, 0x0F, 0xFA, 0xFC, 0xFF


def prodos_name(text, belegt=(), laenge=15):
    """A valid ProDOS name for a title: A-Z, 0-9 and periods, first a letter; different from the names in belegt"""
    n = re.sub(r"[^A-Z0-9.]+", ".", text.upper().replace("'", "")).strip(".")
    n = re.sub(r"\.+", ".", n)
    if not n[:1].isalpha():
        n = "S." + n if n else "SONG"
    if len(n) > laenge:  # without small words more of the title remains
        n = ".".join([w for w in n.split(".") if w not in ("THE", "OF", "A", "AND", "TO", "IN")] or [n])
    kurz = n[:laenge].rstrip(".")
    i = 1
    while kurz in belegt:
        i += 1
        kurz = n[: laenge - len(str(i)) - 1].rstrip(".") + "." + str(i)
    return kurz


class Eintrag:
    """Directory entry: block and number of the entry, and its fields"""

    def __init__(s, pfad, ort, e):
        s.pfad, s.ort = pfad, ort
        s.name = pfad.rpartition("/")[2]
        s.art = e[0] >> 4  # storage type: 1-3 file with 0, 1, 2 levels of index blocks, 13 directory
        s.typ = e[16]
        s.key = e[17] | e[18] << 8
        s.bloecke = e[19] | e[20] << 8
        s.eof = e[21] | e[22] << 8 | e[23] << 16
        s.gesperrt = not e[30] & 2
        s.aux = e[31] | e[32] << 8
        s.ordner = s.art == 13


class Volume:
    """d: the image as bytes. A 2MG header stays in front of the blocks. New files get no date, so that the same content
    always gives the same image"""

    def __init__(s, d):
        s.kopf = b""
        d = bytes(d)
        if d[:4] == b"2IMG":
            a = struct.unpack("<I", d[24:28])[0]
            n = struct.unpack("<I", d[28:32])[0] or struct.unpack("<I", d[20:24])[0] * 512
            if struct.unpack("<I", d[12:16])[0] != 1:
                raise Fehler("2MG-Abbild nicht in ProDOS-Reihenfolge")
            s.kopf, s.ende, d = d[:a], d[a + n :], d[a : a + n]
        else:
            s.ende = b""
        s.d = bytearray(d)
        k = s.block(2) if len(d) >= 6 * 512 else b""
        if len(d) % 512 or len(k) != 512 or k[0:2] != b"\0\0" or k[4] >> 4 != 15 or k[35] != 39 or k[36] != 13:
            raise Fehler("Kein ProDOS-Abbild")
        s.anzahl = k[41] | k[42] << 8
        s.karte = k[39] | k[40] << 8
        if s.anzahl * 512 > len(d) or not 2 < s.karte < s.anzahl:
            raise Fehler("ProDOS-Abbild ist unvollstaendig")

    @staticmethod
    def neu(name, bloecke=1600, boot=b""):
        """Empty volume; boot: the first two blocks (start program of ProDOS)"""
        d = bytearray(bloecke * 512)
        d[: len(boot[:1024])] = boot[:1024]
        for b in range(2, 6):
            struct.pack_into("<HH", d, b * 512, b - 1 if b > 2 else 0, b + 1 if b < 5 else 0)
        n = name.encode("ascii")
        k = bytearray(39)
        k[0] = 0xF0 | len(n)
        k[1 : 1 + len(n)] = n
        k[30:39] = struct.pack("<BBBHHH", 0xC3, 39, 13, 0, 6, bloecke)
        d[1028:1067] = k
        belegt = 6 + -(-bloecke // 4096)
        for b in range(belegt, bloecke):
            d[6 * 512 + b // 8] |= 0x80 >> b % 8
        return Volume(d)

    def abbild(s):
        return s.kopf + bytes(s.d) + s.ende

    @property
    def name(s):
        k = s.block(2)
        return k[5 : 5 + (k[4] & 15)].decode("ascii", "replace")

    def block(s, n):
        return bytes(s.d[n * 512 : n * 512 + 512])

    # ---- free blocks ----
    def freie(s):
        return [b for b in range(s.anzahl) if s.d[s.karte * 512 + b // 8] & 0x80 >> b % 8]

    def _nimm(s, n):
        F = s.freie()
        if len(F) < n:
            raise Fehler(f"Volume voll: {n / 2:g} K noetig, {len(F) / 2:g} K frei")
        for b in F[:n]:
            s.d[s.karte * 512 + b // 8] &= ~(0x80 >> b % 8)
            s.d[b * 512 : b * 512 + 512] = bytes(512)
        return F[:n]

    def _gib(s, B):
        for b in B:
            if not 0 < b < s.anzahl:
                raise Fehler("ProDOS-Verzeichnis beschaedigt")
            s.d[s.karte * 512 + b // 8] |= 0x80 >> b % 8

    # ---- directories ----
    def _orte(s, key):
        """All places for entries of the directory with this key block: (block, number); 0 of the key block is its header"""
        n, gesehen = key, set()
        while n:
            if n in gesehen or n >= s.anzahl:
                raise Fehler("ProDOS-Verzeichnis beschaedigt")
            gesehen.add(n)
            yield from ((n, i) for i in range(13) if (n, i) != (key, 0))
            n = struct.unpack_from("<H", s.d, n * 512 + 2)[0]

    def _roh(s, ort):
        a = ort[0] * 512 + 4 + 39 * ort[1]
        return s.d[a : a + 39]

    def _setze(s, ort, e):
        a = ort[0] * 512 + 4 + 39 * ort[1]
        s.d[a : a + 39] = e

    def _key(s, ordner):
        return s.finde(ordner).key if ordner else 2

    def eintraege(s, ordner=""):
        """Entries of one directory in their order"""
        for ort in s._orte(s._key(ordner)):
            e = s._roh(ort)
            if e[0] >> 4:
                n = e[1 : 1 + (e[0] & 15)].decode("ascii", "replace")
                yield Eintrag(f"{ordner}/{n}" if ordner else n, ort, e)

    def alle(s, ordner=""):
        """All entries of a directory and of those in it"""
        for e in s.eintraege(ordner):
            yield e
            if e.ordner:
                yield from s.alle(e.pfad)

    def finde(s, pfad):
        ordner, _, name = pfad.strip("/").upper().rpartition("/")
        e = next((e for e in s.eintraege(ordner) if e.name == name), None)
        if e is None or ordner and not s.finde(ordner).ordner:
            raise Fehler(f'"{pfad}" gibt es nicht auf dem Volume')
        return e

    def gibt_es(s, pfad):
        try:
            return bool(s.finde(pfad))
        except Fehler:
            return False

    def _neuer_ort(s, ordner):
        key = s._key(ordner)
        letzter = key
        for ort in s._orte(key):
            if not s._roh(ort)[0] >> 4:
                return ort
            letzter = ort[0]
        if key == 2:
            raise Fehler("Hauptverzeichnis voll (51 Eintraege): bitte Ordner verwenden")
        b = s._nimm(1)[0]
        struct.pack_into("<H", s.d, letzter * 512 + 2, b)
        struct.pack_into("<HH", s.d, b * 512, letzter, 0)
        o = s.finde(ordner)  # the directory has become longer
        e = s._roh(o.ort)
        e[19:21] = struct.pack("<H", o.bloecke + 1)
        e[21:24] = struct.pack("<I", o.eof + 512)[:3]
        s._setze(o.ort, e)
        return b, 0

    def _zaehle(s, ordner, n):
        a = s._key(ordner) * 512 + 4 + 33
        struct.pack_into("<H", s.d, a, struct.unpack_from("<H", s.d, a)[0] + n)

    def _eintragen(s, pfad, art, typ, key, bloecke, eof, aux):
        ordner, _, name = pfad.rpartition("/")
        if not re.fullmatch(r"[A-Z][A-Z0-9.]{0,14}", name):
            raise Fehler(f'"{name}" ist kein gueltiger ProDOS-Name')
        ort = s._neuer_ort(ordner)
        n = name.encode("ascii")
        e = bytearray(39)
        e[0] = art << 4 | len(n)
        e[1 : 1 + len(n)] = n
        e[16] = typ
        e[17:24] = struct.pack("<HH", key, bloecke) + struct.pack("<I", eof)[:3]
        e[30] = 0xC3
        e[31:33] = struct.pack("<H", aux)
        e[37:39] = struct.pack("<H", s._key(ordner))
        s._setze(ort, e)
        s._zaehle(ordner, 1)
        return ort

    def ordner(s, pfad):
        """Create a directory unless it exists"""
        pfad = pfad.strip("/").upper()
        if not pfad or s.gibt_es(pfad):
            return
        oben, _, name = pfad.rpartition("/")
        s.ordner(oben)
        with s.ganz():
            b = s._nimm(1)[0]
            ort = s._eintragen(pfad, 13, DIR, b, 1, 512, 0)
            k = bytearray(39)
            k[0] = 0xE0 | len(name)
            k[1 : 1 + len(name)] = name.encode("ascii")
            k[16] = 0x75
            k[30:39] = struct.pack("<BBBHHBB", 0xC3, 39, 13, 0, ort[0], ort[1] + 1, 39)
            s._setze((b, 0), k)

    # ---- files ----
    def _bloecke(s, e):
        """(data blocks, index blocks); 0 = block of zeros that is not stored"""
        index = lambda k: [a | b << 8 for a, b in zip(s.block(k)[:256], s.block(k)[256:])]
        n = -(-e.eof // 512)
        if e.art == 1:
            return [e.key], []
        if e.art == 2:
            return index(e.key)[: max(1, n)], [e.key]
        if e.art == 3:
            M = [m for m in index(e.key)[:128]]
            return [x for m in M for x in (index(m) if m else [0] * 256)][:n], [e.key] + [m for m in M if m]
        raise Fehler(f'"{e.pfad}" ist keine normale Datei')

    def lies(s, pfad):
        return s.inhalt(s.finde(pfad))

    def inhalt(s, e):
        return b"".join(s.block(b) if b else bytes(512) for b in s._bloecke(e)[0])[: e.eof].ljust(e.eof, b"\0")

    def schreibe(s, pfad, daten, typ=BIN, aux=0x2000):
        """Write a file; replaces one of the same name. Its blocks follow each other as far as possible"""
        pfad = pfad.strip("/").upper()
        with s.ganz():
            if s.gibt_es(pfad):
                s.loesche(pfad)
            n = max(1, -(-len(daten) // 512))
            if n > 256:
                raise Fehler("Datei zu lang (hoechstens 128 KB)")
            B = s._nimm(n + (n > 1))
            I, B = (B[:1], B[1:]) if n > 1 else ([], B)
            for i, b in enumerate(B):
                s.d[b * 512 : b * 512 + 512] = daten[512 * i : 512 * i + 512].ljust(512, b"\0")
            if I:
                s.d[I[0] * 512 : I[0] * 512 + n] = bytes(b & 255 for b in B)
                s.d[I[0] * 512 + 256 : I[0] * 512 + 256 + n] = bytes(b >> 8 for b in B)
            s._eintragen(pfad, 2 if I else 1, typ, (I or B)[0], n + len(I), len(daten), aux)

    def loesche(s, pfad):
        """Delete a file, or a directory with everything in it"""
        e = s.finde(pfad)
        with s.ganz():
            if e.ordner:
                for x in list(s.eintraege(e.pfad)):
                    s.loesche(x.pfad)
                s._gib({b for b, _ in s._orte(e.key)})
            else:
                B, I = s._bloecke(e)
                s._gib([b for b in B if b] + I)
            r = s._roh(e.ort)
            r[0] = 0
            s._setze(e.ort, r)
            s._zaehle(e.pfad.rpartition("/")[0], -1)

    def benenne(s, pfad, neu):
        e = s.finde(pfad)
        neu = neu.upper()
        if not re.fullmatch(r"[A-Z][A-Z0-9.]{0,14}", neu):
            raise Fehler(f'"{neu}" ist kein gueltiger ProDOS-Name')
        ordner = e.pfad.rpartition("/")[0]
        if any(x.name == neu for x in s.eintraege(ordner)):
            raise Fehler(f'"{neu}" gibt es schon')
        for ort in [e.ort] + [(e.key, 0)] * e.ordner:  # a directory has its name also in its header
            r = s._roh(ort)
            r[0] = r[0] & 0xF0 | len(neu)
            r[1:16] = neu.encode("ascii").ljust(15, b"\0")
            s._setze(ort, r)

    def verschiebe(s, pfad, ordner):
        """Move a file or a directory into another directory ("" = main directory)"""
        e = s.finde(pfad)
        alt, ordner = e.pfad.rpartition("/")[0], ordner.strip("/").upper()
        if ordner == alt:
            return
        if e.ordner and (ordner + "/").startswith(e.pfad + "/"):
            raise Fehler("Ein Ordner kann nicht in sich selbst liegen")
        if any(x.name == e.name for x in s.eintraege(ordner)):
            raise Fehler(f'"{e.name}" gibt es schon')
        with s.ganz():
            r = bytearray(s._roh(e.ort))
            ort = s._neuer_ort(ordner)
            r[37:39] = struct.pack("<H", s._key(ordner))
            s._setze(ort, r)
            s._zaehle(ordner, 1)
            leer = s._roh(e.ort)
            leer[0] = 0
            s._setze(e.ort, leer)
            s._zaehle(alt, -1)
            if e.ordner:  # its header says where its entry is
                k = s._roh((e.key, 0))
                k[35:38] = struct.pack("<HB", ort[0], ort[1] + 1)
                s._setze((e.key, 0), k)

    class _Ganz:
        def __init__(s, v):
            s.v = v

        def __enter__(s):
            s.alt = bytes(s.v.d)

        def __exit__(s, art, *_):
            if art:
                s.v.d[:] = s.alt

    def ganz(s):
        """with volume.ganz(): either all changes or none"""
        return s._Ganz(s)


def files(d):
    """All files of an image: (path, type, auxiliary type, storage type, content)"""
    v = Volume(d)
    for e in v.alle():
        if not e.ordner:
            yield e.pfad, e.typ, e.aux, e.art, (v.inhalt(e) if e.art < 4 else b"")
