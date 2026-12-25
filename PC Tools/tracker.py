# (2026) VMM - Vintage Micro Music
"""Tracker modules: reads Amiga MOD and Scream Tracker 3 (S3M) files and plays them tick by tick, without sound output.

lies(data)          module: titel, kan (channels), ins (instruments from 1: name, len, vol, loop, ls, ll, pcm), pan (0 left
                    to 1 right for each channel), an (their numbers in the file, from 0), art ("MOD" or "S3M")
spiele(M, seconds)  yields (seconds, [channel state], start of a pattern position) for every tick. Channel state: i number of
                    the instrument, rate values per second, av volume 0-64, pos position in the sample, neu start position
                    if a note starts in this tick, otherwise None

mc16konv.py makes songs from it, VMM Studio plays the original. Documentation: "5 Converters and Tools.pdf", section 5.
"""

import math
import struct

from dos33 import Fehler

ENDUNGEN = (".mod", ".s3m")
SINUS = [round(255 * math.sin(math.pi * i / 32)) for i in range(32)]


def ist_modul(name):
    """by the file name; on the Amiga MOD files begin with "mod." """
    return name.lower().endswith(ENDUNGEN) or name.lower().startswith("mod.")


def lies(d):
    return lies_s3m(d) if d[44:48] == b"SCRM" else lies_mod(d)


def spiele(M, maxs):
    return (spiele_s3m if M["art"] == "S3M" else spiele_mod)(M, maxs)


# ---------------- Amiga MOD ----------------
PAULA = 7093789.2 / 2


