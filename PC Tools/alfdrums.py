# (2026) VMM - Vintage Micro Music
"""Drum rules for both directions. Change here what should sound like what.
  find_drums()  ALF -> MIDI: detects drums by envelope, pitch and noise
  REZEPTE       MIDI -> ALF: "recipes", how each General MIDI drum is played on the card
  plan()        MIDI -> ALF: distributes the strokes over noise and drum tone parts

Documentation: "5 Converters and Tools.pdf", sections 6 and 9
"""

from collections import Counter
from statistics import median


# ---------------- MIDI -> ALF ----------------
# R(pitch, ms, level) = noise (MC1 only); the pitch sets the brightness: 236 very bright ... 110 dull
# Extra: ziel=134, gleit=900 darkens the noise to pitch 134 within 900 ms (sweep);
#        an=1200 lets it swell for 1200 ms (reverse cymbal)
# T(pitch, ms, level) = short square-wave tone; pitch in quarter tones from A 27.5 Hz (24 per octave)
def R(h, ms, pegel=1.0, **extra):
    return ("R", h, ms, pegel, extra)


def T(h, ms, pegel=1.0, **extra):
    return ("T", h, ms, pegel, extra)


REZEPTE = {
    36: T(30, 148),
    35: T(30, 148),  # bass drum: lowest MC1 tone
    38: R(216, 200),
    40: R(206, 160),
    39: R(190, 110),
    37: T(118, 12),  # snare, electric snare, clap, side stick
    42: R(236, 25),
    44: R(236, 25),
    46: R(236, 150, 0.8),  # hi-hat closed / pedal / open
    49: R(226, 700),
    57: R(220, 700),
    52: R(236, 1600, ziel=134, gleit=900),
    55: R(236, 400),  # cymbals
    51: R(236, 60, 0.7),
    59: R(236, 60, 0.7),
    53: T(158, 120, 0.7),  # ride, ride bell
    54: R(236, 50),
    69: R(236, 35, 0.8),
    70: R(236, 30, 0.8),
    82: R(236, 35, 0.8),  # tambourine, cabasa, maracas, shaker
    50: T(99, 45),
    48: T(85, 45),
    47: T(75, 45),
    45: T(65, 45),
    43: T(55, 45),
    41: T(47, 45),  # toms
    56: T(116, 80),
    75: T(134, 5),
    76: T(98, 14),
    77: T(78, 14),  # cowbell, claves, wood block
    60: T(94, 50),
    61: T(80, 50),
    62: T(88, 25),
    63: T(84, 60),
    64: T(68, 60),  # bongos, congas
    65: T(98, 60),
    66: T(82, 60),
    67: T(130, 60),
    68: T(118, 60),
    80: T(158, 40),
    81: T(158, 300),
}
SCHWELL = 119  # GM sound 120 'Reverse Cymbal' stands for swelling noise in MIDI
REZEPTE[-SCHWELL] = R(236, 600, an=1200)
# If parts are scarce (MC1 only): drum tones as tuned noise on the noise part
ALS_RAUSCHEN = {
    36: R(110, 272),
    35: R(110, 272),
    41: R(124, 600),
    43: R(130, 500),
    45: R(140, 450),
    47: R(154, 450),
    48: R(166, 450),
    50: R(178, 400),
}
STANDARD = R(200, 60, 0.8)  # all others
MC16_TIEFER = {35: 24, 36: 24}  # the MC16 goes lower: bass drum at 55 Hz
TOMS = {41, 43, 45, 47, 48, 50}
SCHIEF = 3  # a second drum tone part is 3 quarter tones lower
RAUSCH_TRANSPOSE = 60  # noise pitches above 191 need TRANSPOSE
VORRANG = [36, 35, 38, 40, 49, 57, 50, 48, 47, 45, 43, 41, 39, 37]


def rezept(key, ersatz=False):
    return ALS_RAUSCHEN[key] if ersatz and key in ALS_RAUSCHEN else REZEPTE.get(key, STANDARD)


def ersatz_moeglich(perc):
    """Drum tones may use the noise part if they hardly ever coincide with noise strokes."""
    ton = [n for n in perc if rezept(n["key"])[0] == "T"]
    r = {n["s"] for n in perc if rezept(n["key"])[0] == "R"}
    return (
        bool(ton and r)
        and all(n["key"] in ALS_RAUSCHEN for n in ton)
        and sum(n["s"] in r for n in ton) <= 0.1 * len(ton)
    )


