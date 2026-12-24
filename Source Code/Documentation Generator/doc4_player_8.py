"""Text and figures of Document 4. build_docs.py turns it into a PDF."""

from layout import *

d = Doc(
    "4 Player 8 Manual and Internals",
    "Player 8 for the ALF MC16",
    "Operation and inner workings of the player for ALF songs and songs with samples",
    4,
)
d.p(
    "Player 8 is a self-starting disk for the Apple IIe. It lists the songs on a disk and plays two kinds of files: original ALF songs (Document 1) and songs with samples in the format MC16SONG3 (Document 2). The first part of this document is a manual, the second explains how the player works."
)
d.h2("Requirements")
d.table(
    ["Item", "Requirement"],
    [
        ["Computer", "Apple IIe with 64 KB at 1 MHz; accelerators switched off"],
        ["Sound", "1, 2 or 3 ALF MC16 cards in neighbouring slots"],
        ["Disk", "Disk II controller in slot 6, one or two drives"],
        ["Song disks", "DOS 3.3, 16 sectors, 35 tracks; original ALF disks work directly"],
    ],
    widths=[20, 80],
)
d.p(
    "Player 8 does not support the MC1 and does not read ProDOS disks. The PC converter can transfer songs from ProDOS images to a DOS 3.3 disk (Document 5)."
)
d.h2("Operation")
d.p(
    "Boot <code>MC16PLAYER8.dsk</code> in drive 1. The player reads the directory and shows the list. The disk may then be replaced by any other song disk."
)
rows = [
    "   ALF MC16 PLAYER 8 - ALF UND SAMPLES",
    "K:KARTEN 3  S:SLOT 2 3 4  P:SEITE L M R",
    "D:LAUFWERK 1  L:LESEN  W:WIEDERH. NEIN",
    "-" * 39,
    "",
    "    SONG   STERNENFLUG (MOD)",
    "    SONG   DREI SAMPLES",
    "    ALF    ODE EXAMPLE",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "-" * 39,
    "PFEILE:WAEHLEN  RETURN:SPIELEN  T:TEST",
    "ESC:NEUSTART",
]
g = Svg(640, 345)
g.rect(120, 4, 400, 337, "#14181c", "#14181c", 10)
for i, r in enumerate(rows):
    y = 30 + 15 * i
    if i == 5:
        g.rect(140, y - 11.8, 360, 15, "#9df0b0", "none", 0)
    if r:
        g.raw(
            f'<text x="144" y="{y}" class="mono" font-size="12.8" textLength="{len(r)*8.8:.1f}" xml:space="preserve" fill="{"#14181c" if i==5 else "#9df0b0"}">{r}</text>'
        )
