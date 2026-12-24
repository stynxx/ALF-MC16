#!/usr/bin/env python3
"""ALF Music Card: song format, model of the original player, MIDI export and card simulation (MC1/MC16).
Library; the programs are alfconv.py and mc16konv.py.

Documentation: "1 ALF Music File Format.pdf"
  analyse()   song structure and commands      sections 2, 3, 7
  play()      envelopes and timing             sections 4, 5
  divisor()   pitch on the MC1 and the MC16    section 8
  audio()     simulation of the sound chips    Document 5, section 9
"""

import sys
import os
import re
import struct
import math
import wave
from collections import Counter
import prodos
import alfdrums


# ---------------- DOS 3.3 ----------------
def sec(d, t, s):
    o = (t * 16 + s) * 256
    return d[o : o + 256]


def catalog(d):
    v = sec(d, 17, 0)
    t, s = v[1], v[2]
    seen = set()
    while t and (t, s) not in seen:
        seen.add((t, s))
        c = sec(d, t, s)
        for i in range(11, 256, 35):
            e = c[i : i + 35]
            if e[0] in (0, 255):
                continue
            yield bytes(b & 0x7F for b in e[3:33]).decode("ascii", "replace").rstrip(), e[2] & 0x7F, e[0], e[
                1
            ]
        t, s = c[1], c[2]


def readfile(d, t, s):
    out = b""
    seen = set()
    while t and (t, s) not in seen:
        seen.add((t, s))
        l = sec(d, t, s)
        for i in range(12, 256, 2):
            if l[i] or l[i + 1]:
                out += sec(d, l[i], l[i + 1])
        t, s = l[1], l[2]
    return out


def songs(path):
    d = open(path, "rb").read()
    if len(d) != 143360 and d[1028] >> 4 == 15:  # ProDOS volume: INT files have no length prefix
        for name, typ, aux, st, x in prodos.files(d):
            if typ == 0xFA:
                yield name.split("/")[-1].replace(".", " "), x
        return
    for name, typ, t, s in catalog(d):
        if typ == 1 and name.startswith("M:"):
            r = readfile(d, t, s)
            n = r[0] | r[1] << 8
            yield name[2:], r[2 : 2 + n]


# ---------------- Song format (Document 1, sections 2 to 7) ----------------
NAMES = {
    0xC0: "REST",
    0xC1: "GAP",
    0xC2: "TRANSPOSE",
    0xC3: "ATTACK",
    0xC4: "DECAY",
    0xC5: "VOLUME",
    0xC6: "SUSTAIN",
    0xC7: "RELEASE",
    0xC8: "CHANNEL",
    0xC9: "CALL",
    0xCA: "RETURN",
    0xCB: "STOP",
    0xCC: "TEMPO",
    0xCD: "FUZZ/RATE",
    0xFB: "QUARTER",
    0xFC: "KEY",
    0xFD: "TIME",
    0xFE: "SUB-MARKE",
    0xFF: "END",
}


def word(d, o):
    return d[o] | d[o + 1] << 8


def screen(x):
    """Apple II screen code -> ASCII (also inverse/flashing)."""
    if x >= 0xE0:
        return chr(x & 0x7F) if x < 0xFF else " "
    v = x & 0x3F
    return chr(v + 64 if v < 32 else v)


def repair(d):
    """END command missing but speed + title block present at the end: insert the END command (Document 1, section 10)."""
    k = len(d) - 164
    if k > 0 and d[k : k + 3] == b"\0\0\0" and b"\xff\0\0" not in d:
        return d[:k] + b"\xff" + d[k + 1 :]
    return d


