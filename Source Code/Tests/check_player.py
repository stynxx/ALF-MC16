# (2026) VMM - Vintage Micro Music
"""Checks MP8.MC in the emulator: every write to the cards is compared with an independent model.

    export APPLE2E_ROM=Apple2e.rom DISK2_ROM=DISK2.rom      (your own ROM images)
    python3 check_player.py [DISK.dsk] [48|64|128]     memory of the computer, default 64. For 48K use the ROM of the II+.
                                                       DISK may also be a ProDOS volume (.po)

Needs numpy and a C compiler. For each song and card configuration the result line shows
  spacing     cycles between two sample values (must be 64 everywhere)
  tones       number of tones, and voices whose divisors are not as predicted
  envelopes   notes whose volumes are not as predicted (must be 0)
  samples     number of sample starts, and how many are missing
  unexplained DAC values that belong neither to a sample nor to silence (must be 0)
  late        how late the tones start, in ms: median, 95 % of them, the latest
  divisors    number of divisors written, and how many were interrupted by a control word (must be 0)

Documentation: "4 MP8 Manual and Internals.pdf", sections 5 and 8;
               "3 Playing Samples on the MC16.pdf", sections 5 and 6
"""

import bisect
import collections
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "PC Tools")
sys.path[:0] = [TOOLS, os.path.join(HERE, "..", "MP8")]
import numpy as np
import mc16werkzeug as mw
import mp8song as m8

CPU, N = m8.CPU, m8.TAKTE
S = tempfile.mkdtemp(prefix="mp8_") + os.sep  # work files
DISK = MP8DSK = os.path.join(HERE, "..", "..", "Binaries", "MP8.dsk")
AB, RET = "\x0a", "\r"  # cursor down, RETURN


def emulator():
    exe = S + "apple2e"
    if not os.path.exists(exe):
        subprocess.run(
            ["cc", "-O2", "-w", "-o", exe, os.path.join(HERE, "emulator", "apple2e.c"), "-lm"], check=True
        )
    for v in ("APPLE2E_ROM", "DISK2_ROM"):
        if v not in os.environ:
            sys.exit(f"Set the environment variable {v} to your ROM image (see README.md)")
    return exe


def lauf(keys, secs, name="p.log", d1=None, d2="-", **env):
    """Run: boot disk d1, type `keys`, stop after `secs`. Returns (array of cycle/port/value, screen text)."""
    D = mw.oeffne(open(d1 or DISK, "rb").read())
    if "INTRO" in [D.name(e) for e in D.dateien()]:  # demo disk: its title starts without a key; one key ends it
        env = {"KEYAT": "14", **env}
        secs += 24
    elif hasattr(D, "player"):  # ProDOS volume, on a card in slot 7
        env = {"HDD": d1 or DISK, "HDSLOT": "7", **env}
        d1 = MP8DSK
        keys, secs = "\r\x026;" + keys, secs + 10
    elif not mw.hat_startplayer(D) and mw.player_auf(D):  # DOS 3.3: the start menu comes first
        keys, secs = "\r\x0212;" + keys, secs + 14
    open(S + "keys", "wb").write(keys.encode() + b"\x01")
    r = subprocess.run(
        [emulator(), os.environ["APPLE2E_ROM"], d1 or DISK, d2, S + "keys", str(secs), S + name, *os.environ.get("A2ARGS", "").split()],
        capture_output=True,
        text=True,
        errors="replace",
        env={**os.environ, "P5": os.environ["DISK2_ROM"], **env},
        cwd=S,
    )
    o = r.stdout + r.stderr
    assert "BRK" not in o and "read access" not in o, o[:900]
    return np.array(open(S + name).read().split(), dtype=np.int64).reshape(-1, 3), o


def schirm(o):
    """Text screen at the end of a run"""
    return "\n".join(z for z in o.split("Time ")[-1].split("\n") if z.startswith("| ") or z.startswith("|-"))


def tasten(n, s):
    """Keys that select n cards starting at slot s (menu keys K and S)"""
    a, b, k = 3, 2, ""
    while a != n:
        k += "K"
        a = a % 3 + 1
        if b > 6 - a:
            b = 6 - a
    while b != s:
        k += "S"
        b = b + 1 if b + 1 <= 6 - a else 1
    return k