d.fig(
    g,
    "The menu (screen content from the emulator, redrawn). This version has German texts; Table 1 explains them.",
    width="88%",
)
d.table(
    ["Key", "Screen text", "Function"],
    [
        ["arrow keys", "Pfeile: wählen", "select a song; left and right move by a page"],
        ["RETURN", "Spielen", "load and play; any key stops"],
        ["ESC", "Neustart", "leave the player and boot the disk in drive 1"],
        ["K", "Karten", "number of cards, 1 to 3"],
        ["S", "Slot", "first slot; the cards follow in neighbouring slots"],
        ["P", "Seite", "swap left and right"],
        ["D", "Laufwerk", "drive 1 or 2"],
        ["L", "Lesen", "read the directory again after changing the disk"],
        ["W", "Wiederh. ja/nein", "repeat on or off"],
        [
            "T",
            "Test",
            "test tone on each channel of each card, then a short sample test if the file <code>TEST SAMPLES</code> is on the disk",
        ],
    ],
    "Keys. The player starts with three cards from slot 2.",
    widths=[16, 24, 60],
)
d.p(
    "In the list, <code>SONG</code> marks the format with samples and <code>ALF</code> an original ALF song. The list holds up to 64 entries. Sample files count as entries but are not shown."
)
d.h3("Which card is left?")
d.p(
    "According to the ALF manual, the card in the lowest slot belongs to the left side and the one in the highest slot to the right. With three cards the middle one is connected to both sides. If your cables are the other way round, press P."
)
d.h3("Messages")
d.table(
    ["Message", "Meaning and remedy"],
    [
        ["SAMPLE FEHLT: …", "The named sample file is missing. Song and samples must be on the same disk."],
        ["ZU GROSS FUER 64K", "Song and samples need more memory than there is."],
        ["UNBEKANNTES FORMAT", "The file is damaged or belongs to player versions 5 to 7."],
        ["KEINE SONGS GEFUNDEN …", "No playable song on the disk. Insert another disk and press L."],
    ],
    widths=[32, 68],
)
d.h2("Two players in one")
d.p("The two formats need opposite strategies, so the disk contains two independent playback programs.")
d.table(
    ["", "Songs with samples", "ALF songs"],
    [
        ["Timing", "every slot has exactly 74 cycles", "time periods with a delay loop, as in the original"],
        [
            "Envelopes",
            "finished volume values from the file",
            "calculated in real time from ATTACK, DECAY and so on",
        ],
        ["Preparation", "all addresses inserted before the start", "commands interpreted while playing"],
        ["Channels", "3 samples and 6 voices at most", "up to 9 square-wave parts"],
        ["Size of the song", "up to 45 KB with samples", "up to 37 KB"],
    ],
    None,
    widths=[20, 40, 40],
)
d.p(
    "For ALF songs the player follows the procedure in the ALF manual. The original subtracts its calculation time from the delay loop, but never more than the loop contains. Dense songs therefore run slower than their nominal tempo. Player 8 subtracts the same amounts and waits wherever its own code is faster, so it slows down in the same places. The waiting times were found by comparing songs with the cycle-exact model of the original player. Noise is an MC1 feature and remains silent on the MC16."
)
d.h2("From disk to sound")
g = Svg(640, 392)
L = [("read the directory", "sort: songs first, then samples", T0), ("user selects a song", "", T0)]
g.box(210, 6, 220, 40, ["read the directory", "songs first, then samples"], T0)
g.box(210, 66, 220, 32, "user selects a song", T0)
g.arrow((320, 46), (320, 64))
g.diamond(320, 136, 130, 48, ["file type?"])
g.arrow((320, 98), (320, 111))
C = [
    ("load header and events", "into main memory"),
    ("load samples", "language card first, then main memory"),
    ("assign cards and channels", "from side and importance"),
    ("insert ports into the events", "each entry keeps its duration"),
    ("play", "74 cycles per slot"),
]
for i, (a, b) in enumerate(C):
    g.box(20, 176 + 42 * i, 270, 35, [a, b], T3, size=11.5)
for i in range(4):
    g.arrow((155, 211 + 42 * i), (155, 217 + 42 * i))
g.arrow((255, 136), (155, 136), (155, 174))
g.text(200, 129, "SONG", 11.5, "middle", weight=600)
E_ = [
    ("load the song data", ""),
    ("assign parts to ports", "from the stereo byte"),
    ("play", "commands and envelopes in real time"),
]
for i, (a, b) in enumerate(E_):
    g.box(360, 176 + 62 * i, 250, 42, [a] + ([b] if b else []), T1, size=11.5)
for i in range(2):
    g.arrow((485, 218 + 62 * i), (485, 236 + 62 * i))
