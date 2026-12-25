# (2026) VMM - Vintage Micro Music
"""Generates the 6502 program that plays samples and square-wave voices at the same time.

Documentation: "3 Playing Samples on the MC16.pdf"
  cycles for one sample value (19)     section 4, figure 3
  time slots                           section 5, figure 4
  pointer sets P and Q                 section 5
  divisor bytes written together       section 6 (slot DW)
Choice of 74 cycles = 13,790 Hz:       "2 MC16 Song and Sample Format.pdf", section 5

Principle: every slot lasts exactly N cycles. It sends one value to each of K DACs and then does one
small step of the music. After 128 values the program changes between two pointer sets, so it never has
to calculate an address across a page. All slots exist twice (suffix A and B, one per pointer set).

  N  cycles per sample value        K  number of sample DACs (1-3)
  B  slots per register write of a voice (3, 2 or 1)
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Common"))
import asm6502

CWS = [(0x36, 0x30), (0x76, 0x70), (0xB6, 0xB0)]
SIL = 0x23
ZN = {
    "ZO": 0x19,
    "AL": 0x1A,
    "HI": 0x1B,
    "OI": 0x1C,
    "TK": 0x1D,
    "NV": 0x1E,
    "PW0": 0x10,
    "PW1": 0x11,
    "QW0": 0x20,
    "QW1": 0x21,
    "ZZ": 0x10,
    "SI": 0x11,
    "NP": 0x12,  # directly behind SI: (SI) points to the current code byte
    "BK": 0x18,
    "VV": 0x13,
    "RA": 0x14,
    "RB": 0x16,
    "Z1": 0x28,  # characters of the clock on the screen: seconds, tens of seconds, minutes
    "Z2": 0x29,
    "Z3": 0x2A,
    **{f"P{i}": 0x20 + 2 * i for i in range(3)},
    **{f"Q{i}": 0x30 + 2 * i for i in range(3)},
}
ZP = set(ZN) | {n + "+1" for n in ZN}  # names that are zero page addresses
STATES = (
    ["S0", "S2", "S3"]
    + [f"G{i}" for i in range(11)]
    + [
        "SP0",
        "SP2",
        "SP3",
        "KY",
        "SW",
        "TE",
        "TG",
        "TF",
        "T0",
        "T1",
        "T2",
        "T3",
        "D0",
        "D1",
        "D2",
        "D3",
        "D4",
        "D6",
        "DW",
        "DY",
    ]
)
NEU = {"S2": "S0", "D4": "D3", "D6": "D3", "DW": "D3"}  # restart with this state after a pointer change
CODEENDE = 0x1F00
LUECKE = "; gap"  # place between two groups of slots where lege() may insert unused bytes
TAB, CTP, NXP = 0x1F, 0x20, 0x24


def cyc(line):
    """Cycles of one instruction in straight code (no page crossing, branch not taken)."""
    f = line.split(";")[0].split(None, 1)
    op = f[0]
    a = f[1].strip() if len(f) > 1 else ""
    if op == "JMP":
        return 3
    if op[0] == "B" and op != "BIT":
        return 2
    if not a or a[0] == "#":
        return 2
    if a.endswith(",X)"):
        return 6
    if a[0] == "(":
        return 6 if op == "STA" else 5
    zp = not (a[0] == "$" and len(a.split(",")[0]) > 3) and a.split(",")[0].split("+")[0] in ZP
    if op in ("INC", "DEC"):
        return 5 if zp else 6
    if "," in a:
        return 4 if zp else (5 if op == "STA" else 4)
    return 3 if zp else 4


def pad(n):
    """Wait n cycles in little space (JSR/RTS = 12 cycles in 3 bytes, INC zero page = 5 in 2)"""
    assert n >= 0 and n != 1, ("pad", n)
    j = n // 12
    j -= n - 12 * j == 1
    n -= 12 * j
    k = n // 5
    k -= n - 5 * k == 1
    r = n - 5 * k
    return ["JSR RT"] * j + ["INC ZZ"] * k + ["BIT ZZ"] * (r % 2) + ["NOP"] * ((r - 3 * (r % 2)) // 2)


def nmin(K, B):
    """Smallest possible N: 19 cycles per DAC, 4 for the index, and the longest step (Document 2, section 5)."""
    return 19 * K + 4 + {3: 13, 2: 24, 1: 34}[B]


def lege(code, basis=0x800):
    """Place the code so that no taken branch crosses a page (+1 cycle). The groups of slots between the gaps end with
    a jump, so their order does not matter: always take one that fits at the current address, else leave a gap."""
    G = [[]]
    for z in code[1:]:
        if z == LUECKE:
            G.append([])
        else:
            G[-1].append(z)
    G = [g for g in G if g]
    voll = lambda o, T: [f" ORG ${o:04X}"] + [z for g in T for z in g]
    _, m, sym, lst = asm6502.assemble("\n".join(voll(basis, G)))
    marke = lambda g: next(z.split()[0] for z in g if z[:1].isalpha() and "=" not in z)
    anf = [basis] + [sym[marke(g)] for g in G[1:]]
    laenge = [q - p for p, q in zip(anf, anf[1:] + [basis + len(m)])]
    spr = [[] for _ in G]  # branches of each group: (address behind the branch, target), relative
    for l in lst:
        w = l[13:].split()
        if len(w) == 2 and w[0][0] == "B" and w[0] != "BIT":
            p = int(l[:4], 16) + 2
            i = max(i for i, x in enumerate(anf) if x <= p - 2)
            assert anf[i] <= sym[w[1]] < anf[i] + laenge[i], "branch leaves its group"
            spr[i].append((p - anf[i], sym[w[1]] - anf[i]))
    passt = lambda i, o: all((o + p) >> 8 == (o + q) >> 8 for p, q in spr[i])
    wuerfel = random.Random(1)
    beste = None
    for _ in range(3000):
        o = basis
        while not passt(0, o):
            o += 1
        start, o, T, rest = o, o + laenge[0], [G[0]], list(range(1, len(G)))
        while rest and o <= CODEENDE:
            d, i = min(((d, wuerfel.random(), i) for i in rest for d in [next(d for d in range(256) if passt(i, o + d))]))[::2]
            if d:
                T.append([" DB " + ",".join("0" * d)])
            T.append(G[i])
            rest.remove(i)
            o += d + laenge[i]
        if not rest and (beste is None or o < beste[0]):
            beste = o, start, T
        if beste and beste[0] == basis + len(m):
            break
    assert beste and beste[0] <= CODEENDE, "engine does not fit without page crossings"
    return voll(*beste[1:]), 0


def engine(N, K, B, pt, vl, karten=(0x40, 0x50, 0x60), smp=0xC0C0):
    """Generate the assembler source.
    karten: port base (slot*16) of the cards to initialise; smp: address of the sample card, or one
    (card address, channel 0-2) per sample DAC. The player patches these addresses when it loads a song."""
    if isinstance(smp, int):
        smp = [(smp, i) for i in range(3)]
    code = (
        [" ORG $0800"]
        + [f"{n} = ${a:02X}" for n, a in ZN.items()]
        + [
            *(f"CT{i} = ${CTP+i:02X}00" for i in range(3)),
            f"NXT = ${NXP:02X}00",
            f"ORD = ${NXP+1:02X}00",
            "GO  LDY #0",
        ]
    )
    for c in karten:
        code += (
            [" LDA #0"]
            + [f" STA ${0xC080+c+x:04X}" for x in (0, 1, 2)]
            + [y for w in (0x36, 0x76, 0xB6) for y in (f" LDA #{w}", f" STA ${0xC087+c:04X}")]
            + [" LDA #3", f" STA ${0xC083+c:04X}"]
        )
    code += (
        [" LDA #0", " STA SI", " STA ZO"]
        + [f" STA P{i}" for i in range(3)]
        + [" LDA #$80"]
        + [f" STA Q{i}" for i in range(3)]
        + [f" LDA #{SIL}"]
        + [f" STA {o}{i}+1" for o in "PQ" for i in range(3)]
        + [f" LDA #{TAB}", " STA RA+1", " STA RB+1", " LDA $C010"]
        + [" LDA #0", " STA OI"]
        + [" JMP G0A", "RT RTS", "EXA NOP", "EXB LDA #0"]
        + [f" STA ${0xC080+c+x:04X}" for c in karten for x in (0, 1, 2)]
        + [" RTS"]
    )
    # Two copies: A uses the pointers P0-P2 and prepares Q, B the other way round.
    for cp in "AB":
        o, q = ("P", "Q") if cp == "A" else ("Q", "P")
        other = "BA"["AB".index(cp)]
        hold = []
        kette = []  # slots that follow each other without JMP

        def slot(lab, items, to=None, sw=True, stubs="nach"):
            """One time slot of exactly N cycles: output K sample values, then do a small step of work.
            items: instructions, 'LABEL|instruction' or '?Bxx target'; to=None: fall through; to='(R)': return jump
            """
            # Output: magnitude first, then the sign as control word of the 8253 (CTn translates the byte)
            m = [f"{lab}{cp}"]
            st = []
            t = 19 * K + 2
            for i in range(K):
                m += [
                    f" LDA ({o}{i}),Y",
                    " TAX",
                    f" LDA CT{i},X",
                    f" STX ${smp[i][0]+smp[i][1]:04X}",
                    f" STA ${smp[i][0]+7:04X}",
                ]
            m += [" INY"]
            if sw:
                m += [f" BMI X{lab}{cp}"]
                t += 2
                st += (
                    [f"X{lab}{cp}"]
                    + [
                        " " + x
                        for x in [
                            "LDY #0",
                            f'LDA #{(0 if other=="A" else 128)+3*STATES.index(NEU.get(lab,lab))}',
                            f"STA R{other}",
                        ]
                        + pad(N - t - 1 - 7 - 3)
                    ]
                    + [f" JMP HA0{other}"]
                )
            # The step of work. A branch taken leads to a stub (Z...) that is padded to the same length.
            for n, b in enumerate(items):
                if b[0] == "?":
                    op, z = b[1:].split()
                    m.append(f" {op} Z{n}{lab}{cp}")
                    st += [f"Z{n}{lab}{cp}"] + [" " + x for x in pad(N - t - 6)] + [f" JMP {z}{cp}"]
                    t += 2
                else:
                    a, _, b2 = b.rpartition("|")
                    m.append(a + " " + b2)
                    t += cyc(b2)
            t += 8 if to == "(R)" else 3 if to else 0
            m += [" " + x for x in pad(N - t)]
            if to:
                m.append(f" JMP (R{cp})" if to == "(R)" else f" JMP {to}{cp}")
            if stubs == "kette":
                kette.append((st, m))
            elif stubs == "vor":
                code.extend(st + m)
            elif to:
                code.extend(m + hold + st + [LUECKE])
                hold.clear()
            else:
                code.extend(m)
                hold.extend(st)

        PT = f"PT{cp}|LDA ${pt:02X}00,X"
        VL = f"VL{cp}|LDA ${vl:02X}00,X"
        ST = f"ST{cp}|STA $C0D0"
        TG = f"STA ST{cp}+1"
        # ---- The slots of the event stream (states). TK/VV = code and value, SI = index in the page.
        # S0 fetch the code, S2 fetch the value and write it to the port, S3 next index
        if B == 3:
            slot("S0", ["LDX SI", PT, "?BPL SP0", TG], stubs="vor")
            slot("S2", ["LDX SI", VL, ST])
        elif B == 2:
            slot("S0", ["LDX SI", PT, "?BPL SP0", TG], stubs="vor")
            slot("S2", ["LDX SI", VL, ST, "INC SI", "?BEQ G0"], "S0")
        else:
            slot("S0", ["LDX SI", PT, "?BPL SP0", TG, VL, ST, "INC SI", "?BEQ G0"], "S0")
            slot("S2", [], "S0")
        slot("S3", ["INC SI", "?BEQ G0"], "S0")
        # Fetch the next page: NP from the page order, BK (0 main, 1 auxiliary memory of the IIe) from a second table,
        # which is the page of silence unless the song needs 128K. NV = page of the values. Writes go to the new bank
        # first (G4), so the addresses are patched there; reads, and with them this program, change last (G10).
        # Both banks hold the same program and samples. On a II+ the addresses $C002-$C005 do nothing.
        slot("G0", ["LDX OI", "LDA ORD,X", "STA NP"], "G1")
        slot("G1", ["LDX OI", f"GB{cp}|LDA ${SIL:02X}00,X", "STA BK"], "G2")
        slot("G2", ["INC OI", "LDA #0", "STA SI"], "G3")
        slot("G3", ["LDX OI", f"TM{cp}|LDA $0100,X", "STA Z3"], "G4")  # clock, see below
        slot("G4", ["LDA NP", "CLC", f"GM{cp}|ADC #0", "STA NV"], "G5")
        slot("G5", ["LDX BK", "STA $C004,X"], "G6")
        # five slots in a row: there is no time for a JMP. Two stubs lie before them, three behind, so that
        # all branches reach their stub
        slot("G6", ["LDA NP", "STA PTA+2", "STA PTB+2"], stubs="kette")
        slot("G7", ["LDA NV", "STA VLA+2", "STA VLB+2"], stubs="kette")
        slot("G8", ["LDA NV", "STA VSA+2", "STA VSB+2"], stubs="kette")
        slot("G9", ["LDA NV", "STA VDA+2", "STA VDB+2"], stubs="kette")
        slot("G10", ["LDX BK", "STA $C002,X"], "S0", stubs="kette")
        for st, _ in kette[:2]:
            code.extend(st)
        for _, m in kette:
            code.extend(m)
        for st, _ in kette[2:]:
            code.extend(st)
        code.append(LUECKE)
        # Clock: three tables hold the time at which each step of the page order starts. The minutes are fetched with
        # the page (G3), the other digits when a tone or a sample is started (DY, T3); the change of the pointer set
        # has time to write them to the screen (HA).
        einer = ["LDX OI", f"UE{cp}|LDA $0200,X", "STA Z1"]
        zehner = ["LDX OI", f"TZ{cp}|LDA $0200,X", "STA Z2"]
        # Codes below $80: SP0 fetch code, SP2 fetch value, SP3 decide; KY stop key, SW wait n values
        slot("SP0", ["LDX #0", "LDA (SI,X)", "STA TK"])
        slot("SP2", ["LDX SI", f"VS{cp}|LDA ${vl:02X}00,X", "STA VV"], "SP3")
        slot("SP3", ["LDA TK", "?BNE TE"], "KY")
        slot("KY", ["LDA $C000", "?BMI EX"], "SW")
        # TE end of the song, TG next page, TF divisor or sample start
        slot("TE", ["LDA TK", "CMP #1", "?BEQ EX"], "TG")
        slot("TG", ["LDA TK", "CMP #2", "?BEQ G0"], "TF")
        slot("TF", ["BIT TK", "?BVS D0"], "T0")
        slot("SW", ["DEC VV", "?BNE SW"], "S3")
        # T0 wait until the pointer change is far enough away, T1/T2 put the sample address into the next pointer set
        slot("T0", ["CPY #$78", "?BCS T0"], "T1")
        slot("T1", ["LDX TK", "LDA ZO", f"STA {q}W0,X"], "T2")
        slot("T2", ["LDX TK", "LDA VV", f"STA {q}W1,X"])
        slot("T3", zehner if cp == "A" else einer, "S3")
        # divisor: token ($40, low byte) + (port, high byte); DW writes both bytes together (Document 3, section 6)
        slot("D0", ["INC SI"], "D1")
        slot("D1", ["LDX #0", "LDA (SI,X)", "STA AL"])
        slot("D2", ["LDX SI", f"VD{cp}|LDA ${vl:02X}00,X", "STA HI"], "D3")
        slot("D3", ["LDA AL", f"STA DU{cp}+1"], "D4")
        slot("D4", ["LDA AL", f"STA DO{cp}+1"], "D6")
        slot("D6", ["LDA HI", f"STA DH{cp}+1"], "DW")
        slot("DW", ["LDA VV", f"DU{cp}|STA $C0D0", f"DH{cp}|LDA #0", f"DO{cp}|STA $C0D0"])
        slot("DY", einer if cp == "A" else zehner, "S3")
        # ---- Change of the pointer set after 128 values: prepare the pointers of all DACs for the block after next
        # HA low byte, HB same page or next, HC next page through the table NXT, HD same page; HR return to the state
        for i in range(K):
            n = f"HA{i+1}" if i < K - 1 else "HR"
            zeit = [f"LDA Z{i+1}", f"ZA{i+1}{cp}|STA $02F8"] if K == 3 else []
            slot(f"HA{i}", [f"LDA {o}{i}", "EOR #$80", f"STA {q}{i}"] + zeit, None if zeit else f"HB{i}", False)
            slot(f"HB{i}", [f"LDA {q}{i}", f"?BMI HD{i}"], f"HC{i}", False)
            slot(f"HC{i}", [f"LDX {o}{i}+1", "LDA NXT,X", f"STA {q}{i}+1"], n, False)
            slot(f"HD{i}", [f"LDA {o}{i}+1", f"STA {q}{i}+1"], n, False)
        slot("HR", [], "(R)", False)
    return code
