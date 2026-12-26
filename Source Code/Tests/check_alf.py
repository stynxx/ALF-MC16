# (2026) VMM - Vintage Micro Music
"""Checks the player AMP against the cycle-exact model of the original player (alf.play).

    python3 check_alf.py [--prodos] song1.alf ...      (raw song data; environment as for check_player.py)

The ALF songs used during development are copyrighted and not part of this repository. alfconv.py extracts
songs from your own disks (option --alf).
Documentation: "1 ALF Music File Format.pdf", sections 4, 5 and 11; "4 MP8 Manual and Internals.pdf", section 8
"""

from check_player import *
import alf


def disk(songs, out):
    """Player disk with the given ALF songs"""
    if out.endswith(".po"):
        import prodisk

        D = prodisk.neue_diskette(spieler=("AMP",))
        for n, x in songs:  # in front of them: PRODOS, BASIC.SYSTEM and so on, which are not in the list
            D.alf("M:" + n, x)
        return open(out, "wb").write(D.abbild())
    D = mw.neue_diskette(dos=False, spieler=("AMP",))
    for n, x in songs:
        D.alf("M:" + n, x)
    open(out, "wb").write(D.d)


def soll(x, nc=3):
    """Expected notes: [(seconds, part, divisor)], length, song data, volumes"""
    d = alf.repair(x)
    i = alf.analyse(d)
    i["card"] = "mc16"
    t = 0
    N = []
    vol = []
    for dt, P, new in alf.play(d, i, maxsec=100):
        for j in sorted(new):
            N.append((t, j, P[j].div))
        vol.append((t, [p.cur >> 8 for p in P]))
        t += dt
    return N, t, i, vol


def ist(l):
    """Notes in the log: [(seconds, port, divisor)]"""
    off = {}
    N = []
    for t, p, v in l.tolist():
        if p & 15 in (4, 5, 6):
            if p in off:
                a = off.pop(p)
                N.append((t / CPU, p, a | v << 8))
            else:
                off[p] = v
    return N


if __name__ == "__main__":
    ziel = S + ("alft.po" if "--prodos" in sys.argv else "alft.dsk")
    for p in sys.argv[1:]:
        if p == "--prodos":
            continue
        x = open(p, "rb").read()
        if len(x) > 30000:
            continue
        disk([("X", x)], ziel)
        N, T_, i, vol = soll(x)
        l, o = lauf(RET, min(T_, 100) + 25, "a.log", ziel)
        I = ist(l)
        I = [z for z in I]
        t0 = I[0][0] - N[0][0]
        m = min(len(I), len(N))
        gleich = sum(abs(a[2] - b[2]) <= 1 for a, b in zip(I, N))
        e = [(a[0] - t0) - b[0] for a, b in zip(I[:m], N[:m])]
        print(
            "%-34s parts %d notes %d/%d equal divisors %d, time error at the end %.3f s of %.1f (%.2f %%), max %.3f"
            % (
                p.split("/")[-1][:34],
                i["n"],
                len(I),
                len(N),
                gleich,
                e[-1],
                N[m - 1][0],
                100 * e[-1] / max(1, N[m - 1][0]),
                max(map(abs, e)),
            ),
            flush=True,
        )
