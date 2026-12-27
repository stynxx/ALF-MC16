# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 4. build_docs.py turns it into a PDF."""

from layout import *

d = Doc(
    "4 MP8 Manual and Internals",
    "MP8, the Music Player 8 for the ALF MC16",
    "Operation and inner workings of the player for ALF songs and songs with samples",
    4,
)
d.p(
    "Two programs for the Apple II play the music of this project. <b>MP8.MC</b> (Music Player 8 for the MC16) plays songs with samples in the format MC16SONG8 (Document 2). <b>AMP</b> (ALF Music Player) plays original ALF songs (Document 1). They look alike and come from the same sources. Below, MP8 stands for MP8.MC, and “the player” for both. The first part of this document is a manual, the second explains how the player works. This text describes MP8.MC 2.2 and AMP 1.3. MP8.MC does not play songs in the earlier formats MC16SONG3 to 6; they must be converted again, or played with MP8.MC 1.7 from the folder <code>Archiv</code>. Document 6 explains the change."
)
d.h2("Requirements")
d.table(
    ["Item", "Requirement"],
    [
        ["Computer", "Apple II+ with 48 KB, or with a language card (64 KB); Apple IIe with 64 or 128 KB; the version for ProDOS needs 64 KB; 1 MHz, accelerators switched off"],
        ["Sound", "1, 2 or 3 ALF MC16 cards in neighbouring slots"],
        ["Disk", "Disk II controller, normally in slot 6, with one or two drives; song disks can also be read through a second controller in another slot. ProDOS: 3.5-inch drive, hard disk or memory card with a ProDOS driver in its ROM"],
        ["Song disks", "DOS 3.3, 16 sectors, 35 tracks; original ALF disks work directly. Version for ProDOS: volumes of any size, for example 800 KB"],
    ],
    widths=[20, 80],
)
d.p(
    "The same disk works on all these computers. The player finds out how much memory there is. More memory gives room for longer songs and longer samples: 31 KB with 48 KB, 44 KB with 64 KB and 80 KB with 128 KB."
)
d.p(
    "The MC1 is not supported yet; players for other cards will get names of their own. Both players exist for DOS 3.3 and for ProDOS (section 7). Each reads only its own kind of disk. The PC tools transfer songs between both (Document 5)."
)
d.h2("Operation")
d.p(
    "Boot <code>MP8.dsk</code> in drive 1. DOS 3.3 starts and shows a menu: <b>1</b> or RETURN starts MP8.MC, <b>2</b> AMP, <b>3</b> shows the directory, <b>4</b> leads to BASIC (<code>RUN HELLO</code> returns to the menu). A player that is not on the disk is not in the menu. The player reads the directory and shows the list. The first line shows the memory it has found, the second line the settings. The disk may then be replaced by any other song disk. Every player shows only its own songs. Songs marked 64K do not run on a computer with 48 KB."
)
d.p(
    "<b>ProDOS.</b> <code>MP8.po</code> starts in the same way. In the list, <code>DIR</code> marks a directory; RETURN opens it, and the entry <code>..</code> leads back. The line above the list shows its name. A directory with more than 60 entries is shown in parts: <code>&gt;&gt;&gt;</code> at the end leads to the next part, <code>..</code> to the one before; up to about 300 entries are possible. D changes to the second drive of the card, C to the next card with drives, L reads the main directory again. ESC boots from the card that the player was started from."
)
d.screen(
    [
        "MP8.MC V2.2 (2026) VMM               64K",
        "CARDS 3   SLOT 234  DISK S6 D1 CONT NO",
        "O:OPTIONS  L:READ DISK  A:AMP  ESC:QUIT",
        "-" * 40,
        "DISK TYPE   TITLE              MEMORY",
        " 15K MP8    STERNENFLUG (MOD)       48K",
        " 20K MP8    ZWEI SAMPLES            48K",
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
        "",
        "-" * 40,
        " PLAYING 0:31 / 1:16  ANY KEY STOPS",
        "BASSDRUM, SNARE, HIHAT",
    ],
    5,
    "The menu while a song plays (screen content from the emulator, redrawn).",
    "88%",
)
d.p(
    "The player exists with English and with German screen texts. <code>MP8.dsk</code> is German, the disks with DOS 3.3 are English. The converter and VMM Disk Studio make both kinds (Document 5). The keys are the same."
)
d.table(
    ["Key", "German text", "Function"],
    [
        ["arrow keys", "PFEILE", "select a song; left and up go back, right and down go on"],
        ["RETURN", "SPIELEN", "load and play; any key stops"],
        ["O", "OPTIONEN", "options page with all settings; O, RETURN or ESC lead back to the list"],
        ["L", "LESEN", "read the directory again after changing the disk"],
        ["A, M", "", "change to the other player: A in MP8.MC, M in AMP. Settings, drive and directory stay"],
        ["ESC", "NEUSTART", "leave the player and boot the disk in drive 1, which leads back to the menu"],
        ["K", "KARTEN", "number of cards, 1 to 3"],
        ["S", "SLOTS", "first slot; the cards follow in neighbouring slots"],
        ["F", "FORTSETZEN", "continue: when a song ends, the next one in the list follows, and the first one after the last; on or off"],
        ["C", "CONTROLLER-SLOT", "go to the next slot with a Disk II controller"],
        ["D", "LAUFWERK", "drive 1 or 2"],
        ["P", "SEITEN", "swap left and right"],
        [
            "T",
            "KARTENTEST",
            "test tone on each channel of each card",
        ],
    ],
    "Keys. All keys except the arrows and RETURN work on both pages. The player starts with three cards from slot 2.",
    widths=[16, 24, 60],
)
d.p(
    "The number at the beginning of a line is the size of the file on the disk, rounded to whole kilobytes. <code>MP8</code> marks a song with samples, <code>ALF</code> an original ALF song. On the right is the smallest memory that the song needs. The player takes it from the name of the file. The list holds up to 64 entries."
)
d.p(
    "<b>Clock and description.</b> While a song with samples plays, the status line shows the elapsed time and the length. Below it are up to four lines that describe the song, for example its author or instruments. They stay until another song is loaded."
)
d.h3("Memory of the computer")
d.table(
    ["File", "Runs with", "Room for song data and samples"],
    [
        ["<code>SONG48 NAME</code>", "48 KB and more", "up to 31 KB"],
        ["<code>SONG NAME</code>", "64 KB and more", "up to 44.25 KB"],
        ["<code>SONG128 NAME</code>", "128 KB", "up to 80.5 KB, of which 36 KB for song data"],
    ],
    "Names of the songs on a disk with DOS 3.3.",
    widths=[34, 26, 40],
)
d.p(
    "The converter chooses the name. Most songs fit into 48 KB, and one file is enough. If a song does not, a disk can hold versions for 48, 64 and 128 KB next to each other. The list shows the title once, and the player loads the version that suits the computer."
)
d.h3("Which card is left?")
d.p(
    "According to the ALF manual, the card in the lowest slot belongs to the left side and the one in the highest slot to the right. With three cards the middle one is connected to both sides. If your cables are the other way round, press P."
)
d.h3("Messages")
d.table(
    ["Message", "Meaning and remedy"],
    [
        [
            "NEEDS 64K - FOUND 48K<br>BRAUCHT 64K - VORHANDEN 48K",
            "The song needs more memory. Convert it again for your computer.",
        ],
        ["UNKNOWN FORMAT<br>UNBEKANNTES FORMAT", "The file is damaged or has an earlier format. Convert the music file again."],
        ["THE FILE AMP IS NOT ON THIS DISK<br>DATEI AMP FEHLT AUF DER DISKETTE", "The other player is neither on the disk shown nor on the one in drive 1."],
        ["NO SONGS FOUND …<br>KEINE SONGS GEFUNDEN …", "No playable song on the disk. Insert another disk and press L."],
    ],
    widths=[42, 58],
)
d.h2("Two players")
d.p(
    "The two formats need opposite strategies, so there are two programs. This also leaves room in memory for more functions and for players for other cards. Change without a restart: the player looks for the file of the other one in the directory shown (with ProDOS also in the main directory) and in drive 1, loads it to $4000 and starts it at $4006. There the start program skips the settings, so cards, slots, sides, drive and directory stay."
)
d.table(
    ["", "Songs with samples", "ALF songs"],
    [
        ["Timing", "every slot has exactly 64 cycles", "time periods with a delay loop, as in the original"],
        [
            "Envelopes",
            "tables in the song file, one step every 8 ms",
            "calculated in real time from ATTACK, DECAY and so on",
        ],
        ["Song data", "note lists, read while playing", "commands, interpreted while playing"],
        ["Channels", "9 in total, up to 2 of them with samples", "up to 9 square-wave parts"],
        ["Size of the song", "31 or 44 KB with samples, depending on the computer", "up to 37 KB"],
    ],
    None,
    widths=[20, 40, 40],
)
d.p(
    "For ALF songs the player follows the procedure in the ALF manual. The original subtracts its calculation time from the delay loop, but never more than the loop contains. Dense songs therefore run slower than their nominal tempo. AMP subtracts the same amounts and waits wherever its own code is faster, so it slows down in the same places. The waiting times were found by comparing songs with the cycle-exact model of the original player. Noise is an MC1 feature and remains silent on the MC16."
)
d.h2("From disk to sound")
g = Svg(640, 392)
L = [("read the directory", "sort: songs first, then samples", T0), ("user selects a song", "", T0)]
g.box(210, 6, 220, 40, ["read the directory", "show the songs"], T0)
g.box(210, 66, 220, 32, "user selects a song", T0)
g.arrow((320, 46), (320, 64))
g.diamond(320, 136, 130, 48, ["player?"])
g.arrow((320, 98), (320, 111))
C = [
    ("load the song data", "unpack them, insert the addresses"),
    ("load the samples", "language card first, if there is one"),
    ("assign cards and channels", "from side and importance"),
    ("insert ports into the program", "sample DACs and voices"),
    ("play", "64 cycles per slot"),
]
for i, (a, b) in enumerate(C):
    g.box(20, 176 + 42 * i, 270, 35, [a, b], T3, size=11.5)
