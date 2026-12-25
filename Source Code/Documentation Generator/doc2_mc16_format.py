# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 2. build_docs.py turns it into a PDF."""

from layout import *
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "PC Tools"))
import mc16werkzeug as mw

d = Doc(
    "2 MC16 Song and Sample Format",
    "The MC16 Song and Sample Format",
    "File formats MC16SONG3 to MC16SONG6 for music with digital samples and square-wave voices, and the reasons for its sample rate",
    2,
)
d.p(
    "The original ALF format knows only square waves with calculated envelopes. The format described here adds drums and other recorded sounds. It was designed for the ALF MC16 in an Apple II+ or IIe and is played by MP8, the Music Player 8 (Document 4). MC16SONG3 is for computers with 48 or 64 KB, MC16SONG4 for 128 KB. Both differ only in the few points named in section 4. MC16SONG5 and 6 are the same songs, compressed together with their samples. How the card is made to play samples at all is summarised here and explained in detail in Document 3."
)
d.h2("Design goals")
d.ul(
    "<b>One song for one, two or three cards.</b> The file names voices and sides, not slots or channels. The player assigns the hardware when it loads the song.",
    "<b>Samples are separate files,</b> or packed together with the song. Separate files allow several songs to share one bass drum, and a sample can be exchanged without touching the song. The compressed form needs less space on the disk and loads faster.",
    "<b>Readable header.</b> Title, stereo positions and sample names are plain text.",
    "<b>No calculation during playback.</b> All time positions, divisors and volumes are finished numbers, because the processor is busy with sample output.",
    "<b>Repeats cost nothing.</b> Equal sections are stored once, like the patterns of an Amiga MOD file.",
)
d.h2("Files on the disk")
g = Svg(640, 170)
g.box(20, 55, 200, 60, ["SONG PETER PIPER", "voices, volumes, sample starts"], T2)
for i, (n, l) in enumerate(
    (("SAMPLE BASSDRUM", "0.16 s"), ("SAMPLE SNARE", "0.17 s"), ("SAMPLE HIHAT", "0.05 s"))
):
    g.box(360, 12 + 52 * i, 200, 40, [n, l], T3)
    g.arrow((220, 85), (290, 85), (290, 32 + 52 * i), (357, 32 + 52 * i))
g.text(228, 78, "refers by", 11, color=SUB)
g.text(228, 102, "name", 11, color=SUB)
d.fig(g, "A song refers to its samples by name. All files must be on the same disk. A compressed song contains its samples and needs no other file.")
d.p(
    "Both kinds are DOS 3.3 files of type B with load address <code>$2000</code> in the DOS header. The player ignores the address. File names begin with <code>SONG</code>, <code>SONG48</code>, <code>SONG128</code> or <code>SAMPLE</code> and a space. The three song names stand for versions of a song made for 64, 48 and 128 KB (Document 4, section 2). Numbers of two bytes are stored low byte first."
)
d.h2("Sample files")
d.table(
    ["Offset", "Length", "Content"],
    [
        ["0", "4", "DOS header: load address, length"],
        ["4", "8", "the text <code>MC16SMP1</code>"],
        ["12", "1", "74 = processor cycles per sample value"],
        ["13", "1", "0"],
        ["14", "2", "number of sample values n"],
        ["16", "n", "sample values, one byte each"],
    ],
    "Structure of a sample file.",
    num=(0, 1),
    widths=[12, 12, 76],
)
d.p(
    "A sample value is written to the card without conversion, so its bits follow the hardware. <b>Bit 0 is the sign</b>: even values are positive, odd values negative. The complete byte v is also the <b>magnitude</b> on the exponential curve of the DAC-76:"
)
d.p("magnitude = 2<sup>⌊v/32⌋</sup> × (v mod 32 + 33) – 33&emsp;(0 to 8159)")
g = Svg(640, 262)
p = Plot(g, 60, 28, 560, 175, 0, 255, -8159, 8159)
p.axes(
    [0, 64, 128, 192, 255],
    [-8159, -4000, 0, 4000, 8159],
    "sample value v",
    "level",
    yf=lambda v: f"{v:,}".replace("-", "–"),
)
p.curve([(v, mw.PEGEL[v]) for v in range(0, 256, 2)], C1)
p.curve([(v, -mw.PEGEL[v]) for v in range(1, 256, 2)], C2)
g.text(p.X(196), p.Y(4700), "even: positive", 11.5, "end")
g.text(p.X(196), p.Y(-5300), "odd: negative", 11.5, "end")
d.fig(
    g,
    "Meaning of the sample values. The steps are fine near silence and coarse at high levels, as with µ-law telephone coding. The curve consists of eight straight segments per sign.",
)
d.p(
    "The byte thus offers 128 magnitudes for each sign. The largest level is 8,159 times the smallest, a range of 78 dB, far more than linear 8-bit samples have. Silence is the value 0."
)
d.h2("Song files")
d.p("A song file has five areas: the text header, a small binary header, the page order, the event data and an optional description.")
g = Svg(640, 120)
x = 6
for w, l, c in (
    (52, ["DOS", "4 bytes"], T0),
    (112, ["text header", "up to 248 bytes"], T1),
    (70, ["m, length", "1 + 2 bytes"], T1),
    (84, ["page order", "256 bytes"], T7),
    (112, ["m code pages", "m × 256 bytes"], T2),
    (116, ["m value pages", "≤ m × 256 bytes"], T3),
    (82, ["description", "160 bytes"], T1),
):
    g.box(x, 20, w, 56, l, c)
    x += w
