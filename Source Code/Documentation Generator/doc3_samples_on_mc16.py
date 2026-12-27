# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 3. build_docs.py turns it into a PDF."""

from layout import *
import math

d = Doc(
    "3 Playing Samples on the MC16",
    "Playing Digital Samples on the ALF MC16",
    "How a square-wave music card of 1978 plays recorded sounds without any change to the hardware",
    3,
)
d.p(
    "The ALF MC16 generates square waves with adjustable pitch and loudness. It was never meant for recorded sound. Its circuit nevertheless contains three good digital-to-analog converters, and the processor can reach everything needed to use them directly. This document explains the circuit, the method, the timing and a property of the timer chip that had to be found by measurement."
)
d.h2("The circuit")
d.p(
    "Each card has three identical channels. The figure shows one of them, simplified from the schematic in the ALF manual (pages 11-3 and 11-4). The names in brackets are the positions on the board."
)
g = Svg(640, 392)
g.box(8, 60, 84, 250, ["Apple II bus", "D0–D7", "A0–A2", "device select", "R/W"], T0)
g.box(126, 56, 92, 58, ["2 × 74LS75", "data latch", "(C2, D2)"], T0)
g.arrow((92, 85), (124, 85))
g.text(108, 78, "D0–7", 10, "middle", SUB)
g.box(126, 250, 92, 58, ["74LS04, 74LS32", "address and", "write logic"], T0, size=11)
g.arrow((92, 279), (124, 279))
g.text(108, 272, "A0–2", 10, "middle", SUB)
g.box(262, 30, 112, 130, ["8253 timer (C1)", "channel 0, 1, 2", "ports 4–7"], T1)
g.box(262, 206, 112, 92, ["4 × F4723", "latches (A3–D3)", "ports 0–3"], T3)
g.arrow((218, 85), (260, 85))
g.arrow((240, 85), (240, 238), (260, 238))
g.text(244, 180, "data", 10, color=SUB)
g.arrow((218, 290), (260, 290))
g.text(239, 304, "enable", 10, "middle", SUB)
g.arrow((172, 250), (172, 142), (260, 142))
g.text(176, 200, "select", 10, color=SUB)
g.box(126, 4, 92, 38, ["crystal", "1.782 MHz, LS324"], T0, size=10.5)
g.arrow((218, 23), (232, 23), (232, 52), (260, 52))
g.text(236, 45, "CLK", 10, color=SUB)
g.box(430, 86, 92, 150, ["DAC-76", "(B4, C4, D4)", "", "sign (SB)", "B1–B7, E/D"], T2)
g.arrow((374, 70), (402, 70), (402, 116), (428, 116))
g.text(380, 63, "OUT", 11, weight=600)
g.text(384, 108, "sign", 10, "start", SUB)
g.arrow((374, 250), (402, 250), (402, 206), (428, 206))
g.text(379, 266, "8 bits", 11, weight=600)
g.text(379, 280, "magnitude", 10, color=SUB)
g.line([(374, 222), (388, 222), (388, 176), (318, 176), (318, 160)], SUB, 1, dash="3 3")
g.text(324, 190, "gate", 10, color=SUB)
g.raw(f'<polygon points="556,126 556,196 616,161" fill="{T7}" stroke="{LINE}"/>')
g.text(575, 158, "LM307", 10, "middle")
g.text(573, 171, "(A5)", 9.5, "middle", SUB)
g.arrow((522, 146), (554, 146))
g.arrow((522, 176), (554, 176))
g.text(534, 140, "I+", 10, "middle", SUB)
g.text(538, 190, "I–", 10, "middle", SUB)
g.text(560, 92, "from the 2 other", 10, "middle", SUB)
g.text(560, 104, "channels", 10, "middle", SUB)
g.line([(549, 109), (549, 145)], SUB, 1, dash="3 3")
# output network
g.line([(616, 161), (628, 161), (628, 262), (470, 262), (470, 286)], SUB)


def res(x, y, t, v=False):
    (g.rect(x - 5, y, 10, 26, "#fff", SUB, 0) if v else g.rect(x, y - 5, 30, 10, "#fff", SUB, 0))
    g.text(x + (10 if v else 15), y + (17 if v else -9), t, 10, "start" if v else "middle", SUB)


