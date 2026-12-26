# (2026) VMM - Vintage Micro Music
"""Disk images in DOS 3.3 format: 35 tracks, 16 sectors, directory on track 17 (.dsk / .do, 140 KB).

The only place in this project that reads or writes such images. Used by all PC tools, by the build programs of the
disks and by VMM Disk Studio. Documentation: "5 Converters and Tools.pdf", section 8.
"""

import struct

GROESSE = 143360  # bytes of an image
NUR_SONGS = b"VMMSONGS"  # end of the boot sector of a disk without DOS and player: only track 0 is reserved
VTOC = 17 * 4096  # table of contents: track 17, sector 0


class Fehler(Exception):
    """An error that is shown to the user as it is"""


PHYS = (0, 13, 11, 9, 7, 5, 3, 1, 14, 12, 10, 8, 6, 4, 2, 15)  # place of the DOS sectors 0-15 on the track


def folge(schritt):
    """Order of the sectors of a track in which each one lies so many places behind the one before. A program that
    works on a sector before it reads the next one then does not have to wait for a whole turn of the disk."""
    L = []
    p = 15
    while len(L) < 16:
        while PHYS.index(p) in L:
            p = (p + 1) % 16
        L.append(PHYS.index(p))
        p = (p + schritt) % 16
    return L


