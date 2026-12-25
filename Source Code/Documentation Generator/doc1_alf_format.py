# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 1. build_docs.py turns it into a PDF."""

import os
from layout import *

d = Doc(
    "1 ALF Music File Format",
    "The ALF Music File Format",
    "Structure and playback model of the song files used by the ALF Music Cards MC1 and MC16",
    1,
)
d.p(
    "ALF Products of Denver sold two music cards for the Apple II: the MC16, built around an 8253 timer chip and three DAC-76 converters, and the later MC1 with three SN76489 sound chips. Songs for both are written in the ENTRY editor and stored in one common format. This document describes that format in enough detail to read, write and play such files on any computer."
)
d.p(
    "The main source is chapter 9 (“PERFORM”) of the ALF manual of 1983. It defines all commands. Everything the manual leaves open was found by examining 1,004 different songs and the original player software. Statements that come from this examination are marked as observed."
)
d.h2("Where songs are stored")
d.table(
    ["Medium", "Name", "File type", "Content"],
    [
        ["DOS 3.3 disk", "<code>M:NAME</code>", "I (Integer BASIC)", "2-byte length, then the song data"],
        [
            "ProDOS disk",
            "<code>NAME</code>",
            "INT (<code>$FA</code>)",
            "song data only; the length is in the directory",
        ],
        ["PC", "<code>NAME.alf</code>", "–", "song data only (naming used by this project)"],
    ],
    "Containers for the same song data.",
    widths=[18, 20, 22, 40],
)
d.p(
    "The Integer BASIC file type is a trick. It lets the ALF programs use the DOS commands LOAD and SAVE, but the content is no BASIC program. All numbers of two bytes are stored low byte first, and all addresses inside a song count from the first byte of the song data."
)
d.h2("Overall structure")
g = Svg(640, 150)
x = 6
for w, l, c in (
    (56, ["1 byte", "number of", "parts n"], T1),
    (74, ["2 × n bytes", "part", "addresses"], T1),
    (110, ["optional", "subroutines", ""], T3),
    (74, ["part 0", "ends with", "STOP"], T2),
    (40, ["…"], T2),
    (80, ["part n–1", "ends with", "END"], T2),
    (68, ["1 byte", "initial", "speed"], T7),
    (126, ["160 bytes", "title, 4 lines", "of 40 characters"], T7),
):
    g.box(x, 34, w, 66, [t for t in l if t], c)
    x += w