g.line([(324, 84), (324, 90), (552, 90), (552, 84)])
g.text(438, 108, "event data", 11.5, "middle", SUB)
d.fig(g, "Areas of a song file. The length counts the page order and the event data.")
d.h3("Text header")
d.p("Header of the example “ode to joy.mid” after the conversion with a description:")
d.pre("""MC16SONG3
BEDARF=64
TITEL=ODE TO JOY
TAKTE=74
STEREO=MRMLL
SPUREN=MLR
SAMPLE=BASSDRUM
SAMPLE=SNARE
SAMPLE=HIHAT
SAMPLE=TOM 1
SAMPLE=TOM 2
SAMPLE=TOM 3
SAMPLE=TOM 4
SAMPLE=BECKEN
ZEIT=1:00,1,41
INFO=4
DATEN""")
d.table(
    ["Line", "Meaning"],
    [
        ["<code>MC16SONG3</code> …<br><code>MC16SONG6</code>", "format name and version, always the first line; 5 and 6 are the compressed forms of 3 and 4"],
        ["<code>BEDARF=</code>", "memory in KB that the computer needs: 48, 64 or 128"],
        ["<code>TITEL=</code>", "title"],
        ["<code>TAKTE=74</code>", "processor cycles per sample value; MP8 supports only 74"],
        [
            "<code>STEREO=</code>",
            "one letter per square-wave voice, up to 9: L left, M middle, R right (most important voice first)",
        ],
        ["<code>SPUREN=</code>", "one letter per sample track, up to 3 (most important first)"],
        ["<code>EINZELKARTE</code>", "optional: always play on one card, then repeat on the next card"],
        ["<code>SAMPLE=</code>", "name of a sample file, up to 16 lines; the lines are numbered from 0"],
        [
            "<code>ZEIT=m:ss,n,hh</code>",
            "for the clock: length of the song; n: one time for every step (1) or every second step (2) of the page order, 0 for no clock; hh: last step of the page order, hexadecimal",
        ],
        ["<code>INFO=4</code>", "a description of four lines follows the event data"],
        ["<code>DATEN</code>", "end of the header"],
    ],
    "Header lines. <code>BEDARF</code>, <code>ZEIT</code> and <code>INFO</code> are optional. The keywords are German: Bedarf = requirement, Titel = title, Takte = cycles, Spuren = tracks, Einzelkarte = single card, Zeit = time, Daten = data.",
    widths=[24, 76],
)
d.p(
    "Lines end with a carriage return (<code>$0D</code>) and use plain ASCII. The order of voices and tracks matters when a computer has fewer cards than the song can use: the most important ones then get the channels."
)
d.p(
    "Players from before MP8 skip the optional lines. They play the same songs, only without clock and description."
)
d.h3("Event data")
d.p(
    "Every event consists of a <b>code</b> and a <b>value</b>. Codes and values are stored in separate areas, m pages each, so one 8-bit index reads both. The pages are played in the sequence given by the page order, which has room for 256 entries. The first page has number 0."
)
d.p(
    "<b>Times for the clock.</b> The bytes behind the last used entry of the page order hold the number of seconds from one step to the next, 0 to 15, two values per byte with the first one in the upper half. The player adds them up and does not have to measure anything. The converter leaves the clock out if the free entries are not sufficient."
)
d.p(
    "<b>Description.</b> Four lines of 40 characters in Apple screen code: capital letters, digits and punctuation with the highest bit set."
)
d.p(
    "<b>MC16SONG4.</b> The number of pages m is even, because the player divides the pages between main and auxiliary memory. All value pages are complete. These songs can be longer than 64 KB, so the length in the DOS header holds only the lower 16 bits, and programs must calculate it from m: 256 + 512 × m bytes from the page order on."
)
d.h3("Compressed songs: MC16SONG5 and MC16SONG6")
d.p(
    "These formats hold a song of the kind 3 or 4 together with its samples in one compressed file. The header stays readable and is the same except for the first line. Behind it follow without gaps:"
)
d.ul(
    "the song data in compressed form, in the order in which the player stores them. MC16SONG5: page order, codes, values. MC16SONG6: page order, codes for main memory, codes for auxiliary memory, values for main memory, values for auxiliary memory; every one of these five blocks is compressed on its own;",
    "the 160 bytes of the description, not compressed, if the header contains <code>INFO=4</code>;",
    "for every <code>SAMPLE</code> line, in the same order, two bytes with the length of the uncompressed sample (low byte first) and its compressed values.",
    ol=True,
)
d.table(
    ["Control byte", "Followed by", "Meaning"],
    [
        ["<code>00</code>–<code>7F</code>: n", "n + 1 bytes", "take over these bytes unchanged"],
        ["<code>80</code>–<code>FF</code>: 80 + n", "distance, two bytes, low byte first", "copy n + 3 bytes that were already unpacked; the distance is negative, <code>FFFF</code> means the byte directly before"],
    ],
    None,
    widths=[24, 30, 46],
)
d.p(
    "A block ends when all its bytes are there; there is no end mark. Source and target of a copy may overlap, so a run of equal bytes is a copy with the distance –1. The player needs no additional memory, because it reads the part to copy from the place where it has just stored it."
)
d.table(
    ["Code", "Value", "Event", "Time slots"],
    [
        ["<code>00</code>", "n", "wait n sample periods; 0 means 256", "6 + n"],
        ["<code>01</code>", "–", "end of the song", "–"],
        ["<code>02</code>", "–", "continue with the next page of the page order", "17"],
        ["<code>03</code>", "–", "start of a section, only at the start of a page", "7"],
        ["<code>10 12 14</code>", "number", "start a sample on track 1, 2 or 3", "12 or more"],
        [
            "<code>40</code>, then <code>90</code> + voice",
            "low byte, high byte",
            "new divisor for a voice (1,782,000 / frequency)",
            "16",
        ],
        ["<code>80</code> + voice", "0–255", "volume of a voice", "3"],
    ],
    "Events. Voices count from 0. One time slot is one sample period of 74 cycles.",
    widths=[24, 18, 42, 16],
)
d.p(
    "Even reading an event takes time, and the song must allow for it. Table 3 lists the regular costs. Moving to a new page adds 11 slots, and so does the pointer change after every 128 sample values. The converter simulates these rules slot by slot and shortens the waits accordingly. This keeps the music in time without a clock in the computer."
)
d.p(
    "The two halves of a divisor use two consecutive events that must lie in the same page. The player collects both bytes first and then sends them together (the reason is in Document 3, section 6)."
)
d.h3("Sections and repeats")
g = Svg(640, 170)
g.text(20, 22, "page order", 12, weight=600)
for i, (n, c) in enumerate((("A", T1), ("A", T1), ("B", T2), ("A", T1), ("C", T3), ("B", T2), ("A", T1))):
    g.box(20 + 84 * i, 32, 76, 34, "section " + n, c, bold=False)
