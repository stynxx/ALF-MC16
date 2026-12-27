#!/usr/bin/env python3
# (2026) VMM - Vintage Micro Music
# Disk and file tool for MP8.MC and AMP. The song format itself is in mp8song.py.
#
# Documentation: "5 Converters and Tools.pdf", section 8 (commands)
# Song format:   "2 MC16 Song and Sample Format.pdf"
# Disk layout:   "4 MP8 Manual and Internals.pdf", section 7
#
# Commands: neu = new disk, liste = list, hole = get, setze = put, loesche = delete,
# text = song to text, sample/wav = WAV to sample and back.
# The text below is the help shown by the program (German).
"""(2026) VMM - Werkzeug fuer die Song- und Sample-Dateien des MC16-Players (nur Python 3, keine Zusatzpakete).

  neu     DISK.dsk [en] [MP8.MC] [AMP] [ohne-dos]
                                            startfaehige Diskette mit DOS 3.3, Startmenue und Playern anlegen, ohne Songs.
                                            MP8.MC spielt Songs mit Samples, AMP originale ALF-Songs; ohne Angabe beide.
                                            en = englisch; ohne-dos = der Player startet ohne DOS, 44 Sektoren mehr frei
  neu     DISK [en] nur-songs               Diskette nur fuer Songs, ohne Player und Startmenue (DOS 3.3 oder ProDOS), fuer Laufwerk 2
  player  DISK [en] nur-songs               Player und Startmenue entfernen
  player  DISK [en] [MP8.MC] [AMP]          diese Player in neuester Fassung auf die Diskette, andere entfernen; ohne Angabe die,
                                            die ihre Songs brauchen
  neu     DISK.po [en] [1600]               dasselbe mit ProDOS, Zahl der Bloecke (1600 = 800 KB); laeuft ab 64K
  ordner  DISK.po "NAME"                    ProDOS: Ordner anlegen
  uebernimm DISK QUELLE [ORDNER]            alle Songs einer anderen Diskette dazulegen; ORDNER nur bei ProDOS
  dos     DISK.dsk [en]                     Diskette ohne DOS in eine mit DOS 3.3 und Startmenue umwandeln
  liste   DISK.dsk                          Inhaltsverzeichnis zeigen
  hole    DISK.dsk "DATEINAME" ziel.bin     Datei aus der Diskette holen
  verschiebe DISK.po "NAME" [ORDNER]        ProDOS: Datei in einen Ordner legen, ohne ORDNER ins Hauptverzeichnis
  setze   DISK.dsk "DATEINAME" quelle.bin   Datei auf die Diskette schreiben (ersetzt eine gleichnamige)
  loesche DISK.dsk "DATEINAME"              Datei loeschen
  text    song.bin song.txt                 Notenlisten eines Songs als lesbarer Text
  sample  klang.wav sample.bin              WAV (16 Bit PCM) in Sample-Datei wandeln
  wav     sample.bin klang.wav              Sample-Datei in WAV wandeln

Dateinamen auf der Diskette: Songs "SONG <Titel>" (64K), "SONG48 <Titel>" (48K), "SONG128 <Titel>" (128K), originale ALF-Songs "M:<Name>" (Typ I). Auf ProDOS-Disketten (.po, .hdv, .2mg) gelten dieselben Namen,
auf Wunsch mit Ordner davor: "ALF/M:SAINTS".
"""

import os
import re
import struct
import sys
import wave

from dos33 import Diskette, Fehler
import mp8song
from mp8song import CPU, PEGEL, RATE, TAKTE, UHR, dos, ist_song  # noqa: F401

HIER = os.path.dirname(os.path.abspath(__file__))
SCHRITT = 6  # distance of the sectors on the disk: measured, shortest loading time of the player


def dateiname(titel):
    """Title as file name for this computer; Windows does not allow these characters"""
    return re.sub(r'[<>:"/\\|?*]', "-", titel).rstrip(" .") or "SONG"


