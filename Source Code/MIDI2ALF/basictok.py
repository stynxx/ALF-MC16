# (2026) VMM - Vintage Micro Music
"""Turn Applesoft BASIC text into a tokenised program (load address $0801). Used by diskette.py;
see Document 5 ("5 Converters and Tools.pdf"), section 10."""

import re

TOK = "END FOR NEXT DATA INPUT DEL DIM READ GR TEXT PR# IN# CALL PLOT HLIN VLIN HGR2 HGR HCOLOR= HPLOT DRAW XDRAW HTAB HOME ROT= SCALE= SHLOAD TRACE NOTRACE NORMAL INVERSE FLASH COLOR= POP VTAB HIMEM: LOMEM: ONERR RESUME RECALL STORE SPEED= LET GOTO RUN IF RESTORE & GOSUB RETURN REM STOP ON WAIT LOAD SAVE DEF POKE PRINT CONT LIST CLEAR GET NEW TAB( TO FN SPC( THEN AT NOT STEP + - * / ^ AND OR > = < SGN INT ABS USR FRE SCRN( PDL POS SQR RND LOG EXP COS SIN TAN ATN PEEK LEN STR$ VAL ASC CHR$ LEFT$ RIGHT$ MID$".split()


def line(s):
    out = bytearray()
    i = 0
    data = False
    while i < len(s):
        c = s[i]
        if c == '"':
            j = s.find('"', i + 1)
            j = len(s) if j < 0 else j + 1
            out += s[i:j].encode()
            i = j
            continue
        if data:
            if c == ":":
                data = False
            if c != " " or 1:
                out += c.encode() if c != " " else b""
            i += 1
            continue
        if c == " ":
            i += 1
            continue
        for k, t in enumerate(TOK):
            # spaces inside keywords do not occur here
            if s.startswith(t, i):
                if t == "AT" and s[i : i + 3] in ("ATN",):
                    continue
                if t == "TO" and False:
                    continue
                out.append(0x80 + k)
                i += len(t)
                if t == "REM":
                    out += s[i:].encode()
                    return bytes(out)
                if t == "DATA":
                    data = True
                break
        else:
            out += c.encode()
            i += 1
    return bytes(out)


def tokenize(src, start=0x801, keep_rem=True):
    a = start
    res = b""
    for l in src.strip().split("\n"):
        m = re.match(r"\s*(\d+)\s*(.*)$", l)
        b = line(m[2])
        assert len(b) < 250, (m[1], len(b))
        n = a + 4 + len(b) + 1
        res += n.to_bytes(2, "little") + int(m[1]).to_bytes(2, "little") + b + b"\0"
        a = n
    return res + b"\0\0"
