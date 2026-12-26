# (2026) VMM - Vintage Micro Music
"""Generates the 6502 program that plays samples, note lists and envelopes at the same time.

Documentation: "3 Playing Samples on the MC16.pdf"
  cycles for one sample value (19)     section 4, figure 3
  time slots                           section 5, figure 4
  pointer sets P and Q                 section 5
  divisor bytes written together       section 6 (slot DW)
Note lists, instruments and tables:    "2 MC16 Song and Sample Format.pdf", sections 4 and 5
Choice of 74 cycles = 13,790 Hz:       the same document, section 6

Principle: every slot lasts exactly N cycles. It sends one value to each of the three sample DACs and then does one small step
of the music. After 128 values the program changes between two pointer sets, so it never has to calculate an address across a
page. This change is also the clock of the music: one tick = 128 values = 9.28 ms. At every change half of the voices get the
next level of their envelope; in the time between, the program goes through the note lists of all tracks.
All slots exist twice (suffix A and B, one per pointer set)."""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Common"))
import asm6502

K = 3  # sample DACs, also the number of sample tracks
STIMMEN = 9  # voices at most
CWS = [(0x36, 0x30), (0x76, 0x70), (0xB6, 0xB0)]
# Memory pages, from the end of the program to the start of the song data
TAB = 0x39  # 2 pages: jump tables for the return after a pointer change
MAP = 0x3B  # level of the envelope + loudness of the note -> volume byte
CTP = 0x3C  # 3 pages: sample byte -> control word of the 8253, one table for each DAC
SIL = 0x3F  # page of silence
NXP = 0x40  # page that follows in a sample; entries 9-24: first page of each sample
SONG = 0x41  # song data: NEX, LEV, DUR, TLO, THI (1 page each), then the note lists
CODEENDE = TAB * 256
# Tables that the loader fills ($0900-$0964): ports of the voices and DACs of the tracks, index = track * 2
PRT, PRV, DACT, SEK = 0x0928, 0x0929, 0x0920, 0x093A
TIM = 0x0944  # steps until the next entry of the envelope, per voice, every second byte
ZN = {
    "TR": 0x00,  # track * 2 that is being worked on: 0-2 samples, 3-11 voices
    "TI": 0x01,  # ticks that have not been worked on yet
    "BY": 0x02,
    "EH": 0x03,  # the envelopes have their own cell: they may interrupt any step
    "CK": 0x04,  # ticks until the next second
    "ZZ": 0x10,
    "VV": 0x13,
    "RA": 0x14,
    "RB": 0x16,
    "ZO": 0x19,
    "AL": 0x1A,
    "HI": 0x1B,
    "TK": 0x1D,
    "Z1": 0x28,  # characters of the clock on the screen: seconds, tens of seconds, minutes
    "Z2": 0x29,
    "Z3": 0x2A,
    **{f"P{i}": 0x20 + 2 * i for i in range(K)},
    **{f"Q{i}": 0x30 + 2 * i for i in range(K)},
}
# Data of the tracks in the zero page, index = track * 2
ORDL, PTL, CNT, INS = 0x36, 0x4E, 0x66, 0x67  # pointers to section list and notes; ticks to wait; instrument
POS, LOUD = 0x7E - 6, 0x7F - 6  # voices: position in the envelope tables, loudness
ZP = set(ZN) | {n + "+1" for n in ZN}  # names that are zero page addresses
STATES = (
    "W0 W1 K0 K1 K2 K3 K4 K5 K6 WK Q0 QA Q1 Q2 F3 F4 C3 C4 CI CL CP CQ N0 N1 N2 N3 N4 D3 D4 D6 DW V0 V2 V3 V4 V5 V6 V7 V1 VA VB V8 L3 "
    "O5 O6 O7 TX T0 T1 T2 T3"
).split() + [a + b for a in ("FA", "CA", "LA", "OA", "OB") for b in "0123"]
NEU = {"D4": "D3", "D6": "D3", "DW": "D3", "V1": "V7", "VA": "V7", "VB": "V7", "V8": "V7", "T3": "T2"}  # restart with this state after a pointer change
LUECKE = "; gap"  # place between two groups of slots where lege() may insert unused bytes