def plan(perc, tick, mc16, frei, ersatz=False):
    """perc: MIDI notes (s, key, amp); frei: largest number of parts available.
    Result: [(kind, notes)], omitted strokes. kind = 'R' (noise) or 'T' (tone). Notes carry pitch, s, e, ms, amp."""
    rank = lambda n: VORRANG.index(n["key"]) if n["key"] in VORRANG else 99
    todo = {"R": [], "T": []}
    lost = Counter()
    for n in sorted(perc, key=lambda n: (n["s"], rank(n))):
        art, h, ms, g, extra = rezept(n["key"], ersatz)
        if art == "R" and mc16:
            lost["ohne Rauschen nicht spielbar"] += 1
            continue
        if mc16:
            h = MC16_TIEFER.get(n["key"], h)
        todo[art].append(
            dict(
                s=n["s"],
                pitch=h,
                ms=ms,
                amp=n["amp"] * g,
                key=n["key"],
                e=n["e"] if extra.get("an") else n["s"] + max(1, round(ms / 1000 / tick)),
                **extra
            )
        )
    arten = [a for a in "TR" if todo[a]]

    def spread(notes, k):
        """Distribute over k monophonic parts. A soft stroke does not cut off a long one."""
        V = [[] for _ in range(k)]
        miss = 0
        for n in notes:
            free = [v for v in V if not v or v[-1]["e"] <= n["s"]]
            if free:
                max(free, key=lambda v: v[-1]["s"] if v and v[-1]["key"] == n["key"] else -1).append(n)
                continue
            v = min(V, key=lambda v: v[-1]["s"])
            old = v[-1]
            if old["s"] < n["s"] and (
                n["ms"] >= 0.4 * old["ms"] or n["s"] - old["s"] >= 0.5 * (old["e"] - old["s"])
            ):
                old["e"] = n["s"]
                v.append(n)
            else:
                miss += 1
        return V, miss

    anzahl = {a: 1 for a in arten}
    while len(arten) and sum(anzahl.values()) > frei:
        del anzahl[max(anzahl, key=lambda a: "TR".index(a))]
    rest = frei - sum(anzahl.values())
    for a in ("R", "T"):  # a second part if strokes overlap and there is room
        if a in anzahl and rest and spread([dict(n) for n in todo[a]], 1)[1]:
            anzahl[a] = 2
            rest -= 1
    out = []
    for a in arten:
        if a not in anzahl:
            lost["kein Part frei"] += len(todo[a])
            continue
        V, miss = spread(todo[a], anzahl[a])
        lost["gleichzeitig mit anderer Trommel"] += miss
        if a == "T" and any(n["key"] in TOMS for n in todo[a]):  # double the toms, slightly detuned
            if len(V) < 2 and rest:
                V.append([])
                rest -= 1
            if len(V) > 1:
                for n in [n for v in V for n in v if n["key"] in TOMS]:
                    for v in V:
                        if n not in v and not any(o["s"] < n["e"] and n["s"] < o["e"] for o in v):
                            v.append(dict(n, pitch=n["pitch"] - SCHIEF, key=-1))
                            v.sort(key=lambda o: o["s"])
                            break
        out += [(a, v) for v in V if v]
    return out, +lost