def teiler(f):
    """Divisor of the timer for a frequency in Hz"""
    return max(1, min(65535, round(UHR / f)))


# ---------- Disk with the players (Document 4, section 7) ----------
# name on the disk: beginning of the files with the program (from Source Code/MP8/build_player.py), beginnings of the files it plays
SPIELER = {"MP8.MC": ("mp8mc", ("SONG ", "SONG48 ", "SONG128 ")), "AMP": ("amp", ("M:",))}
ALT = "MP8"  # up to version 1.5 one program for both kinds of songs


def _lies(name):
    with open(os.path.join(HIER, name), "rb") as f:
        return f.read()


def player_datei(name, sprache="de", system="dos"):
    """Program of a player with German ("de") or English ("en") screen texts for "dos" (DOS 3.3) or "prodos" """
    return _lies(f"{SPIELER[name][0]}_{system}_{sprache}.bin")


def player_dos33(name, sprache="de"):
    """The program as content of a DOS 3.3 file"""
    return dos(player_datei(name, sprache), 0x4000)


def spuren_lesen(d):
    """Tracks 0-3 in the order of the program: the sectors of a track lie on the disk in reverse order"""
    return b"".join(d[(16 * a + 15 - i) * 256 :][:256] for a in range(4) for i in range(16))


def player_spuren(name, sprache="de"):
    """The same program as tracks 0-3 of a disk that starts it without DOS: the last page of the file is the boot sector"""
    p = player_datei(name, sprache)
    b = p[:-256].ljust(63 * 256, b"\0")
    return spuren_lesen(b[: 15 * 256] + p[-256:] + b[15 * 256 :])


def hello(sprache="de", spieler=tuple(SPIELER), system="dos"):
    """Start menu for these players, an Applesoft program (Source Code/DOS 3.3 Disk/hello_mp8.bas.txt). It has a variable for
    every player: 1 = show it"""
    b = _lies(f"{'hello' if system == 'dos' else 'startup'}_{sprache}.bin")
    for v, n in ((b"M1\xd0", "MP8.MC"), (b"A1\xd0", "AMP")):
        assert b.count(v) == 1
        b = b.replace(v + b"1", v + (b"1" if n in spieler else b"0"))
    return b


def dos_spuren():
    """Tracks 0-2 with DOS 3.3. It belongs to Apple; in this project it is only on the disk ALFMP8.dsk"""
    for p in (os.path.join(HIER, "ALFMP8.dsk"), os.path.join(HIER, "..", "Binaries", "ALFMP8.dsk")):
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f.read(3 * 4096)
    raise Fehler("ALFMP8.dsk fehlt (DOS 3.3): bitte aus dem Ordner Binaries neben die Programme legen")


def oeffne(d):
    """Disk image -> Diskette (DOS 3.3) or ProDiskette (ProDOS volume)"""
    import prodisk

    if len(d) != 143360 or prodisk.ist_prodos(d):
        return prodisk.ProDiskette(d)
    return Diskette(d)


def neue_diskette(sprache="de", dos=True, spieler=tuple(SPIELER)):
    """Empty bootable disk: with DOS 3.3, start menu and these players, or without DOS. Then the first player starts from tracks 0-3,
    and the others are files that it can load. Without players: only for songs, booting it shows a message"""
    if not spieler:
        return Diskette.neu(_lies(f"songdisk_{sprache}.bin"), ab=1)
    if dos:
        D = Diskette.neu(dos_spuren(), ab=3)
        D.schreibe("HELLO", hello(sprache, spieler), 2)
    else:
        D = Diskette.neu(player_spuren(spieler[0], sprache))
        spieler = spieler[1:]
    for n in spieler:
        D.schreibe(n, player_dos33(n, sprache))
    return D


def hat_startplayer(D):
    """Does a player of its own start from this disk, without DOS?"""
    if hasattr(D, "player"):  # ProDOS
        return False
    return any(x in bytes(b & 127 for b in D.d[:256]) for x in (b"MP8 ", b"MC16-PLAYER", b"AMP WIRD", b"AMP IS"))


