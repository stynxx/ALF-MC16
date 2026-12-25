# (2026) VMM - Vintage Micro Music
"""Small 6502 assembler, used for the player and for MIDI2ALF.

    python3 asm6502.py source.s target.bin [listing.txt]

Syntax: labels in column 1, NAME = value, ORG, DB, DW, DS, $hex, %binary, <low byte, >high byte,
* = current address, comments after ";". Branches that are too far are replaced by an inverted
branch and a JMP. assemble(text) returns (origin, code, symbols, listing).
Used by build_player.py (Document 4) and build_midi2alf.py (Document 5, section 10).
"""

import re
import sys

OP = {}


def d(m, **k):
    for a, c in k.items():
        OP[m, a] = c


for m, b in dict(ORA=0, AND=0x20, EOR=0x40, ADC=0x60, STA=0x80, LDA=0xA0, CMP=0xC0, SBC=0xE0).items():
    d(m, zx=b + 1, z=b + 5, i=b + 9, a=b + 13, zy=b + 0x11, zpx=b + 0x15, ay=b + 0x19, ax=b + 0x1D)
del OP["STA", "i"]
for m, b in dict(ASL=0, ROL=0x20, LSR=0x40, ROR=0x60).items():
    d(m, z=b + 6, n=b + 10, a=b + 14, zpx=b + 0x16, ax=b + 0x1E)
for m, b in dict(DEC=0xC0, INC=0xE0).items():
    d(m, z=b + 6, a=b + 14, zpx=b + 0x16, ax=b + 0x1E)
d("LDX", i=0xA2, z=0xA6, a=0xAE, zpy=0xB6, ay=0xBE)
d("LDY", i=0xA0, z=0xA4, a=0xAC, zpx=0xB4, ax=0xBC)
d("STX", z=0x86, a=0x8E, zpy=0x96)
d("STY", z=0x84, a=0x8C, zpx=0x94)
d("CPX", i=0xE0, z=0xE4, a=0xEC)
d("CPY", i=0xC0, z=0xC4, a=0xCC)
d("BIT", z=0x24, a=0x2C)
d("JMP", a=0x4C, ind=0x6C)
d("JSR", a=0x20)
for m, c in dict(BPL=0x10, BMI=0x30, BVC=0x50, BVS=0x70, BCC=0x90, BCS=0xB0, BNE=0xD0, BEQ=0xF0).items():
    d(m, r=c)
for m, c in dict(
    PHP=8,
    PLP=0x28,
    PHA=0x48,
    PLA=0x68,
    DEY=0x88,
    TAY=0xA8,
    INY=0xC8,
    INX=0xE8,
    CLC=0x18,
    SEC=0x38,
    CLI=0x58,
    SEI=0x78,
    TYA=0x98,
    CLV=0xB8,
    CLD=0xD8,
    SED=0xF8,
    TXA=0x8A,
    TXS=0x9A,
    TAX=0xAA,
    TSX=0xBA,
    DEX=0xCA,
    NOP=0xEA,
    RTS=0x60,
    RTI=0x40,
    BRK=0,
).items():
    d(m, n=c)


