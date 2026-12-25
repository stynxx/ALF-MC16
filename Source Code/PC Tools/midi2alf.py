#!/usr/bin/env python3
"""MIDI -> ALF song data (MC1/MC16) and DOS 3.3 data disks. Library, started through alfconv.py;
mc16konv.py uses its MIDI reader, the assignment of voices and the envelopes as well.

Documentation: "5 Converters and Tools.pdf", sections 4 and 9; output format: "1 ALF Music File Format.pdf"
"""

import os
import struct
import math
import unicodedata
import alf
import alfdrums
from alf import CPU


# ---------------- Read MIDI ----------------
def read_midi(path):
    d = open(path, "rb").read()
    assert d[:4] == b"MThd", "keine MIDI-Datei"
    hl, fmt, ntr, div = struct.unpack(">IHHH", d[4:14])
    pos = 8 + hl
    ev = []
    order = 0
    assert fmt < 2 and not div & 0x8000, "nur Format 0/1 mit Viertel-Teilung"
    for tr in range(ntr):
        ln = struct.unpack(">I", d[pos + 4 : pos + 8])[0]
        i = pos + 8
        end = i + ln
        pos = end
        t = 0
        status = 0

        def var():
            nonlocal i
            v = 0
            while True:
                b = d[i]
                i += 1
                v = v << 7 | b & 127
                if not b & 128:
                    return v

        while i < end:
            t += var()
            b = d[i]
            if b & 128:
                status = b
                i += 1
            if status == 0xFF:
                typ = d[i]
                i += 1
                n = var()
                ev.append((t, order, tr, 0xFF, typ, d[i : i + n]))
                i += n
            elif status in (0xF0, 0xF7):
                n = var()
                i += n
            else:
                k = 1 if status & 0xF0 in (0xC0, 0xD0) else 2
                ev.append((t, order, tr, status, d[i], d[i + 1] if k == 2 else 0))
                i += k
            order += 1
    ev.sort(key=lambda e: (e[0], e[1]))
    return div, ev


def notes_from(div, ev):
    """Notes in seconds; also texts, first tempo and time signature."""
    tempo = 500000
    last = 0
    now = 0.0
    first = None
    sig = (4, 4)
    texts = []
    names = []
    ch = [
        dict(prog=0, vol=100, expr=127, pan=64, bend=0.0, range=2.0, rpn=[127, 127], pedal=False)
        for _ in range(16)
    ]
    open_ = {}
    held = []
    notes = []

    def level(c, v):
        return (v / 127 * ch[c]["vol"] / 127 * ch[c]["expr"] / 127) ** 2

    def close(n, t):
        n["end"] = t
        n["te"] = last
        notes.append(n)

    span = {}
    for t, _, tr, st, a, b in ev:
        if t > last:
            span[tempo] = span.get(tempo, 0) + t - last
        now += (t - last) * tempo / 1e6 / div
        last = t
        if st == 0xFF:
            if a == 0x51:
                tempo = int.from_bytes(b, "big")
                first = first or tempo
            elif a == 0x58 and len(b) > 1:
                sig = (b[0], 1 << b[1])
            elif a == 1:
                texts.append(b.decode("utf-8", "replace"))
            elif a == 3 and tr == 0:
                names.append(b.decode("utf-8", "replace"))
            continue
        k, c = st & 0xF0, st & 15
        s = ch[c]
        if k == 0xC0:
            s["prog"] = a
        elif k == 0xE0:
            s["bend"] = ((b << 7 | a) - 8192) / 8192 * s["range"]
        elif k == 0xB0:
            if a == 7:
                s["vol"] = b
            elif a == 11:
                s["expr"] = b
            elif a == 10:
                s["pan"] = b
            elif a == 101:
                s["rpn"][0] = b
            elif a == 100:
                s["rpn"][1] = b
            elif a == 6 and s["rpn"] == [0, 0]:
                s["range"] = b
            elif a == 64:
                s["pedal"] = b >= 64
                if not s["pedal"]:
                    for n in [n for n in held if n["ch"] == c]:
                        held.remove(n)
                        close(n, now)
            if a in (7, 11):
                for (cc, _k), n in open_.items():
                    if cc == c:
                        n["amp"] = max(n["amp"], level(c, n["vel"]))
                        n["curve"].append((now, level(c, n["vel"])))
        elif k in (0x80, 0x90):
            if (c, a) in open_:
                n = open_.pop((c, a))
                if s["pedal"] and c != 9:
                    held.append(n)
                else:
                    close(n, now)
            if k == 0x90 and b:
                for n in [n for n in held if n["ch"] == c and n["key"] == a]:
                    held.remove(n)
                    close(n, now)
                open_[c, a] = dict(
                    ts=t,
                    ch=c,
                    key=a,
                    start=now,
                    vel=b,
                    amp=level(c, b),
                    prog=s["prog"],
                    pan=s["pan"],
                    bend=s["bend"],
                    curve=[(now, level(c, b))],
                )
    for n in list(open_.values()) + held:
        close(n, now)
    return notes, texts, names, (first or 500000) / 1e6, sig, span