def startmenue(D):
    """The start program HELLO of a DOS 3.3 disk"""
    return next((D.roh(e) for e in D.dateien() if D.name(e) == "HELLO" and e[2] & 127 == 2), b"")


def _unser_menue(H):
    return b"BRUN MP8" in H or b"BRUN AMP" in H


def zu_dos(D, sprache="de", spieler=None):
    """Returns a disk with DOS 3.3, start menu, these players (None: those that its songs need) and the same files.
    spieler=(): a disk for songs only"""
    neu = neue_diskette(sprache, spieler=(noetig(D) or ("MP8.MC",)) if spieler is None else spieler)
    menue = _unser_menue(startmenue(D))
    for e in D.dateien():
        if D.name(e) in (*SPIELER, ALT) or D.name(e) == "HELLO" and menue:
            continue
        b = D.roh(e)
        song = e[2] & 127 == 4 and D.name(e).startswith("SONG")
        neu.schreibe(D.name(e), b, e[2], SCHRITT if song else None)
    return neu


def player_auf(D):
    """The players on a disk: {name: program}. ALT = the earlier one for all songs"""
    if hasattr(D, "player"):
        return D.player()
    P = {}
    if hat_startplayer(D):
        b = spuren_lesen(bytes(D.d[:16384]))
        n = re.search(rb"(MP8\.MC|AMP) V\d", b)
        P[n[1].decode() if n else ALT] = b
    for e in D.dateien():
        if D.name(e) in (*SPIELER, ALT) and e[2] & 127 == 4:
            P.setdefault(D.name(e), D.inhalt(e)[4:])
    return P


def noetig(D):
    """The players that the songs of a disk need, on a ProDOS volume in all directories"""
    N = [D.name(e) for e in (D.alle_dateien() if hasattr(D, "player") else D.dateien())]
    return tuple(s for s, (_, vor) in SPIELER.items() if any(n.startswith(vor) for n in N))


def fehlt(D):
    """The players that are missing for the songs of a disk. A disk without any player is meant for the second drive"""
    P = player_auf(D)
    alt = ("MP8.MC",) if alter_player(D) and not eigenes_menue(D) else ()
    return () if not P else tuple(s for s in noetig(D) if s in alt or s not in P and (ALT not in P or s in alt))


def eigenes_menue(D):
    """Disks with more programs in their start menu (demo disks, MIDI2ALF): it stays as it is"""
    H = b"" if hasattr(D, "player") else startmenue(D)
    return b"MIDI2ALF" in H or b"INTRO" in H


def setze_player(D, spieler, sprache="de"):
    """Put the current version of these players on the disk, remove the others and adapt the start menu. The kind of disk stays.
    Without players it becomes a disk for songs only, and back"""
    spieler = tuple(s for s in SPIELER if s in spieler)
    if hasattr(D, "player"):
        return D.setze_player(spieler, sprache)
    if eigenes_menue(D) and (ALT in player_auf(D) or set(player_auf(D)) != set(spieler)):
        raise Fehler("Diese Diskette hat ein eigenes Startmenue und behaelt ihre Player")
    if D.nur_songs and not spieler:
        return
    if D.nur_songs or not spieler and (hat_startplayer(D) or _unser_menue(startmenue(D))):
        D.d[:] = zu_dos(D, sprache, spieler).d
        return
    vor = bytes(D.d)
    try:
        for n in (*SPIELER, ALT):
            if any(D.name(e) == n for e in D.dateien()):
                D.loesche(n)
        if hat_startplayer(D):
            p = player_spuren(spieler[0], sprache)
            D.d[: len(p)] = p
            spieler = spieler[1:]
        for n in spieler:
            D.schreibe(n, player_dos33(n, sprache))
        if _unser_menue(startmenue(D)) and not eigenes_menue(D):
            D.schreibe("HELLO", hello(sprache, spieler), 2)
    except Fehler:
        D.d[:] = vor
        raise