g.arrow((385, 136), (485, 136), (485, 174))
g.text(430, 129, "ALF", 11.5, "middle", weight=600)
d.fig(g, "Steps after a song has been selected.")
d.h2("Assignment to one, two or three cards")
d.p("A song file names sides, not channels. While loading, the player applies these rules:")
d.ul(
    "<b>Sample tracks first.</b> If there are enough channels for all voices and tracks, every track gets its own DAC. Otherwise the tracks that fall on the same card share one DAC.",
    "<b>Voices next,</b> in order of importance, on the remaining channels, if possible on the card of their side.",
    "<b>If voices are left over,</b> they look for a channel at the start of each note: first a channel that is nearly silent, then the channel of the least important voice, provided it is less important than the new one. Otherwise the note is dropped.",
    ol=True,
)
g = Svg(640, 218)


def card(x, y, t, ch):
    g.text(x + 48, y - 6, t, 11, "middle", SUB)
    for i, (n, c) in enumerate(ch):
        g.box(x, y + 24 * i, 96, 21, n, c, size=10.5, bold=False, rx=2)


S_ = ("samples", T3)
V_ = ("voice", T1)
g.text(20, 22, "3 cards", 12.5, weight=600)
for i, (s, v) in enumerate((("left", "snare"), ("middle", "bass drum"), ("right", "hi-hat"))):
    card(20 + 104 * i, 46, s, [(v, T3), V_, V_])
g.text(372, 22, "2 cards", 12.5, weight=600)
card(372, 46, "left", [("drum + snare", T3), V_, V_])
card(476, 46, "right", [("hi-hat", T3), V_, V_])
g.text(20, 142, "1 card", 12.5, weight=600)
g.box(84, 128, 96, 21, "all drums", T3, size=10.5, bold=False, rx=2)
g.box(84, 152, 96, 21, "voice", T1, size=10.5, bold=False, rx=2)
g.box(84, 176, 96, 21, "voice", T1, size=10.5, bold=False, rx=2)
g.text(210, 146, "The song has six voices and three sample tracks. With three", 11.5, color=SUB)
g.text(210, 162, "cards everything is played. With two cards four channels remain", 11.5, color=SUB)
g.text(210, 178, "for the voices, with one card two.", 11.5, color=SUB)
d.fig(g, "Result for a song with six voices and three sample tracks (“Peter Piper”, one of the test songs).")
d.p(
    "With two cards the middle position does not exist. Sample tracks from the middle go to the left, voices from the middle to the right."
)
d.p(
    "<b>Two samples on one DAC.</b> If a bass drum and a hi-hat start together but share a DAC, the player looks for a ready-made mixture, for example the file <code>SAMPLE BASSDRUM+HIHAT</code>. Up to five such mixtures are used per song. If there is none, or not enough memory, the more important track plays."
)
d.p(
    "A dropped entry in the song is replaced by a different entry of the same duration. The music therefore stays in time in every configuration."
)
d.h2("Memory")
g = Svg(640, 342)
x = 150
w = 330
M = [
    ("$0000–$08FF", "system area, screen, disk routine", T0, 30),
    ("$0900–$24FF", "playback program and its tables", T2, 44),
    ("$2500–$B9FF", "page order, song events, samples (149 pages)", T3, 110),
    ("$BA00–$BFFF", "directory, 64 entries", T1, 26),
    ("$C000–$CFFF", "input and output, cards", T0, 26),
    ("$D000–$F0FF", "bank 2: samples (33 pages)", T3, 44),
    ("$F100–$FFFF", "loader, channel assignment, disk buffer", T2, 34),
]
y = 6
pos = {}
for a, t, c, h in M:
    g.box(x, y, w, h, t, c, size=11.5, bold=False)
    g.text(x - 10, y + h / 2 + 4, a, 10.5, "end", mono=True)
    pos[a[:5]] = (y, h)
    y += h