def zwischen(l):
    """Divisors written, and divisors with a control word between low and high byte (Document 3, section 6)"""
    off = {}
    n = bad = 0
    for t, p, v in l.tolist():
        k = p & 15
        s = p >> 4
        if k in (4, 5, 6):
            if (s, k) in off:
                n += 1
                bad += off.pop((s, k))
            else:
                off[s, k] = 0
        elif k == 7:
            for z in off:
                if z[0] == s:
                    off[z] = 1
    return n, bad


def modell(s, nc, start, pan):
    """Independent model of the assignment in loader.s. s: mp8song.Datei, nc: cards, start: first slot, pan: sides swapped.
    Returns the ports of the DACs of the tracks, and the volume ports of the voices (None = left out)"""
    nv, nt = len(s.stereo), len(s.spuren)
    kt = {1: [0, 0, 0], 2: [0, 0, 1], 3: [0, 1, 2]}[nc]
    kv = {1: [0, 0, 0], 2: [0, 1, 1], 3: [0, 1, 2]}[nc]
    slot = lambda k: start + (nc - 1 - k if pan else k)
    eigen = nt <= max(nc, 3 * nc - nv)
    benutzt, dac, da = [0] * 3, [], {}
    for x in s.spuren:
        k = kt["LMR".index(x)]
        if eigen or k not in da:
            da[k] = (k, benutzt[k])
            benutzt[k] += 1
        dac.append(da[k])
    frei = [(k, c) for k in range(nc) for c in range(benutzt[k], 3)]
    stimmen = []
    for x in s.stereo:
        p = next((p for p in frei if p[0] == kv["LMR".index(x)]), frei[0] if frei else None)
        if p:
            frei.remove(p)
        stimmen.append(p)
    port = lambda p: None if p is None else slot(p[0]) * 16 + p[1]
    return [port(p) for p in dac], [port(p) for p in stimmen]


def pruefe(l, s, nc, start, pan):
    """Compare a log with the song s"""
    dac, stimmen = modell(s, nc, start, pan)
    assert set((l[:, 1] >> 4).tolist()) <= set(range(start, start + nc))
    t, p, w = l[:, 0], l[:, 1], l[:, 2]
    karte = m8.lautstaerken()
    lang = N * 128  # cycles of a tick
    # ---- values of the sample DACs
    beginn = ende = None
    abstand, fehlt, unklar, starts = collections.Counter(), 0, 0, 0
    for port in dict.fromkeys(dac):
        a, b = t[p == port], w[p == port]
        d = np.diff(a)
        i0 = int(np.flatnonzero((d[:-2] == N) & (d[1:-1] == N) & (d[2:] == N))[0])
        i1 = int(np.flatnonzero(d == N)[-1]) + 1
        beginn, ende = a[i0], a[i1]
        abstand.update(d[i0:i1].tolist())
        b = b[i0 : i1 + 1]
        E = {}  # tick -> sample; of several tracks on one DAC the last start counts
        for n in range(len(dac)):
            for x, c, _ in s.ereignisse(n) if dac[n] == port else ():
                if c >= m8.NOTE:
                    E[x] = c - m8.NOTE
        starts += len(E)
        soll = np.zeros(len(b) + 70000, dtype=np.int64)
        zeiten = sorted(E)
        for x, nx in zip(zeiten, zeiten[1:] + [10**6]):  # the sample starts at one of the next pointer changes
            n = E[x]
            y = np.frombuffer(s.samples[n], np.uint8)
            for z in range(x + 1, x + 7):
                k = min(len(y), len(b) - 128 * z, max(1, 128 * (nx + 1 - z)))
                if k <= 0 or (b[128 * z : 128 * z + k] == y[:k]).all():
                    break
            else:
                fehlt += 1
                continue
            soll[128 * z :] = 0
            soll[128 * z : 128 * z + len(y)] = y[: len(soll) - 128 * z]
        unklar += int((b != soll[: len(b)])[:-1].sum())
    # ---- voices
    falsch = huellen = toene = 0
    spaet = []
    for v, port in enumerate(stimmen):
        if port is None:
            continue
        ende = t[-1] if ende is None else ende
        D = [(a, x) for a, q, x in zip(t.tolist(), p.tolist(), w.tolist()) if q == port + 4]
        ist = [(D[i][0], D[i][1] | D[i + 1][1] << 8) for i in range(0, len(D) - 1, 2)]
        E = list(s.ereignisse(m8.SPUREN + v))
        soll = [(x, s.teiler[c], b) for x, c, b in E if c >= m8.NOTE]
        if beginn is None and soll:  # no samples: the first tone is the start
            beginn = ist[0][0] - soll[0][0] * lang
        toene += len(soll)
        if [x[1] for x in ist] != [x[1] for x in soll]:
            falsch += 1
            continue
        spaet += [(a - beginn - x * lang) / CPU * 1000 for (a, _), (x, _, _) in zip(ist, soll)]
        L = [(a, x) for a, q, x in zip(t.tolist(), p.tolist(), w.tolist()) if q == port]
        zeiten = [a for a, _ in L]
        ins = laut = 0
        j = -1
        for i, (x, c, b) in enumerate(E):
            if c == m8.INSTR:
                ins = b
            elif c == m8.LAUT:
                laut = b
            elif c >= m8.NOTE:
                j += 1
                if b & m8.BINDUNG:
                    continue
                # until the next start, release or change of the loudness
                bis = next((y for y, c2, b2 in E[i + 1 :] if c2 in (m8.LAGE, m8.LAUT) or c2 >= m8.NOTE and not b2 & m8.BINDUNG), 10**9)
                a = bisect.bisect_right(zeiten, ist[j][0])
                e = bisect.bisect_left(zeiten, min(ist[j][0] + (bis - x - 6) * lang, ende - 3000))
                g = [y for _, y in L[a:e]]
                k, q = [], ins
                while len(k) < len(g) + 2:
                    k.append(karte[s.lev[q] + laut])
                    q = s.nex[q]
                if len(g) > 2 and g != k[: len(g)] and g[1:] != k[: len(g) - 1] and g != k[1 : len(g) + 1]:
                    huellen += 1
    q = np.percentile(spaet, (50, 95, 100)) if spaet else (0, 0, 0)
    return (
        f"spacing {dict(abstand)}, tones {toene} wrong {falsch}, envelopes wrong {huellen}, samples {starts} missing {fehlt}, unexplained {unklar}, "
        f"late {q[0]:.1f}/{q[1]:.1f}/{q[2]:.1f} ms, divisors/interrupted {zwischen(l)}, left out {stimmen.count(None)}, "
        f"{(ende - beginn) / CPU:.2f} s (planned {s.ende * m8.TICK:.2f})"
    )