def doppelkanaele(notes):
    """Files in the old Microsoft double format contain the piece twice (channels 1-10 and 11-16).
    Result: {copy: original} (from 0) if the upper channels have the same notes."""
    by = {}
    for n in notes:
        by.setdefault(n["ch"], set()).add((n["ts"], n["key"]))
    out = {}
    for c in range(10, 16):
        for o in range(10):
            if c in by and o in by and len(by[c]) >= 8 and len(by[c] & by[o]) >= 0.9 * len(by[c]):
                out[c] = o
                break
    return out


# ---------------- Assign voices ----------------
def allocate(notes, voices):
    """Monophonic voices. The highest and the lowest note have priority."""
    V = [[] for _ in range(voices)]
    dropped = cut = 0
    onsets = {}
    for n in notes:
        onsets.setdefault(n["s"], []).append(n)
    for s in sorted(onsets):
        g = sorted(onsets[s], key=lambda n: -n["key"])
        if len(g) > 2:
            g = [g[0], g[-1]] + g[1:-1]
        for n in g:
            free = [v for v in range(voices) if not V[v] or V[v][-1]["e"] <= s]
            if free:
                best = min(
                    free,
                    key=lambda v: (
                        0 if V[v] and V[v][-1]["ch"] == n["ch"] else 1 if not V[v] else 2,
                        V[v][-1]["e"] if V[v] else 0,
                        v,
                    ),
                )
                V[best].append(n)
                continue
            act = [V[v][-1] for v in range(voices)]
            hi = max(x["key"] for x in act + [n])
            lo = min(x["key"] for x in act + [n])
            cand = [v for v in range(voices) if V[v][-1]["s"] < s and V[v][-1]["key"] not in (hi, lo)]
            if not cand and n["key"] in (hi, lo):
                cand = [v for v in range(voices) if V[v][-1]["s"] < s]
            if not cand:
                dropped += 1
                continue
            v = min(cand, key=lambda v: V[v][-1]["s"])
            V[v][-1]["e"] = s
            cut += 1
            V[v].append(n)
    return V, dropped, cut


# ---------------- Create ALF data ----------------
def envelope(prog):
    """(attack s, decay s, sustain level 0..1, release s) by General MIDI family."""
    f = prog // 8
    if f in (0, 1, 3, 4) or prog in (45, 46, 47):
        return (0, 1.6, 0.0, 0.10)  # struck or plucked
    if f in (5, 6, 11):
        return (0.09, 0.3, 1.0, 0.20)  # strings, pads
    if f == 7:
        return (0.03, 0.3, 0.85, 0.08)  # brass
    return (0, 0.2, 1.0, 0.04)  # organ, woodwind, lead