def analyse(d):
    """Walk through all commands and give every byte a role (Document 1, sections 2, 3 and 7)."""
    n = d[0]
    assert 1 <= n <= 9
    starts = [word(d, 1 + 2 * i) for i in range(n)]
    used = bytearray(len(d))
    used[: 1 + 2 * n] = b"\x01" * (1 + 2 * n)
    lines = []
    subs = []
    ops = Counter()
    end = None

    def walk(o, label, stop):
        nonlocal end
        lines.append(f"\n[{label} @ {o:04X}]")
        while o + 3 <= len(d):
            c, a, b = d[o : o + 3]
            used[o : o + 3] = b"\x01\x01\x01"
            ops[c] += 1
            txt = f"NOTE {c:3d}  Dauer {a|b<<8}" if c < 0xC0 else f'{NAMES.get(c,"NOP?")} {a} {b} ({a|b<<8})'
            lines.append(f"  {o:04X}: {c:02X} {a:02X} {b:02X}  {txt}")
            if c == 0xC9 and a | b << 8 not in subs:
                subs.append(a | b << 8)
            if c in stop:
                if c == 0xFF:
                    end = o
                return
            o += 3

    for i, o in enumerate(starts):
        walk(o, f"Part {i}", (0xCB, 0xFF) if i < n - 1 else (0xFF,))
    i = 0
    frag = {}
    while i < len(subs):
        t = subs[i]
        used[t : t + 2 * n] = b"\x01" * (2 * n)
        slot = d[t : t + 2 * n]
        if any(x != 0xFE for x in slot):
            frag[t] = slot
        p = t - 1  # filler FE bytes in front of the reserved area
        while p >= 0 and not used[p] and d[p] == 0xFE:
            used[p] = 1
            p -= 1
        walk(t + 2 * n, f"Unterprogramm {t:04X}", (0xCA, 0xFF))
        i += 1
    speed = d[end + 3]
    title = d[end + 4 : end + 164]
    used[end + 3 : end + 164] = b"\x01" * len(used[end + 3 : end + 164])
    titles = ["".join(map(screen, title[k : k + 40])).strip() for k in range(0, 160, 40)]
    rest = []
    k = 0
    while k < len(d):
        if not used[k]:
            j = k
            while j < len(d) and not used[j]:
                j += 1
            rest.append((k, d[k:j]))
            k = j
        else:
            k += 1
    return dict(
        n=n,
        starts=starts,
        speed=speed,
        titles=[t for t in titles if t],
        listing=lines,
        ops=ops,
        frag=frag,
        rest=rest,
        subs=subs,
    )


# ---------------- Model of the original player PERFORM (Document 1, sections 4 and 5) ----------------
CPU = 1020484  # average processor clock of the Apple II in Hz (NTSC)
TEILER = [
    15632,
    15184,
    14752,
    14336,
    13936,
    13536,
    13152,
    12768,
    12416,
    12064,
    11712,
    11376,
    11056,
    10736,
    10432,
    10144,
    9856,
    9568,
    9296,
    9040,
    8768,
    8528,
    8288,
    8048,
]  # pitch divisors of the original MC1 player, from pitch 30
D16 = [int(1782000 / (27.5 * 2 ** (k / 24)) + 0.5) for k in range(24)]  # MC16: 8253 at 1.782 MHz


def divisor(p, mc16=False):
    if mc16:
        q, k = divmod(p, 24)
        v = D16[k]
        return max(1, min(65535, (v >> q) + ((v >> (q - 1)) & 1 if q else 0)))
    q, k = divmod(p - 30, 24)
    v = TEILER[k]
    return max(1, (v >> q) + 8 + (v >> (q - 1) & 1 if q else 0) >> 4)