g.text(20, 112, "stored once", 12, weight=600)
for i, (n, c) in enumerate((("A", T1), ("B", T2), ("C", T3))):
    g.box(120 + 150 * i, 96, 130, 42, ["section " + n, "1 or more pages"], c)
g.arrow((142, 68), (180, 94))
g.arrow((226, 68), (330, 94))
g.arrow((394, 68), (480, 94))
d.fig(g, "Equal sections share the same pages, like patterns in a MOD file.")
d.p(
    "A section begins with the event <code>03</code> and then sets pitch and volume of all sounding voices again. It therefore sounds right regardless of what was played before. The player also assigns the channels anew at each section start, for the same reason. The test song “Sternenflug” plays 40 sections in 77 seconds and stores only 20."
)
d.h3("Small example")
t = "TITEL MINIMAL\nSTEREO LR\nSPUREN M\nSAMPLE BASSDRUM\n0.0 TON 1 440Hz\n0.0 LAUT 1 180\n0.0 TON 2 220Hz\n0.0 LAUT 2 150\n0.0 SPIELE 1 BASSDRUM\n0.5 LAUT 1 0\n0.5 SPIELE 1 BASSDRUM\n1.0 ENDE\n"
f = mw.text_song(t)
s = mw.song_lesen(f)
A = list(mw.ablauf(s))[:10]
d.p(f"Two voices and a bass drum, one second long, give a file of {len(f)} bytes. Its first events are:")
ex = {
    (3, 0): "start of the section",
    (128, 0): "voice 1 silent (starting state)",
    (129, 0): "voice 2 silent",
    (16, 0): "start sample 0 (BASSDRUM) on track 1",
}
R = []
for sl, c, v, c2, v2 in A:
    if c == 0x40:
        D = v | v2 << 8
        x = f"voice {(c2&15)+1}: divisor {D:,} = {1782000/D:.0f} Hz"
    elif c == 0:
        x = f"wait {v or 256} sample periods"
    elif (c, v) in ex:
        x = ex[c, v]
    else:
        x = f"voice {(c&15)+1}: volume {v}"
    R.append(
        [
            f"{sl}",
            f"{c:02X}" + (f" {c2:02X}" if c == 0x40 else ""),
            f"{v:02X}" + (f" {v2:02X}" if c == 0x40 else ""),
            x,
        ]
    )