g.arrow((99, 34), (99, 18), (283, 18), (283, 31))
g.arrow((99, 34), (99, 18), (397, 18), (397, 31))
g.text(112, 12, "address of the first command of each part", 11, color=SUB)
g.line([(6, 112), (6, 118), (440, 118), (440, 112)])
g.text(223, 134, "3-byte commands and address tables", 11, "middle", SUB)
g.line([(440, 112), (440, 118), (634, 118), (634, 112)])
g.text(537, 134, "last 161 bytes of the file", 11, "middle", SUB)
d.fig(g, "Layout of a song. A part is a list of commands for one channel. All parts run at the same time.")
d.p(
    "A song has 1 to 9 parts because three MC16 cards, or one MC1, offer nine channels. In the examined collection the median song has a size of 2.7 KB, the largest one 25 KB. The title uses Apple II screen characters, normally ASCII capitals with bit 7 set, padded with spaces (<code>$A0</code>). Some titles use inverse or flashing characters."
)
d.h2("Commands")
d.p(
    "Every command has exactly three bytes: a command number and a parameter of two bytes. The parameter is either one 16-bit number or two separate bytes."
)
d.h3("Notes and rests")
d.p(
    "Command numbers 0 to 191 are notes, and the number itself is the pitch in quarter tones. Pitch 0 is the A at 27.5 Hz, and 24 steps make one octave. The parameter gives the duration in time periods."
)
d.p(
    "<b>Frequency</b> = 27.5 Hz × 2<sup>pitch / 24</sup>. For whole semitones, <b>MIDI key</b> = 21 + pitch / 2."
)
d.table(
    ["Command", "Hex", "Parameter", "Effect"],
    [
        ["note", "<code>00–BF</code>", "duration", "set the pitch, start the envelope, wait"],
        ["REST", "<code>C0</code>", "duration", "start the release phase, wait"],
    ],
    None,
    widths=[16, 14, 22, 48],
)
d.h3("Settings")
d.table(
    ["Command", "Hex", "Parameter", "Effect"],
    [
        [
            "GAP",
            "<code>C1</code>",
            "time periods",
            "release starts this long before the end of a note; 65535 = never",
        ],
        [
            "TRANSPOSE",
            "<code>C2</code>",
            "offset, mask",
            "every pitch is ANDed with the mask, then the signed offset is added; editor songs use mask 254",
        ],
        ["ATTACK", "<code>C3</code>", "rate", "loudness increase per time period"],
        ["DECAY", "<code>C4</code>", "rate", "loudness decrease per time period after the peak"],
        ["VOLUME", "<code>C5</code>", "level", "peak loudness of the following notes"],
        ["SUSTAIN", "<code>C6</code>", "level", "loudness that is held after the decay"],
        ["RELEASE", "<code>C7</code>", "rate", "loudness decrease per time period during the release"],
        ["TEMPO", "<code>CC</code>", "value", "older MC16 tempo control, see section 5"],
        ["FUZZ", "<code>CD 00</code>", "<code>00</code> or <code>60</code>", "noise off or on (MC1 only)"],
        ["RATE", "<code>CD 01</code>", "rate", "new playback speed for all parts"],
    ],
    None,
    widths=[16, 14, 20, 50],
)
d.h3("Control flow")
d.table(
    ["Command", "Hex", "Parameter", "Effect"],
    [
        ["CHANNEL", "<code>C8</code>", "port, stereo", "first command of each part, see section 6"],
        ["CALL", "<code>C9</code>", "address", "run a subroutine"],
        ["RETURN", "<code>CA</code>", "same address", "end of the subroutine"],
        ["STOP", "<code>CB</code>", "0", "end of this part; the others continue"],
        ["END", "<code>FF</code>", "0", "end of the song; closes the last part"],
    ],
    None,
    widths=[16, 14, 20, 50],
)
d.h3("Commands for the editor")
d.p(
    "The player ignores the numbers <code>$CE</code> to <code>$FD</code>. ENTRY uses three of them to show the score correctly (observed): <code>$FB</code> QUARTER is the length of a quarter note in time periods, usually 240. <code>$FC</code> KEY is the key signature, and <code>$FD</code> TIME the time signature, with the count in the first byte and the note value in the second. A converter should read QUARTER and TIME because they give the beat, which the notes alone do not show. <code>$FE</code> fills the space in front of subroutines and ends the song if the player ever reaches it."
)
d.h2("Envelopes")
d.p(
    "The cards have no envelope hardware. The player calculates the loudness of every part anew in every time period, several hundred times a second. It keeps three values per part:"
)
d.ul(
    "<b>current loudness</b>, 0 to 65535: the MC16 receives the upper 8 bits, the MC1 the upper 4 bits;",
    "<b>desired loudness</b>: the level the current loudness moves towards;",
    "<b>current sustain</b>: the next desired loudness once the first one has been reached.",
)
# envelope sim
A, D_, V, S_, R = 900, 260, 55000, 30000, 700
T, GAP = 300, 70
cur = 0
des = V
cs = S_
dec = D_
pts = []
for t in range(T + 40):
    if t == T - GAP:
        des = 0
        cs = 0
        dec = R
    if t == T:
        break
    if cur == des:
        des = cs
    elif cur < des:
        cur = min(des, cur + A)
        des = cs if cur == des else des
    else:
        cur = max(des, cur - dec)
        des = cs if cur == des else des
    pts.append((t, cur))