# Processor cycles per code section of the original player (PERFORM core with colour display), counted in the
# ProDOS player. Triples: parts 0-6, 7, 8 (page crossings during memory access).
ZEIT = dict(
    tick0=15,
    pre=(25, 29, 29),
    up=(29, 31, 33),
    upramp=(19, 23, 23),
    upclamp=(21, 25, 25),
    upover=1,
    dnin=6,
    dn=(28, 32, 32),
    dnramp=(19, 23, 23),
    dnclamp=(18, 22, 22),
    dnunder=1,
    eq=(28, 30, 30),
    clamp=(40, 44, 44),
    credit=7,
    send=(92, 97, 97),
    envend=15,
    gap1=(10, 10, 12),
    gap2=(10, 10, 12),
    rel=(40, 42, 42),
    chk=(6, 6, 7),
    chk2=(6, 6, 7),
    dech=7,
    dec=28,
    cmd=21,
    stop=7,
    cm2=12,
    cm3=7,
    cm4=13,
    n1=(14, 14, 16),
    n2=101,
    f0ba=34,
    oct1=17,
    octd=14,
    octc=4,
    octu=14,
    n3=48,
    n4=21,
    n5=(44, 46, 46),
    n6=(16, 16, 17),
    n7=8,
    rest=(50, 52, 52),
    t1=11,
    t2=11,
    t3=6,
    x1=22,
    x2=8,
    x3=8,
    ch=40,
    c1=10,
    call1=12,
    call2=69,
    jn=3,
    ret0=2,
    ret1=14,
    ret2=42,
    x4=4,
    nop=4,
    cd1=6,
    cd2=4,
    fz=16,
    rt=12,
)
ZEIT = {k: (v,) * 9 if isinstance(v, int) else (v[0],) * 7 + v[1:] for k, v in ZEIT.items()}


class Part:
    def __init__(s, pc):
        s.pc = pc
        s.tr = 0
        s.cur = 0
        s.des = 0
        s.csus = 0
        s.cdec = 50
        s.gap = 65535
        s.att = 8192
        s.dec = 50
        s.vol = 55000
        s.sus = 0
        s.rel = 50
        s.tp = 0
        s.mask = 255
        s.pitch = None
        s.div = 0
        s.pos = 1
        s.ch = 0
        s.noise = False