def erneuere(D, sprache="de"):
    """Put the current versions on the disk: of the players that are there, and of those that its songs need"""
    P = set(player_auf(D)) | set(noetig(D))
    setze_player(D, [s for s in SPIELER if s in P] or ["MP8.MC"], sprache)


def alter_player(D):
    """Is there a player for songs on this disk that does not know the present song format (before MP8.MC 2.1)?"""
    P = player_auf(D)
    return (ALT in P or "MP8.MC" in P) and (player_version(D) or (0, 0)) < (2, 1)


def player_version(D, name=None):
    """Version of a player on this disk, e.g. (1, 6); without name: of the one for songs with samples, also of an earlier one.
    None if there is none, or if it is older than MP8"""
    P = player_auf(D)
    b = P.get(name or ("MP8.MC" if "MP8.MC" in P else ALT), b"")
    v = re.search(rb"(?:MP8|MP8\.MC|AMP) V(\d+)\.(\d+)", b)
    return (int(v[1]), int(v[2])) if v else None


# ---------- Songs and samples ----------
def kb(n):
    """Bytes as kilobytes, exactly: 11328 -> "11,06"; whole sectors have at most two decimals"""
    return f"{n / 1024:.2f}".rstrip("0").rstrip(".").replace(".", ",")


VORNE = ("SONG ", "SONG48 ", "SONG128 ")  # first word of the file names of songs: for 64K, 48K and 128K


def songname(titel, system=64):
    return {48: "SONG48 ", 128: "SONG128 "}.get(system, "SONG ") + titel


def musik_von(Q, ordner=""):
    """Songs and ALF songs of a disk in all directories: (name on the disk, content)"""
    for e in Q.dateien(ordner) if hasattr(Q, "player") else Q.dateien():
        n = Q.name(e)
        if getattr(e, "ist_ordner", False):
            yield from musik_von(Q, e.eintrag.pfad)
        elif n.startswith("M:"):
            yield n, Q.inhalt(e)
        elif n.startswith("SONG"):
            f = Q.inhalt(e)
            if ist_song(f):
                yield n, f


def uebernimm(D, Q):
    """Copy all music of disk Q to disk D, on a ProDOS volume to its current directory. Songs that are already there with the
    same name are replaced. Songs in earlier formats stay behind. Returns the names"""
    namen = []
    for n, f in musik_von(Q):
        D.schreibe(n, f, 1 if n[:2] == "M:" else 4, schritt=None if n[:2] == "M:" else SCHRITT)
        namen.append(n)
    return namen


# Sample files are used on the PC only: PC Tools/Samples, and inside of songs for VMM Editor
def sample_datei(b):
    """b: bytes in DAC format (magnitude on the DAC curve, bit 0 = sign: even +, odd -). See Document 5, section 10."""
    if not 0 < len(b) <= 0x9000:
        raise Fehler("Sample leer oder zu lang")
    return dos(b"MC16SMP1" + bytes([TAKTE, 0]) + struct.pack("<H", len(b)) + bytes(b))


def sample_lesen(f):
    if f[4:11] != b"MC16SMP":
        raise Fehler("Keine Sample-Datei")
    return f[16 : 16 + struct.unpack("<H", f[14:16])[0]]