d.table(["Slot", "Codes", "Values", "Meaning"], R, None, num=(0,), widths=[12, 16, 16, 56], mono=(1, 2))
d.p(
    "The notes come 61 slots (4.4 ms) after the sample start on purpose. Samples can start only every 128 slots, so they are heard a little after their event. A constant delay of 74 slots (5.4 ms) for the voices balances this on average."
)
d.h3("Text form for editing")
d.p(
    "The tool <code>mc16werkzeug.py</code> (also the library for both file formats) converts a song into a text file and back. The example above looks like this as text (<i>Ton</i> = tone, <i>laut</i> = loudness, <i>spiele</i> = play, <i>Ende</i> = end):"
)
d.pre(t)
# ---------- sample rate ----------
d.h2("Why 13,790 Hz?")
d.p(
    "The sample rate is a compromise between sound quality, the speed of the processor and memory. The processor sets the hard limit, so the reasoning starts there."
)
d.h3("1. The processor sets the timing")
d.p(
    "The MC16 has no buffer and no interrupt. Each sample value has to be written by the 6502 at exactly the right moment, and between two values there must be time for the rest of the music. The processor of an Apple II runs at 1,020,484 cycles per second on average, and the program can only count cycles. The sample period is therefore always a whole number of cycles."
)
d.p(
    "Output of one value to one DAC takes <b>19 cycles</b>: fetch the value (5), copy it (2), look up the sign (4), write the magnitude (4), write the sign (4). Counting the position and testing for the end of a block takes another <b>4 cycles</b>. One small step of the music, for example reading an event code and testing it, needs <b>13 cycles</b>."
)
g = Svg(640, 150)
sc = 7.4
x = 60
parts = [("DAC 1", 19, T3), ("DAC 2", 19, T3), ("DAC 3", 19, T3), ("4", 4, T0), ("music", 13, T2)]
for n, w, c in parts:
    g.box(x, 34, w * sc, 40, n if w < 5 else [n, f"{w} cycles"], c)
    x += w * sc
