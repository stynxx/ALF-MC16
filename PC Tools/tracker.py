# (2026) VMM - Vintage Micro Music
"""Tracker modules: reads Amiga MOD, Scream Tracker 3 (S3M), FastTracker 2 (XM) and OctaMED (MMD0 to MMD3) files and plays them tick by tick, without sound output.

lies(data)          module: titel, kan (channels), ins (instruments from 1: name, len, vol, loop, ls, ll, pcm), pan (0 left
                    to 1 right for each channel), an (their numbers in the file, from 0), art ("MOD", "S3M", "XM" or "MED")
spiele(M, seconds)  yields (seconds, [channel state], start of a pattern position) for every tick. Channel state: i number of
                    the instrument, rate values per second, av volume 0-64, pos position in the sample, neu start position
                    if a note starts in this tick, otherwise None; w (MED) sample to be heard if not that of instrument i

mc16konv.py makes songs from it, VMM Disk Studio plays the original. Documentation: "5 Converters and Tools.pdf", section 5.
"""

import math
import struct

from dos33 import Fehler

ENDUNGEN = (".mod", ".s3m", ".xm", ".med", ".8med", ".mmd0", ".mmd1", ".mmd2", ".mmd3")
SINUS = [round(255 * math.sin(math.pi * i / 32)) for i in range(32)]


def ist_modul(name):
    """by the file name; on the Amiga the kind often stands in front ("mod.name") """
    return name.lower().endswith(ENDUNGEN) or name.lower().startswith(("mod.", "med.", "8med.", "mmd"))


def lies(d):
    if d[:17] == b"Extended Module: ":
        return lies_xm(d)
    if d[:3] == b"MMD":
        return lies_med(d)
    if d[:3] == b"MED" and d[3:4] < b" ":
        raise Fehler("sehr alte MED-Datei, bitte in OctaMED als Modul speichern")
    return lies_s3m(d) if d[44:48] == b"SCRM" else lies_mod(d)


def spiele(M, maxs):
    return dict(MOD=spiele_mod, S3M=spiele_s3m, XM=spiele_xm, MED=spiele_med)[M["art"]](M, maxs)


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


# ---------------- FastTracker 2 (XM) ----------------
def _huellkurve(b, n, sus, ls, le, typ):
    """Volume envelope: points [(tick, value)], place where it waits for the end of the note, loop; None if not used"""
    if not typ & 1 or not 1 <= n <= 12:
        return None
    P = [struct.unpack("<2H", b[4 * k : 4 * k + 4]) for k in range(n)]
    P = [(x, min(64, y)) for x, y in P]
    w = lambda k: P[k][0] if k < n else None
    return dict(p=P, sus=w(sus) if typ & 2 else None, schleife=(w(ls), w(le)) if typ & 4 and ls < n and le < n else None)


def _schleife(x, y, ls, ll, art):
    """Sets sample values and loop; art: 0 none, 1 forward, 2 forward and backward (written out)"""
    x.update(pcm=y, len=len(y), loop=False, ls=0, ll=0)
    ll = min(ll, len(y) - ls)
    if art and ll > 2 and ls >= 0:
        y = y[: ls + ll]
        if art == 2:
            y = y + y[ls:][::-1]
            ll *= 2
        x.update(pcm=y, loop=True, ls=ls, ll=ll)