class Diskette:
    """d: content of the image; ab: first track that may be used for files, if the table of contents says it is free"""

    def __init__(s, daten, ab=3):
        if len(daten) != GROESSE:
            raise Fehler("Kein 140K-Abbild in DOS-Sektorfolge (.dsk/.do)")
        s.d = bytearray(daten)
        s._ab = ab

    @property
    def nur_songs(s):
        """Disk for songs only, without DOS and player"""
        return s.d[256 - len(NUR_SONGS) : 256] == NUR_SONGS

    @property
    def ab(s):
        return 1 if s.nur_songs else s._ab

    EINHEIT = 256  # bytes of a sector

    def abbild(s):
        return bytes(s.d)

    @classmethod
    def neu(cls, system=b"", ab=4):
        """Empty disk. The tracks before ab are reserved for the system (player, DOS 3.3 or a message)"""
        s = cls(bytes(GROESSE), ab)
        d = s.d
        d[: len(system)] = system
        for i in range(14):  # chain of the directory sectors 15 to 1
            o = VTOC + (15 - i) * 256
            d[o + 1], d[o + 2] = 17, 14 - i
        v = VTOC
        d[v + 1 : v + 4] = bytes([17, 15, 3])
        d[v + 6] = 254  # volume number
        d[v + 0x27] = 122  # entries per track/sector list
        d[v + 0x30] = 18
        d[v + 0x31] = 1
        d[v + 0x34 : v + 0x38] = bytes([35, 16, 0, 1])
        for t in range(ab, 35):
            if t != 17:
                d[v + 0x38 + 4 * t : v + 0x3A + 4 * t] = b"\xff\xff"
        return s

    def sek(s, t, k):
        return memoryview(s.d)[(t * 16 + k) * 256 : (t * 16 + k) * 256 + 256]

    # ---- directory ----
    def _alle(s):
        """All 105 places of the directory"""
        t, k = s.d[VTOC + 1], s.d[VTOC + 2]
        n = 0
        while t and n < 16:
            c = s.sek(t, k)
            n += 1
            for i in range(7):
                yield c[11 + 35 * i : 46 + 35 * i]
            t, k = c[1], c[2]

    def eintraege(s):
        """Entries including deleted ones (first byte 255): track, sector, type, 30 characters, length"""
        for e in s._alle():
            if e[0] == 0:
                return
            yield e

    def dateien(s):
        """Entries of the existing files"""
        return [e for e in s.eintraege() if e[0] != 255]

    @staticmethod
    def name(e):
        return "".join(chr(b & 127) for b in e[3:33]).rstrip()

    def finde(s, name):
        for e in s.dateien():
            if s.name(e) == name.upper():
                return e
        raise Fehler(f"Datei nicht gefunden: {name}")

    # ---- reading ----
    def sektoren(s, e):
        """Track/sector lists and data sectors of a file"""
        t, k = e[0], e[1]
        L = []
        S = []
        while t and (t, k) not in L:
            L.append((t, k))
            c = s.sek(t, k)
            S += [(c[i], c[i + 1]) for i in range(12, 256, 2) if c[i]]
            t, k = c[1], c[2]
        return L, S

    def roh(s, e):
        """Whole sectors of a file"""
        return b"".join(bytes(s.sek(*x)) for x in s.sektoren(e)[1])

    def inhalt(s, e):
        """A file with its DOS header (types I and A: length; type B: address, length), without the rest of the last sector"""
        b = s.roh(e)
        if b[4:13] == b"MC16SONG4":  # may be longer than the length in the DOS header can say
            e = b.index(b"\rDATEN\r", 4) + 7
            return b[: e + 3 + 256 + 512 * b[e] + (160 if b"\rINFO=" in b[:e] else 0)]
        if e[2] & 127 in (1, 2):
            return b[: 2 + struct.unpack("<H", b[:2])[0]]
        return b[: 4 + struct.unpack("<H", b[2:4])[0]]

    def lies(s, name):
        return s.inhalt(s.finde(name))

    # ---- free sectors ----
    def frei(s, t, k, setze=None):
        o = VTOC + 0x38 + 4 * t + (0 if k >= 8 else 1)
        m = 1 << (k & 7)
        if setze is not None:
            s.d[o] = s.d[o] | m if setze else s.d[o] & ~m
        return bool(s.d[o] & m)

    def freie(s, schritt=None):
        """Free sectors in the order in which a file gets them; without schritt as DOS does it"""
        spuren = [*range(18, 35), *range(16, s.ab - 1, -1)]
        return [(t, k) for t in spuren for k in (folge(schritt) if schritt else range(15, -1, -1)) if s.frei(t, k)]

    # ---- writing ----
    def loesche(s, name):
        e = s.finde(name)
        L, S = s.sektoren(e)
        for x in L + S:
            s.frei(*x, setze=True)
        e[32] = e[0]
        e[0] = 255

    def schreibe(s, name, daten, typ=4, schritt=None):
        """Write a file (type 0 T, 1 I, 2 A, 4 B; daten with its DOS header); replaces a file of the same name.
        schritt: distance of its sectors, see folge()"""
        name = name.upper()
        alt = bytes(s.d)
        try:
            s.loesche(name)
        except Fehler:
            pass
        ns = -(-len(daten) // 256)
        nl = max(1, -(-ns // 122))
        F = s.freie(schritt)
        if len(F) < ns + nl:
            s.d[:] = alt
            raise Fehler(f"Diskette voll: {ns+nl} Sektoren noetig, {len(F)} frei")
        platz = next((e for e in s._alle() if e[0] in (0, 255)), None)
        if platz is None:
            s.d[:] = alt
            raise Fehler("Verzeichnis voll")
        L, S = F[:nl], F[nl : nl + ns]
        for i, x in enumerate(L):
            c = bytearray(256)
            c[1:3] = bytes(L[i + 1]) if i + 1 < nl else b"\0\0"
            c[5:7] = struct.pack("<H", i * 122)
            for j, y in enumerate(S[i * 122 : i * 122 + 122]):
                c[12 + 2 * j : 14 + 2 * j] = bytes(y)
            s.sek(*x)[:] = c
        for i, x in enumerate(S):
            s.sek(*x)[:] = daten[i * 256 : i * 256 + 256].ljust(256, b"\0")
        for x in L + S:
            s.frei(*x, setze=False)
        platz[:] = (
            bytes([*L[0], typ])
            + bytes(ord(c) | 128 for c in name.ljust(30)[:30])
            + struct.pack("<H", ns + nl)
        )

    def basic(s, name, programm):
        """Applesoft program in tokens"""
        s.schreibe(name, struct.pack("<H", len(programm)) + programm, 2)

    def alf(s, name, song):
        """Original ALF song"""
        s.schreibe(name, struct.pack("<H", len(song)) + song, 1)

    def binaer(s, name, adresse, daten):
        """Binary file with load address"""
        s.schreibe(name, struct.pack("<HH", adresse, len(daten) & 0xFFFF) + daten, 4)