for y, n in ((286, "LEFT"), (340, "RIGHT")):
    if y == 340:
        g.line([(470, 286), (470, 340)], SUB)
    g.line([(470, y), (484, y)], SUB)
    g.line([(484, y - 9), (484, y + 9)], INK, 2)
    g.line([(489, y - 9), (489, y + 9)], INK, 2)
    g.text(487, y - 13, "6.8 µF", 10, "middle", SUB)
    g.line([(489, y), (506, y)], SUB)
    res(506, y, "2 k")
    g.line([(536, y), (580, y)], SUB)
    g.line([(556, y), (556, y + 8)], SUB)
    res(556, y + 8, "1 k", True)
    g.line([(549, y + 36), (563, y + 36)], SUB, 1.6)
    g.line([(556, y + 34), (556, y + 36)], SUB)
    g.raw(f'<circle cx="584" cy="{y}" r="4" fill="#fff" stroke="{INK}"/>')
    g.text(593, y + 4, n, 11, weight=600)
d.fig(
    g,
    "Signal path of one channel of the MC16. The currents of all three DACs add up in the LM307, so one card has one mono signal on both output connectors.",
)
d.ul(
    "The <b>8253</b> contains three counters. Each one divides the crystal frequency by a 16-bit divisor. Its output is connected to the <b>sign input</b> of the DAC and so switches the output voltage between plus and minus.",
    "The <b>DAC-76</b> is a “COMDAC” made for digital telephone systems. It turns 8 bits into a current along an exponential curve. ALF used it as a loudness control because the curve suits the ear.",
    "The card can only be written. The read input of the 8253 is tied to +5 V, so a program cannot look at the state of the counters.",
)
d.h2("The eight ports")
d.table(
    ["Port", "Address (slot 2)", "Function"],
    [
        ["0, 1, 2", "<code>$C0A0–$C0A2</code>", "loudness of channel 0, 1, 2 (magnitude)"],
        ["3", "<code>$C0A3</code>", "gates of counters 0 and 1; value 3 for normal operation"],
        ["4, 5, 6", "<code>$C0A4–$C0A6</code>", "divisor of channel 0, 1, 2; low byte first, then high byte"],
        ["7", "<code>$C0A7</code>", "control word of the 8253"],
    ],
    "Ports of the card. In general the address is $C080 + 16 × slot + port.",
    widths=[14, 28, 58],
)
d.p(
    "The relative output level for a loudness value v is 2<sup>⌊v/32⌋</sup> × (v mod 32 + 33) – 33, which gives 0 to 8,159."
)
d.h2("The idea: a timer that does not count")
d.p(
    "In normal use the timer oscillates and the loudness changes slowly. For samples the roles are reversed: <b>the timer output stands still, and the loudness changes 15,945 times per second</b>. The timer then only decides the sign."
)
d.p(
    "The 8253 makes this possible because of the way it starts. A control word sets the output to a defined level at once, but counting begins only when a divisor has been written. Without a divisor, the output remains where it is:"
)
d.table(
    ["Channel", "Output high (+)<br>mode 3, square wave", "Output low (–)<br>mode 0"],
    [
        ["0", "<code>$36</code>", "<code>$30</code>"],
        ["1", "<code>$76</code>", "<code>$70</code>"],
        ["2", "<code>$B6</code>", "<code>$B0</code>"],
    ],
    "Control words for port 7.",
    w="75%",
)
g = Svg(640, 372)


# left: square mode, right: sample mode
def wav(x0, title, mag, sign, out, smooth=None):
    W = 270
    n = len(mag)
    g.text(x0, 18, title, 12.5, weight=600)
    for lab, y, h, data, c in (
        ("loudness register", 44, 60, mag, C1),
        ("timer output = sign", 138, 40, sign, C2),
        ("voltage at the output", 212, 120, out, C7),
    ):
        g.text(x0, y - 8, lab, 11, color=SUB)
        mid = y + h if lab[0] != "v" else y + h / 2
        g.line([(x0, mid), (x0 + W, mid)], GRID, 1)
        pts = []
        for i, v in enumerate(data):
            Y = y + h - v * h if lab[0] != "v" else y + h / 2 - v * h / 2
            pts += [(x0 + i * W / n, Y), (x0 + (i + 1) * W / n, Y)]
        g.line(pts, c, 1.8)
        if lab[0] == "v" and smooth:
            g.line(
                [(x0 + (i + 0.5) * W / n, y + h / 2 - v * h / 2) for i, v in enumerate(smooth)],
                SUB,
                1,
                dash="3 3",
            )
    g.text(x0 + W / 2, 350, "time", 11, "middle", SUB)