g.line([(60, 84), (60, 92), (x, 92), (x, 84)])
g.text(
    (60 + x) / 2,
    110,
    "one time slot = 3 × 19 + 4 + 13 = 74 cycles → 1,020,484 / 74 = 13,790 sample values per second",
    12,
    "middle",
    weight=600,
)
g.text(
    (60 + x) / 2,
    132,
    "the same slot repeats 13,790 times per second, for all three DACs",
    11.5,
    "middle",
    SUB,
)
d.fig(g, "Use of the 74 cycles of a sample period. There is no unused cycle in the slot that sets the limit.")
d.p(
    "The number 74 is thus the smallest possible value for the chosen arrangement: three sample DACs, one on each card, and up to six square-wave voices. A complete register write for a voice is divided over three slots. This is fast enough for music, with about 4,600 register writes per second."
)
R = []
for k in (1, 2, 3):
    n = 19 * k + 17
    R.append([str(k), str(9 - k), str(n), f"{1020484/n:,.0f}", f"{1020484/n/2000:.1f}"])
d.table(
    ["Sample DACs", "Voices left", "Cycles", "Rate in Hz", "Highest frequency in kHz"],
    R,
    "Highest possible sample rate for one to three sample DACs with this method.",
    num=(0, 1, 2, 3, 4),
)
d.p(
    "Leaving out voices would gain little, because the output of the samples alone needs 61 of the 74 cycles. Completing a register write within one slot instead of three would need 95 cycles and lower the rate to 10.7 kHz."
)
d.h3("2. Lower rates cost quality")
d.p(
    "To see what the rate does to the sound, seven short pieces with piano, guitar, trombone and drums were played through a model of the card at different rates. The result was compared with the original at 44.1 kHz. The figure shows the distance between the signal and all errors together: missing high frequencies, image frequencies and the steps of the DAC. The error is weighted like human hearing (A-weighting)."
)
G = {
    36: (33.4, 26.9, 32.2, 34.5, 21.6, 24.0, 19.4),
    41: (33.0, 26.6, 31.4, 34.2, 19.4, 23.1, 16.3),
    47: (32.5, 26.2, 30.7, 33.3, 15.5, 21.4, 12.9),
    51: (32.4, 25.9, 29.8, 33.4, 13.4, 20.0, 11.2),
    55: (31.5, 25.3, 27.4, 32.8, 11.6, 18.5, 10.0),
    60: (29.1, 24.3, 24.9, 30.0, 10.4, 17.1, 8.6),
    64: (27.2, 23.4, 23.5, 27.9, 9.1, 16.3, 7.7),
    69: (25.3, 22.3, 21.8, 25.7, 7.8, 14.7, 6.7),
    74: (23.9, 21.2, 20.5, 24.3, 6.4, 13.6, 5.5),
    80: (22.5, 20.1, 18.8, 22.9, 5.1, 12.9, 4.3),
    85: (21.5, 19.3, 17.8, 21.9, 4.9, 11.9, 3.9),
    110: (16.6, 15.3, 12.8, 17.3, 2.2, 8.7, 1.8),
    128: (15.3, 13.8, 11.3, 15.7, 0.8, 7.0, -0.2),
}
P = sorted((1020484 / n / 1000, sum(v[:4]) / 4, sum(v[4:]) / 3) for n, v in G.items())
g = Svg(640, 312)
p = Plot(g, 60, 50, 500, 205, 7, 29, 0, 35)
p.axes(
    [8, 10, 13.79, 18.55, 24, 28.35],
    [0, 10, 20, 30],
    "sample rate in kHz",
    "signal-to-error distance in dB",
    xf=lambda v: f"{v:.1f}" if v in (13.79, 18.55, 28.35) else str(v),
    dy=32,
)
for v, t_ in ((13.79, "3 DACs"), (18.55, "2 DACs"), (28.35, "1 DAC")):
    g.line([(p.X(v), 50), (p.X(v), 255)], LINE, 1, dash="4 3")
    g.text(p.X(v), 43, t_, 11, "middle", SUB)
p.curve([(a, b) for a, b, c in P], C1)
p.curve([(a, c) for a, b, c in P], C2)
for a, b, c in P:
    if abs(a - 13.79) < 0.01:
        for q, cl in ((b, C1), (c, C2)):
            g.raw(f'<circle cx="{p.X(a)}" cy="{p.Y(q)}" r="4.5" fill="{cl}" stroke="#fff" stroke-width="2"/>')
        g.text(p.X(a) + 9, p.Y(b) + 14, f"{b:.1f}", 11.5)
        g.text(p.X(a) + 9, p.Y(c) + 14, f"{c:.1f}", 11.5)