g = Svg(640, 250)
p = Plot(g, 60, 28, 560, 165, 0, 300, 0, 65535)
p.axes(
    [0, 60, 120, 180, 240, 300],
    [0, 30000, 55000],
    "time periods since the start of the note",
    "current loudness",
    yf=lambda v: f"{v:,}",
)
p.curve(pts, C1, 2.5)
g.line([(p.X(230), 28), (p.X(230), 193)], LINE, 1, dash="4 3")
g.text(p.X(28), p.Y(59000), "VOLUME", 11, "start", SUB)
g.text(p.X(27), p.Y(14000), "ATTACK rate", 11.5, "start")
g.text(p.X(118), p.Y(47500), "DECAY rate", 11.5)
g.text(p.X(184), p.Y(34000), "SUSTAIN", 11.5, "middle")
g.text(p.X(252), p.Y(24000), "RELEASE rate", 11.5)
g.line([(p.X(230), 40), (p.X(300), 40)], LINE, 1)
g.text(p.X(265), 36, "GAP", 11.5, "middle")
d.fig(
    g,
    "Envelope of one note, calculated with the rules above (ATTACK 900, DECAY 260, VOLUME 55000, SUSTAIN 30000, RELEASE 700, GAP 70).",
)
d.p(
    "A note copies VOLUME, SUSTAIN and DECAY into the working values. A rest, or the moment when the remaining time equals GAP, sets the desired loudness and the sustain to 0 and uses RELEASE as the rate. The loudness never jumps to 0 at a new note. It continues from its present value, which is why repeated notes without a gap run together."
)
d.h2("Time and tempo")
d.p(
    "All durations count time periods. The length of a period follows from the initial speed near the end of the file:"
)
d.p("<b>periods per second</b> ≈ 92,773 / speed&emsp;and&emsp;<b>rate</b> = speed – 11 × number of parts")
d.p(
    "With the common speed of 190 there are about 488 periods per second, so a quarter note of 240 periods lasts 0.49 s. The rate is the number of steps in a delay loop. The term 11 × parts allows for the average calculation time of the parts. The formula therefore holds only on average: when many notes start together, the original player needs longer and the music slows down slightly. A converter that needs exact times has to count the processor cycles of the player."
)
d.p(
    "A speed of 0 marks songs for the “timing mode” of the MC16 (observed). There the card itself measures the time, and one period lasts TEMPO / 1,782,000 seconds. Many songs with speed 0 contain no TEMPO command; for these the delay loop behaves as if the speed were 256."
)
g = Svg(640, 312)
g.box(20, 20, 170, 40, ["wait until the period", "is over"], T0, bold=False)
g.box(20, 92, 170, 52, ["for every part:", "move current loudness", "towards desired"], T1)
g.box(20, 176, 170, 40, ["send loudness", "to the card"], T1)
g.arrow((105, 60), (105, 90))
g.arrow((105, 144), (105, 174))
g.arrow((105, 216), (105, 250), (262, 250))
g.diamond(330, 250, 136, 60, ["remaining", "time = GAP?"])
g.arrow((330, 220), (330, 196))
g.box(262, 158, 136, 38, ["start release"], T3)
g.text(338, 212, "yes", 11, color=SUB)
g.arrow((398, 177), (470, 177), (470, 226))
g.arrow((398, 250), (406, 250))
g.text(402, 243, "no", 11, "middle", SUB)
g.diamond(470, 250, 128, 48, ["time used up?"])
g.arrow((534, 250), (566, 250), (566, 196))
g.text(548, 243, "yes", 11, "middle", SUB)
g.box(502, 130, 128, 66, ["read commands", "until a note or", "rest sets a time"], T2)
g.arrow((566, 130), (566, 40), (192, 40))
g.text(380, 33, "next period", 11, "middle", SUB)
g.arrow((470, 274), (470, 300), (8, 300), (8, 40), (18, 40))
g.text(150, 294, "no: remaining time – 1, next period", 11, "middle", SUB)
d.fig(
    g, "What the original player does in each time period (simplified from the flowchart in the ALF manual)."
)
d.h2("Channels and stereo")
d.p(
    "Each part begins with CHANNEL. Its second byte addresses the hardware: 16 × slot plus the channel. The third byte describes the stereo position independently of the slot: the lower half is for the MC1 or three MC16, the upper half for two MC16. Each half contains position × 4 + channel, where position 0 is left, 1 middle and 2 right for three positions."
)
d.p(
    "ENTRY and PLAY calculate the second byte again from the third one before playback, according to the slots in use. With two MC16, position 0 selects the first card and position 1 the second. For the MC16 the manual contradicts itself about the second byte. The text says 16 × slot + 4 × channel, but the configuration routine printed two pages earlier produces 16 × card slot + channel, which matches the port numbers of the card. New programs should use the third byte and calculate the port themselves."
)
d.h2("Subroutines")
d.p(
    "Repeated passages are stored once and called with CALL. The player keeps the return address inside the song, in reserved bytes directly in front of the subroutine. Every part has its own pair of bytes there, so several parts can run the same subroutine at once."
)
g = Svg(640, 104)
x = 20
for w, l, c in (
    (90, ["filler", "FE …"], T0),
    (80, ["part 0", "FE FE"], T3),
    (80, ["part 1", "FE FE"], T3),
    (60, ["…"], T3),
    (90, ["command", "3 bytes"], T2),
    (70, ["…"], T2),
    (120, ["RETURN", "address"], T2),
):
    g.box(x, 40, w, 44, l, c)
    x += w