N = 120
m1 = [0.95 * math.exp(-(i // 20) * 0.35) for i in range(N)]
s1 = [1 if (i // 6) % 2 == 0 else 0 for i in range(N)]
wav(20, "Normal use: square wave", m1, s1, [a * (2 * b - 1) for a, b in zip(m1, s1)])
N = 44
f = [
    math.sin(2 * math.pi * (i + 0.5) / 22) * 0.6 + 0.35 * math.sin(6 * math.pi * (i + 0.5) / 22 + 0.6)
    for i in range(N)
]
wav(350, "Sample playback: any waveform", [abs(v) for v in f], [1 if v >= 0 else 0 for v in f], f, f)
d.fig(
    g,
    "The same circuit in both uses. Left: the timer oscillates while the loudness fades slowly. Right: the program sets loudness and sign for every single value. (Principle; the loudness is drawn on a linear scale.)",
)
d.h2("From sample value to voltage")
d.p(
    "A sample byte contains everything the hardware needs. The complete byte is the loudness value. Bit 0 at the same time gives the sign, so neighbouring values are nearly equal in level but have opposite signs. The program performs five steps for each value:"
)
g = Svg(640, 176)
cy = [
    ("fetch value", 5, T0),
    ("copy", 2, T0),
    ("look up sign", 4, T0),
    ("write magnitude", 4, T3),
    ("write sign", 4, T2),
]
x = 20
sc = 31.6
for n, c, f_ in cy:
    g.box(round(x, 1), 54, round(c * sc, 1), 46, [n, f"{c} cycles"] if c > 2 else [n, f"{c}"], f_, size=11.5)
    x += c * sc
g.text(20, 40, "19 cycles = 18.6 µs for one DAC", 12, weight=600)
a = 20 + 15 * sc
b = 20 + 19 * sc
g.arrow((a, 102), (a, 126))
g.arrow((b, 102), (b, 126))
g.text(a, 142, "new magnitude", 11.5, "middle")
g.text(b, 142, "new sign", 11.5, "end")
g.line([(a, 152), (a, 158), (b, 158), (b, 152)])
g.text((a + b) / 2, 172, "3.9 µs", 11, "middle", SUB)
d.fig(
    g,
    "Work for one sample value. For two DACs this sequence runs twice in a row, so the second channel is 18.6 µs later, which is inaudible.",
)
d.p(
    "For about four microseconds after each change of sign the new magnitude still has the old sign. Signs change near the zero line, where the magnitude is small, so the error is short and weak. The DAC holds every value until the next one arrives. The output is therefore a staircase, and the card has no filter to smooth it. Image frequencies above 8 kHz remain and give the sound a slightly bright, rough character. An amplifier with a treble control can soften them."
)
d.h2("Samples and music at the same time")
d.p(
    "The processor must not miss a sample period, not even while it reads the next note. The playback program is therefore cut into <b>time slots of exactly 64 cycles</b>. Every slot sends one value to each of the two DACs and then performs one small, fixed step of the music. Longer tasks are spread over several slots. All branches of the program have the same length; unused time is filled with waiting instructions."
)
g = Svg(640, 184)
for i in range(4):
    x = 14 + 154 * i
    g.box(x, 34, 30, 46, "L", T3)
    g.box(x + 30, 34, 30, 46, "R", T3)
    g.box(
        x + 60,
        34,
        90,
        46,
        [["position and", "level"], ["add loudness,", "look up volume"], ["set time and", "position"], ["write volume", "to the voice"]][i],
        T2,
        size=10,
        bold=False,
    )
    g.text(x + 75, 24, f"slot {i+1}", 11, "middle", SUB)
g.arrow((14 + 462 + 111, 80), (14 + 462 + 111, 108))
g.box(436, 110, 190, 36, "loudness of a square-wave voice", T1, size=11.5, bold=False)
g.text(14, 132, "a new tone takes 13 slots (0.8 ms) in total", 11.5, color=SUB)
g.text(14, 172, "L, R: one sample value each, 19 cycles", 11.5, color=SUB)
d.fig(g, "Sample output and music share every time slot. Example: the last four slots of a new tone, its first volume.")
d.p(
    "Reading memory across a 256-byte boundary would take one extra cycle or need an address calculation. The program avoids both with two sets of pointers. While one set is in use, the other is prepared for the next 128 values. New samples can start only at such a change, every 8 ms. The same interval is the clock of the music (Document 2, section 5). When no sample plays on a track, its pointer leads to a page of silence, so the timing never varies."
)
d.h2("A pitfall in the 8253")
d.p(
    "The first test disk played samples correctly. When music was moved to the same cards as the samples, a recording of the real cards showed <b>detuned notes</b>, although the program wrote the right divisors. In the emulator everything was in tune."
)
d.p(
    "The recorded pitches were compared with the list of all register writes. Only notes were wrong where a control word had reached the same 8253 between the low and the high byte of a divisor. The control words were those for the sample sign, and they addressed a different counter of the chip. The measured frequencies fit the explanation that the low byte was replaced by the current count of the running counter."
)
g = Svg(640, 230)


def seq(y, title, items, ok):
    g.text(20, y, title, 12, weight=600)
    x = 20
    for t, w, c in items:
        g.box(x, y + 12, w, 38, t, c, size=11, bold=False)
        x += w + 6
    g.text(20, y + 72, ok, 11.5, color=SUB)


seq(
    24,
    "Version 2: wrong pitch",
    [
        ("divisor, low byte", 116, T1),
        ("sign, channel 0", 104, T2),
        ("sign, channel 0", 104, T2),
        ("sign, channel 0", 104, T2),
        ("divisor, high byte", 122, T1),
    ],
    "Control words of the sample channel fall between the two bytes. The low byte is lost.",
)
seq(
    134,
    "From version 3 on: right pitch",
    [
        ("sign, channel 0", 104, T2),
        ("sign, channel 0", 104, T2),
        (["low + high byte"], 122, T1),
        ("sign, channel 0", 104, T2),
        ("sign, channel 0", 104, T2),
    ],
    "Both bytes are collected first and then written 6 cycles apart in one slot.",
)
d.fig(g, "Order of the writes to one 8253 (time runs from left to right).")
d.note(
    "<b>Rule for own programs.</b> Between the low and the high byte of a divisor, no control word may be sent to the same 8253, not even for another counter."
)
d.h2("Several cards and stereo")
d.p(
    "One card is mono. With several cards each one is connected to its own side of the amplifier. The ALF manual (page 1-1) assigns the lowest slot to the left and the highest to the right. With three cards, the middle one goes to both sides."
)
d.table(
    ["Cards", "Sample channels", "Square-wave channels", "Stereo"],
    [["1", "1", "2", "mono"], ["2", "2", "4", "left, right"], ["3", "2", "7", "samples left and right, voices left, middle and right"]],
    "Typical division of the channels for a song with two sample tracks and seven voices.",
    widths=[14, 24, 30, 32],
)
d.h2("How the method was developed")
d.p("Every stage was calculated first, then simulated and only then taken to the real machine:")
g = Svg(640, 216)
S = [
    ("listening test", "model of the DAC curve,", "instruments at several rates"),
    ("cycle count", "program timing by hand,", "limits for 1 to 3 DACs"),
    ("emulator", "complete Apple IIe, log of", "every write to the cards"),
    ("real hardware", "test disk, recording of", "the amplifier output"),
]
for i, (a_, b_, c_) in enumerate(S):
    g.box(6 + 160 * i, 30, 146, 64, [a_, b_, c_], [T1, T1, T3, T2][i], size=11.5)
for i in range(3):
    g.arrow((152 + 160 * i, 62), (164 + 160 * i, 62))
g.box(
    326,
    150,
    290,
    44,
    ["comparison: recorded pitch and logged writes", "explains differences, leads to new rules"],
    T7,
    size=11.5,
)
g.arrow((560, 94), (560, 148))
g.arrow((326, 172), (240, 172), (240, 96))
g.text(232, 140, "corrected", 11, "end", SUB)
g.text(232, 153, "program", 11, "end", SUB)
d.fig(
    g,
    "Working method. The recordings of the real cards were essential, because the emulator did not know the behaviour described in section 6.",
)
d.p(
    "The emulator checks also confirm that the spacing of the sample values is exactly 64 cycles throughout, that every value sent to a DAC belongs to a sample or to silence, and that no divisor is interrupted by a control word."
)
d.note(
    "<b>State of testing (December 2026).</b> Sample playback was confirmed on real cards in an Apple IIe with the first test disk, and again in the channel test of the second. MP8.MC up to version 1.7, with the corrected handling of the 8253, has been confirmed on an Apple IIe with 128 KB and three cards. A test program that reads note lists sounded nearly the same there. The version described here, with two sample DACs and 15,945 Hz, runs as expected as MP8.MC 2.2 on an Apple IIe with 128 KB."
)
d.h2("Limits of the method")
d.ul(
    "The processor is fully occupied. No moving picture, no disk access and no keyboard input other than a stop key are possible during playback. MP8 shows a clock, whose digits are written in time slots that were free.",
    "The program needs a 6502 or 65C02 at 1 MHz. An accelerator must be switched off.",
    "Highest frequency 8 kHz. At most two samples at the same time.",
    "Samples start on a grid of 8 ms and always play at their recorded pitch. Other pitches need their own sample.",
)

d.p(
    "The program that generates the playback engine is <code>Source Code/MP8/sample_engine.py</code>. The emulator and the checks are in <code>Source Code/Tests/</code>."
)