def play(d, info, maxsec=None):
    """Cycle-exact model of PERFORM. Yields (seconds, parts, new_notes) for each time period.
    The duration includes the calculation time of the player: many notes at once slow the piece down
    (Document 1, section 5)."""
    n = info["n"]
    P = [Part(o) for o in info["starts"]]
    mc16 = info.get("card") == "mc16"
    rate = (info["speed"] - 11 * n) & 255
    ret = {}
    t = 0.0
    tempo = 0  # 8 bits as in the player: speed 0 acts like 256
    maxsec = maxsec or info.get("maxsec", 1800)
    Z = ZEIT
    off = [0x18] * n
    fd = 2
    H = 0x0C00
    info["takt"] = ((info["speed"] - 11 * n & 255) + 11 * n) * 11 / CPU  # nominal length of a time period

    def release(p):
        p.cdec = p.rel
        p.des = 0
        p.csus = 0

    def inc(a):
        return 9 if a + 1 & 255 else 14  # increment the pointer, address a

    def draw(i):  # octave marker in the colour display
        nonlocal fd
        ok = off[i] <= 0x27
        fd ^= 15
        return Z["f0ba"][i] - (0 if ok else 5)

    while t < maxsec:
        z = Z["tick0"][0]
        w = rate  # w = rest of the delay loop
        for i, p in enumerate(P):
            z += Z["pre"][i] + Z["envend"][i] + 3
            cur, des = p.cur, p.des
            p.wrote = cur != des
            if cur == des:
                z += Z["eq"][i]
                p.des = p.csus
                continue
            if cur < des:
                z += 1 + Z["up"][i]
                v = cur + p.att
                if v > 65535:
                    z += Z["upover"][i] - 1
                    clamp = True
                else:
                    clamp = v >= des
                    z += Z["upclamp" if clamp else "upramp"][i] - 1
            else:
                z += Z["dnin"][i] + Z["dn"][i]
                v = cur - p.cdec
                if v < 0:
                    z += Z["dnunder"][i]
                    clamp = True
                else:
                    clamp = v <= des
                    z += Z["dnclamp" if clamp else "dnramp"][i]
            if clamp:
                p.cur = des
                p.des = p.csus
                z += Z["clamp"][i]
                c = 15
            else:
                p.cur = v
                c = 12
            w -= c
            z += Z["credit"][i] + Z["send"][i] + (1 if w >= 0 else 2)
            w = max(0, w)
        new = set()
        for i, p in enumerate(P):
            z += Z["gap1"][i]
            if (p.tr ^ p.gap) & 255:
                z += 2
            else:
                z += Z["gap2"][i]
                if p.tr != p.gap:
                    z += 1
                else:
                    z += Z["rel"][i]
                    release(p)
            guard = 0
            while True:
                z += Z["chk"][i]
                if p.tr & 255:
                    z += 1
                    break
                z += Z["chk2"][i]
                if p.tr:
                    z += Z["dech"][i]
                    break
                z += 1 + Z["cmd"][i]
                guard += 1
                if guard > 10000:
                    raise ValueError("Endlosschleife ohne Dauer")
                if p.pc + 3 > len(d):
                    return
                c, a, b = d[p.pc : p.pc + 3]
                v = a | b << 8
                h = H + p.pc
                if c == 0xCB:
                    z += Z["stop"][i] + Z["dech"][i]
                    break
                if c in (0xFF, 0xFE):
                    return
                nxt = p.pc + 3
                note = c < 0xC0
                w -= 55 if note else 16
                z += (
                    1
                    + inc(h)
                    + Z["cm2"][i]
                    + (2 if note else 1)
                    + Z["cm3"][i]
                    + (1 if w >= 0 else 2)
                    + Z["cm4"][i]
                )
                w = max(0, w)
                tail = inc(h + 2) + Z["t3"][i]
                if note:
                    x = (c & p.mask) + p.tp & 255
                    if mc16:
                        y = max(30, x)
                    else:
                        y = x
                        e = 0
                        while y < 30:
                            y += 24
                            e += 1
                        x = y
                        z += 5 * e - 1 if e else 1
                    p.pitch = x
                    p.div = divisor(x, mc16)
                    y -= 30
                    z += Z["n1"][i] + Z["n2"][i] + draw(i)
                    while True:  # shift the display by octaves until the note fits
                        z += Z["oct1"][i]
                        q = (y >> 1) + 15 - off[i]
                        if q < 0:
                            off[i] -= 12
                            z += Z["octd"][i]
                            continue
                        z += 1 + Z["octc"][i]
                        if q < 40:
                            z += 1
                            break
                        off[i] += 12
                        z += Z["octu"][i]
                    q = y // 24
                    z += Z["n3"][i] + draw(i) + 11 * q + 5 + Z["n4"][i] + 14 * q + 5
                    low = (TEILER[y % 24] >> q & 255) + 8 + (TEILER[y % 24] >> q - 1 & 1 if q else 0)
                    z += 5 if low < 256 else 9
                    z += (
                        Z["n5"][i]
                        + 6 * Z["n6"][i]
                        - 1
                        + Z["n7"][i]
                        + 1
                        + Z["t1"][i]
                        + inc(h + 1)
                        + Z["t2"][i]
                        + tail
                    )
                    p.des = p.vol
                    p.csus = p.sus
                    p.cdec = p.dec
                    p.tr = v
                    new.add(i)
                elif c == 0xC0:
                    release(p)
                    p.tr = v
                    z += 1 + Z["rest"][i] + Z["t1"][i] + inc(h + 1) + Z["t2"][i] + tail
                else:
                    z += 3 + Z["x1"][i]
                    if c < 0xC8:
                        z += Z["x2"][i] + Z["x3"][i] + Z["t1"][i] + inc(h + 1) + Z["t2"][i] + tail
                        if c == 0xC1:
                            p.gap = v
                        elif c == 0xC2:
                            p.tp = a - 256 if a > 127 else a
                            p.mask = b
                        elif c == 0xC3:
                            p.att = v
                        elif c == 0xC4:
                            p.dec = v
                        elif c == 0xC5:
                            p.vol = v
                        elif c == 0xC6:
                            p.sus = v
                        elif c == 0xC7:
                            p.rel = v
                    elif c == 0xC8:
                        z += 1 + Z["ch"][i] + inc(h + 1) + Z["jn"][i] + tail
                        s = b >> 4 if mc16 and n <= 6 else b & 15
                        p.pos = (s >> 2) & 3
                        p.ch = s & 3
                        p.pos = (
                            2 if mc16 and n <= 6 and p.pos == 1 else p.pos
                        )  # stereo/channel (3rd byte; upper 4 bits only for two MC16, where position 1 = right)
                    else:
                        z += 1 + Z["c1"][i]
                        if c == 0xC9:
                            z += Z["call1"][i] + inc(h + 1) + Z["call2"][i]
                            ret[v, i] = nxt
                            nxt = v + 2 * n
                        elif c == 0xCA:
                            z += (
                                1
                                + Z["ret0"][i]
                                + Z["ret1"][i]
                                + inc(h + 1)
                                + Z["ret2"][i]
                                + ((v & 255) + 2 * i > 255)
                                + ((v & 255) + 2 * i + 1 > 255)
                            )
                            nxt = ret[v, i]
                        else:
                            z += 1 + Z["ret0"][i] + 1 + Z["x4"][i]
                            if c != 0xCD:
                                z += 1 + Z["nop"][i] + inc(h + 1) + Z["jn"][i] + tail
                            else:
                                z += Z["cd1"][i] + inc(h + 1) + Z["cd2"][i] + tail
                                if a == 1:
                                    z += 1 + Z["rt"][i]
                                    rate = b
                                elif a == 0:
                                    z += Z["fz"][i]
                                    p.noise = (b == 0x60) and not mc16
                                else:
                                    z += 3 + Z["jn"][i]
                            if c == 0xCC and info["speed"] == 0:
                                tempo = v  # timing mode: 1782000/TEMPO time periods per second
                p.pc = nxt
            p.tr = p.tr - 1 & 0xFFFF
            z += Z["dec"][i] + 2
        z += 3 + 11 * (w + 1) - 1 + 3 - 2
        dt = tempo / 1782000 if tempo else z / CPU
        yield dt, P, new
        t += dt