def lies_xm(d):
    """Instruments keep their numbers; if one has several samples, the others follow behind the last instrument"""
    try:
        ver, kopf = struct.unpack("<HI", d[58:64])
        if not 0x102 <= ver <= 0x104:
            raise Fehler("XM-Datei einer alten Version wird nicht unterstuetzt")
        no, rest, kan, np, ni, fl, sp, bpm = struct.unpack("<8H", d[64:80])
        folge = list(d[80 : 80 + min(no, 256)])
        if not 0 < kan <= 128 or np > 256 or ni > 256:
            raise Fehler("XM-Datei beschaedigt")
        a = 60 + kopf
        def lies_muster(a):
            pat = []
            for _ in range(np):
                if ver == 0x102:
                    hl, _, zeilen, n = struct.unpack("<IBBH", d[a : a + 8])
                    zeilen += 1
                else:
                    hl, _, zeilen, n = struct.unpack("<IBHH", d[a : a + 9])
                a += hl
                e = a + n
                if zeilen > 1024 or a > len(d):
                    raise Fehler("XM-Datei beschaedigt")
                Z = [[(0, 0, 0, 0, 0)] * kan for _ in range(zeilen)]
                for r in range(zeilen if n else 0):
                    for c in range(kan):
                        if a >= e:
                            break
                        b = d[a]
                        if b & 128:
                            a += 1
                            z = []
                            for k in range(5):
                                z.append(d[a] if b >> k & 1 else 0)
                                a += b >> k & 1
                        else:
                            z = d[a : a + 5]
                            a += 5
                        Z[r][c] = tuple(z)
                a = e
                pat.append(Z)
            return pat, a

        def lies_daten(K, a):
            for l, ls, ll, typ, pack, x in K:
                if pack == 0xAD and not typ & 16:  # ADPCM (ModPlug)
                    tab = struct.unpack("16b", d[a : a + 16])
                    w, y = 0, []
                    for v in d[a + 16 : a + 16 + (l + 1) // 2]:
                        for z in (v & 15, v >> 4):
                            w = (w + tab[z] + 128) % 256 - 128
                            y.append(w)
                    a += 16 + (l + 1) // 2
                    y = y[:l]
                elif typ & 16:
                    y, w = [], 0
                    for v in struct.unpack(f"<{l // 2}H", d[a : a + l // 2 * 2].ljust(l // 2 * 2, b"\0")):
                        w = w + v & 0xFFFF
                        y.append((w - 65536 * (w > 32767)) / 256)
                    a += l
                    ls, ll = ls // 2, ll // 2
                    if typ & 32:  # stereo (OpenMPT): left half
                        y, ls, ll = y[: len(y) // 2], ls // 2, ll // 2
                else:
                    y, w = [], 0
                    for v in d[a : a + l]:
                        w = w + v & 255
                        y.append(w - 256 * (w > 127))
                    a += l
                    if typ & 32:
                        y, ls, ll = y[: len(y) // 2], ls // 2, ll // 2
                _schleife(x, y, ls, ll, typ & 3 if typ & 3 < 3 else 2)
            return a

        spaeter = []
        if ver == 0x104:
            pat, a = lies_muster(a)
        ins, mehr = [None], []
        for _ in range(ni):
            if a + 4 > len(d):  # some programs leave out the empty instruments at the end
                break
            g = struct.unpack("<I", d[a : a + 4])[0]
            b = d[a : a + max(g, 29)].ljust(263, b"\0")
            name = b[4:26].split(b"\0")[0].decode("cp437").strip()
            n = struct.unpack("<H", b[27:29])[0]
            a += max(g, 4)
            leer = dict(name=name, len=0, vol=64, ls=0, ll=0, loop=False, pcm=[], karte=None)
            if not n:
                ins.append(leer)
                continue
            hg = struct.unpack("<I", b[29:33])[0] or 40
            kurve = _huellkurve(b[129:177], b[225], b[227], b[228], b[229], b[233])
            aus = struct.unpack("<H", b[239:241])[0]
            K = []
            for k in range(n):
                q = d[a : a + 40].ljust(40, b"\0")
                a += hg
                l, ls, ll, vol, ft, typ, pan, rel, pack = struct.unpack("<IIIBbBBbB", q[:18])
                l = min(l, len(d))
                K.append((l, ls, ll, typ, pack, dict(leer, vol=min(64, vol), ft=ft, rel=rel, pan=pan / 255, kurve=kurve, aus=aus)))
            if ver == 0x104:
                a = lies_daten(K, a)
            else:
                spaeter.append(K)
            K = [k[5] for k in K]
            nr = [len(ins)]
            ins.append(K[0])
            for x in K[1:]:
                x["folgt"] = True
                mehr.append(x)
                nr.append(-len(mehr))
            K[0]["karte"] = [nr[k] if k < len(nr) else 0 for k in b[33:129]]
        if ver < 0x104:  # versions 1.02 and 1.03: patterns behind the instruments, then the values of all samples
            pat, a = lies_muster(a)
            for K in spaeter:
                a = lies_daten(K, a)
    except (struct.error, IndexError, ValueError):
        raise Fehler("XM-Datei beschaedigt") from None
    n = len(ins)
    ins += mehr
    for x in ins[1:n]:
        if x["karte"]:
            x["karte"] = [k if k >= 0 else n - 1 - k for k in x["karte"]]
    folge = [x for x in folge if x < np]
    benutzt = sorted({c for p in set(folge) for Z in pat[p] for c, z in enumerate(Z) if 0 < z[0] < 97})
    if not folge or not benutzt:
        raise Fehler("leeres Modul")
    return dict(
        titel=d[17:37].split(b"\0")[0].decode("cp437").strip(),
        kan=kan, ins=ins, folge=folge, pat=pat, art="XM", pan=[0.5] * kan, an=range(kan),
        linear=bool(fl & 1), sp=sp or 6, bpm=bpm if bpm >= 32 else 125, rest=rest if rest < len(folge) else 0,
    )  # fmt: skip


def _kurvenwert(K, x):
    P = K["p"]
    if x >= P[-1][0]:
        return P[-1][1]
    for (a, u), (b, v) in zip(P, P[1:]):
        if a <= x < b:
            return u + (v - u) * (x - a) / (b - a)
    return P[0][1]


def spiele_xm(M, maxs):
    ins, folge, linear = M["ins"], M["folge"], M["linear"]
    kanaele = [
        dict(
            i=0, inst=0, x=None, per=0, ziel=0, vol=0, pos=0.0, rate=0, av=0, neu=None, pan=0.5, porta=0, off=0, an=True,
            env=0, fade=1.0, vs=0, vd=0, vp=0, ts=0, td=0, tp=0, zaehl=0, trem=0, loop=0, lz=0, mem={}, arp=0,
        )
        for _ in range(M["kan"])
    ]  # fmt: skip
    summe = [[0, 0] for _ in kanaele]
    sp, bpm, gv = M["sp"], M["bpm"], 64
    schwing = lambda p: SINUS[p & 31] * (1 if p & 63 < 32 else -1)

    def periode(n, x, ft=None):
        n += x["rel"] - 1
        ft = x["ft"] if ft is None else ft
        return 7680 - 64 * n - ft / 2 if linear else 1712 * 2 ** ((48 - n - ft / 128) / 12)

    def rate(p):
        return 8363 * 2 ** ((4608 - p) / 768) if linear else 8363 * 1712 / p

    def note(k, n, e, x):
        """Start note n (1-96) of the current instrument"""
        i = ins[k["inst"]] if 0 < k["inst"] < len(ins) else None
        s = i["karte"][n - 1] if i and i["karte"] else 0
        if not s or not ins[s]["pcm"]:
            k["per"] = 0
            k["x"] = None
            return
        k["i"], k["x"] = s, ins[s]
        k["per"] = k["ziel"] = periode(n, ins[s], (x & 15) * 16 - 128 if e == 14 and x >> 4 == 5 else None)
        k["pos"], k["neu"] = 0.0, 0
        k["vp"] = k["tp"] = k["zaehl"] = 0

    def frisch(k):
        """An instrument number: volume and envelope start again"""
        if k["x"]:
            k["vol"], k["pan"] = k["x"]["vol"], k["x"]["pan"]
        k["env"], k["fade"], k["an"] = 0, 1.0, True

    def loslassen(k):
        k["an"] = False
        if k["x"] and not k["x"]["kurve"]:
            k["vol"] = 0

    def merke(k, e, x, je=False):
        """Last value of the effect if x is 0; je: separately for both halves"""
        a = k["mem"].get(e, 0)
        x = ((x & 0xF0) or (a & 0xF0)) | ((x & 15) or (a & 15)) if je else x or a
        k["mem"][e] = x
        return x

    o = r = 0
    t = 0.0
    war = set()
    while o < len(folge) and t < maxs:
        if (o, r) in war:
            break
        war.add((o, r))
        Z = M["pat"][folge[o]][r]
        jmp = brk = loop = None
        verz = 0
        for n, i, v, e, x in Z:
            if e == 15 and x:
                sp, bpm = (x, bpm) if x < 32 else (sp, x)
            elif e == 11:
                jmp = x
            elif e == 13:
                brk = (x >> 4) * 10 + (x & 15)
            elif e == 14 and x >> 4 == 14:
                verz = x & 15
        for tk in range(sp * (1 + verz)):
            erst = tk % sp == 0
            for c, (k, (n, i, v, e, x)) in enumerate(zip(kanaele, Z)):
                k["neu"] = None
                hi, lo = x >> 4, x & 15
                vh, vl = v >> 4, v & 15
                gleit = e in (3, 5) or vh == 15
                if tk == (lo if e == 14 and hi == 13 else 0):
                    if i:
                        k["inst"] = i
                    if n == 97:
                        loslassen(k)
                    elif 0 < n < 97:
                        if gleit and k["per"] and k["x"]:
                            k["ziel"] = periode(n, k["x"])
                        else:
                            note(k, n, e, x)
                            if e == 9:
                                k["off"] = x * 256 or k["off"]
                                if k["neu"] is not None:
                                    k["pos"] = k["neu"] = k["off"]
                                    if k["off"] >= k["x"]["len"]:
                                        k["per"] = 0
                    if i and n != 97:
                        frisch(k)
                    if 1 <= vh <= 5:
                        k["vol"] = min(64, v - 16)
                    elif vh == 12:
                        k["pan"] = vl / 15
                per, vol = k["per"], k["vol"]
                if tk == 0:
                    if vh == 8:
                        vol -= vl
                    elif vh == 9:
                        vol += vl
                    elif vh == 10:
                        k["vs"] = vl or k["vs"]
                    elif vh == 11:
                        k["vd"] = vl or k["vd"]
                    elif vh == 15:
                        k["porta"] = vl * 16 or k["porta"]
                    if e == 3:
                        k["porta"] = x or k["porta"]
                    elif e == 4:
                        k["vs"], k["vd"] = hi or k["vs"], lo or k["vd"]
                    elif e == 7:
                        k["ts"], k["td"] = hi or k["ts"], lo or k["td"]
                    elif e == 8:
                        k["pan"] = x / 255
                    elif e == 12:
                        vol = x
                    elif e == 16:
                        gv = min(64, x)
                    elif e == 21 and k["x"]:
                        k["env"] = x
                    elif e == 14 and hi in (1, 2, 10, 11):
                        w = merke(k, 32 + hi, lo)
                        per += {1: -4 * w, 2: 4 * w}.get(hi, 0) if per else 0
                        vol += {10: w, 11: -w}.get(hi, 0)
                    elif e == 14 and hi == 6:
                        if lo == 0:
                            k["loop"] = r
                        elif k["lz"] == 0:
                            k["lz"], loop = lo, k["loop"]
                        else:
                            k["lz"] -= 1
                            loop = k["loop"] if k["lz"] else loop
                    elif e == 33 and per:
                        w = merke(k, 48 + hi, lo)
                        per += {1: -w, 2: w}.get(hi, 0)
                if not erst:
                    if e == 1 and per:
                        per -= 4 * merke(k, 1, x)
                    elif e == 2 and per:
                        per += 4 * merke(k, 2, x)
                    if gleit and per and k["ziel"]:
                        q = 4 * k["porta"]
                        per = min(k["ziel"], per + q) if per < k["ziel"] else max(k["ziel"], per - q)
                    if e in (4, 6) or vh == 11:
                        k["vp"] = (k["vp"] + k["vs"]) & 63
                    if e == 7:
                        k["tp"] = (k["tp"] + k["ts"]) & 63
                    if e in (5, 6, 10):
                        w = merke(k, 10, x)
                        vol += w >> 4 or -(w & 15)
                    elif e == 17:
                        w = merke(k, 17, x)
                        gv = max(0, min(64, gv + (w >> 4 or -(w & 15))))
                    elif e == 25:
                        w = merke(k, 25, x)
                        k["pan"] = max(0, min(1, k["pan"] + (w >> 4 or -(w & 15)) / 255))
                    if vh == 6:
                        vol -= vl
                    elif vh == 7:
                        vol += vl
                if e == 14 and hi == 12 and tk == lo:
                    vol = 0
                if e == 14 and hi == 9 and lo and tk and tk % lo == 0 and per:
                    k["pos"], k["neu"] = 0.0, 0
                if e == 20 and tk == x:
                    loslassen(k)
                    vol = k["vol"]
                if e == 27 and per:
                    w = merke(k, 27, x, True)
                    k["zaehl"] += 1
                    if w & 15 and k["zaehl"] >= w & 15:
                        k["zaehl"] = 0
                        if tk:
                            k["pos"], k["neu"] = 0.0, 0
                            vol = _retrig(vol, w >> 4)
                k["vol"] = vol = max(0, min(64, vol))
                if per:
                    k["per"] = per = max(1, min(32000, per))
                if e == 0 and x and per:
                    q = (0, hi, lo)[tk % sp % 3]
                    per = per - 64 * q if linear else per / 2 ** (q / 12)
                if (e in (4, 6) or vh == 11) and per and not erst:
                    per += schwing(k["vp"]) * k["vd"] / 32
                if e == 7 and not erst:
                    vol = max(0, min(64, vol + schwing(k["tp"]) * k["td"] / 64))
                if e == 29:
                    w = merke(k, 29, x)
                    if tk:
                        k["trem"] = (k["trem"] + 1) % ((w >> 4) + (w & 15) + 2)
                    if k["trem"] > w >> 4:
                        vol = 0
                s = k["x"]
                a = vol * gv / 64 if per > 0 and s else 0
                if s:  # envelope and fading after the end of the note
                    K = s["kurve"]
                    if K:
                        a *= _kurvenwert(K, k["env"]) / 64
                        if not (k["an"] and K["sus"] is not None and k["env"] == K["sus"]):
                            k["env"] += 1
                            if K["schleife"] and k["env"] > K["schleife"][1] >= k["env"] - 1:
                                if k["an"] or K["sus"] is None or K["sus"] != K["schleife"][1]:
                                    k["env"] = K["schleife"][0]
                    a *= k["fade"]
                    if not k["an"]:
                        k["fade"] = max(0.0, k["fade"] - s["aus"] / 32768)
                if k["neu"] is not None and not per:
                    k["neu"] = None
                k["rate"] = rate(per) if per > 0 else 0
                k["av"] = a
                summe[c][0] += k["pan"] * a
                summe[c][1] += a
            yield t, kanaele, (o, r) if tk == 0 else None
            for k in kanaele:
                k["pos"] += k["rate"] * 2.5 / bpm
            t += 2.5 / bpm
        M["pan"] = [a / b if b else 0.5 for a, b in summe]
        if loop is not None:
            r = loop
            [war.discard((o, q)) for q in range(loop, 256)]
            continue
        if jmp is not None or brk is not None:
            o, r = o + 1 if jmp is None else jmp, brk or 0
            if o < len(folge) and r >= len(M["pat"][folge[o]]):
                r = 0
        else:
            r += 1
            if r >= len(M["pat"][folge[o]]):
                o, r = o + 1, 0
        if r == 0:
            for k in kanaele:
                k["loop"] = 0


# ---------------- OctaMED (MMD0 to MMD3) ----------------
def lies_med(d):
    """All kinds of MED modules with a header "MMD". Instruments with several samples (octaves, waveforms of a synthesizer
    sound) keep their number for the first one; the others follow behind the last instrument"""
    ver = d[3] - 48
    u16 = lambda a: struct.unpack(">H", d[a : a + 2])[0]
    u32 = lambda a: struct.unpack(">I", d[a : a + 4])[0]
    s8 = lambda v: v - 256 * (v > 127)
    try:
        if not 0 <= ver <= 3:
            raise Fehler("gepackte MED-Datei, bitte zuerst entpacken")
        lied, bloecke, proben, ex = u32(8), u32(16), u32(24), u32(32)
        k = lied + 63 * 8
        if d[k + 283] > 63 or u16(k) > 9999:
            raise Fehler("MED-Datei beschaedigt")
        nb, laenge, tempo = u16(k), u16(k + 2), u16(k + 260)
        transp, fl, fl2, sp, haupt, ni = s8(d[k + 262]), d[k + 263], d[k + 264], d[k + 265], d[k + 282], d[k + 283]
        spur = list(d[k + 266 : k + 282])
        folge, sprung, pan = [], {}, None
        misch = ver >= 2 and fl2 & 128
        if ver < 2:
            folge = list(d[k + 4 : k + 4 + min(laenge, 256)])
        else:
            ptab, stab, vtab, nsp, nps, pantab = struct.unpack(">IIIHHI", d[k + 4 : k + 24])
            spur = [min(64, v) for v in d[vtab : vtab + nsp]] if vtab else [64] * nsp
            if pantab and (ver > 2 or misch and u32(k + 24) & 2):
                pan = [(max(-16, min(16, s8(v))) + 16) / 32 for v in d[pantab : pantab + nsp]]
            for q in range(min(laenge, 999)):
                z = u16(stab + 2 * q)
                if z >= nps:
                    continue
                a, von = u32(ptab + 4 * z), len(folge)
                bef = u32(a + 32)
                N = [u16(a + 42 + 2 * j) for j in range(u16(a + 40))]
                folge += [x for x in N if x < 0x8000]
                while bef and u16(bef) != 0xFFFF:  # commands in the list: 1 stop, 2 jump
                    sprung[von + u16(bef)] = len(folge) + 9999 if d[bef + 2] == 1 else u16(bef + 4) if d[bef + 2] == 2 else None
                    bef += 4 + d[bef + 3]
        pat, fein7 = [], False
        for b in range(nb):
            a = u32(bloecke + 4 * b)
            if ver == 0:
                n, zeilen, info, a = d[a], d[a + 1] + 1, 0, a + 2
            else:
                n, zeilen, info, a = u16(a), u16(a + 2) + 1, u32(a + 4), a + 8
            if not 0 < n <= 64 or zeilen > 3200 or a + n * zeilen * (3 + (ver > 0)) > len(d):
                raise Fehler("MED-Datei beschaedigt")
            Z = []
            for r in range(zeilen):
                L = []
                for c in range(n):
                    if ver == 0:
                        x, y, p = d[a : a + 3]
                        L.append([x & 63, y >> 4 | (x & 128) >> 3 | (x & 64) >> 1, [(y & 15, p)]])
                        a += 3
                    else:
                        x, i, e, p = d[a : a + 4]
                        L.append([x & 127 or (255 if x == 128 else 0), i & 63, [(e, p)]])
                        a += 4
                Z.append(L)
            fein7 |= bool(info and u32(info + 16))  # volumes in 128 steps (MED Soundstudio)
            if info and u32(info + 12):  # further pages with commands
                s = u32(info + 12)
                for q in range(u16(s)):
                    a = u32(s + 4 + 4 * q)
                    for r in range(zeilen if a else 0):
                        for c in range(n):
                            Z[r][c][2].append((d[a], d[a + 1]))
                            a += 2
            pat.append([[(x, i, [q for q in E if q != (0, 0)]) for x, i, E in L] for L in Z])
        zusatz = namen = titel = 0
        zn = zg = nn = ng = tl = 0
        if ex:
            zusatz, zn, zg = struct.unpack(">IHH", d[ex + 4 : ex + 12])
            namen, nn, ng = struct.unpack(">IHH", d[ex + 20 : ex + 28])
            titel, tl = struct.unpack(">II", d[ex + 44 : ex + 52])
        ins, mehr = [None], []
        for i in range(ni):
            ls, ll, _, _, vol, tr = struct.unpack(">HHBBBb", d[lied + 8 * i : lied + 8 * i + 8])
            z = d[zusatz + i * zg : zusatz + i * zg + zg].ljust(24, b"\0") if zusatz and i < zn else bytes(24)
            name = d[namen + i * ng : namen + i * ng + min(ng, 40)].split(b"\0")[0].decode("latin-1").strip() if namen and i < nn else ""
            x = dict(name=name, len=0, vol=min(64, vol), ls=0, ll=0, loop=False, pcm=[], tr=tr, ft=s8(z[3]), hold=z[0], decay=z[1])
            x.update(syn=None, okt=[], grund=0, tief=0, stumm=False)
            ins.append(x)
            a = u32(proben + 4 * i) if proben else 0
            if not a:
                continue
            l, typ = struct.unpack(">Ih", d[a : a + 6])
            if ver >= 3 and zg >= 5:
                x["grund"] = z[4]
            if ver >= 3 and zg >= 19:
                x["vol"] = x["vol"] * min(127, z[18] or 127) / 127
            art = int(ll > 1)
            ls, ll = 2 * ls, 2 * ll
            if ver >= 2 and zg >= 8:
                art = z[5] & 1 and (2 if z[5] & 8 else 1)
                x["stumm"] = bool(z[5] & 4)
            if ver >= 3 and zg >= 18:
                ls, ll = struct.unpack(">II", z[10:18])
            if typ >= 0:
                o = {1: 5, 2: 3, 3: 2, 4: 4, 5: 6, 6: 7}.get(typ & 15, 1)
                if typ & 15 > 7 or typ & 192:
                    continue  # packed or unknown
                x["tief"] = 24 * (typ & 15 == 7)
                a += 6
                n = l // (2 ** o - 1)
                for q in range(o):
                    t = d[a : a + n]
                    y = [v / 256 for v in struct.unpack(f">{len(t) // 2}h", t[: len(t) // 2 * 2])] if typ & 16 else list(struct.unpack(f"{len(t)}b", t))
                    k = x if q == 0 else dict(x, folgt=True)
                    _schleife(k, y, ls, ll, art)
                    if q:
                        mehr.append(k)
                    if o > 1:
                        x["okt"].append(-len(mehr) if q else i + 1)
                    a, n, ls, ll = a + n, 2 * n, 2 * ls, 2 * ll
            elif typ >= -2:  # synthesizer sound, with or without a sample
                _, vl, wl, vs, ws, nw = struct.unpack(">8sHHBBH", d[a + 6 : a + 22])
                if nw > 64:
                    continue
                vt, wt = d[a + 22 : a + 22 + min(vl, 128)], d[a + 150 : a + 150 + min(wl, 128)]
                W = []
                for q in range(nw):
                    b = a + u32(a + 278 + 4 * q)
                    n = u32(b) if typ == -2 and q == 0 else 2 * u16(b)
                    b += 6 if typ == -2 and q == 0 else 2
                    W.append(list(struct.unpack(f"{len(d[b:b+n])}b", d[b : b + n])))
                roh = W[:]
                if typ == -2 and W:
                    _schleife(x, W[0], ls, ll, art)
                    W = W[1:]
                n = max([len(w) for w in W] or [0])  # all waveforms get the length of the longest one: same pitch at the same rate
                nr, fak = [i + 1] if typ == -2 else [], [1.0] if typ == -2 else []
                x["vol"] = 64 if typ == -1 else x["vol"]
                for q, w in enumerate(W):
                    w = w or [0]
                    y = [w[int(j * len(w) / n)] * (1 - (f := j * len(w) / n % 1)) + w[(int(j * len(w) / n) + 1) % len(w)] * f for j in range(n)]
                    k = x if typ == -1 and q == 0 else dict(x, folgt=True)
                    _schleife(k, y, 0, n, 1)
                    if k is not x:
                        mehr.append(k)
                    nr.append(i + 1 if k is x else -len(mehr))
                    fak.append(n / len(w))
                x["tief"] = 24 if typ == -1 and ver <= 2 else 0
                x["syn"] = dict(vt=vt, wt=wt, vs=vs, ws=ws, nr=nr, fak=fak, roh=roh) if nr else None
    except (struct.error, IndexError, ValueError):
        raise Fehler("MED-Datei beschaedigt") from None
    n = len(ins)
    ins += mehr
    um = lambda k: k if k > 0 else n - 1 - k
    for x in ins[1:n]:
        x["okt"] = [um(k) for k in x["okt"]]
        if x["syn"]:
            x["syn"]["nr"] = [um(k) for k in x["syn"]["nr"]]
    kan = max([4] + [len(p[0]) for p in pat])
    folge = [x if x < nb else None for x in folge]
    if not any(z[0] for p in folge if p is not None for Z in pat[p] for z in Z):
        raise Fehler("leeres Modul")
    spur = (spur + [64] * kan)[:kan]
    if fl & 64:
        bpm = lambda t: (179, 164, 152, 141, 131, 123, 116, 110, 104, 99)[min(t, 10) - 1]
    elif fl2 & 32:
        bpm = lambda t: t * ((fl2 & 31) + 1) / 4 if t > 6 else 111.5
    else:
        bpm = lambda t: 157.86 if misch and t < 8 else 6 * 1773447 / 14500 / t if t <= 10 and not misch else t / 0.264
    return dict(
        titel=d[titel : titel + min(tl, 60)].split(b"\0")[0].decode("latin-1").strip() if titel else "",
        kan=kan, ins=ins, folge=folge, sprung=sprung, pat=pat, art="MED", ver=ver, an=range(kan),
        pan=((pan or []) + [(0.2, 0.8, 0.8, 0.2)[c % 4] for c in range(kan)][len(pan or []) :])[:kan],
        bpm=bpm, tempo=tempo or 33, sp=max(1, min(32, sp)), spur=spur, haupt=min(64, haupt or 64), transp=transp,
        hexv=bool(fl & 16), fein7=fein7, jeder=not fl & 32, tief=24 * (ver > 2), grenze=48 if misch else 36,
    )  # fmt: skip


# Instruments with samples for several octaves: number of samples -> (which one, transposition) for each octave
OKTAVEN = {
    2: ((1, 1, 0, 0, 0, 0, 0, 0), (0, 0, -12, -12, -24, -36, -48, -60)),
    3: ((2, 2, 1, 1, 0, 0, 0, 0), (0, 0, -12, -12, -24, -36, -48, -60)),
    4: ((3, 3, 2, 2, 1, 0, 0, 0), (0, 0, -12, -12, -24, -36, -48, -60)),
    5: ((4, 3, 2, 1, 1, 0, 0, 0), (12, 0, -12, -24, -24, -36, -48, -60)),
    6: ((5, 4, 3, 2, 1, 0, 0, 0), (12, 0, -12, -24, -36, -48, -48, -60)),
    7: ((6, 5, 4, 3, 2, 1, 0, 0), (12, 0, -12, -24, -36, -48, -60, -72)),
}


def spiele_med(M, maxs):
    ins, folge = M["ins"], M["folge"]
    kanaele = [
        dict(
            i=0, w=0, per=0, ziel=0, vol=0, pos=0.0, rate=0, av=0, neu=None, porta=0, off=0, hold=-1, decay=0, halt=False,
            vs=0, vd=0, vp=0, ts=0, td=0, tp=0, loop=0, lz=0, start=False, fak=1.0, syn=None,
        )
        for _ in range(M["kan"])
    ]  # fmt: skip
    sp, bpm, bpmvon = M["sp"], M["bpm"](M["tempo"]), M["bpm"]
    schwing = lambda p: SINUS[p & 31] * (1 if p & 63 < 32 else -1)

    def tonhoehe(i, n, ft=None):
        """(number of the sample, period as on the Amiga) for note n of instrument i; ft: fine tuning instead of its own"""
        x = ins[i]
        if x["grund"] and n == 1:
            n = x["grund"]
        n += M["transp"] - 1
        if x["okt"]:  # samples for several octaves: the deepest notes use the longest sample
            n += x["tr"] - M["tief"]
            welches, versatz = OKTAVEN[len(x["okt"])]
            q = max(0, min(n // 12, 7))
            n += versatz[q]
            if n >= M["grenze"]:
                n -= (n - M["grenze"]) // 12 * 12 + 12
            s = welches[q]
            k = x["okt"][s]
        else:
            n -= M["tief"] + x["tief"]
            if n + x["tr"] >= M["grenze"]:  # the Amiga has only three octaves
                n -= (n + x["tr"] - M["grenze"]) // 12 * 12 + 12
            n += x["tr"]
            k = i
        return k, 856 * 2 ** (-(n + (x["ft"] if ft is None else ft) / 8) / 12)

    def welle(k, q):
        S = k["syn"]
        if q < len(S["nr"]):
            k["w"], k["fak"] = S["nr"][q], S["fak"][q]

    def beginne(k, i, n, ft):
        x = ins[i]
        k["i"] = i
        k["w"], k["per"] = tonhoehe(i, n, ft)
        k["ziel"], k["pos"], k["neu"], k["fak"], k["vp"], k["tp"] = k["per"], 0.0, 0, 1.0, 0, 0
        k["syn"] = S = x["syn"]
        if S:
            k.update(v=0, vz=0, vw=0, vv=0, vsp=S["vs"], q=0, qz=0, qw=0, qv=0, qsp=S["ws"], arp=None, sv=64, tv=0, tf=0, tz=0, env=None)
            k["ab"] = 0
            welle(k, 0)
        elif not ins[k["w"]]["pcm"]:
            k["per"], k["neu"] = 0, None
        k["i"] = k["w"] if x["okt"] else i

    def skript(k):
        """One tick of a synthesizer sound: a list of volumes and a list of waveforms, both with commands"""
        S = k["syn"]
        k["vz"] -= 1
        if k["vsp"] and k["vz"] <= 0:
            k["vz"] = k["vsp"]
            if k["vw"] > 0:
                k["vw"] -= 1
            else:
                for _ in range(8):  # jumps do not take time
                    if k["v"] >= len(S["vt"]):
                        break
                    b = S["vt"][k["v"]]
                    p = S["vt"][k["v"] + 1] if k["v"] + 1 < len(S["vt"]) else 0
                    if b in (0xFF, 0xFB):
                        break
                    k["v"] += 1 + (0xF0 <= b <= 0xFA)
                    if b == 0xFE:
                        k["v"] = p
                        continue
                    if b == 0xFA:
                        k["q"], k["qw"] = p, 0
                    elif b in (0xF5, 0xF4):
                        k["env"] = [p, 0, b == 0xF5]
                    elif b == 0xF3:
                        k["vv"] = p
                    elif b == 0xF2:
                        k["vv"] = -p
                    elif b == 0xF1:
                        k["vw"] = max(p, 1) - 1
                    elif b == 0xF0:
                        k["vsp"] = p
                    elif b <= 64:
                        k["sv"] = b
                    break
            e = k["env"]
            if e and e[0] < len(S["roh"]) and len(S["roh"][e[0]]) == 128:
                k["sv"] = (S["roh"][e[0]][e[1]] + 128) / 4
                e[1] += 1
                if e[1] == 128:
                    e[1] = 0
                    k["env"] = e if e[2] else None
            k["sv"] = max(0, min(64, k["sv"] + k["vv"]))
        k["qz"] -= 1
        if k["qsp"] and k["qz"] <= 0:
            k["qz"] = k["qsp"]
            if k["qw"] > 0:
                k["qw"] -= 1
            else:
                for _ in range(8):
                    if k["q"] >= len(S["wt"]):
                        break
                    b = S["wt"][k["q"]]
                    p = S["wt"][k["q"] + 1] if k["q"] + 1 < len(S["wt"]) else 0
                    if b in (0xFF, 0xFB):
                        break
                    k["q"] += 1 + (0xF0 <= b <= 0xFA and b != 0xF6)
                    if b == 0xFE:
                        k["q"] = p
                        continue
                    if b == 0xFC:
                        L = []
                        while k["q"] < len(S["wt"]) and S["wt"][k["q"]] < 128:
                            L.append(S["wt"][k["q"]])
                            k["q"] += 1
                        k["q"] += 1
                        k["arp"], k["az"] = L or None, 0
                    elif b == 0xFA:
                        k["v"], k["vw"] = p, 0
                    elif b == 0xF6:
                        k["ab"] = 0
                    elif b == 0xF5:
                        k["tf"] = p
                    elif b == 0xF4:
                        k["tv"] = p
                    elif b == 0xF3:
                        k["qv"] = -p
                    elif b == 0xF2:
                        k["qv"] = p
                    elif b == 0xF1:
                        k["qw"] = max(p, 1) - 1
                    elif b == 0xF0:
                        k["qsp"] = p
                    elif b < 0x40:
                        welle(k, b)
                    break
            k["ab"] += k["qv"]

    o = r = 0
    t = 0.0
    war = set()
    while o < len(folge) and t < maxs:
        if r == 0 and M["sprung"].get(o) is not None and (o, -1) not in war:
            war.add((o, -1))
            if folge[o] is None or M["sprung"][o] > len(folge):
                o = M["sprung"][o]
                continue
        if folge[o] is None:
            o += 1
            continue
        if (o, r) in war:
            break
        war.add((o, r))
        P = M["pat"][folge[o]]
        Z = P[r] + [(0, 0, [])] * (M["kan"] - len(P[r]))
        W = P[r + 1] if r + 1 < len(P) else []
        jmp = brk = loop = None
        verz = 0
        schluss = False
        for n, i, E in Z:
            for e, x in E:
                if e == 9 and 0 < x <= 32:
                    sp = x
                elif e == 15 and x == 0:
                    brk = 0
                elif e == 15 and x <= 0xF0:
                    bpm = bpmvon(x)
                elif e == 15 and x == 0xFE:
                    schluss = True
                elif e == 11:
                    jmp = x
                elif e == 0x1D:
                    brk = x
                elif e == 0x1E:
                    verz = min(x, 15)
        for tk in range(sp * (1 + verz)):
            erst = tk == 0
            for c, (k, (n, i, E)) in enumerate(zip(kanaele, Z)):
                k["neu"] = None
                D = dict(E)
                gleit = 3 in D or 5 in D
                wdh = warte = 0
                if 0x1F in D and n:
                    warte, wdh = D[0x1F] >> 4, D[0x1F] & 15
                x = D.get(15, 0)
                if x == 0xF1:
                    wdh = 3
                elif x == 0xF2:
                    warte = 3
                elif x == 0xF3:
                    wdh = 2
                if tk == warte and tk < sp:
                    if i and i < len(ins):
                        k["vol"] = 0 if ins[i]["stumm"] else ins[i]["vol"]
                        k["start"] = i
                    j = k["start"]
                    if n == 255 or (x == 0xFF and not n):
                        k["per"], k["neu"] = 0, None
                    elif n and j:
                        if (gleit or x == 0xFD) and k["per"]:
                            k["ziel"] = tonhoehe(j, n)[1]
                            if x == 0xFD:
                                k["per"] = k["ziel"]
                        else:
                            beginne(k, j, n, (D[0x15] & 15) - 16 * ((D[0x15] & 15) > 7) if 0x15 in D else None)
                            if 0x19 in D:
                                k["off"] = D[0x19] * 256 or k["off"]
                                if k["neu"] is not None:
                                    k["pos"] = k["neu"] = k["off"]
                                    if k["off"] >= ins[k["w"]]["len"]:
                                        k["per"], k["neu"] = 0, None
                        if i and not gleit:
                            k["hold"], k["decay"] = ins[j]["hold"] or -1, ins[j]["decay"]
                            if D.get(8):
                                k["hold"], k["decay"] = D[8] & 15 or -1, D[8] >> 4
                elif wdh and tk % wdh == 0 and tk and k["per"]:
                    k["pos"], k["neu"] = 0.0, 0
                if erst:
                    q = W[c] if c < len(W) else None
                    k["halt"] = bool(q and q[1] and not q[0] or q and q[0] and any(e == 3 for e, _ in q[2]))
                per, vol = k["per"], k["vol"]
                jeder = not erst or M["jeder"]
                zitter = 0
                for e, x in E:
                    hi, lo = x >> 4, x & 15
                    if erst:
                        if e == 12:
                            if M["hexv"]:
                                vol = ((x & 127) + 1) // 2 if M["fein7"] else min(64, x & 127)
                            elif x < 0x99:
                                vol = hi * 10 + lo
                        elif e == 3:
                            k["porta"] = x or k["porta"]
                        elif e in (4, 0x14):
                            k["vs"], k["vd"] = hi or k["vs"], lo or k["vd"]
                        elif e == 7:
                            k["ts"], k["td"] = hi or k["ts"], lo or k["td"]
                        elif e == 0x11 and per:
                            per -= x
                        elif e == 0x12 and per:
                            per += x
                        elif e == 0x1A:
                            vol += x
                        elif e == 0x1B:
                            vol -= x
                        elif e == 0x0E and k["syn"]:
                            k["q"], k["qw"] = x, 0
                        elif e == 0x16:
                            if x == 0:
                                k["loop"] = r
                            elif k["lz"] == 0:
                                k["lz"], loop = x, k["loop"]
                            else:
                                k["lz"] -= 1
                                loop = k["loop"] if k["lz"] else loop
                    if e == 0x18 and tk == x:
                        vol = 0
                    if jeder:
                        if e == 1 and per:
                            per -= x
                        elif e == 2 and per:
                            per += x
                        if e in (5, 6, 10, 13):
                            vol += hi or -lo
                    if e in (3, 5) and per and jeder:
                        per = min(k["ziel"], per + k["porta"]) if per < k["ziel"] else max(k["ziel"], per - k["porta"])
                    if e in (4, 6, 0x14) and not erst:
                        k["vp"] = (k["vp"] + k["vs"]) & 63
                        zitter = schwing(k["vp"]) * k["vd"] / (128 if e == 0x14 else 64)
                if k["hold"] == 0:  # the end of the note
                    if k["syn"]:
                        k["v"], k["vw"], k["vz"], k["hold"] = k["decay"], 0, 0, -1
                    else:
                        vol = vol - k["decay"] if k["decay"] else 0
                        k["hold"] = 0 if vol > 0 else -1
                elif k["hold"] > 0 and not k["halt"]:
                    k["hold"] -= 1
                k["vol"] = vol = max(0, min(64, vol))
                if per:
                    k["per"] = per = max(28, min(6848, per))
                if 7 in D and not erst:
                    k["tp"] = (k["tp"] + k["ts"]) & 63
                    vol = max(0, min(64, vol + schwing(k["tp"]) * k["td"] / 64))
                if per:
                    per += zitter
                if D.get(0) and per:
                    per /= 2 ** ((0, D[0] >> 4, D[0] & 15)[tk % 3] / 12)
                a = vol
                if k["syn"] and per:
                    skript(k)
                    a = a * k["sv"] / 64
                    per += k["ab"] + schwing(k["tz"] >> 4) * k["tv"] / 1024
                    k["tz"] += k["tf"]
                    if k["arp"]:
                        per /= 2 ** (k["arp"][k["az"] % len(k["arp"])] / 12)
                        k["az"] += 1
                    per = max(14, per)
                k["rate"] = 8363 * 428 / per * k["fak"] if per else 0
                k["av"] = a * M["spur"][c] * M["haupt"] / 4096 if per else 0
            yield t, kanaele, (o, r) if tk == 0 else None
            for k in kanaele:
                k["pos"] += k["rate"] * 2.5 / bpm
            t += 2.5 / bpm
        if schluss:
            break
        if loop is not None:
            r = loop
            [war.discard((o, q)) for q in range(loop, len(P))]
            continue
        if jmp is not None or brk is not None:
            o, r = o + 1 if jmp is None else jmp, brk or 0
            if o < len(folge) and folge[o] is not None and r >= len(M["pat"][folge[o]]):
                r = 0
        else:
            r += 1
            if r >= len(P):
                r = 0
                o = M["sprung"].get(o) if M["sprung"].get(o) is not None else o + 1