def fitted(n):
    """Envelope from the CC11/CC7 curve of the note (volume in steps as on the card), otherwise None."""
    c = [(t, max(0, (30 + 20 * math.log10(max(a, 1e-4))) / 2)) for t, a in n["curve"]]
    if len(c) < 3:
        return None
    d = n["end"] - n["start"]

    def at(t):
        return [l for u, l in c if u <= t + 1e-9][-1]

    top = max(l for _, l in c)
    tp = next(t for t, l in c if l >= top - 0.5)
    if top < 1:
        return None
    q = n["start"] + 0.75 * d
    if tp >= q:
        tp = n["start"] + 0.5 * d
    end = at(q)
    att = tp - n["start"]

    def step(x, lo):
        return 0 if x < lo else 2 ** (round(2 * math.log2(x)) / 2)  # coarse steps: fewer commands

    if end >= top - 1:
        # hardly any decay: look at the curve to the end, otherwise sustain
        return (step(att, 0.008), 0.2, 1.0, 0.04)
    t_end = next((t for t, l in c if t > tp and l <= end + 0.25), None)
    if t_end is None:
        return None
    if q - t_end > 1.2 * (t_end - tp):
        return (
            step(att, 0.008),
            step((t_end - tp) * top / (top - end), 0.01) or 0.01,
            round(end / top, 1),
            0.05,
        )
    return (step(att, 0.008), step((q - tp) * top / (top - end), 0.01) or 0.01, 0.0, 0.05)


