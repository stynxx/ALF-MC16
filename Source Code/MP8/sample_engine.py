# (2026) VMM - Vintage Micro Music
"""Generates the 6502 program that plays samples, note lists and envelopes at the same time.

Documentation: "3 Playing Samples on the MC16.pdf"
  cycles for one sample value (19)     section 4, figure 3
  time slots                           section 5, figure 4
  pointer sets P and Q                 section 5
  divisor bytes written together       section 6 (slot DW)
Note lists, instruments and tables:    "2 MC16 Song and Sample Format.pdf", sections 4 and 5
Choice of 64 cycles = 15,945 Hz:       the same document, section 6

Principle: every slot lasts exactly N cycles. It sends one value to each of the two sample DACs and then does one small step
of the music, up to 22 cycles. After 128 values the program changes between two pointer sets, so it never has to calculate an
address across a page. This change is also the clock of the music: one tick = 128 values = 8.03 ms. At every change all voices get
the next level of their envelope; in the time between, the program goes through the note lists of all tracks.
All slots exist twice (suffix A and B, one per pointer set)."""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Common"))
import asm6502

K = 2  # sample DACs, also the number of sample tracks
STIMMEN = 9  # voices at most
# Memory pages, from the end of the program to the start of the song data
TAB = 0x23  # 2 pages: jump tables for the return after a pointer change
MAP = 0x25  # level of the envelope + loudness of the note -> volume byte
CTP = 0x26  # 2 pages: sample byte -> control word of the 8253, one table for each DAC
SIL = 0x28  # page of silence
NXP = 0x29  # page that follows in a sample; entries 9-24: first page of each sample
SONG = 0x2A  # song data: NEX, LEV, DUR, TLO, THI (1 page each), then the note lists
CODEENDE = TAB * 256
# Tables that the loader fills ($0900-$0964): ports of the voices and DACs of the tracks, index = track * 2
PRT, PRV, DACT, SEK = 0x0928, 0x0929, 0x0920, 0x093A
TIM = 0x0944  # steps until the next entry of the envelope, per voice, every second byte
ZN = {
    "TR": 0x00,  # track * 2 that is being worked on: 0-1 samples, 2-10 voices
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
ORDL, PTL, CNT, INS = 0x36, 0x4C, 0x62, 0x63  # pointers to section list and notes; ticks to wait; instrument
POS, LOUD = 0x78, 0x79  # voices: position in the envelope tables, loudness
ZP = set(ZN) | {n + "+1" for n in ZN}  # names that are zero page addresses
STATES = "W0 WK K1 K3 K5 K6 Q0 Q1 FA F2 FB F4 F5 FC CL CP L1 N1 N2 N3 DW V2 V3 V4 V5 OA O2 OB O4 OC TX T2".split()
NEU = {"DW": "N3", "V5": "V4"}  # restart with this state after a pointer change
LDX_TR = f"DB $AE,{ZN['TR']},0"  # LDX TR with 4 cycles, where one cycle would be left
LUECKE = "; gap"  # place between two groups of slots where lege() may insert unused bytes


def cyc(line):
    """Cycles of one instruction in straight code (no page crossing, branch not taken)."""
    f = line.split(";")[0].split(None, 1)
    op = f[0]
    a = f[1].strip() if len(f) > 1 else ""
    if op == "DB":  # instructions with an absolute address in the zero page, or whose index always crosses a page
        return {"$AD": 4, "$AE": 4, "$BD": 5}[a.split(",")[0]]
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
    of the voices (labels PV0A-PV8B, + 1) and the number of tracks (QNx+1)."""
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
        + [f" LDA #{TAB}", " STA RA+1", f" LDA #{TAB+1}", " STA RB+1", " LDA #1", " STA TI", " LDA #125", " STA CK", " LDA $C010"]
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
                st += [f"X{lab}{cp}", f" LDA #{3*STATES.index(NEU.get(lab,lab))}", f" JMP XC{cp}"]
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
            if stubs == "vor":
                code.extend(st + m)
            elif to:
                code.extend(m + hold + st + [LUECKE])
                hold.clear()
            else:
                code.extend(m)
                hold.extend(st)

        # Rest of a slot whose 128th value was sent, for all slots: note where to go on, then change the pointer set
        code += [f"XC{cp} LDY #0", f" STA R{other}"] + [" " + z for z in pad(N - 19 * K - 18)] + [f" JMP HA0{other}", LUECKE]
        # ---- A new tick: stop key, clock on the screen, then all tracks one after the other
        slot("W0", ["LDA TI", "?BEQ W0", "DEC TI", "LDA #0", "STA TR"], "WK")
        slot("WK", ["LDA $C000", "?BMI EX", "DEC CK", "?BEQ K1"], "Q0")
        slot("K1", ["LDX Z1", f"DB $BD,{(SEK-0xB0) & 255},{(SEK-0xB0) >> 8}", "STA CK", "INC Z1"])  # a second has 125 or 124 ticks
        slot("K3", ["LDA Z1", "CMP #$BA", "?BCC Q0", "LDA #$B0", "STA Z1", "INC Z2"], "K5")
        slot("K5", ["LDA Z2", "CMP #$B6", "?BCC Q0", "LDA #$B0", "STA Z2", "INC Z3"])
        slot("K6", [f"DB $AE,{ZN['Z3']},0", "CPX #$BA", "?BCC Q0", "LDA #$B0", "STA Z3", "LDA #$B1", f"STA ${uhr[2]-1:04X}"], "Q0")  # 10 minutes
        slot("Q0", ["LDX TR", f"DEC ${CNT:02X},X", "?BEQ FA"])
        slot("Q1", ["LDX TR", "INX", "INX", "STX TR", f"QN{cp}|CPX #22", "?BNE Q0"], "W0")
        # ---- Next entry of a note list, two bytes; F2 end of the section? The lists are always in the main memory. With 128 KB everything
        # else, also this program, is read from the auxiliary memory: only here it changes to the main memory, where the same
        # instructions are at the same place, and back. The loader patches the way back (SW...) for songs without auxiliary memory
        def liest(z, sw):
            return ["LDX TR", "STA $C002", f"LDA (${z:02X},X)", f"SW{sw}{cp}|STA $C002"]
        # ---- Next section of the track; address 0 = end of the song. O4 goes on with FA
        slot("OA", liest(ORDL, 2) + ["STA AL"])
        slot("O2", ["LDX TR", f"INC ${ORDL:02X},X", "LDA AL", f"STA ${PTL:02X},X"], "OB")
        slot("OC", ["LDX TR", f"INC ${ORDL+1:02X},X", f"DB $AD,{ZN['HI']},0", "?BEQ EX", f"STA ${PTL+1:02X},X"], "FA")
        slot("OB", liest(ORDL, 3) + ["STA HI"], None, True, "vor")
        slot("O4", ["LDX TR", f"INC ${ORDL:02X},X", "?BEQ OC", "LDA HI", "?BEQ EX", f"STA ${PTL+1:02X},X"])
        slot("FA", liest(PTL, 0) + ["STA BY"])
        slot("F2", ["LDX TR", f"INC ${PTL:02X},X", "LDA BY", "?BEQ OA"], "FB")
        slot("FB", liest(PTL, 1) + ["STA VV"])
        # Entries begin at even addresses, so only the second step can reach a new page (FC). Command or note?
        slot("F4", ["LDX TR", f"INC ${PTL:02X},X", "?BEQ FC", "LDA BY", "CMP #8", "?BCS L1"])
        # commands: instrument, CL loudness, CP position in the envelope tables (release)
        slot("F5", ["LDA BY", "CMP #3", "?BEQ CL", "?BCS CP", "LDX TR", "LDA VV", f"STA ${INS:02X},X"], "FA")
        slot("FC", ["LDX TR", f"INC ${PTL+1:02X},X", "LDA BY", "CMP #8", "?BCS L1"], "F5")
        slot("CL", ["LDX TR", "LDA VV", f"STA ${LOUD-2*K:02X},X"], "FA")
        slot("CP", ["LDX TR", "LDA VV", f"STA ${POS-2*K:02X},X", "LDA #1", f"STA TIM-{2*K},X"], "FA")
        # L1 duration; bit 7 = tie: new tone, but the envelope goes on. N1 rest, sample or tone
        slot("L1", ["LDX TR", "LDA VV", "AND #$7F", f"STA ${CNT:02X},X"], "N1")
        slot("N1", ["LDA BY", "CMP #9", "?BCC Q1", "LDA TR", f"CMP #{2*K}", "?BCC TX"], None, True, "vor")
        # tone: N2/N3 divisor from the table, port; DW writes both bytes together (Document 3, section 6)
        slot("N2", ["LDX BY", "LDA TLO,X", "STA AL", "LDA THI,X", "STA HI"], "N3")
        slot("N3", ["LDX TR", f"LDA PRT-{2*K},X", f"STA DU{cp}+1", f"STA DO{cp}+1", "LDA HI", f"STA DH{cp}+1"])
        slot("DW", ["LDA AL", f"DU{cp}|STA $C0D0", f"DH{cp}|LDA #0", f"DO{cp}|STA $C0D0", "LDA VV", "?BMI Q1"])
        # start of the envelope: V2/V3 calculate the first volume, V4 sets position and time until the next entry, V5 writes the
        # volume. If the envelopes interrupt between V4 and V5, V4 is done again
        slot("V2", ["LDX TR", f"LDA ${INS:02X},X", "STA BY", "TAX", "LDA LEV,X", "STA HI"], "V3")
        slot("V3", [LDX_TR, f"LDA ${LOUD-2*K:02X},X", "CLC", "ADC HI", "TAX", "LDA MAP,X", "STA HI"])
        slot("V4", ["LDX BY", "LDA DUR,X", "LDX TR", f"STA TIM-{2*K},X", "LDA BY", f"STA ${POS-2*K:02X},X"])
        slot("V5", [LDX_TR, f"LDA PRV-{2*K},X", f"STA VP{cp}+1", "LDA HI", f"VP{cp}|STA $C0D0"], "Q1")
        # ---- Sample: TX its DAC and its first page, T2 puts the address into the next pointer set
        slot("TX", ["LDX TR", "LDA DACT,X", "STA TK", "LDX BY", "LDA NXT,X", "STA AL"])
        slot("T2", ["LDX TK", "LDA ZO", f"STA ${ZN[q+'0']:02X},X", "LDA AL", f"STA ${ZN[q+'0']+1:02X},X"], "Q1")
        # ---- Change of the pointer set after 128 values: prepare the pointers of all DACs for the block after next
        # HA other half; of the next page through the table NXT, or HD of the same page. HK shows the clock
        for i in range(K):
            n = f"HA{i+1}" if i < K - 1 else "HK"
            slot(f"HA{i}", [f"LDA {o}{i}", "EOR #$80", f"STA {q}{i}", f"?BMI HD{i}", f"DB $AE,{ZN[o+str(i)]+1},0", "LDA NXT,X", f"STA {q}{i}+1"], n, False)
            slot(f"HD{i}", [f"LDA {o}{i}+1", f"STA {q}{i}+1"], n, False)
        slot("HK", [z for i in range(3) for z in (f"LDA Z{i+1}", f"STA ${uhr[i]:04X}")], "G0", False)
        # Envelopes: G counts the time until the next entry of two voices. If it is over, E gets the position and time of the next entry
        # and R writes its volume (the carry stays clear between both). Then G of the second voice alone, or of the next two
        tim = lambda v: f"${TIM+2*v:04X}"
        for v in range(STIMMEN):
            a, l = POS + 2 * v, LOUD + 2 * v
            if v == STIMMEN - 1:
                slot(f"G{v}", [f"DEC {tim(v)}", f"?BEQ E{v}", "INC TI"], "(R)", False)
            elif v % 2:
                slot(f"G{v}", [f"DEC {tim(v)}", f"?BEQ E{v}"], f"G{v+1}", False)
            else:
                slot(f"G{v}", [f"DEC {tim(v)}", f"?BEQ E{v}", f"DEC {tim(v+1)}", f"?BEQ E{v+1}"], f"G{v+2}", False)
            slot(f"E{v}", [f"LDX ${a:02X}", "LDA NEX,X", f"STA ${a:02X}", "TAX", "LDA DUR,X", f"STA {tim(v)}", "CLC"], None, False)
            slot(f"R{v}", [f"DB $AE,{a},0", "LDA LEV,X", f"ADC ${l:02X}", "TAX", "LDA MAP,X", f"PV{v}{cp}|STA $02F0"], f"G{v+1}" if v < STIMMEN - 1 else "HZ", False)
        slot("HZ", ["INC TI"], "(R)", False)
    return code