# ---------------- MIDI ----------------
def halfstep(pitch, tp):
    """Quarter tone value -> semitone. Odd values mostly come from detuning
    (transpose +-1, also plus octaves); then return the undetuned note."""
    if pitch & 1:
        r = tp - 24 * round(tp / 24)
        if r & 1:
            pitch -= 1 if r > 0 else -1
    return pitch // 2


def vlq(v):
    b = [v & 127]
    while v > 127:
        v >>= 7
        b.append(v & 127 | 128)
    return bytes(reversed(b))


def track(ev):
    ev.sort(key=lambda e: (e[0], e[1]))
    out = b""
    last = 0
    for t, _, m in ev:
        out += vlq(t - last) + m
        last = t
    out += b"\0\xff\x2f\0"
    return b"MTrk" + struct.pack(">I", len(out)) + out


def midi(path, name, d, info, pitchbend=False, tonal=True, drums=True):
    n = info["n"]
    q = 240
    sig = None
    for l in range(info["starts"][0], len(d) - 2, 3):
        if d[l] == 0xFB:
            q = word(d, l + 1) or 240
        if d[l] == 0xFD:
            sig = (d[l + 1], d[l + 2])
        if d[l] in (0xCB, 0xFF) or d[l] <= 0xC0:
            break
    q = min(q, 32767)
    chans = [c for c in range(16) if c != 9]
    ev = [[(0, 0, b"\xff\x03" + vlq(len(f"Part {i}")) + f"Part {i}".encode())] for i in range(n)]
    meta = [(0, 0, b"\xff\x03" + vlq(len(name)) + name.encode("ascii", "replace"))]
    for line in info["titles"]:
        meta.append((0, 0, b"\xff\x01" + vlq(len(line)) + line.encode("ascii", "replace")))
    if sig and sig[1] in (1, 2, 4, 8, 16):
        meta.append((0, 0, bytes([255, 0x58, 4, sig[0], int(math.log2(sig[1])), 24, 8])))
    for i in range(n):
        c = chans[i]
        ev[i].append((0, 1, bytes([0xC0 | c, 80])))
        if pitchbend:
            ev[i] += [
                (0, 1, bytes([0xB0 | c, 101, 0])),
                (0, 1, bytes([0xB0 | c, 100, 0])),
                (0, 1, bytes([0xB0 | c, 6, 2])),
            ]
    dr = alfdrums.find_drums(d, info, tonal) if drums else {}
    if any(v for _, v in dr.values()):
        meta.append((0, 1, bytes([0xB9, 7, 88])))  # level matched to the MC1 simulation
    on = [None] * n
    cc = [None] * n
    pan = [None] * n
    dts = []
    tick = 0
    for dt, P, new in play(d, info):
        dts.append(dt)
        for i, p in enumerate(P):
            ch = chans[i]
            lv = p.cur >> 12
            hit = dr.get((tick, i))
            if on[i] and (i in new or (p.cur == 0 and p.des == 0)):
                ev[i].append((tick, 2, bytes([0x80 | on[i][0], on[i][1], 0])))
                on[i] = None
            if hit:  # drums: the volume goes into the velocity
                key, vel = hit
                if key < 0:  # swelling noise: GM 'Reverse Cymbal' on the melody channel
                    end = tick + max(1, p.tr)
                    if vel:
                        ev[i] += [
                            (tick, 3, bytes([0xC0 | ch, -key])),
                            (tick, 3, bytes([0xB0 | ch, 11, 127])),
                            (tick, 4, bytes([0x90 | ch, 60, vel])),
                            (end, 1, bytes([0x80 | ch, 60, 0])),
                            (end, 2, bytes([0xC0 | ch, 80])),
                        ]
                    cc[i] = 127
                    continue
                if vel:
                    ev[i] += [
                        (tick, 4, bytes([0x99, key, vel])),
                        (tick + max(1, min(p.tr, round(0.1 / info["takt"]))), 2, bytes([0x89, key, 0])),
                    ]
                continue
            start = i in new and not p.noise and (p.vol >= 4096 or p.cur >= 4096)  # leave out silent notes
            v = 0 if lv == 0 else round(127 * 10 ** (-(30 - 2 * lv) / 40))
            if on[i] or start:
                if v != cc[i]:
                    ev[i].append((tick, 3, bytes([0xB0 | ch, 11, v])))
                    cc[i] = v
            if start:
                pn = {0: 20, 1: 64, 2: 108}.get(p.pos, 64)
                if pn != pan[i]:
                    ev[i].append((tick, 3, bytes([0xB0 | ch, 10, pn])))
                    pan[i] = pn
                if pitchbend:
                    key = 21 + p.pitch // 2
                    bend = 8192 + (p.pitch & 1) * 2048
                    ev[i].append((tick, 3, bytes([0xE0 | ch, bend & 127, bend >> 7])))
                else:
                    key = 21 + halfstep(p.pitch, p.tp)
                if 0 <= key < 128:
                    ev[i].append((tick, 4, bytes([0x90 | ch, key, 127])))
                    on[i] = (ch, key)
        tick += 1
    # tempo for every two quarters from the real running time; the note grid stays even
    old = None
    for k in range(0, len(dts), 2 * q):
        part = dts[k : k + 2 * q]
        us = min(0xFFFFFF, round(sum(part) / len(part) * q * 1e6))
        if old is None or abs(us / old - 1) > 0.001:
            meta.append((k, 0, b"\xff\x51\x03" + us.to_bytes(3, "big")))
            old = us
    for i in range(n):
        if on[i]:
            ev[i].append((tick, 2, bytes([0x80 | on[i][0], on[i][1], 0])))
    open(path, "wb").write(
        b"MThd" + struct.pack(">IHHH", 6, 1, n + 1, q) + track(meta) + b"".join(track(e) for e in ev)
    )
    return tick