# ---------------- ALF -> MIDI ----------------
def own_recipes(N, sweep, hit, out):
    """Recognise parts that plan() created by pitch and decay rate, and read them back exactly."""
    inv = {}
    for key, (art, h, ms, _, x) in REZEPTE.items():
        if key < 0 or x:
            continue
        inv.setdefault((art, h), []).append((ms, key, 1))
        if key in MC16_TIEFER:
            inv.setdefault((art, MC16_TIEFER[key]), []).append((ms, key, 1))
        if key in TOMS:
            inv.setdefault((art, h - SCHIEF), []).append((ms, key, 0))
    for key, (art, h, ms, _, x) in ALS_RAUSCHEN.items():
        inv.setdefault((art, h), []).append((ms, key, 1))

    def look(e):
        ms = 65535 / e["dec_raw"] * e["ms"]
        return next(
            (
                (k, v)
                for m, k, v in inv.get(("R" if e["noise"] else "T", e["pitch"]), [])
                if abs(ms / m - 1) < 0.12 + e["ms"] / m / 2
            ),
            None,
        )

    parts = {}
    done = set()
    for e in N:
        parts.setdefault(e["i"], []).append(e)
    for i, L in parts.items():
        M = [(e, None if id(e) in sweep or e["noise"] and e["att"] > 300 else look(e)) for e in L]
        rest = [m for e, m in M if not (id(e) in sweep or e["noise"] and e["att"] > 300)]
        if not rest or sum(m is not None for m in rest) < 0.95 * len(rest):
            continue
        done.add(i)
        for e, m in M:
            if id(e) in sweep:
                hit(e, 52)
                if not sweep[id(e)]:
                    out[e["t"], i] = (52, 0)
            elif e["noise"] and e["att"] > 300:
                hit(e, -SCHWELL)
            elif m:
                hit(e, m[0])
                if not m[1]:
                    out[e["t"], i] = (m[0], 0)
    return done