def assemble(src):
    sym = {}

    def ev(e, pc, final):
        e = e.strip()
        f = lambda x: x
        if e[0] == "<":
            e = e[1:]
            f = lambda x: x & 255
        elif e[0] == ">":
            e = e[1:]
            f = lambda x: x >> 8 & 255
        e = re.sub(r"\$([0-9A-Fa-f]+)", r"0x\1", e)
        e = re.sub(r"%([01]+)", r"0b\1", e)
        e = re.sub(r"(?<![\w])\*(?![\w(])", str(pc), e) if e == "*" else e
        names = dict(sym)
        try:
            return f(eval(e, {"__builtins__": {}}, names))
        except NameError as x:
            if final:
                raise SystemExit(f"unbekannt: {e}")
            return None

    out = None
    far = set()
    INV = dict(BPL="BMI", BMI="BPL", BVC="BVS", BVS="BVC", BCC="BCS", BCS="BCC", BNE="BEQ", BEQ="BNE")
    n = 0
    final = 0
    while n < 12:
        n += 1
        grew = False
        pc = 0
        code = bytearray()
        org = None
        lst = []
        for ln, l in enumerate(src.split("\n"), 1):
            s = l.split(";")[0].rstrip()
            if not s.strip():
                lst.append("            " + l)
                continue
            m = re.match(r"^(\w+)\s*=\s*(.+)$", s)
            if m:
                sym[m[1]] = ev(m[2], pc, final)
                lst.append("            " + l)
                continue
            m = re.match(r"^(\w+)?\s*(.*)$", s)
            lab, rest = (m[1], m[2]) if s[0] != " " else (None, s.strip())
            if lab:
                sym[lab] = pc
            b = b""
            if rest:
                p = rest.split(None, 1)
                op = p[0].upper()
                arg = p[1].strip() if len(p) > 1 else ""
                if op == "ORG":
                    pc = org = ev(arg, pc, 1)
                elif op == "DB":
                    b = b"".join(
                        (
                            bytes(x.strip()[1:-1], "ascii")
                            if x.strip()[0] == '"'
                            else bytes([(ev(x, pc, final) or 0) & 255])
                        )
                        for x in arg.split(",")
                    )
                elif op == "DW":
                    b = b"".join(
                        ((ev(x, pc, final) or 0) & 65535).to_bytes(2, "little") for x in arg.split(",")
                    )
                elif op == "DS":
                    b = bytes(ev(arg, pc, 1))
                else:

                    def z(e):
                        v = ev(e, pc, final)
                        return v is not None and v < 256 and not e.strip().startswith("*")

                    if not arg or arg.upper() == "A":
                        md, e = "n", None
                    elif arg[0] == "#":
                        md, e = "i", arg[1:]
                    elif re.match(r"^\((.+),[xX]\)$", arg):
                        md, e = "zx", re.match(r"^\((.+),[xX]\)$", arg)[1]
                    elif re.match(r"^\((.+)\),[yY]$", arg):
                        md, e = "zy", re.match(r"^\((.+)\),[yY]$", arg)[1]
                    elif op == "JMP" and arg[0] == "(":
                        md, e = "ind", arg[1:-1]
                    elif arg[-2:].upper() == ",X":
                        e = arg[:-2]
                        md = "zpx" if z(e) and (op, "zpx") in OP else "ax"
                    elif arg[-2:].upper() == ",Y":
                        e = arg[:-2]
                        md = "zpy" if z(e) and (op, "zpy") in OP else "ay"
                    elif (op, "r") in OP:
                        md, e = "r", arg
                    else:
                        e = arg
                        md = "z" if z(e) and (op, "z") in OP else "a"
                    if (op, md) not in OP:
                        raise SystemExit(f"Zeile {ln}: {l}")
                    b = bytes([OP[op, md]])
                    if md != "n":
                        v = ev(e, pc, final) or 0
                        if md == "r":
                            if ln not in far and n > 2 and not -128 <= v - pc - 2 < 128:
                                far.add(ln)
                                grew = True  # too far: invert the branch + JMP
                            if ln in far:
                                b = bytes([OP[INV[op], "r"], 3, 0x4C]) + (v & 65535).to_bytes(2, "little")
                            else:
                                b += bytes([v - pc - 2 & 255])
                        elif md in ("a", "ax", "ay", "ind"):
                            b += (v & 65535).to_bytes(2, "little")
                        else:
                            if final and not 0 <= v < 256:
                                raise SystemExit(f"Zeile {ln}: Wert {v}")
                            b += bytes([v & 255])
            lst.append(f'{pc:04X} {b[:3].hex(" ").upper():8}  {l}')
            code += b
            pc += len(b)
        out = org, bytes(code), dict(sym), lst
        if final:
            break
        final = n > 3 and not grew
    return out


if __name__ == "__main__":
    o, c, sym, l = assemble(open(sys.argv[1]).read())
    open(sys.argv[2], "wb").write(c)
    if len(sys.argv) > 3:
        open(sys.argv[3], "w").write("\n".join(l) + "\n")
    print(f"{sys.argv[2]}: ${o:04X}-${o+len(c)-1:04X}, {len(c)} Bytes")