g.text(p.X(28.35) + 8, p.Y(P[-1][1]) + 4, "piano, guitar,", 11.5)
g.text(p.X(28.35) + 8, p.Y(P[-1][1]) + 18, "trombone", 11.5)
g.text(p.X(28.35) + 8, p.Y(P[-1][2]) + 4, "drums", 11.5)
d.fig(
    g,
    "Quality over the sample rate (simulation of one DAC; average of four pieces with melodic instruments and three with drums). Dashed lines: limits from Table 4.",
)
b8, d8 = P[0][1:]
b13, d13 = next((b, c) for a, b, c in P if abs(a - 13.79) < 0.01)
b18, d18 = next((b, c) for a, b, c in P if abs(a - 18.55) < 0.01)
d.p(
    f"At 8 kHz drums lose most of their brightness; the error is almost as large as the signal ({d8:.1f} dB). At 13.8 kHz melodic instruments reach {b13:.1f} dB and drums {d13:.1f} dB. The low value for drums looks worse than it sounds: cymbals and snares are close to noise, and the comparison counts every deviation of the waveform, even where the ear hears only a slightly duller sound. The frequency range reaches 6.9 kHz, about that of AM radio."
)
d.p(
    f"Two DACs at 18.6 kHz would gain {b18-b13:.0f} dB for melodic instruments and {d18-d13:.0f} dB for drums, but they allow only two different samples at a time and cannot serve left, middle and right separately."
)
d.h3("3. Memory")
R = []
for r in (7973, 13790, 18554, 28347):
    R.append([f"{r:,}", f"{r/1024:.1f}", f"{182*256/r:.1f}"])
d.table(
    ["Rate in Hz", "KB per second", "Seconds in 45 KB"],
    R,
    "Memory needed by one sample track. 45 KB is all the space for song and samples together in a computer with 64 KB.",
    num=(0, 1, 2),
    w="70%",
)
d.p(
    "A drum kit of seven sounds occupies about 14 KB at 13.8 kHz. At twice the rate it would take 27 KB and leave too little room for the song."
)
d.h3("4. One fixed rate for all configurations")
d.p(
    "With one or two cards a higher rate would be possible. But every sample would then have to exist in several versions, and the timing of the song data, which counts sample periods, would change too. The format therefore uses 74 cycles everywhere. The same files play on one, two and three cards."
)
d.note(
    "<b>Result.</b> 13,790 Hz is the highest rate at which three independent samples and six square-wave voices can play at the same time, with evenly spaced sample values. It is also a sensible use of the memory. On European Apple II models the processor clock is lower by about half a percent, and samples and tempo follow it. The square-wave voices keep their pitch because the card has its own crystal."
)
d.h2("How the samples reach the card")
d.p(
    "The MC16 was designed for square waves. Each channel has a timer output that switches the sign of the DAC, and a register that sets the loudness. For samples the timer is kept from oscillating:"
)
d.ul(
    "A control word without a divisor holds the timer output permanently high (positive) or low (negative).",
    "The loudness register then sets the magnitude. Writing it 13,790 times per second produces the waveform.",
)
d.p(
    "One value therefore needs two writes to the card: the magnitude, and 4 cycles later the sign. The sample byte goes to the loudness register as it is. A table with 256 entries turns the same byte into the control word. This works with an unmodified card. Channels not used for samples keep playing square waves in the normal way."
)
d.h2("Limits")
d.table(
    ["Property", "Limit"],
    [
        ["square-wave voices", "9 in the file; 6 sound at once next to three samples"],
        ["sample tracks", "3"],
        ["different samples per song", "16, plus up to 5 ready-made mixtures (Document 4)"],
        ["page order", "256 pages"],
        ["event data", "127 pages of codes and 127 of values; MC16SONG4: 147 of each"],
        ["song and samples together", "in MP8 120 pages (30 KB) with 48 KB, 182 pages (45 KB) with 64 KB, 329 pages (82 KB) with 128 KB"],
        ["length with clock", "less than 10 minutes"],
        ["start of samples", "grid of 128 sample periods = 9.3 ms"],
        ["length of a sample", "technically 36 KB; in practice limited by the memory"],
    ],
    widths=[36, 64],
)
d.p(
    "Earlier players of this project (versions 5 to 7) used older song formats, which MP8 rejects. Sample files are the same in all versions."
)