DAC = [((2 ** (v // 32)) * (v % 32 + 33) - 33) / 8159 for v in range(256)]


def loudness(a, mc16):
    a = min(1.0, max(a, 1e-4))
    if mc16:
        return min(range(1, 256), key=lambda v: abs(DAC[v] - a)) * 256 + 255
    return max(1, min(15, round((30 + 20 * math.log10(a)) / 2))) * 4096 + 4095


def cmd(c, v=0):
    return bytes([c, v & 255, v >> 8 & 255])


def clean(s):
    s = s.translate(
        str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"})
    )
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return "".join(c for c in s.upper() if 32 <= ord(c) < 96)


def compress(streams, n, limit=95):
    """Move repeats to subroutines (CALL/RETURN, Document 1, section 7). Result: finished bytes from the song start."""
    S = [[bytes(s[k : k + 3]) for k in range(0, len(s), 3)] for s in streams]
    subs = []
    over = (3 - 2 * n % 3) + 2 * n + 3
    fixed = {0xC8, 0xCB, 0xFF}
    for L in (512, 256, 128, 64, 32, 16, 8, 5):
        while len(subs) < limit:
            pos = {}
            allS = S + subs
            for a, s in enumerate(allS):
                for k in range(len(s) - L + 1):
                    pos.setdefault(hash(tuple(s[k : k + L])), []).append((a, k))
            best = None
            for P in pos.values():
                if len(P) < 2:
                    continue
                occ = []
                for a, k in P:
                    if not occ or occ[-1][0] != a or k >= occ[-1][1] + L:
                        occ.append((a, k))
                gain = len(occ) * (3 * L - 3) - 3 * L - over
                if len(occ) > 1 and gain > 0 and (best is None or gain > best[0]):
                    best = (gain, occ)
            if not best:
                break
            occ = best[1]
            a0, k0 = occ[0]
            body = allS[a0][k0 : k0 + L]
            occ = [(a, k) for a, k in occ if allS[a][k : k + L] == body]
            if len(occ) < 2 or any(t[0] in fixed for t in body):
                break
            while True:  # extend all occurrences to the right together
                M = len(body)
                nx = [allS[a][k + M] if k + M < len(allS[a]) else None for a, k in occ]
                if (
                    nx[0] is None
                    or len(set(nx)) > 1
                    or nx[0][0] in fixed
                    or any(b[0] == a[0] and b[1] < a[1] + M + 1 for a, b in zip(occ, occ[1:]))
                ):
                    break
                body = body + [nx[0]]
            num = len(subs)
            call = ("CALL", num)
            for a, k in reversed(occ):
                allS[a][k : k + len(body)] = [call]
            subs.append(list(body))
    off = 1 + 2 * n
    adr = []
    pad = 3 - 2 * n % 3
    for s in subs:
        adr.append(off + pad)
        off += pad + 2 * n + 3 * len(s) + 3
    enc = lambda t: b"\xc9" + struct.pack("<H", adr[t[1]]) if t[0] == "CALL" else t
    out = b""
    starts = []
    for q, s in enumerate(subs):
        out += b"\xfe" * (pad + 2 * n) + b"".join(map(enc, s)) + b"\xca" + struct.pack("<H", adr[q])
    for s in S:
        starts.append(1 + 2 * n + len(out))
        out += b"".join(map(enc, s))
    assert 1 + 2 * n + len(out) < 65536, "Song zu lang (mehr als 64 KB)"
    return bytes([n]) + b"".join(struct.pack("<H", x) for x in starts) + out, len(subs)


def convert(path, card="mc1", pitchbend=False, parts=9, speed=190, titles=None, drums=True, _min=0, von=0, bis=1e9, ohne=()):
    mc16 = card == "mc16"
    div, ev = read_midi(path)
    notes, texts, names, spq, sig, span = notes_from(div, ev)
    assert notes, "keine Noten"
    dop = doppelkanaele(notes)
    notes = [n for n in notes if n["ch"] not in dop]
    if ohne or von or bis < 1e8:  # leave out channels (1-16), or only a part: seconds from the first bar
        m = min(notes, key=lambda n: n["ts"])
        z0 = m["start"] - m["ts"] % (div * 4 * sig[0] // sig[1]) / div * spq
        notes = [
            n
            for n in notes
            if n["ch"] + 1 not in ohne
            and n["start"] - z0 < bis
            and (n["start"] - z0 >= von - 0.001 or (n["ch"] != 9 and n["end"] - z0 > von + 0.06))
        ]
        assert notes, "keine Noten in diesem Ausschnitt"
        for n in notes:
            for t, z, q in (("ts", "start", max), ("te", "end", min)):
                g = z0 + (von if q is max else bis)
                if q(n[z], g) != n[z]:
                    n[t], n[z] = max(0, n[t] + round((g - n[z]) / spq * div)), g
        if von:  # the part starts at time 0
            m = min(notes, key=lambda n: n["ts"])
            z0 += von
            d = m["ts"] - round((m["start"] - z0) / spq * div)
            for n in notes:
                n["ts"], n["te"] = max(0, n["ts"] - d), n["te"] - d
                n["start"], n["end"] = n["start"] - z0, n["end"] - z0
                n["curve"] = [(max(n["start"], t - z0), l) for t, l in n["curve"]]
    tick = speed * 11 / CPU
    info = (
        ["Doppelformat: Kanal " + ", ".join(str(c + 1) for c in sorted(dop)) + " sind Kopien und entfallen"]
        if dop
        else []
    )
    if span and max(span) / min(span) < 1.04:  # (almost) constant tempo: even grid from MIDI ticks
        spq = sum(k * v for k, v in span.items()) / sum(span.values()) / 1e6
        quarter = round(spq / tick)
        if _min:
            quarter = max(1, int(spq / tick))
        fit = [
            c
            for c in (div, div / 2, div / 4, div / 8, div * 2, div * 4, div / 3, 240, 192, 120, 480)
            if c == int(c)
            and 110 <= spq / c * CPU / 11 <= 258
            and spq / c * CPU / 11 >= _min
            and (c == div or spq / c * CPU / 11 >= 0.7 * speed)
        ]
        quarter = int(fit[0]) if fit else max(1, quarter)
        tick = spq / quarter  # the grid of the MIDI file if possible
        for n in notes:
            n["s"] = round(n["ts"] * quarter / div)
            n["e"] = max(n["s"] + 1, round(n["te"] * quarter / div))
    else:
        quarter = max(1, min(65535, round(spq / tick)))
        for n in notes:
            n["s"] = round(n["start"] / tick)
            n["e"] = max(n["s"] + 1, round(n["end"] / tick))
    speed = max(100, min(255, round(tick * CPU / 11)))
    for n in notes:
        if n["ch"] != 9 and n["prog"] == alfdrums.SCHWELL:
            n["ch"] = 9
            n["key"] = -alfdrums.SCHWELL
    perc = [n for n in notes if n["ch"] == 9]
    mel = [n for n in notes if n["ch"] != 9]
    if perc and not drums:
        info.append(f"{len(perc)} Schlagzeugnoten weggelassen")
        perc = []
    top = max(n["amp"] for n in notes) or 1
    for n in mel:
        p = 2 * (n["key"] - 21) + (round(n["bend"] * 2) if pitchbend else 0)
        q = p
        lo, hi = (0 if mc16 else 30), 191
        while p < lo:
            p += 24
        while p > hi:
            p -= 24
        n["pitch"] = p
        n["folded"] = p != q
    # number of voices from the largest number of simultaneous notes
    pts = sorted([(n["s"], 1) for n in mel] + [(n["e"], -1) for n in mel])
    cur = poly = 0
    for _, d in pts:
        cur += d
        poly = max(poly, cur)
    need = len(
        {alfdrums.REZEPTE.get(n["key"], alfdrums.STANDARD)[0] for n in perc} - ({"R"} if mc16 else set())
    )
    ersatz = not mc16 and need > 1 and poly > parts - need and alfdrums.ersatz_moeglich(perc)
    if ersatz:
        need = 1
        info.append("Stimmen knapp: Trommeltoene als gestimmtes Rauschen")
    nv = max(1 if mel else 0, min(poly, parts - need))
    V, dropped, cut = allocate(mel, nv) if mel else ([], 0, 0)
    V = [v for v in V if v]
    kind = ["M"] * len(V)
    dp, lost = alfdrums.plan(perc, tick, mc16, parts - len(V), ersatz) if perc else ([], {})
    for k, v in dp:
        kind.append(k)
        V.append(v)
    for k, c in lost.items():
        info.append(f"{c} Schlagzeugnoten weggelassen ({k})")
    n_parts = len(V)
    assert 1 <= n_parts <= 9 and speed >= 11 * n_parts + 1
    # place of each part: (position, channel). MC1: position 0 left, 1 middle, 2 right; MC16: position = card
    if mc16:
        cards = (n_parts + 2) // 3
        sides = {1: [64], 2: [20, 108], 3: [20, 64, 108]}[cards]
    else:
        sides = [20, 64, 108]
    slots = [(p, c) for c in range(3) for p in range(len(sides))]
    place = [None] * n_parts

    def take(i, want, ok=lambda s: True):
        s = min((s for s in slots if ok(s)), key=lambda s: (abs(sides[s[0]] - want), s[1]))
        slots.remove(s)
        place[i] = s

    nz = [i for i, k in enumerate(kind) if k == "R"]
    for i, side in zip(nz, (64, 108, 20)):
        take(i, side, lambda s: s[1] == 2)  # the noise clock always comes from channel 2
    for i in sorted((i for i in range(n_parts) if i not in nz), key=lambda i: kind[i] != "T"):
        take(i, 64 if kind[i] == "T" else sorted(n["pan"] for n in V[i])[len(V[i]) // 2])
    total = max(n["e"] for v in V for n in v) + round(1.0 / tick)
    gap = max(1, round(0.012 / tick))
    streams = []
    for i, v in enumerate(V):
        noise = kind[i] == "R"
        pos, chn = place[i]
        if mc16:
            second = (4 + pos) * 16 + 4 * chn
            third = (min(pos, 1) * 4 + chn) << 4 | pos * 4 + chn
        else:
            second = 4 * 16 + {0: 0, 1: 2, 2: 1}[pos] + 4 * chn
            third = (pos * 4 + chn) * 0x11
        s = bytearray([0xC8, second, third])
        s += (
            cmd(0xFC)
            + bytes([0xFD, sig[0] & 255, sig[1] & 255])
            + cmd(0xFB, quarter)
            + cmd(0xC1, 65535)
            + bytes(
                [
                    0xC2,
                    alfdrums.RAUSCH_TRANSPOSE if noise else 0,
                    255 if not noise and any(n["pitch"] & 1 for n in v) else 254,
                ]
            )
        )
        if noise:
            s += bytes([0xCD, 0, 96])
        state = {}

        def setv(c, val):
            if state.get(c) != val:
                s.extend(cmd(c, val))
                state[c] = val

        def rest(n):
            while n > 0:
                k = min(n, 60000)
                s.extend(cmd(0xC0, k))
                n -= k

        t = 0
        for j, n in enumerate(v):
            att, dec, sus, rel = (
                (fitted(n) or envelope(n["prog"]))
                if kind[i] == "M"
                else (n.get("an", 0) / 1000, n["ms"] / 1000, 0.0, n["ms"] / 1000)
            )
            vol = loudness(n["amp"] / top, mc16)
            sl = int(vol * sus)
            setv(0xC3, 65535 if not att else max(1, min(65535, round(vol * tick / att))))
            setv(
                0xC4,
                max(
                    1, min(65535, round((max(vol - sl, vol // 4) if kind[i] == "M" else 65535) * tick / dec))
                ),
            )
            setv(0xC5, vol)
            setv(0xC6, sl)
            setv(0xC7, max(1, min(65535, round((vol if kind[i] == "M" else 65535) * tick / rel))))
            rest(n["s"] - t)
            e = n["e"]
            nxt = v[j + 1] if j + 1 < len(v) else None
            if kind[i] == "M" and nxt and nxt["pitch"] == n["pitch"] and nxt["s"] - e < gap:
                e = max(n["s"] + 1, nxt["s"] - gap)  # makes the new attack audible
            d = e - n["s"]
            if n.get("ziel"):  # sweep: slices of about 28 ms, then fade out
                k = max(1, round(0.028 / tick))
                steps = min(round(n["gleit"] / 1000 / tick), d * 2 // 3) // k
                for q in range(steps):
                    s.extend(
                        cmd(
                            n["pitch"]
                            + 2 * round((n["ziel"] - n["pitch"]) * q / max(1, steps) / 2)
                            - alfdrums.RAUSCH_TRANSPOSE,
                            k,
                        )
                    )
                n = dict(n, pitch=n["ziel"])
                d -= steps * k
            while d > 0:
                k = min(d, 60000)
                s.extend(cmd(n["pitch"] - (alfdrums.RAUSCH_TRANSPOSE if noise else 0), k))
                d -= k
            t = e
        rest(total - t)
        streams.append(s + (cmd(0xFF) if i == n_parts - 1 else cmd(0xCB)))
    if not titles:
        titles = (
            [x for x in texts if x.strip()]
            or [x for x in names if x.strip()]
            or [os.path.splitext(os.path.basename(path))[0]]
        )
    lines = []
    for x in titles:
        x = clean(x)
        while x and len(lines) < 4:
            lines.append(x[:40])
            x = x[40:]
    title = "".join(l.ljust(40) for l in (lines + [""] * 4)[:4])
    code, _ = compress(streams, n_parts)
    data = code + bytes([speed]) + bytes(ord(c) | 0x80 for c in title)
    # choose the speed byte so that the length is right including the calculation time of the player
    at = len(data) - 161
    for _ in range(4):
        k = z = 0
        for dt, _P, _n in alf.play(data, alf.analyse(data)):
            k += 1
            z += dt
        speed = max(100, min(255, round(speed + (tick - z / k) * CPU / 11)))
        data = data[:at] + bytes([speed]) + data[at + 1 :]
    if z / k > tick * 1.015 and not _min:  # the Apple II cannot keep up: coarser time grid
        need = min(255, z / k * CPU / 11 * 1.08)
        res = convert(path, card, pitchbend, parts, need, titles, drums, _min=need, von=von, bis=bis, ohne=ohne)
        res[3].append("dichter Satz: groeberes Zeitraster, damit der Player das Tempo haelt")
        return res
    if dropped or cut:
        info.append(f"Stimmen reichen nicht: {dropped} Noten weggelassen, {cut} gekuerzt")
    f = sum(n["folded"] for n in mel)
    if f:
        info.append(f"{f} Noten in den Tonumfang oktaviert")
    if mc16 and n_parts > 3:
        info.append(f"braucht {(n_parts+2)//3} MC16-Karten")
    if len(data) > 28 * 1024:
        info.append(f"{len(data)//1024} KB: zu gross fuer PLAY (max. 28 KB)")
    return data, n_parts, lines, info


# ---------------- DOS 3.3 data disk ----------------
def write_dsk(path, files):
    img = bytearray(143360)
    used = {(0, s) for s in range(16)} | {(17, s) for s in range(16)}

    def at(t, s):
        return (t * 16 + s) * 256

    free = [(t, s) for t in list(range(18, 35)) + list(range(16, 0, -1)) for s in range(15, -1, -1)]

    def alloc():
        x = free.pop(0)
        used.add(x)
        return x

    entries = []
    left = []
    for name, data in files:
        body = struct.pack("<H", len(data)) + data
        ns = (len(body) + 255) // 256
        nl = (ns + 121) // 122
        if ns + nl > len(free) or len(entries) >= 105:
            left.append(name)
            continue
        lists = [alloc() for _ in range(nl)]
        secs = [alloc() for _ in range(ns)]
        for li, (t, s) in enumerate(lists):
            o = at(t, s)
            if li + 1 < nl:
                img[o + 1], img[o + 2] = lists[li + 1]
            img[o + 5 : o + 7] = struct.pack("<H", li * 122)
            for k, (dt, ds) in enumerate(secs[li * 122 : (li + 1) * 122]):
                img[o + 12 + 2 * k], img[o + 13 + 2 * k] = dt, ds
        for k, (t, s) in enumerate(secs):
            img[at(t, s) : at(t, s) + 256] = body[256 * k : 256 * k + 256].ljust(256, b"\0")
        entries.append((lists[0], name, ns + nl))
    for i in range(15):
        o = at(17, 15 - i)
        if i < 14:
            img[o + 1], img[o + 2] = 17, 14 - i
        for k, ((t, s), name, n) in enumerate(entries[i * 7 : i * 7 + 7]):
            e = o + 11 + 35 * k
            img[e : e + 3] = bytes([t, s, 1])
            img[e + 3 : e + 33] = bytes(ord(c) | 0x80 for c in name.ljust(30)[:30])
            img[e + 33 : e + 35] = struct.pack("<H", n)
    v = at(17, 0)
    img[v + 1 : v + 4] = bytes([17, 15, 3])
    img[v + 6] = 254
    img[v + 0x27] = 122
    img[v + 0x30] = 18
    img[v + 0x31] = 1
    img[v + 0x34 : v + 0x38] = bytes([35, 16, 0, 1])
    for t in range(35):
        bits = sum(1 << s for s in range(16) if (t, s) not in used)
        img[v + 0x38 + 4 * t : v + 0x3A + 4 * t] = bytes([bits >> 8, bits & 255])
    open(path, "wb").write(img)
    return left