def lies_mod(d):
    kz = d[1080:1084]
    n = 31
    kan = {
        b"M.K.": 4,
        b"M!K!": 4,
        b"FLT4": 4,
        b"4CHN": 4,
        b"6CHN": 6,
        b"8CHN": 8,
        b"FLT8": 8,
        b"OCTA": 8,
        b"CD81": 8,
    }.get(kz)
    if kan is None and kz[1:] == b"CHN" and kz[:1].isdigit():
        kan = int(kz[:1])
    if kan is None and kz[2:] == b"CH" and kz[:2].isdigit():
        kan = int(kz[:2])
    if kan is None:
        n = 15
        kan = 4
        if len(d) < 1700 or any(d[20 + 30 * i + 25] > 64 or d[20 + 30 * i + 24] > 15 for i in range(15)):
            raise Fehler("keine MOD-Datei oder gepackt")
    if kz == b"FLT8":
        raise Fehler("FLT8-Module werden nicht unterstuetzt")
    ins = [None]
    o = 20
    for i in range(n):
        x = d[o : o + 30]
        l, ft, vol, ls, ll = struct.unpack(">HBBHH", x[22:30])
        ins.append(
            dict(
                name=x[:22].split(b"\0")[0].decode("latin-1").strip(),
                len=2 * l,
                ft=(ft & 15) - 16 * ((ft & 15) > 7),
                vol=min(64, vol),
                ls=2 * ls if n == 31 else ls,
                ll=2 * ll,
            )
        )
        o += 30
    laenge = d[o]
    folge = list(d[o + 2 : o + 130])
    o += 130 + (4 if n == 31 else 0)
    np = max(folge) + 1
    daten = sum(i["len"] for i in ins[1:])
    brauch = lambda k: o + k * 256 * kan + daten
    if laenge and laenge <= 128 and abs(len(d) - brauch(max(folge[:laenge]) + 1)) < abs(len(d) - brauch(np)):
        np = max(folge[:laenge]) + 1  # entries behind the end do not count
    if not 1 <= laenge <= 128 or max(folge) > 127 or len(d) < o + np * 256 * kan:
        raise Fehler("keine MOD-Datei, gepackt oder beschaedigt")
    if (
        kz == b"M.K."
        and all(i["vol"] == 64 and i["ft"] == 0 for i in ins[1:] if i["len"])
        and 0 <= len(d) - (o + np * 2048 + daten) <= 2
    ):
        kan = 8  # 8 channels under a wrong signature (WOW)
    pat = []
    for p in range(np):
        rows = []
        for r in range(64):
            z = []
            for c in range(kan):
                a, b, c_, e = d[o : o + 4]
                o += 4
                z.append(((a & 0xF0) | c_ >> 4, (a & 15) << 8 | b, c_ & 15, e))
            rows.append(z)
        pat.append(rows)
    for i in ins[1:]:
        if d[o : o + 5] == b"ADPCM":  # packed samples (ModPlug)
            tab = [x - 256 if x > 127 else x for x in d[o + 5 : o + 21]]
            w = 0
            y = []
            for b in d[o + 21 : o + 21 + (i["len"] + 1) // 2]:
                for q in (b & 15, b >> 4):
                    w = (w + tab[q] + 128) % 256 - 128
                    y.append(w)
            i["pcm"] = y[: i["len"]]
            o += 21 + (i["len"] + 1) // 2
            i["loop"] = i["ll"] > 2 and i["ls"] < len(i["pcm"])
            continue
        i["pcm"] = [x - 256 if x > 127 else x for x in d[o : o + i["len"]]]
        o += i["len"]
        i["loop"] = i["ll"] > 2 and i["ls"] < len(i["pcm"])
    return dict(
        titel=d[:20].split(b"\0")[0].decode("latin-1").strip(),
        kan=kan,
        ins=ins,
        folge=folge[:laenge],
        pat=pat,
        art="MOD",
        an=range(kan),
        pan=[(0.15, 0.85, 0.85, 0.15)[c % 4] for c in range(kan)],
    )


def spiele_mod(M, maxs):
    """Tracker playback tick by tick: yields (seconds, [channel state], start of a pattern position)"""
    K = [
        dict(
            i=0,
            per=0,
            ziel=0,
            vol=0,
            pos=0.0,
            porta=0,
            vs=0,
            vd=0,
            vp=0,
            ts=0,
            td=0,
            tp=0,
            off=0,
            neu=None,
            loop=0,
            lz=0,
            aus=0,
            av=0,
        )
        for _ in range(M["kan"])
    ]
    sp, bpm = 6, 125
    o = r = 0
    t = 0.0
    war = set()
    halt = 0

    def per(p, ft):
        return p * 2 ** (-ft / 96)

    while o < len(M["folge"]) and t < maxs:
        if (o, r) in war and not halt:
            break
        war.add((o, r))
        Z = M["pat"][M["folge"][o]][r]
        brk = jmp = None
        verz = 0
        loop = None
        for k, (i, p, e, x) in zip(K, Z):
            if e == 15 and x:
                if x < 32:
                    sp = x
                else:
                    bpm = x
            elif e == 11:
                jmp = x
                brk = brk or 0
            elif e == 13:
                brk = min(63, (x >> 4) * 10 + (x & 15))
                jmp = jmp if jmp is not None else o + 1
            elif e == 14 and x >> 4 == 14:
                verz = x & 15
        ticks = sp * (1 + verz)
        for tk in range(ticks):
            for c, (k, (i, p, e, x)) in enumerate(zip(K, Z)):
                k["neu"] = None
                hi, lo = x >> 4, x & 15
                delay = lo if e == 14 and hi == 13 else 0
                if tk == delay and (tk == 0 or delay):
                    if 0 < i < len(M["ins"]):
                        k["i"] = i
                        k["vol"] = M["ins"][i]["vol"]
                    if p:
                        ft = M["ins"][k["i"]]["ft"] if k["i"] else 0
                        if e == 14 and hi == 5:
                            ft = lo - 16 * (lo > 7)
                        q = per(p, ft)
                        if e in (3, 5) and k["per"]:
                            k["ziel"] = q
                        else:
                            k["per"] = k["ziel"] = q
                            k["pos"] = 0.0
                            k["vp"] = k["tp"] = 0
                            k["neu"] = 0
                        if e == 9 and k["neu"] is not None:
                            k["off"] = x * 256 or k["off"]
                            k["pos"] = k["neu"] = k["off"]
                if tk == 0:
                    if e == 12:
                        k["vol"] = min(64, x)
                    elif e == 3 and x:
                        k["porta"] = x
                    elif e == 4:
                        k["vs"] = hi or k["vs"]
                        k["vd"] = lo or k["vd"]
                    elif e == 7:
                        k["ts"] = hi or k["ts"]
                        k["td"] = lo or k["td"]
                    elif e == 14:
                        if hi == 1:
                            k["per"] = max(113, k["per"] - lo)
                        elif hi == 2:
                            k["per"] = min(856, k["per"] + lo)
                        elif hi == 10:
                            k["vol"] = min(64, k["vol"] + lo)
                        elif hi == 11:
                            k["vol"] = max(0, k["vol"] - lo)
                        elif hi == 6:
                            if lo == 0:
                                k["loop"] = r
                            else:
                                if k["lz"] == 0:
                                    k["lz"] = lo
                                    loop = k["loop"]
                                else:
                                    k["lz"] -= 1
                                    if k["lz"]:
                                        loop = k["loop"]
                elif tk % sp:
                    if e == 1:
                        k["per"] = max(113, k["per"] - x)
                    elif e == 2:
                        k["per"] = min(856, k["per"] + x)
                    if e in (3, 5) and k["per"] and k["ziel"]:
                        k["per"] = (
                            min(k["ziel"], k["per"] + k["porta"])
                            if k["per"] < k["ziel"]
                            else max(k["ziel"], k["per"] - k["porta"])
                        )
                    if e in (5, 6, 10):
                        k["vol"] = max(0, min(64, k["vol"] + (hi if hi else -lo)))
                    if e in (4, 6):
                        k["vp"] = (k["vp"] + k["vs"]) & 63
                    if e == 7:
                        k["tp"] = (k["tp"] + k["ts"]) & 63
                if e == 14 and hi == 12 and tk == lo:
                    k["vol"] = 0
                if e == 14 and hi == 9 and lo and tk and tk % lo == 0:
                    k["pos"] = 0.0
                    k["neu"] = 0
                pe = k["per"]
                vo = k["vol"]
                if e == 0 and x and pe:
                    pe *= 2 ** (-(0, hi, lo)[tk % 3] / 12)
                if e in (4, 6):
                    pe += SINUS[k["vp"] & 31] * k["vd"] / 128 * (1 if k["vp"] < 32 else -1)
                if e == 7:
                    vo = max(
                        0, min(64, vo + SINUS[k["tp"] & 31] * k["td"] / 64 * (1 if k["tp"] < 32 else -1))
                    )
                k["rate"] = PAULA / pe if pe > 0 else 0
                k["av"] = vo
            yield t, K, (o, r) if tk == 0 else None
            for k in K:
                k["pos"] += k["rate"] * 2.5 / bpm
            t += 2.5 / bpm
        if loop is not None:
            r = loop
            [war.discard((o, q)) for q in range(loop, 64)]
            continue
        if jmp is not None:
            if jmp <= o and (jmp, brk or 0) in war:
                break
            o, r = jmp, brk or 0
        else:
            r += 1
            if r == 64:
                o += 1
                r = 0
        for k in K:
            if r == 0:
                k["loop"] = 0


# ---------------- Scream Tracker 3 (S3M) ----------------
UHR_ST3 = 14317056  # rate = UHR_ST3 / period
OKTAVE = (1712, 1616, 1524, 1440, 1356, 1280, 1208, 1140, 1076, 1016, 960, 907)
D, E, F, G, H, I, J, K, L, Q, R, S = (ord(c) - 64 for c in "DEFGHIJKLQRS")
GEMEINSAM = {D, E, F, I, J, K, L, Q, R, S}  # effects that use the last value of any effect if their own is 0


def _instrument(d, p, unsigned):
    b = d[p : p + 80]
    if len(b) < 80:
        raise Fehler("S3M-Datei beschaedigt")
    x = dict(name=b[48:76].split(b"\0")[0].decode("cp437").strip(), len=0, vol=min(64, b[28]), ls=0, ll=0, loop=False)
    x.update(c2=struct.unpack("<I", b[32:36])[0] or 8363, pcm=[])
    if b[0] == 1:
        n, ls, le = struct.unpack("<III", b[16:28])
        a = (b[13] << 16 | b[14] | b[15] << 8) * 16
        if b[30]:
            raise Fehler("S3M mit gepackten Samples wird nicht unterstuetzt")
        w = 2 if b[31] & 4 else 1  # 16 bits; of a stereo sample only the left half, which comes first
        roh = d[a : a + n * w]
        if w == 2:
            y = struct.unpack(f"<{len(roh) // 2}H", roh[: len(roh) // 2 * 2])
            y = [(v - 32768 if unsigned else v - 65536 * (v > 32767)) / 256 for v in y]
        else:
            y = [v - 128 if unsigned else v - 256 * (v > 127) for v in roh]
        x.update(pcm=y, len=len(y))
        if b[31] & 1 and ls + 2 < le and ls < len(y):
            x["loop"] = True
            x["pcm"] = y[:le]
            x.update(ls=ls, ll=min(le, len(y)) - ls)
    elif b[0] >= 2:  # AdLib: a plain square wave of 32 values, fading if the operator has no sustain
        x["adlib"] = True
        if b[0] == 2 and b[16 + 1] & 32:
            x.update(pcm=[100] * 16 + [-100] * 16, len=32, loop=True, ls=0, ll=32)
        else:
            fall = max(1, b[16 + 5] & 15) if b[0] == 2 else 8
            n = int(8363 * min(3, 6 / 2 ** (fall / 2))) // 32 * 32 + 32
            x.update(pcm=[(100 if i % 32 < 16 else -100) * math.exp(-4 * i / n) for i in range(n)], len=n)
    return x


def lies_s3m(d):
    try:
        no, ni, np, _, _, ffi = struct.unpack("<6H", d[32:44])
        gv, sp, bpm, mv, _, dp = d[48:54]
        folge = [x for x in d[96 : 96 + no]]
        a = 96 + no
        ip = struct.unpack(f"<{ni}H", d[a : a + 2 * ni])
        pp = struct.unpack(f"<{np}H", d[a + 2 * ni : a + 2 * (ni + np)])
        a += 2 * (ni + np)
        lage = [d[a + c] if dp == 252 else 0 for c in range(32)]
        an = [c for c in range(32) if d[64 + c] < 128]
        ins = [None] + [_instrument(d, 16 * p, ffi == 2) for p in ip]
        pat = []
        benutzt = set()
        for p in pp:
            Z = [[None] * 32 for _ in range(64)]
            a, r = 16 * p + 2, 0
            while p and r < 64:
                b = d[a]
                a += 1
                if not b:
                    r += 1
                    continue
                n, i, v, e, x = 255, 0, 255, 0, 0
                if b & 32:
                    n, i = d[a : a + 2]
                    a += 2
                if b & 64:
                    v = d[a]
                    a += 1
                if b & 128:
                    e, x = d[a : a + 2]
                    a += 2
                Z[r][b & 31] = (n, i, v, e, x)
                if n < 254:
                    benutzt.add(b & 31)
            pat.append(Z)
    except (struct.error, IndexError, ValueError):
        raise Fehler("S3M-Datei beschaedigt") from None
    if 255 in folge:
        folge = folge[: folge.index(255)]
    folge = [x for x in folge if x < np]
    an = [c for c in an if c in benutzt]
    if not folge or not an:
        raise Fehler("leeres Modul")
    # Global effects count even in channels without notes; the player reads them from all 32 channels
    pan = []
    for c in an:
        t = d[64 + c]
        q = 0.5 if not mv & 128 or t >= 16 else 0.2 if t < 8 else 0.8
        pan.append((lage[c] & 15) / 15 if lage[c] & 32 else q)
    return dict(
        titel=d[:28].split(b"\0")[0].decode("cp437").strip(),
        kan=len(an), ins=ins, folge=folge, pat=pat, art="S3M", pan=pan,
        an=an, aus=[c for c in range(32) if d[64 + c] >= 128],
        gv=min(64, gv) or 64, sp=sp or 6, bpm=bpm if bpm > 32 else 125, grenzen=bool(d[38] & 16), schnell=bool(d[38] & 64) or d[40:42] == b"\0\x13",
    )  # fmt: skip


def _retrig(v, x):
    """Change of the volume by effect Q"""
    if x in (6, 7, 14, 15):
        return {6: v * 2 // 3, 7: v // 2, 14: v * 3 // 2, 15: v * 2}[x]
    return v + (0, -1, -2, -4, -8, -16, 0, 0, 0, 1, 2, 4, 8, 16)[x]


def spiele_s3m(M, maxs):
    """M["pan"] is replaced by the average position of each channel at the end (effect S8)"""
    kanaele = [
        dict(
            i=0, naechst=0, per=0, ziel=0, vol=0, pos=0.0, rate=0, av=0, neu=None, pan=p, wert=0, porta=0, off=0,
            vs=0, vd=0, vp=0, tp=0, zaehl=0, trem=0, loop=0, lz=0,
        )
        for p in M["pan"]
    ]  # fmt: skip
    ins, folge = M["ins"], M["folge"]
    summe = [[0, 0] for _ in kanaele]
    sp, bpm, gv = M["sp"], M["bpm"], M["gv"]
    pmin, pmax = (4 * 113, 4 * 856) if M["grenzen"] else (64, 32767)
    begrenzt = lambda q: max(pmin, min(pmax, q))
    leer = (255, 0, 255, 0, 0)
    o = r = 0
    t = 0.0
    war = set()

    def periode(k, n):
        return OKTAVE[min(11, n & 15)] * 8363 * 16 / 2 ** (n >> 4) / ins[k["i"]]["c2"]

    def note(k, n):
        if not 0 < k["naechst"] < len(ins) or not ins[k["naechst"]]["pcm"]:
            k["per"] = 0
            return
        k["i"] = k["naechst"]
        k["per"] = k["ziel"] = periode(k, n)
        k["pos"] = 0.0
        k["neu"] = 0
        k["vp"] = k["tp"] = k["zaehl"] = 0

    while o < len(folge) and t < maxs:
        if (o, r) in war:
            break
        war.add((o, r))
        zeile = M["pat"][folge[o]][r]
        Z = [zeile[c] or leer for c in M["an"]]
        jmp = brk = loop = None
        verz = 0
        gneu = None
        for c, z in enumerate(zeile):
            if not z or c in M["aus"]:
                continue
            e, x = z[3], z[4]
            if e == 1 and x:  # A
                sp = x
            elif e == 2:  # B
                jmp = x
            elif e == 3:  # C
                brk = min(63, (x >> 4) * 10 + (x & 15))
            elif e == 20 and x > 32:  # T
                bpm = x
            elif e == 22 and x <= 64:  # V
                gneu = x
            elif e == S and x >> 4 == 14 and not verz:
                verz = x & 15
        P = []  # effect with the value that counts
        for k, (n, i, v, e, x) in zip(kanaele, Z):
            if x:
                k["wert"] = x
            elif e in GEMEINSAM:
                x = k["wert"]
            P.append((n, i, v, e, x, x >> 4, x & 15))
        for tk in range(sp * (1 + verz)):
            for c, (k, (n, i, v, e, x, hi, lo)) in enumerate(zip(kanaele, P)):
                k["neu"] = None
                if tk == (lo if e == S and hi == 13 else 0):
                    if i:
                        k["naechst"] = i
                        if i < len(ins):
                            k["vol"] = ins[i]["vol"]
                    if n == 254:
                        k["per"] = 0
                    elif n < 254:
                        if e in (G, L) and k["per"] and k["i"]:
                            k["ziel"] = periode(k, n)
                        else:
                            note(k, n)
                    if v <= 64:
                        k["vol"] = v
                    if e == 15:  # O
                        k["off"] = x * 256 or k["off"]
                        if k["neu"] is not None:
                            k["pos"] = k["neu"] = k["off"]
                per, vol = k["per"], k["vol"]
                erst = tk % sp == 0
                if tk == 0:
                    if e == G and x:
                        k["porta"] = x
                    elif e in (H, 21):
                        k["vs"], k["vd"] = hi or k["vs"], lo or k["vd"]
                    elif e == S and hi == 8:
                        k["pan"] = lo / 15
                    elif e == 24 and x <= 128:  # X, not in Scream Tracker itself
                        k["pan"] = x / 128
                    elif e == S and hi == 11:
                        if lo == 0:
                            k["loop"] = r
                        elif k["lz"] == 0:
                            k["lz"], loop = lo, k["loop"]
                        else:
                            k["lz"] -= 1
                            loop = k["loop"] if k["lz"] else loop
                    elif e == E and per:
                        per += 4 * lo if hi == 15 else lo if hi == 14 else 0
                    elif e == F and per:
                        per -= 4 * lo if hi == 15 else lo if hi == 14 else 0
                if e in (D, K, L):
                    if lo == 15 and hi:
                        vol += hi if tk == 0 else 0
                    elif hi == 15 and lo:
                        vol -= lo if tk == 0 else 0
                    elif not erst or M["schnell"]:
                        vol += -lo if lo else hi
                if not erst and per:
                    if e == E and x < 0xE0:
                        per += 4 * x
                    elif e == F and x < 0xE0:
                        per -= 4 * x
                    if e in (G, L) and k["ziel"]:
                        q = 4 * k["porta"]
                        per = min(k["ziel"], per + q) if per < k["ziel"] else max(k["ziel"], per - q)
                    if e in (H, 21, K):
                        k["vp"] = (k["vp"] + k["vs"]) & 63
                    elif e == R:
                        k["tp"] = (k["tp"] + hi) & 63
                if e == S and hi == 12 and tk == lo and lo:
                    k["per"] = per = 0
                if e == Q and lo:
                    if k["zaehl"] >= lo:
                        k["zaehl"] = 0
                        k["pos"], k["neu"] = 0.0, 0
                        vol = _retrig(vol, hi)
                    k["zaehl"] += 1
                k["vol"] = vol = max(0, min(64, vol))
                if per:
                    k["per"] = per = begrenzt(per)
                if e == J and per:
                    per /= 2 ** ((0, hi, lo)[tk % 3] / 12)
                schwing = lambda p: SINUS[p & 31] * (1 if p < 32 else -1)
                if e in (H, K, 21) and per:
                    per += schwing(k["vp"]) * k["vd"] / (128 if e == 21 else 32)
                if e == R:
                    vol = max(0, min(64, vol + schwing(k["tp"]) * lo / 128))
                if e == I:
                    k["trem"] = (k["trem"] + 1) % (hi + lo + 2)
                    if k["trem"] > hi:
                        vol = 0
                if k["neu"] is not None and not per:
                    k["neu"] = None
                k["rate"] = UHR_ST3 / per if per > 0 else 0
                k["av"] = vol * gv / 64 if per else 0
                summe[c][0] += k["pan"] * k["av"]
                summe[c][1] += k["av"]
            yield t, kanaele, (o, r) if tk == 0 else None
            for k in kanaele:
                k["pos"] += k["rate"] * 2.5 / bpm
            t += 2.5 / bpm
        gv = gv if gneu is None else gneu
        M["pan"] = [a / b if b else p for (a, b), p in zip(summe, M["pan"])]
        if loop is not None:
            r = loop
            [war.discard((o, q)) for q in range(loop, 64)]
            continue
        if jmp is not None or brk is not None:
            o, r = o + 1 if jmp is None else jmp, brk or 0
        else:
            o, r = (o, r + 1) if r < 63 else (o + 1, 0)
        if r == 0:
            for k in kanaele:
                k["loop"] = 0