def daten(disk=None):
    """{name: content} of all files on a disk"""
    D = mw.oeffne(open(disk or DISK, "rb").read())
    if hasattr(D, "player"):
        return {e.name: b"" if e.ist_ordner else D.inhalt(e) for e in D.dateien()}
    return {D.name(e): D.lies(D.name(e)) for e in D.eintraege() if e[0] != 255}


def liste(DAT, system=64):
    """Songs in the order of the menu; of two versions of a song the one that the player chooses"""
    if "MP8.MC.SYSTEM" in DAT:  # ProDOS: directories too
        return [n for n in DAT if n.startswith("SONG") or not DAT[n]]
    rang = {48: ("SONG48 ", "SONG ", "SONG128 "), 64: ("SONG ", "SONG48 ", "SONG128 "), 128: ("SONG128 ", "SONG ", "SONG48 ")}[system]
    L = [n.split(" ", 1)[1] for n in DAT if n.startswith(rang)]
    return [next(r + x for r in rang if r + x in DAT) for x in dict.fromkeys(L)]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        DISK = os.path.abspath(sys.argv[1])
    system = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    os.environ["A2ARGS"] = {48: "48k", 64: "", 128: "aux"}[system]
    DAT = daten()
    L = liste(DAT, system)
    for nm in L:
        if not DAT[nm]:
            continue
        s = m8.lies(DAT[nm])
        if s.system > system:
            print(nm, "does not fit |", schirm(lauf(AB * L.index(nm) + RET + "\x02" + "3;", 30)[1]).split("\n")[-3])
            continue
        secs = 45 + s.ende * m8.TICK
        choose = AB * L.index(nm) + RET
        for n, first, pan in ((3, 2, 0), (3, 1, 1), (2, 4, 0), (1, 5, 0)):
            l, _ = lauf(tasten(n, first) + "P" * pan + choose, secs)
            print(nm, n, "cards from slot", first, "swapped" * pan, "|", pruefe(l, s, n, first, pan), flush=True)
