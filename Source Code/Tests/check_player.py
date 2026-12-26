# (2026) VMM - Vintage Micro Music
"""Checks MP8 in the emulator: every write to the cards is compared with an independent model.

    export APPLE2E_ROM=Apple2e.rom DISK2_ROM=DISK2.rom      (your own ROM images)
    python3 check_player.py [DISK.dsk] [48|64|128]     memory of the computer, default 64. For 48K use the ROM of the II+.
                                                       DISK may also be a ProDOS volume (.po)

Needs numpy and a C compiler. For each song and card configuration the result line shows
  writes      number of writes for square-wave voices, and whether all are as predicted
  samples     number of sample starts, and how many are missing
  unexplained DAC values that belong neither to a sample nor to silence (must be 0)
  spacing     cycles between two sample values (must be 74-74)
  divisors    number of divisors written, and how many were interrupted by a control word (must be 0)

Documentation: "4 MP8 Manual and Internals.pdf", sections 5 and 8;
               "3 Playing Samples on the MC16.pdf", sections 5, 6 and 8
"""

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

CPU = mw.CPU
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
    elif not mw.hat_startplayer(D) and mw.player_inhalt(D):  # DOS 3.3: the start menu comes first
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


def modell(f, nc, start, pan, DAT, off=0):
    """Independent model of loader.s: predicts all writes for square-wave voices and all sample starts.
    f: song file, nc: cards, start: first slot, pan: sides swapped, DAT: files on the disk"""
    s = mw.song_lesen(f)
    nv, nt = len(s["stereo"]), len(s["spuren"])
    ne = 1 if s["einzeln"] else nc
    pos = ["LMR".index(x) for x in s["stereo"]]
    tp = ["LMR".index(x) for x in s["spuren"]]
    kt = {1: [0, 0, 0], 2: [0, 0, 1], 3: [0, 1, 2]}[ne]
    kv = {1: [0, 0, 0], 2: [0, 1, 1], 3: [0, 1, 2]}[ne]
    slot = lambda k: start + off + (ne - 1 - k if pan else k)
    eigen = nt <= max(ne, 3 * ne - nv)
    benutzt = [0] * 3
    dac = []
    sp = {}
    for t in range(nt):
        k = kt[tp[t]]
        if not eigen and k in sp:
            dac.append(sp[k])
            continue
        dac.append((k, benutzt[k]))
        sp[k] = dac[-1]
        benutzt[k] += 1
    kan = [(k, c) for k in range(ne) for c in range(benutzt[k], 3)]
    karte = [kv[p] for p in pos]
    aus = []
    starts = []
    stat = collections.Counter()
    port = lambda i, d=0: slot(kan[i][0]) * 16 + kan[i][1] + d

    def neu_():
        nonlocal wer, hat, soll, neu, akt
        wer = [None] * len(kan)
        hat = [None] * nv
        soll = [0] * nv
        neu = [0] * nv
        akt = [0] * len(kan)
        for v in range(nv):
            fr = [i for i in range(len(kan)) if wer[i] is None]
            i = next((i for i in fr if kan[i][0] == karte[v]), fr[0] if fr else None)
            if i is not None:
                wer[i] = v
                hat[v] = i

    wer = hat = soll = neu = akt = None
    neu_()

    def nach(i):
        akt[i] = soll[wer[i]] if wer[i] is not None else akt[i]
        aus.append((port(i), akt[i]))

    def auffrischen():
        nach(next((i for i in reversed(range(len(kan))) if wer[i] is not None and akt[i] != soll[wer[i]]), 0))

    A = list(mw.ablauf(s))
    x = 0
    while x < len(A):
        t0, p, w, p2, w2 = A[x]
        if p == 3:
            neu_()
        elif p == 1:
            break
        elif p & 128:
            v = p & 15
            soll[v] = w
            neu[v] = 0
            nach(hat[v]) if hat[v] is not None else auffrischen()
        elif p == 0x40:
            v = p2 & 15
            neu[v] = 1
            stat["Noten"] += 1
            if hat[v] is None:
                leise = [
                    i for i in range(len(kan)) if wer[i] is None or (not neu[wer[i]] and soll[wer[i]] < 64)
                ]
                i = next((i for i in leise if kan[i][0] == karte[v]), leise[0] if leise else None)
                if i is None:
                    k = max(range(len(kan)), key=lambda i: wer[i])
                    i = k if wer[k] > v else None
                if i is not None:
                    if wer[i] is not None:
                        hat[wer[i]] = None
                    wer[i] = v
                    hat[v] = i
                    stat["Wechsel"] += 1
            if hat[v] is not None:
                aus += [(port(hat[v], 4), w), (port(hat[v], 4), w2)]
            else:
                stat["weg"] += 1
                auffrischen()
        elif p in (16, 18, 20):
            t = (p - 16) // 2
            nm = s["samples"][w]
            d = dac[t]
            while A[x + 1][1] in (16, 18, 20) and dac[(A[x + 1][1] - 16) // 2] == d:
                m = nm + "+" + s["samples"][A[x + 1][2]]
                ok = "SAMPLE " + m in DAT
                stat["gemischt" if ok else "verdeckt"] += 1
                nm = m if ok else nm
                x += 1
            starts.append((A[x][0], slot(d[0]) * 16 + d[1], nm))
        x += 1
    return aus, starts, dict(stat), {slot(d[0]) * 16 + d[1] for d in dac}


def gleich(b, i, x, v):
    """How many values of b from i on agree with sample x from v on"""
    n = min(len(b) - i, len(x) - v)
    return next((k for k in range(n) if b[i + k] != x[v + k]), n)


def pruefe(l, f, nc, start, pan, DAT, off=0):
    """Compare a log with the model"""
    aus, starts, stat, dp = modell(f, nc, start, pan, DAT, off)
    p0 = min(dp)
    a = l[l[:, 1] == p0][:, 0]
    g = np.diff(a)
    i0 = np.flatnonzero((g[:-3] == 74) & (g[1:-2] == 74) & (g[2:-1] == 74))[0]
    t0 = a[i0]
    a = a[i0:]
    e = np.flatnonzero(np.diff(a) > 200)
    t1 = a[e[0]] if len(e) else a[-1]
    w = l[(l[:, 0] >= t0) & (l[:, 0] <= t1)]
    ne = 1 if mw.song_lesen(f)["einzeln"] else nc
    ctl = {(p & 0xF0) + 7 for p in dp}
    mus = [(int(p), int(v)) for _, p, v in w[~np.isin(w[:, 1], list(dp) + list(ctl))]]
    assert set((w[:, 1] >> 4).tolist()) <= set(range(start + off, start + off + ne))
    fehl = laerm = 0
    B = {p: w[w[:, 1] == p][:, 2].astype(np.uint8).tobytes() for p in dp}
    X = [
        mw.sample_lesen(v) for k, v in DAT.items() if k[:6] == "SAMPLE"
    ]  # explain every DAC value: continuation, start of a sample, or silence
    for p in dp:
        b = B[p]
        cur = b""
        pos = 0
        i = 0
        n = 0
        for i in range(len(b)):
            e = cur[pos] if pos < len(cur) else 0
            if b[i] != e:  # a new sample; its first values may be 0 and look like silence
                K = [(x, v) for x in X for v in range(256) if b[i : i + 24] == x[v : v + 24]]
                # samples may begin alike: take the one that agrees longest
                k = max(K, key=lambda k: gleich(b, i, *k), default=None)
                if k is None:
                    # the end of the song may cut a sample: the last value is silence
                    laerm += not (i == len(b) - 1 and b[i] == 0)
                    continue
                cur, pos = k
                n += 1
            pos += 1
        dr = 0
        for q, p2, nm in starts:
            if p2 == p:
                x = mw.sample_lesen(DAT["SAMPLE " + nm])
                J = [
                    j
                    for j in (
                        b.find(x[:60], max(0, q + dr - 300), q + dr + 460),
                        b.find(x[:60], max(0, q + dr - 900), q + dr + 960),
                    )
                    if j >= 0
                ]
                i = min(J, key=lambda j: abs(j - q - dr), default=-1)
                fehl += i < 0
                if i >= 0:
                    dr = i - q
    d = np.diff(w[w[:, 1] == p0][:-1, 0])
    return (
        f'writes {len(aus)} {"ok" if mus==aus else "WRONG"}, samples {len(starts)} missing {fehl}, unexplained {laerm}, spacing {d.min()}-{d.max()}, divisors/interrupted {zwischen(w)}, {(t1-t0)/CPU:.2f} s (planned {list(mw.ablauf(mw.song_lesen(f)))[-1][0]/mw.RATE:.2f}), {stat}',
        t0,
        t1,
    )


def daten(disk=None):
    """{name: content} of all files on a disk"""
    D = mw.oeffne(open(disk or DISK, "rb").read())
    if hasattr(D, "player"):
        return {e.name: b"" if e.ist_ordner else D.inhalt(e) for e in D.dateien()}
    return {D.name(e): D.lies(D.name(e)) for e in D.eintraege() if e[0] != 255}


def liste(DAT, system=64):
    """Songs in the order of the menu; of several versions of a song the one that the player chooses"""
    if "MP8.SYSTEM" in DAT:  # ProDOS: everything, directories too
        return [n for n in DAT if n.startswith(("SONG", "M:")) or not DAT[n]]
    rang = {48: ("SONG48 ", "SONG ", "SONG128 "), 64: ("SONG ", "SONG48 ", "SONG128 "), 128: ("SONG128 ", "SONG ", "SONG48 ")}[system]
    L = []
    for n in DAT:
        if n[:2] == "M:":
            L.append((n, n))
        elif n.split(" ")[0] + " " in rang:
            t = n.split(" ", 1)[1]
            if not any(t == x and y[:2] != "M:" for x, y in L):
                L.append((t, next(r + t for r in rang if r + t in DAT)))
    return [y for _, y in L]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        DISK = os.path.abspath(sys.argv[1])
    system = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    os.environ["A2ARGS"] = {48: "48k", 64: "", 128: "aux"}[system]
    DAT = daten()
    ALLE = DAT
    L = liste(DAT, system)
    for nm in L:
        if nm[:2] == "M:" or not DAT[nm]:
            continue
        f, S_ = mw.entpacke_datei(ALLE[nm])  # compressed songs bring their own samples
        DAT = {**ALLE, nm: f, **{"SAMPLE " + n: b for n, b in (S_ or {}).items()}}
        s = mw.song_lesen(f)
        if (s["bedarf"] or 0) > system or not mw.groesse(DAT[nm], {n: DAT["SAMPLE " + n] for n in s["samples"]}, system)[3]:
            print(nm, "does not fit |", schirm(lauf(AB * L.index(nm) + RET + "\x02" + "3;", 30)[1]).split("\n")[-3])
            continue
        secs = 35 + 2 * (list(mw.ablauf(s))[-1][0] / mw.RATE) * (3 if s["einzeln"] else 1)
        choose = AB * L.index(nm) + RET
        for n, first, pan in ((3, 2, 0), (3, 1, 1), (2, 4, 0), (1, 5, 0)):
            l, _ = lauf(tasten(n, first) + "P" * pan + choose, secs)
            r = pruefe(l, DAT[nm], n, first, pan, DAT)[0]
            print(nm, n, "cards from slot", first, "swapped" * pan, "|", r, flush=True)