def find_drums(d, info, tonal=True):
    """Detect drums. Result: {(time period, part): (GM key, velocity)}; velocity 0 = do not output.
    Noise: colour from the noise clock (tone channel 2 of the same position), role from the decay time.
    Tones: score per part and envelope (immediate attack, no sustain, short decay, hardly any change
    of pitch, low, loud, doubled a semitone apart in a second part). See Document 5, section 6."""
    from alf import play

    G = {}
    N = []
    clk = {}
    at = {}
    for tick, (dt, P, new) in enumerate(play(d, info)):
        for i in new:
            if P[i].ch == 2:
                clk[P[i].pos] = P[i].div
        for i in new:
            p = P[i]
            if p.vol < 4096:
                continue
            ms = info["takt"] * 1000
            dur = (p.tr + 1) * ms
            dec = p.vol / max(1, p.dec) * ms
            gate = dur - (p.gap * ms if p.gap * ms < dur else 0) + p.vol / max(1, p.rel) * ms
            held = p.sus > p.vol * 0.1
            e = dict(
                t=tick,
                i=i,
                ms=ms,
                pitch=p.pitch,
                vol=p.vol,
                att=p.vol / max(1, p.att) * ms,
                T=gate if held else min(dec, gate),
                dec=dec,
                dec_raw=max(1, p.dec),
                held=held,
                dur=dur,
                own=63780 / p.div,
                hz=63780 / (clk.get(p.pos) or p.div),
                noise=p.noise,
            )
            N.append(e)
            G.setdefault((i, p.noise, p.att, p.dec, held), []).append(e)
            at.setdefault(tick, []).append(e)
    # noise sweeps: a chain of short slices of changing pitch without gaps = ONE stroke
    sweep = {}
    byp = {}
    for e in N:
        if e["noise"]:
            byp.setdefault(e["i"], []).append(e)
    for L in byp.values():
        k = 0
        while k < len(L):
            j = k
            while (
                j + 1 < len(L)
                and L[j]["dur"] <= 45
                and (L[j + 1]["t"] - L[j]["t"]) * L[j]["ms"] <= L[j]["dur"] + 5
            ):
                j += 1
            if len({x["pitch"] for x in L[k : j + 1]}) >= 5:
                for m, x in enumerate(L[k : j + 1]):
                    sweep[id(x)] = m == 0
            k = j + 1
    out = {}

    def hit(e, key):
        out[e["t"], e["i"]] = (key, max(1, round(127 * 10 ** (-(30 - 2 * (e["vol"] >> 12)) / 40))))

    done = own_recipes(N, sweep, hit, out)
    for (i, noise, *_), g in sorted(G.items(), key=lambda x: not x[0][1]):  # noise first
        if i in done:
            continue
        if noise:
            run = []

            def flush():
                if len(run) >= 4:  # fill: noise gets darker stroke by stroke
                    toms = [50, 48, 45, 41]
                    for k, e in enumerate(run):
                        hit(e, 38 if k == 0 else toms[round((k - 1) * 3 / (len(run) - 2))])
                run.clear()

            for e in g:
                if id(e) in sweep:
                    hit(e, 52)
                    if not sweep[id(e)]:
                        out[e["t"], e["i"]] = (52, 0)
                    flush()
                    continue
                if e["att"] > 300:
                    hit(e, -SCHWELL)
                    flush()
                    continue
                if e["own"] < 900 or (e["hz"] < 900 and e["T"] > 40):
                    key = 36
                elif e["T"] <= 40:
                    key = 42
                elif e["hz"] > 20000 and e["T"] <= 100:
                    key = 42  # brightest noise, short: hi-hat pattern
                elif e["hz"] < 2500:
                    key = 41 if e["hz"] < 1500 else 45
                elif e["hz"] < 5000 and e["dec"] > 350:
                    key = 48  # long decay and medium pitch: drum
                else:
                    key = 38 if e["T"] <= 350 else 49
                hit(e, key)
                if key == 36 or key in (41, 48) and e["dec"] > 350:
                    flush()
                    continue
                if run and not (e["hz"] < run[-1]["hz"] and (e["t"] - run[-1]["t"]) * e["ms"] < 300):
                    flush()
                run.append(e)
            flush()
            continue
        if not tonal or len(g) < 3:
            continue
        T = median(e["dec"] for e in g)
        if g[0]["held"] or median(e["att"] for e in g) > 10 or T > 160:
            continue
        n = len(g)
        cnt = Counter(e["pitch"] for e in g).most_common()
        mid = median(21 + e["pitch"] / 2 for e in g)
        clash = (
            sum(
                any(
                    o["i"] != e["i"]
                    and not o["noise"]
                    and 0 < abs(o["pitch"] - e["pitch"]) <= 3
                    and abs(o["dec"] - e["dec"]) < 15
                    for o in at[e["t"]]
                )
                for e in g
            )
            / n
        )
        pts = 3 if T <= 12 else 2 if T <= 50 else 1 if T <= 100 else 0
        one = n >= 8 and cnt[0][1] >= 0.95 * n
        if one:
            pts += 3
        elif n >= 16 and T <= 50 and sum(c for _, c in cnt[:2]) >= 0.95 * n:
            pts += 2
        cluster = clash >= 0.5 and T <= 60
        if cluster:
            pts += 3
        elif len(cnt) >= 5:
            pts -= 2
        pts += (mid <= 45) + (max(e["vol"] for e in g) >= 60000)
        chord = (
            sum(
                any(
                    o["i"] != e["i"]
                    and not o["noise"]
                    and abs(o["pitch"] - e["pitch"]) > 3
                    and o["dec"] == e["dec"]
                    and o["att"] == e["att"]
                    for o in at[e["t"]]
                )
                for e in g
            )
            / n
        )
        own = [e for e in N if e["i"] == i and not e["noise"]]
        ids = {id(e) for e in g}  # scattered between melody notes?
        runs = sum(id(e) in ids and (k == 0 or id(own[k - 1]) not in ids) for k, e in enumerate(own))
        if len(own) > n and n / runs < 4:
            pts -= 3
        if chord >= 0.5 and not cluster:
            pts -= 3  # chord of equal voices
        if pts < 4:
            continue
        snare = {e["t"] for e in N if e["noise"] and out.get((e["t"], e["i"]), (0,))[0] == 38}
        both = sum(e["t"] in snare for e in g)
        body = both >= 0.95 * n and both >= 0.8 * len(snare)  # only the body of the snare
        many = sum(c >= 0.05 * n for _, c in cnt)
        for e in g:
            m = 21 + e["pitch"] // 2
            if cluster or (many > 2 and T > 12):
                key = 50 if m >= 67 else 48 if m >= 60 else 45 if m >= 50 else 41  # toms
            elif m <= 45:
                key = 36  # bass drum
            elif T <= 50:
                key = 75 if m >= 84 else 76 if m >= 65 else 77  # claves, wood block
            else:
                key = 56 if m >= 71 else 47
            hit(e, key)
            if body:
                out[e["t"], e["i"]] = (key, 0)
    # merge rolls of single strokes under 30 ms; the same drum in two parts counts once
    last = {}
    for (t, i), (key, v) in sorted(out.items(), key=lambda x: (x[0][0], -x[1][1])):
        ms = N[0]["ms"]
        if key in last and (t - last[key]) * ms < 30:
            out[t, i] = (key, 0)
        else:
            last[key] = t
    return out