y0, h0 = pos["$D000"]
g.box(500, y0, 130, h0, ["bank 1: menu,", "ALF player"], T2, size=11.5, bold=False)
g.text(565, y0 - 6, "same addresses", 10.5, "middle", SUB)
d.fig(
    g,
    "Memory while a song is loaded (heights not to scale). Green areas hold song and samples, 182 pages of 256 bytes together.",
)
d.p(
    "The language card area from $D000 appears twice in an Apple IIe with 64 KB. One bank holds samples, the other the menu and the ALF player. The part above $F100 is always visible and switches between them."
)
d.h2("The disk")
g = Svg(640, 112)
sc = 608 / 35
for a, b, t, c in (
    (0, 4, ["player", "0–3"], T2),
    (4, 17, ["files", "tracks 4–16"], T3),
    (17, 18, [""], T1),
    (18, 35, ["files", "tracks 18–34"], T3),
):
    g.box(round(16 + a * sc, 1), 16, round((b - a) * sc, 1), 50, t, c, rx=0)
g.arrow((16 + 17.5 * sc, 92), (16 + 17.5 * sc, 68))
g.text(16 + 17.5 * sc, 106, "track 17: directory", 11.5, "middle")
d.fig(
    g, "A player disk is a normal DOS 3.3 data disk. The first four tracks contain the player instead of DOS."
)
d.p(
    "The first sector is loaded by the ROM of the disk controller. It then loads the rest of the player and stays in memory as the disk routine. Before the first head movement it switches off magnet 0 of the drive, which the ROM leaves on; otherwise a real drive would not leave track 0. DOS is not needed, which leaves its memory free for music. An empty player disk has 480 free sectors (120 KB)."
)
d.h3("Version for DOS 3.3")
d.p(
    "The disk <code>ALFMUSIC.dsk</code> contains the same player with English texts as a normal binary file, <code>PLAYER8</code>. It is started from the menu of that disk or with <code>BRUN PLAYER8</code>. A short program in front copies the parts of the player to the addresses in Figure 4 and rebuilds the decoding table that the controller ROM otherwise creates when booting. From then on both versions work alike. DOS is overwritten, so ESC boots the disk again, which leads back to the menu."
)
d.h2("Checks")
d.p(
    "All tests ran in an emulator of the Apple IIe with simulated disk mechanics, which records every access to the cards with its processor cycle. An independent model of the file format predicts what should arrive at the cards, and a program compares the two lists."
)
d.table(
    ["Check", "Result"],
    [
        [
            "Songs with samples on 3, 2 and 1 cards, different slots, sides swapped",
            "all writes as predicted, sample spacing always 74 cycles",
        ],
        ["39 ALF songs, most of them selected at random", "all pitches correct (divisor ±1)"],
        [
            "Tempo of these songs compared with the original player model",
            "mostly within 1 %, largest difference 2.6 %",
        ],
        [
            "Original ALF disk in drive 2, empty drive, missing sample, wrong format",
            "works, or gives the right message",
        ],
    ],
    None,
    widths=[56, 44],
)
d.note(
    "<b>State of testing (December 2026).</b> Player 8 has not yet been confirmed on real hardware. The sample method itself has (Document 3, section 8)."
)

d.h2("Files in the repository")
d.table(
    ["File", "Content"],
    [
        ["<code>Binaries/MC16PLAYER8.dsk</code>", "bootable player disk with demo songs"],
        ["<code>Binaries/MC16SONGS.dsk</code>", "further songs, made with the converter"],
        ["<code>Source Code/Player 8/boot.s</code>", "boot sector and disk routine (section 7)"],
        ["<code>…/loader.s</code>", "loading, assignment to the cards, event stream (sections 4 and 5)"],
        [
            "<code>…/menu.s, texts_….s</code>",
            "menu, directory, card test; German and English texts (section 2)",
        ],
        ["<code>…/dos_start.s</code>", "start from DOS 3.3 (section 7)"],
        ["<code>…/alf_player.s</code>", "player for ALF songs (section 3)"],
        ["<code>…/sample_engine.py</code>", "generates the program for samples and voices (Document 3)"],
        ["<code>…/build_player.py</code>", "assembles the player"],
        ["<code>Source Code/Tests/</code>", "emulator and checks (section 8)"],
    ],
    None,
    widths=[42, 58],
)