# ---------------- Audio (SN76489) ----------------
def audio(path, d, info):
    import numpy as np
    from scipy.signal import resample_poly

    SR = 44100
    OS = 4
    fs = SR * OS
    n = info["n"]
    mc16 = info.get("card") == "mc16"
    if mc16:  # DAC-76 curve from the ALF manual; volume byte = upper 8 bits
        amp = [((2 ** (v // 32)) * (v % 32 + 33) - 33) / 8159 for v in range(256)]
        shift = 8
        clock = 1782000
    else:
        amp = [0] + [10 ** (-(30 - 2 * v) / 20) for v in range(1, 16)]
        shift = 12
        clock = CPU / 16
    lfsr = np.empty(32767, np.float32)
    r = 0x4000
    for k in range(32767):
        lfsr[k] = 1 if r & 1 else -1
        r = (r >> 1) | (((r ^ (r >> 1)) & 1) << 14)
    L = []
    R = []
    ph = [0.0] * n
    t = 0.0
    done = 0
    # MC1: registers of the three SN76489 (3 tones + noise per stereo position)
    tdiv = [[0] * 3 for _ in range(3)]
    vol = [[0] * 4 for _ in range(3)]
    tph = [[0.0] * 3 for _ in range(3)]
    nph = [0.0] * 3
    for dt, P, new in play(d, info):
        t += dt
        m = int(t * fs) - done
        done += m
        l = np.zeros(m, np.float32)
        r_ = np.zeros(m, np.float32)
        if not mc16:
            for i, p in enumerate(P):
                g, c = min(p.pos, 2), min(p.ch, 2)
                if p.wrote:
                    vol[g][3 if p.noise else c] = (
                        p.cur >> 12
                    )  # FUZZ redirects the volume to the noise generator
                if i in new:
                    tdiv[g][c] = p.div
            for g in range(3):
                for c in range(4):
                    k = 2 if c == 3 else c  # noise clock = tone channel 2 of the same position
                    if not tdiv[g][k]:
                        continue
                    f = clock / tdiv[g][k]
                    a = amp[vol[g][c]]
                    start = nph[g] if c == 3 else tph[g][c]
                    end = (start + m * f / fs) % 32767
                    if c == 3:
                        nph[g] = end
                    else:
                        tph[g][c] = end
                    if not a or (c < 3 and f > 20000):
                        continue
                    x = start + np.arange(m) * (f / fs)
                    w = lfsr[x.astype(np.int64) % 32767] if c == 3 else np.where(x % 1 < 0.5, 1.0, -1.0)
                    w = (w * a).astype(np.float32)
                    if g != 2:
                        l += w
                    if g != 0:
                        r_ += w
            L.append(l)
            R.append(r_)
            continue
        for i, p in enumerate(P):
            if not p.div:
                continue
            f = clock / p.div
            a = amp[p.cur >> shift]
            x = ph[i] + np.arange(m) * (f / fs)
            ph[i] = (ph[i] + m * f / fs) % 32767
            if not a:
                continue
            w = lfsr[x.astype(np.int64) % 32767] if p.noise else np.where(x % 1 < 0.5, 1.0, -1.0)
            w = (w * a).astype(np.float32)
            if p.pos != 2:
                l += w
            if p.pos != 0:
                r_ += w
        L.append(l)
        R.append(r_)
    s = np.stack([resample_poly(np.concatenate(c), 1, OS) for c in (L, R)], 1)
    if info.get("tausch"):
        s = s[:, ::-1]
    s -= s.mean(0)
    s *= 0.9 / max(1e-9, np.abs(s).max())
    w = wave.open(path, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((s * 32767).astype("<i2").tobytes())
    w.close()


def safe(s):
    return " ".join(
        re.sub(r"[^\w .-]", " ", s.replace("'", "").replace("&", " and ").replace("#", "Nr ")).split()
    )


def fingerprint(d, info):
    """Sound in the MC1 and MC16 model plus title text; equal = duplicate."""
    hs = []
    for card in ("mc1", "mc16"):
        i = dict(info, card=card)
        h = 0
        for dt, P, new in play(d, i):
            h = hash((h, dt, tuple(new), tuple((p.cur >> 8, p.div, p.pos, p.noise) for p in P)))
        hs.append(h)
    return hs[0], hs[1], " ".join(" ".join(info["titles"]).upper().split())