for i in range(4):
    g.arrow((155, 211 + 42 * i), (155, 217 + 42 * i))
g.arrow((255, 136), (155, 136), (155, 174))
g.text(200, 129, "MP8.MC", 11.5, "middle", weight=600)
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
d.p(
    "The samples are in the song file (Document 2, section 3). The player unpacks them while it reads, directly into their final place. A loaded song stays in memory: playing it again needs no disk, even after a change of cards, slots or sides."
)
d.p(
    "<b>Order of the sectors.</b> A disk turns on while the player works on a sector. If the next sector of the file has just passed, a whole turn of 0.2 s is lost. The programs for the PC therefore store songs in an order that suits the player: every sixth sector. Files that DOS has written can be read as well, but need longer."
)
d.h2("Assignment to one, two or three cards")
d.p("A song file names sides, not channels. Before every start the player applies these rules:")
d.ul(
    "<b>Sample tracks first.</b> If there are enough channels for all voices and tracks, every track gets its own DAC. Otherwise the tracks that fall on the same card share one DAC.",
    "<b>Voices next,</b> in order of importance, on the remaining channels, if possible on the card of their side.",
    "<b>If there are more voices than channels,</b> the last ones, which are the least important, are left out. The rest of the song is not affected.",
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
for i, (s, L_) in enumerate((("left", [("bass drum", T3), V_, V_]), ("middle", [V_, V_, V_]), ("right", [("hi-hat", T3), V_, V_]))):
    card(20 + 104 * i, 46, s, L_)
g.text(372, 22, "2 cards", 12.5, weight=600)
card(372, 46, "left", [("bass drum", T3), V_, V_])
card(476, 46, "right", [("hi-hat", T3), V_, V_])
g.text(20, 142, "1 card", 12.5, weight=600)
g.box(84, 128, 96, 21, "all drums", T3, size=10.5, bold=False, rx=2)
g.box(84, 152, 96, 21, "voice", T1, size=10.5, bold=False, rx=2)
g.box(84, 176, 96, 21, "voice", T1, size=10.5, bold=False, rx=2)
g.text(210, 146, "The song has seven voices and two sample tracks. With three", 11.5, color=SUB)
g.text(210, 162, "cards everything is played. With two cards four channels remain", 11.5, color=SUB)
g.text(210, 178, "for the voices, with one card two.", 11.5, color=SUB)
d.fig(g, "Result for a song with seven voices and two sample tracks.")
d.p(
    "With two cards the middle position does not exist. Sample tracks from the middle go to the left, voices from the middle to the right. The converter puts the samples on the left and on the right; in VMM Editor every track can be moved to another card."
)
d.p(
    "<b>Several sample tracks on one DAC.</b> A new sample cuts off the one before. If two start together, the more important one is heard: the song file holds the most important track last (Document 2, section 3). The converter can arrange a song for one or two cards and then prepares mixtures of the most frequent pairs, for example bass drum with hi-hat (Document 5)."
)
d.h2("Memory")
g = Svg(640, 436)
COL = ((90, "48 KB"), (350, "64 KB and more"))
W = 200


def bar(col, y, h, adr, lines, c):
    x = COL[col][0]
    g.box(x, y, W, h, lines, c, size=11, bold=False, rx=2)
    g.text(x + 4, y + 11, adr, 9, mono=True, color=SUB)


for x, t in COL:
    g.text(x + W / 2, 14, t, 12.5, "middle", weight=600)
for c in range(2):
    bar(c, 24, 34, "$0000", "system area, screen", T0)
    bar(c, 58, 44, "$0900", "playback program", T2)
    bar(c, 102, 40, "$2300", "tables of the program, silence", T2)
bar(0, 142, 96, "$2A00", ["song data and samples", "31 KB"], T3)
bar(0, 238, 36, "$A600", "directory, disk buffer", T1)
bar(0, 274, 46, "$AD00", ["loader, assignment, menu"], T2)
bar(1, 142, 142, "$2A00", ["song data and samples", "36 KB"], T3)
bar(1, 284, 36, "$BA00", "directory", T1)
for c in range(2):
    bar(c, 320, 30, "$C000", "input and output, cards", T0)
x = COL[1][0]
g.box(x, 350, W / 2, 46, ["samples", "8.25 KB"], T3, size=11, bold=False, rx=2)
g.box(x + W / 2, 350, W / 2, 46, ["menu", ""], T2, size=11, bold=False, rx=2)
g.text(x + 4, 361, "$D000", 9, mono=True, color=SUB)
bar(1, 396, 34, "$F100", "loader, disk buffer", T2)
g.box(COL[0][0], 350, W, 80, ["ROM"], T0, size=11, bold=False, rx=2)
g.text(COL[0][0] + 4, 361, "$D000", 9, mono=True, color=SUB)
d.fig(g, "Memory while a song is loaded (heights not to scale). Green areas hold the song. A song for 128 KB has its samples in the auxiliary memory.")
d.p(
    "<b>64 KB.</b> The language card area from $D000 appears twice. One bank holds samples, the other the menu, in AMP also the playback program. The part above $F100 is always visible and switches between them."
)
d.p(
    "<b>48 KB.</b> Without a language card, the loader and the menu move to the end of main memory. The disk contains the program once, together with a list of the bytes that differ at the new addresses. The start program applies this list. AMP loads songs to $2500 and has room for 37 KB."
)
d.p(
    "<b>Tables.</b> $2300: return addresses for the change of pointers; $2500: MAP, from the sum of level and loudness to the volume byte; $2600: control words for the signs; $2800: silence; $2900: the page that follows each page of the samples, and the first page of every sample. Sides, ports and counters of the voices are at $0900–$0964, positions and durations of the tracks in the zero page from $36 on."
)
d.p(
    "<b>128 KB.</b> A song of the third kind keeps its song data in the main memory ($2A00–$B9FF, 36 KB). Its samples go to the language card first and then to $2F00–$BFFF of the auxiliary memory. Before playing, the loader copies the playback program, its tables and the five tables of the song to the same addresses of the auxiliary memory. There the program runs and reads the samples without any switching. Only the four time slots that read a byte of a note list switch to the main memory with $C002 and back with $C003; the same instructions are at the same place in both memories. 80STORE keeps the clock on the visible screen. A RAM disk in the auxiliary memory is overwritten."
)
d.p(
    "<b>Clock.</b> The numbers for the clock on the screen are also written in time slots that were free. A second has 125 or 124 ticks of the music, so the program only counts ticks."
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
    g, "A disk without DOS. Its directory is that of a normal DOS 3.3 data disk; the first four tracks contain the player."
)
d.p(
    "New disks contain DOS 3.3, a start menu and the players as files. A disk can also start a player without DOS from the first four tracks, which leaves 44 sectors more for music; <code>mc16werkzeug.py neu … ohne-dos</code> creates it."
)
d.h3("Disk without DOS")
d.p(
    "The ROM of the disk controller loads the first sector. This sector loads the rest of the four tracks to $4000 and stays in memory as the disk routine. Before the first head movement it switches off magnet 0 of the drive, which the ROM leaves on; otherwise a real drive would not leave track 0. Then the start program <code>setup.s</code> tests the memory and unpacks the parts of the player to the addresses in Figure 4. DOS is not needed, which leaves its memory free for music. An empty disk of this kind has 480 free sectors (120 KB)."
)
d.h3("Disk with DOS 3.3")
d.p(
    "Tracks 0 to 2 contain DOS 3.3. The Applesoft program <code>HELLO</code> shows the start menu, and the players are normal binary files, <code>MP8.MC</code> and <code>AMP</code>, started from the menu or with <code>BRUN MP8.MC</code> and <code>BRUN AMP</code>. The menu has a variable for each player that says whether it is on the disk; the PC tools set it. All files can be copied, renamed and deleted with the usual programs, for example FID. An empty disk with both players has 432 free sectors (108 KB); MP8.MC needs 35 sectors and AMP 25. <code>ALFMUSIC.dsk</code> and <code>ALFMP8.dsk</code> use the same players. DOS loads them to $4000, where the program contains the same data as the four tracks. The parts of the player are compressed in it. The start program also rebuilds the decoding table that the controller ROM otherwise creates when booting. Then both versions work alike. DOS is overwritten, so ESC boots the disk again, which leads back to the menu."
)
d.h3("Disk for songs only")
d.p(
    "Such a disk has neither DOS nor players and is meant for the second drive; key D changes to it. Only track 0 is reserved: its first sector shows a message when the disk is booted, and ends with the letters <code>VMMSONGS</code>, by which the PC tools recognize it. All other tracks except the directory hold files, 528 sectors (132 KB). An empty ProDOS volume of this kind has 1593 free blocks (796 KB)."
)
d.h3("ProDOS")
d.p(
    "The players need the language card and the whole main memory, so ProDOS cannot stay. It starts a player (<code>MP8.MC.SYSTEM</code> or <code>AMP.SYSTEM</code>, type SYS, loaded to $2000), and from then on the player reads the volume itself. For the blocks of 512 bytes it calls the driver that every card for 3.5-inch drives, hard disks or memory cards has in its ROM (<code>boot_prodos.s</code>, in page $0800): command, drive, buffer and block number in $42–$47, address from the last byte of the ROM. The screen holes, eight bytes at the end of each half page of the text screen, belong to these cards and are not touched. Buffer for the block: $0200–$03FF. List of the blocks of the open file: $FE00–$FFEF, enough for 120 KB."
)
d.p(
    "A song file has the type BIN and starts directly with <code>MC16SONG</code>, without the four bytes that DOS 3.3 puts in front. The list shows the title and the memory from the header of the song, so the title may be longer than a ProDOS name. ALF songs have the type INT, as on the ProDOS disks of the time; the list shows their names with spaces instead of periods. All other files are ignored."
)
d.p(
    "The source files are the same for all versions. Lines between <code>;#IF X</code> and <code>;#END</code> belong only to X: <code>DOS</code>, <code>PRODOS</code>, <code>MP8</code> or <code>AMP</code>. The parts of ProDOS for disks and directories are in <code>disk_prodos.s</code> and <code>dir_prodos.s</code>."
)
d.h3("Demo disks with a title")
d.p(
    "The disks in the folder <code>Demos</code> contain two more files. The menu starts <code>INTRO</code>, which moves itself to the text page ($0400–$07FF), hidden behind the picture, and reads the file <code>INTRO DATA</code> through the directory with the disk routine of the player. This file holds pieces of memory that <code>build_demos.py</code> has prepared: the picture for the second hi-res page, the playback program with its tables, set to three cards in slots 2, 3 and 4, and the song data with their samples. The pieces are compressed like songs (Document 2, section 3). In front of each stand its first page, the number of pages and the kind: main memory, or copy to auxiliary memory, which the picture of the IIe needs. At the end of the music, or with any key, <code>INTRO</code> loads the file <code>MP8.MC</code> and starts it as DOS does. The title of the disk for the IIe needs 128 KB; with less memory the player starts at once."
)
d.h2("Checks")
d.p(
    "These tests ran in an emulator of the Apple II+ and IIe with simulated disk mechanics, which records every access to the cards with its processor cycle. An independent model of the file format predicts what should arrive at the cards, and a program compares the two lists."
)
d.table(
    ["Check", "Result"],
    [
        [
            "All songs of the disks with 48, 64 and 128 KB, on 3, 2 and 1 cards, different slots, sides swapped",
            "sample spacing always 64 cycles; every tone, envelope and sample as predicted; no other writes",
        ],
        ["Start of the tones, compared with their place in the note list", "half of them within 2 to 4 ms, 95 % within 4 to 9 ms, the latest after 19 ms"],
        ["Continue with ALF songs, songs with samples and a song that needs more memory; stop by a key while playing, loading and during a message", "works"],
        ["Start from the player disk and from DOS 3.3 with 48, 64 and 128 KB; song disk at a second controller", "works"],
        ["Title of the demo disks with 48 and 128 KB: picture, music, end and keys", "picture identical, all writes as predicted"],
        ["ProDOS 2.4.3 on an 800 KB volume, 64 and 128 KB: start, directories, second drive, songs on 3, 2 and 1 cards", "all writes as predicted, sample spacing always 64 cycles"],
        ["16 ALF songs with DOS 3.3 (48 KB) and ProDOS", "the same notes and the same tempo"],
        ["Change between MP8.MC and AMP with DOS 3.3 (48, 64 and 128 KB) and ProDOS, from both drives; missing player", "works, settings stay, songs afterwards as predicted"],
        ["39 ALF songs, most of them selected at random", "all pitches correct (divisor ±1)"],
        [
            "Tempo of these songs compared with the original player model",
            "mostly within 1 %, largest difference 2.6 %",
        ],
        [
            "Original ALF disk in drive 2, empty drive, earlier format, song that needs more memory",
            "works, or gives the right message",
        ],
    ],
    None,
    widths=[56, 44],
)
d.note(
    "<b>State of testing (December 2026).</b> <b>MP8.MC 2.2 with its songs for 128 KB and AMP 1.3 have been checked in the emulator, but not yet on real hardware.</b> Test disks with note lists, but still with three sample DACs and 13,790 Hz, were compared with version 1.7 on an Apple IIe with three MC16 cards and sounded nearly the same. The versions before (MP8.MC 1.7, AMP 1.1) have been confirmed on an Apple IIe with 128 KB and three cards in slots 2, 3 and 4 and on an Apple II+ with 64 KB, including the start menu, “continue”, stopping with a key, the change between the players, ProDOS and the demo disks. Not tested on real hardware: 48 KB, and the start from a controller in a slot other than 6."
)

d.h2("Files in the repository")
d.table(
    ["File", "Content"],
    [
        ["<code>Binaries/MP8.dsk, MP8.po</code>", "bootable disks with DOS 3.3 and with ProDOS (800 KB), players and songs"],
        ["<code>Binaries/MC16SONGS.dsk</code>", "further songs, made with the converter"],
        ["<code>Source Code/MP8/boot.s</code>", "boot sector and disk routine (section 7)"],
        ["<code>…/loader.s</code>", "loading and unpacking, assignment to the cards (sections 4 and 5)"],
        ["<code>…/controller.s</code>", "search for disk controllers (section 6)"],
        [
            "<code>…/menu.s, texts_….s</code>",
            "menu, directory, card test; German and English texts (section 2)",
        ],
        ["<code>…/setup.s</code>", "start: tests the memory, unpacks the player (sections 6 and 7)"],
        ["<code>…/boot_prodos.s, disk_prodos.s, dir_prodos.s</code>", "reading of ProDOS volumes (section 7)"],
        ["<code>…/wechsel_dos.s, wechsel_prodos.s</code>", "change to the other player (section 3)"],
        ["<code>…/alf_player.s</code>", "player for ALF songs (section 3)"],
        ["<code>…/sample_engine.py</code>", "generates the program for samples and voices (Document 3)"],
        ["<code>…/build_player.py</code>", "assembles both players"],
        ["<code>Source Code/Demo Disks/</code>", "title of the disks in <code>Demos</code> (section 7)"],
        ["<code>Source Code/Tests/</code>", "emulator and checks (section 8)"],
    ],
    None,
    widths=[42, 58],
)