g.arrow((110, 16), (110, 38))
g.text(118, 24, "CALL and RETURN point here, not to the first command", 11.5, color=SUB)
d.fig(
    g,
    "Subroutine for a song with several parts. Filler and reserved bytes together must be a multiple of three bytes, with at least one filler byte.",
)
d.p(
    "Subroutines may call others. A subroutine that calls itself makes the song repeat forever. ENTRY allows 100 of them, numbered 0 to 99. About three quarters of the examined songs use subroutines."
)
d.h2("Pitch on the two cards")
d.table(
    ["", "MC16", "MC1"],
    [
        ["sound chip", "8253 timer, one per 3 channels", "3 × SN76489"],
        [
            "clock",
            "1,782,000 Hz from a crystal on the card",
            "taken from the Apple II (1,020,484 Hz ÷ 16 as reference)",
        ],
        ["divisor", "1,782,000 / frequency, 16 bits", "63,780 / frequency, 10 bits"],
        ["lowest pitch", "0 (27.5 Hz)", "30 (65.4 Hz); lower notes are raised by octaves"],
        ["loudness steps", "256, exponential converter", "16, 2 dB each"],
        ["noise", "no", "yes, brightness set by channel 2"],
    ],
    "Differences that matter for playback.",
    widths=[18, 41, 41],
)
d.h2("Complete example")
d.p(
    "This song was written for this document. Part 0 plays the first two bars of “Ode to Joy” twice with a subroutine, and part 1 adds a bass. It has 295 bytes and plays for 8.4 seconds. The repository contains it as <code>Binaries/Examples/ode example.alf</code>."
)
b = open(
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "..", "Binaries", "Examples", "ode example.alf"
    ),
    "rb",
).read()
col = [None] * len(b)


def m(a, e, c):
    for i in range(a, e):
        col[i] = c


m(0, 5, T1)
m(5, 0x26, T3)
m(0x26, 0x53, T2)
m(0x53, 0x86, "#fbdcc9")
m(0x86, len(b), T7)
rows = ""
for o in range(0, 0xB8, 16):
    rows += (
        f"{o:04X}&nbsp; "
        + "".join(
            f'<span style="background:{col[i]}">{b[i]:02X}{"&nbsp;" if i+1<min(o+16,0xb8) and col[i+1]==col[i] else ""}</span>'
            + ("" if i + 1 < o + 16 and i + 1 < len(b) and col[i + 1] == col[i] else "&nbsp;")
            for i in range(o, min(o + 16, 0xB8))
        )
        + "<br>"
    )
d.add(f'<div class="hex">{rows}…&nbsp;&nbsp;&nbsp;&nbsp; title filled with A0 up to 0126</div>')
sw = lambda c, t: f'<span style="background:{c};padding:.6mm 2mm;margin-right:3mm">{t}</span>'
d.add(
    '<p style="font-size:9.5pt">'
    + sw(T1, "count, addresses")
    + sw(T3, "subroutine")
    + sw(T2, "part 0")
    + sw("#fbdcc9", "part 1")
    + sw(T7, "speed, title")
    + "</p>"
)
d.table(
    ["Address", "Bytes", "Meaning"],
    [
        ["0000", "02", "two parts"],
        ["0001", "26 00 53 00", "part 0 starts at $0026, part 1 at $0053"],
        ["0005", "FE FE", "filler, so that 2 + 4 bytes are a multiple of three"],
        ["0007", "FE FE FE FE", "return addresses of part 0 and part 1; this is the subroutine address"],
        ["000B", "56 F0 00", "note 86: 330 Hz (E4), 240 periods"],
        ["0026", "C8 20 00", "CHANNEL: slot 2, channel 0; stereo left"],
        ["002F", "FB F0 00", "QUARTER = 240"],
        ["0035", "C2 00 FE", "TRANSPOSE 0, mask 254"],
        ["003E", "C5 D8 D6", "VOLUME = 55000"],
        ["0047", "C9 07 00", "CALL subroutine $0007"],
        ["0050", "CB 00 00", "STOP: part 0 is finished"],
        ["0074", "36 C0 03", "note 54: 131 Hz (C3), 960 periods"],
        ["0083", "FF 00 00", "END of the song"],
        ["0086", "BE", "initial speed 190"],
        ["0087", "CF C4 C5 …", "title: “ODE TO JOY (EXCERPT)”"],
    ],
    "Selected entries of the example.",
    widths=[12, 24, 64],
    mono=(0, 1),
)
d.h2("Notes for writers of tools")
d.ul(
    "Find the title and the speed from the END command, not from the file size. In 21 of the 1,004 songs other bytes follow the title or the end is cut short.",
    "Some copies of songs have lost their END command. The three zero bytes in front of the 161 final bytes then show where it was.",
    "Calculate pitch as (number AND mask) + offset with 8-bit wrap-around. On the MC1, noise pitches above 191 are reached only this way.",
    "Limit the number of commands that take no time. A damaged file can otherwise lock up a player.",
    "The original PLAY program loads at most 28 KB (limit used by the converters of this project).",
)
d.h2("How the description was checked")
d.p(
    "A Python model of the player was built from the manual and then compared with the machine code of the original ProDOS player, instruction by instruction. For 30 songs the calculated running time differed from the original code by 39 ms at most, typically by less than 10 ms. A hardware recording of “Toccata” on an MC1 agreed with the calculated tempo to 0.006 %."
)