def song_text(f):
    """The note lists of a song as text, for reading"""
    s = mp8song.lies(f)
    A = [f"# {s.titel}: {s.zeit}, {len(s.stereo)} Stimmen ({s.stereo}), Sample-Spuren ({s.spuren}), {s.seiten} Seiten Songdaten"]
    A.append(f"# Zeiten und Dauern in Takten zu {1000 * mp8song.TICK:.2f} ms. I = Instrument (Lage in den Huellkurven), L = Lautstaerke, H = Huellkurve ab Lage")
    A += [f"INFO {z}" for z in s.text]
    A += [f"SAMPLE {n + 1}: {len(b) // 256} Seiten, {len(b) / RATE:.2f} s" for n, b in enumerate(s.samples)]
    for nr in range(mp8song.SPUREN + len(s.stereo)):
        L = [(t, c, w) for t, c, w in s.ereignisse(nr)]
        if nr < mp8song.SPUREN and all(c == mp8song.RUHE for _, c, _ in L):
            continue
        A += ["", f"SPUR {nr + 1}" if nr < mp8song.SPUREN else f"STIMME {nr - mp8song.SPUREN + 1}"]
        zeile = []
        for t, c, w in L:
            if c < mp8song.RUHE:
                zeile.append({mp8song.INSTR: "I", mp8song.LAUT: "L", mp8song.LAGE: "H"}[c] + str(w))
                continue
            d = w & 127
            if c == mp8song.RUHE:
                was = "PAUSE" if not zeile else "WEITER"
            elif nr < mp8song.SPUREN:
                was = f"SAMPLE {c - mp8song.NOTE + 1}"
            else:
                was = f"{'BINDE' if w & mp8song.BINDUNG else 'TON'} {s.teiler[c]} ({UHR / s.teiler[c]:.1f} HZ)"
            A.append(f"{t:6d} {d:4d}  " + " ".join([was, *zeile]))
            zeile = []
    return "\n".join(A) + "\n"


def wav_sample(pfad):
    with wave.open(pfad) as w:
        if w.getsampwidth() != 2:
            raise Fehler("Nur 16-Bit-WAV")
        c, r, n = w.getnchannels(), w.getframerate(), w.getnframes()
        a = struct.unpack(f"<{n*c}h", w.readframes(n))
    x = [sum(a[i : i + c]) / c for i in range(0, len(a), c)]
    sp = max(map(abs, x)) or 1
    q = r / RATE
    out = bytearray()
    for i in range(int(len(x) / q)):  # average over one sample step (simple low-pass filter)
        a0, a1 = i * q, (i + 1) * q
        y = 0
        j = int(a0)
        while j < a1 and j < len(x):
            y += x[j] * (min(a1, j + 1) - max(a0, j))
            j += 1
        y = y / q / sp * 0.97 * PEGEL[255]
        g = y < 0
        b = min(range(g, 256, 2), key=lambda v: abs(PEGEL[v] - abs(y)))
        out.append(b)
    return sample_datei(out)


def schreibe_wav(pfad, kanaele, rate, daten):
    """daten: 16-bit values as bytes"""
    with wave.open(pfad, "wb") as w:
        w.setparams((kanaele, 2, round(rate), 0, "NONE", ""))
        w.writeframes(daten)


def sample_wav(f, pfad):
    b = sample_lesen(f)
    schreibe_wav(pfad, 1, RATE, b"".join(struct.pack("<h", int((-1 if v & 1 else 1) * PEGEL[v] / PEGEL[255] * 32000)) for v in b))


def liste(D, ordner="", tief=0):
    """Show the files of a disk, on a ProDOS volume with all directories"""
    if not hasattr(D, "player"):
        for e in D.dateien():
            print("%3d Sektoren  %s" % (e[33] | e[34] << 8, D.name(e)))
        return
    for e in D.dateien(ordner):
        print("%4d Bloecke  %s%s%s" % (e.bloecke, "   " * tief, e.name, "/" if e.ist_ordner else ""))
        if e.ist_ordner:
            liste(D, e.eintrag.pfad, tief + 1)


def hinweis(D):
    """Say which players are missing for the songs of a disk"""
    if fehlt(D):
        print("Achtung: fuer Songs auf dieser Diskette fehlt der Player", ", ".join(fehlt(D)), "- siehe mc16werkzeug.py player")


def frei_text(D):
    return f"{len(D.freie())} {'Bloecke' if hasattr(D, 'player') else 'Sektoren'} frei"