def cyc(line):
    """Cycles of one instruction in straight code (no page crossing, branch not taken)."""
    f = line.split(";")[0].split(None, 1)
    op = f[0]
    a = f[1].strip() if len(f) > 1 else ""
    if op == "DB":  # instructions with an absolute address in the zero page, or whose index always crosses a page
        return {"$8D": 4, "$9D": 5, "$BD": 5, "$FE": 7}[a.split(",")[0]]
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
    ort = a.split(",")[0]
    zp = len(ort) == 3 if ort[0] == "$" else ort.split("+")[0] in ZP
    if op in ("INC", "DEC"):
        return (6 if "," in a else 5) if zp else 6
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


def engine(N, smp, uhr=(0x2F8,) * 3):
    """Generate the assembler source. smp: (card address, channel 0-2) for each sample DAC; uhr: places of
    the seconds, tens and minutes on the screen. The player patches these addresses, those
    of the voices (labels PV0-PV8, + 1) and the number of tracks (QNx+1)."""
    code = (
        [" ORG $0800"]
        + [f"{n} = ${a:02X}" for n, a in ZN.items()]
        + [f"CT{i} = ${CTP+i:02X}00" for i in range(K)]
        + [f"{n} = ${a:04X}" for n, a in dict(NXT=NXP << 8, MAP=MAP << 8, PRT=PRT, PRV=PRV, DACT=DACT, TIM=TIM).items()]
        + [f"{n} = ${SONG+i:02X}00" for i, n in enumerate(("NEX", "LEV", "DUR", "TLO", "THI"))]
        + ["GO  LDY #0", " STY ZO", " STY TR"]
        + [f" STY P{i}" for i in range(K)]
        + [" LDA #$80"]
        + [f" STA Q{i}" for i in range(K)]
        + [f" LDA #{SIL}"]
        + [f" STA {o}{i}+1" for o in "PQ" for i in range(K)]
        + [f" LDA #{TAB}", " STA RA+1", f" LDA #{TAB+1}", " STA RB+1", " LDA #1", " STA TI", " LDA #108", " STA CK", " LDA $C010"]
        + [" JMP W0A", "RT RTS", "EXA NOP", "EXB RTS"]
    )
    # Two copies: A uses the pointers P0-P2 and prepares Q, B the other way round.
    for cp in "AB":
        o, q = ("P", "Q") if cp == "A" else ("Q", "P")
        other = "BA"["AB".index(cp)]
        hold = []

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
                    + [" " + x for x in ["LDY #0", f"LDA #{3*STATES.index(NEU.get(lab,lab))}", f"STA R{other}"] + pad(N - t - 1 - 7 - 3)]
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
            if to and to[0] == "|":  # the loader may change this jump
                m.append(f"{to[1:].split()[0]}{cp} JMP {to.split()[1]}{cp}")
            elif to:
                m.append(f" JMP (R{cp})" if to == "(R)" else f" JMP {to}{cp}")
            if stubs == "vor":
                code.extend(st + m)
            elif to:
                code.extend(m + hold + st + [LUECKE])
                hold.clear()
            else:
                code.extend(m)
                hold.extend(st)

        def hole(n, ziel, zeiger, weiter):
            """Four slots: fetch a byte through a pointer of the track and move the pointer on"""
            slot(n + "0", ["LDX TR", f"LDA (${zeiger:02X},X)", f"DB $8D,{ZN[ziel]},0"], None, True, "vor")  # STA with 4 cycles
            slot(n + "1", ["LDX TR", f"INC ${zeiger:02X},X"])
            slot(n + "2", ["LDX TR", f"LDA ${zeiger:02X},X", f"?BNE {weiter}"])
            slot(n + "3", ["LDX TR", f"DB $FE,{zeiger+1},0"], weiter)  # INC with 7 cycles

        # ---- A new tick: clock on the screen, stop key, then all tracks one after the other
        slot("W0", ["LDA TI", "?BNE W1"], "W0")
        slot("W1", ["DEC TI", "LDA #0", "STA TR"], "K0")
        slot("K0", ["DEC CK", "?BEQ K1"], "WK")
        slot("K1", ["LDX Z1", f"DB $BD,{(SEK-0xB0) & 255},{(SEK-0xB0) >> 8}", "STA CK"])  # a second has 108 or 107 ticks
        slot("K2", ["INC Z1"], "K3")
        slot("K3", ["LDA Z1", "CMP #$BA", "?BCC WK"])
        slot("K4", ["LDA #$B0", "STA Z1", "INC Z2"], "K5")
        slot("K5", ["LDA Z2", "CMP #$B6", "?BCC WK"])
        slot("K6", ["LDA #$B0", "STA Z2", "INC Z3"], "WK")
        slot("WK", ["LDA $C000", "?BMI EX"], "Q0")
        slot("Q0", ["LDX TR", f"DEC ${CNT:02X},X"])
        slot("QA", ["LDX TR", f"LDA ${CNT:02X},X", "?BEQ FA0"])
        slot("Q1", ["INC TR", "INC TR"], "Q2")
        slot("Q2", ["LDA TR", f"QN{cp}|CMP #24", "?BNE Q0"], "W0")
        # ---- Next entry of a note list. FA fetch the code, F3 end of the section?, F4 command or note?
        hole("FA", "BY", PTL, "F3")
        slot("F3", ["LDA BY", "?BEQ OA0"], "F4")
        slot("F4", ["LDA BY", "CMP #8", "?BCS LA0"], "CA0")
        # commands: CI instrument, CL loudness, CP position in the envelope tables (release)
        hole("CA", "VV", PTL, "C3")
        slot("C3", ["LDA BY", "CMP #3", "?BCC CI"], "C4")
        slot("C4", ["LDA BY", "CMP #3", "?BEQ CL"], "CP")
        slot("CI", ["LDX TR", "LDA VV", f"STA ${INS:02X},X"], "FA0")
        slot("CL", ["LDX TR", "LDA VV", f"STA ${LOUD:02X},X"], "FA0")
        slot("CP", ["LDX TR", "LDA VV", f"STA ${POS:02X},X"], "CQ")
        slot("CQ", ["LDX TR", "LDA #1", "STA TIM-6,X"], "FA0")
        # LA duration; bit 7 = tie: new tone, but the envelope goes on. N0 rest, N1 sample or tone
        hole("LA", "VV", PTL, "L3")
        slot("L3", ["LDX TR", "LDA VV", "AND #$7F", f"DB $9D,{CNT},0"])
        slot("N0", ["LDA BY", "CMP #9", "?BCC Q1"], "N1")
        slot("N1", ["LDA TR", "CMP #6", "?BCC TX"], "N2")
        # tone: N2/N3 divisor from the table, N4 port; DW writes both bytes together (Document 3, section 6)
        slot("N2", ["LDX BY", "LDA TLO,X", "STA AL"], "N3")
        slot("N3", ["LDX BY", "LDA THI,X", "STA HI"], "N4")
        slot("N4", ["LDX TR", "LDA PRT-6,X", "STA TK"], "D3")
        slot("D3", ["LDA TK", f"STA DU{cp}+1"], "D4")
        slot("D4", ["LDA TK", f"STA DO{cp}+1"], "D6")
        slot("D6", ["LDA HI", f"STA DH{cp}+1"], "DW")
        slot("DW", ["LDA AL", f"DU{cp}|STA $C0D0", f"DH{cp}|LDA #0", f"DO{cp}|STA $C0D0"])
        # start of the envelope: V2-V7 calculate the first volume, V1 sets the position, VA/VB the time until the next entry,
        # V8 writes the volume. If the envelopes interrupt V1-V8, these steps are done again
        slot("V0", ["LDA VV", "?BMI Q1"], "V2")
        slot("V2", ["LDX TR", f"LDA ${INS:02X},X", "STA BY"], "V3")
        slot("V3", ["LDX BY", "LDA LEV,X", "STA HI"], "V4")
        slot("V4", ["LDX TR", f"LDA ${LOUD:02X},X", "STA AL"], "V5")
        slot("V5", ["LDA HI", "CLC", "ADC AL", "STA HI"])
        slot("V6", ["LDX HI", "LDA MAP,X", "STA HI"], "V7")
        slot("V7", ["LDX TR", "LDA PRV-6,X", f"STA VP{cp}+1"])
        slot("V1", ["LDX TR", f"LDA ${INS:02X},X", f"STA ${POS:02X},X"])
        slot("VA", ["LDX BY", "LDA DUR,X", "STA AL"], "VB")
        slot("VB", ["LDX TR", "LDA AL", "STA TIM-6,X"])
        slot("V8", ["LDA HI", f"VP{cp}|STA $C0D0"], "Q1")
        # ---- Next section of the track; address 0 = end of the song
        hole("OA", "AL", ORDL, "OB0")
        hole("OB", "HI", ORDL, "O5")
        slot("O5", ["LDA HI", "?BEQ EX"], "O6")
        slot("O6", ["LDX TR", "LDA AL", f"STA ${PTL:02X},X"], "O7")
        slot("O7", ["LDX TR", "LDA HI", f"STA ${PTL+1:02X},X"], "FA0")
        # ---- Sample: TX its DAC, T0 its first page, T1 wait until the pointer change is far enough away, T2/T3 put the
        # address into the next pointer set
        slot("TX", ["LDX TR", "LDA DACT,X", "STA TK"], "T0")
        slot("T0", ["LDX BY", "LDA NXT,X", "STA AL"], "T1")
        slot("T1", ["CPY #$78", "?BCS T1"], "T2")
        slot("T2", ["LDX TK", "LDA ZO", f"STA ${ZN[q+'0']:02X},X"], "T3")
        slot("T3", ["LDX TK", "LDA AL", f"STA ${ZN[q+'0']+1:02X},X"], "Q1")
        # ---- Change of the pointer set after 128 values: prepare the pointers of all DACs for the block after next
        # HA low byte, HB same page or next, HC next page through the table NXT, HD same page. HA also shows the clock
        for i in range(K):
            n = f"HA{i+1}" if i < K - 1 else "HE"
            slot(f"HA{i}", [f"LDA {o}{i}", "EOR #$80", f"STA {q}{i}", f"LDA Z{i+1}", f"STA ${uhr[i]:04X}"], None, False)
            slot(f"HB{i}", [f"LDA {q}{i}", f"?BMI HD{i}"], f"HC{i}", False)
            slot(f"HC{i}", [f"LDX {o}{i}+1", "LDA NXT,X", f"STA {q}{i}+1"], n, False)
            slot(f"HD{i}", [f"LDA {o}{i}+1", f"STA {q}{i}+1"], n, False)
        # Envelopes: copy A serves the voices 0-2, copy B 3-5, so each voice is served every second change (18.6 ms): is it time for the next
        # entry of its envelope? Then position, time and volume. For
        # songs with more than six voices the loader changes the jump EVx: then A also serves 6 and 8, and B serves 7.
        for teil in (range(3), (6, 8)) if cp == "A" else (range(3, 6), (7,)):
            for v in teil:
                a, l = POS + 6 + 2 * v, LOUD + 6 + 2 * v
                z = f"${TIM+2*v:04X}"
                erst = "HE" if v in (0, 3) else "HF" if v in (6, 7) else f"E{v}A"
                fertig = "HG" if v in (2, 5) else "HH" if v in (7, 8) else f"E{teil[teil.index(v)+1]}A"
                slot(erst, [f"DEC {z}", f"?BNE {fertig}"], f"E{v}B", False)
                slot(f"E{v}B", [f"LDX ${a:02X}", "LDA NEX,X", f"STA ${a:02X}"], f"E{v}C", False)
                slot(f"E{v}C", [f"LDX ${a:02X}", "LDA DUR,X", f"STA {z}"], None, False)
                slot(f"E{v}D", [f"LDX ${a:02X}", "LDA LEV,X", "CLC", f"ADC ${l:02X}", "STA EH"], None, False)
                slot(f"E{v}E", ["LDX EH", "LDA MAP,X", f"PV{v}|STA $02F0"], None, False)
            slot("HG" if v in (2, 5) else "HH", [], "|EV HZ" if v in (2, 5) else "HZ", False)
        slot("HZ", ["INC TI"], "(R)", False)
    return code