def main(a):
    if len(a) > 1 and a[0] == "neu":
        sprache = "en" if "en" in a[2:] else "de"
        spieler = tuple(s for s in SPIELER if s in [x.upper() for x in a[2:]]) or tuple(SPIELER)
        spieler = () if "nur-songs" in a[2:] else spieler
        if a[1].lower().endswith((".po", ".hdv", ".2mg")):
            import prodisk

            zahl = next((int(x) for x in a[2:] if x.isdigit()), 1600)
            if not 280 <= zahl <= 65535 or a[1].lower().endswith(".2mg"):
                raise Fehler("neues ProDOS-Volume: .po oder .hdv mit 280 bis 65535 Bloecken")
            D = prodisk.neue_diskette(sprache, os.path.splitext(os.path.basename(a[1]))[0], zahl, spieler=spieler)
        else:
            D = neue_diskette(sprache, "ohne-dos" not in a[2:], spieler)
        open(a[1], "wb").write(D.abbild())
        print(a[1], "angelegt,", frei_text(D))
        return 0
    if len(a) < 2 or a[0] not in ("liste", "dos", "hole", "setze", "loesche", "ordner", "verschiebe", "uebernimm", "player", "text", "sample", "wav"):
        print(__doc__)
        return 1
    lies = lambda p: open(p, "rb").read()

    def schreib(p, b):
        open(p, "wb").write(b)
        print(f"{p}: {len(b)} Bytes")

    b = a[0]
    if b in ("liste", "dos", "hole", "setze", "loesche", "ordner", "verschiebe", "uebernimm", "player"):
        D = oeffne(lies(a[1]))
        if b in ("dos") and hasattr(D, "player") or b in ("ordner", "verschiebe") and not hasattr(D, "player"):
            raise Fehler(f'"{b}" gibt es fuer diese Art von Diskette nicht')
        if b == "liste":
            liste(D)
            print(frei_text(D))
            hinweis(D)
        elif b == "player":
            N = [s for s in SPIELER if s in [x.upper() for x in a[2:]]] or noetig(D) or ["MP8.MC"]
            N = [] if "nur-songs" in a[2:] else N
            setze_player(D, N, "en" if "en" in a[2:] else "de")
            print("Player:", ", ".join(N) or "keine", "-", frei_text(D))
            hinweis(D)
            schreib(a[1], D.abbild())
        elif b == "uebernimm":
            if len(a) > 3:
                if not hasattr(D, "player"):
                    raise Fehler("Ordner gibt es nur auf ProDOS-Disketten")
                D.neuer_ordner(a[3])
                D.ordner = D.finde(a[3]).eintrag.pfad
            print(len(uebernimm(D, oeffne(lies(a[2])))), "Songs uebernommen,", frei_text(D))
            hinweis(D)
            schreib(a[1], D.abbild())
        elif b == "ordner":
            D.neuer_ordner(a[2])
            schreib(a[1], D.abbild())
        elif b == "verschiebe":
            D.verschiebe(a[2], a[3] if len(a) > 3 else "")
            schreib(a[1], D.abbild())
        elif b == "dos":
            if not hat_startplayer(D):
                raise Fehler("diese Diskette startet nicht ohne DOS")
            D = zu_dos(D, "en" if "en" in a[2:] else "de")
            print(len(D.freie()), "Sektoren frei")
            schreib(a[1], D.d)
        elif b == "hole":
            schreib(a[3], D.lies(a[2]))
        else:
            (
                D.schreibe(a[2], lies(a[3]), 1 if a[2].upper().startswith("M:") else 4)
                if b == "setze"
                else D.loesche(a[2])
            )
            schreib(a[1], D.abbild())
    elif b == "text":
        schreib(a[2], song_text(lies(a[1])).encode())
    elif b == "sample":
        schreib(a[2], wav_sample(a[1]))
    else:
        sample_wav(lies(a[1]), a[2])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except IndexError:
        sys.exit("Fehler: Angabe fehlt (Aufruf ohne Angaben zeigt die Hilfe)")
    except UnicodeDecodeError:
        sys.exit("Fehler: keine Textdatei")
    except (Fehler, OSError, wave.Error) as x:
        sys.exit(f"Fehler: {x}")
