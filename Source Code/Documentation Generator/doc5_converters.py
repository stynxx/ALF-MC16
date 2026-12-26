# (2026) VMM - Vintage Micro Music
"""Text and figures of Document 5. build_docs.py turns it into a PDF."""

from layout import *

d = Doc(
    "5 Converters and Tools",
    "Converters and Tools",
    "Turning MIDI files, tracker modules and ALF songs into music for the MC16, and back",
    5,
)
d.p(
    "Several programs connect the ALF world with common music formats. This document shows which program does what, how to use it and which methods stand behind the conversion. The formats are described in Documents 1 and 2."
)
d.h2("Overview")
g = Svg(640, 350)
for i, (a, b) in enumerate(
    (
        ("MIDI", ".mid"),
        ("module", ".mod .s3m .xm .med"),
        ("ALF song", ".alf, .dsk, .po"),
        ("WAV sound", ".wav, 16 bits"),
    )
):
    g.box(8, 24 + 80 * i, 132, 46, [a, b], T0)
g.box(226, 14, 176, 66, ["mc16konv.py", "converter for MP8", "PC, Python 3"], T2)
g.box(226, 100, 176, 56, ["alfconv.py", "archive and MC1 tool", "PC, Python 3"], T2)
g.box(226, 176, 176, 56, ["MIDI2ALF.dsk", "converter on the Apple", "DOS 3.3, BASIC"], T2)
g.box(226, 266, 176, 56, ["mc16werkzeug.py", "disk and file tool", "PC, Python 3"], T2)
g.box(492, 14, 140, 56, ["SONG file", "with its samples", "for MP8"], T3, size=11.5)
g.box(492, 110, 140, 46, ["ALF song", "M:NAME"], T3)
g.box(492, 176, 140, 46, ["MIDI, MP3"], T3)
g.box(492, 266, 140, 56, ["SAMPLE file,", "text form of songs,", "disk contents"], T3, bold=False, size=11.5)


def A(*p, c=SUB):
    g.line(p, c, 1.6, True)


A((140, 32), (224, 32), c=C1)
A((140, 120), (160, 120), (160, 52), (224, 52), c=C2)
A((140, 207), (180, 207), (180, 68), (224, 68), c=C7)
A((180, 140), (224, 140), c=C7)
A((206, 32), (206, 116), (224, 116), c=C1)
A((206, 116), (206, 204), (224, 204), c=C1)
A((140, 287), (224, 287))
A((402, 38), (490, 38))
A((402, 62), (464, 62), (464, 122), (490, 122))
A((402, 132), (490, 132))
A((402, 146), (446, 146), (446, 199), (490, 199))
A((402, 204), (430, 204), (430, 146 + 0), (430, 146)) if 0 else None
g.line([(402, 212), (476, 212), (476, 146)], SUB)
g.arrow((476, 146), (490, 146))
A((402, 294), (490, 294))
d.fig(g, "Sources, programs and results. Blue: MIDI; orange: modules; violet: ALF songs.")
d.table(
    ["Task", "Program"],
    [
        ["Song with samples from MIDI, a tracker module (MOD, S3M, XM, OctaMED) or ALF", "<code>mc16konv.py</code>"],
        [
            "ALF song for the MC16 from MIDI; copy ALF songs to a player disk",
            "<code>mc16konv.py --alf</code>",
        ],
        [
            "ALF song for the MC1 from MIDI; ALF songs to MIDI or MP3; many files at once",
            "<code>alfconv.py</code>",
        ],
        ["MIDI to ALF directly on the Apple II", "<code>MIDI2ALF.dsk</code>"],
        [
            "Create and manage player disks, edit songs as text, turn WAV files into samples",
            "<code>mc16werkzeug.py</code>",
        ],
    ],
    "Which program for which task?",
    widths=[66, 34],
)
d.p(
    "The PC programs need only Python 3. Audio previews also need NumPy, and MP3 output needs SciPy and FFmpeg. Program messages and option names are German; this document translates them."
)
d.p(
    "<b>With a window.</b> VMM Disk Studio in the folder <code>Apps</code> (macOS, Windows, Linux) offers the same functions with a graphical interface in English and German. It uses the programs of the folder <code>PC Tools</code>, so the results are the same. In addition it plays the original file for comparison and edits disk images. Its own README explains it."
)
d.h2("Quick start")
d.pre("""python3 mc16werkzeug.py neu MYDISK.dsk en       new player disk, English texts
python3 mc16konv.py song.mid --disk MYDISK.dsk  convert MIDI, add song and samples
python3 mc16konv.py song.mod --disk MYDISK.dsk  the same for an Amiga module
python3 mc16werkzeug.py liste MYDISK.dsk        show the directory""")
d.p(
    "Copy the image to a floppy disk or an emulator drive and boot it. All files of the folder <code>PC Tools</code> must stay together."
)
d.h2("The converter mc16konv.py")
d.table(
    ["Option", "Meaning"],
    [
        ["<code>--disk FILE.dsk</code>", "write the song with its samples to this disk image, compressed in one file"],
        ["<code>--getrennt</code>", "write song and samples as separate, uncompressed files, for players before MP8 V1.2; chosen automatically if the disk contains such a player"],
        ["<code>-o FOLDER</code>", "folder for the single files"],
        ["<code>--wav</code>", "also write an audio preview"],
        ["<code>--titel TEXT</code>", "title and file name"],
        [
            "<code>--ziel 48,64,128</code>",
            "memory of the computer in KB, one or more versions; without this option 64. The player selects the best version (Document 4, section 2)",
        ],
        [
            "<code>--karten 3</code>",
            "number of MC16 cards the song is made for, 1 to 3: tones and drums are arranged for 3, 6 or 9 channels",
        ],
        [
            '<code>--text "A|B|C|D"</code>',
            "description that the player shows, up to four lines of 40 characters. Without this option it comes from the file: instrument names (MOD), texts and track names (MIDI) or title lines (ALF)",
        ],
        ["<code>--von S</code>, <code>--bis S</code>", "convert only the part from second S to second S of the source"],
        ["<code>--song TEXT</code>", "from a disk image, take only songs whose name contains TEXT"],
        ["<code>--samples 1,3</code>", "MOD: play these instruments as samples"],
        ["<code>--toene 2,5</code>", "MOD: play these instruments as square waves"],
        ["<code>--ohne-samples</code>", "use square waves only"],
        ["<code>--oktave N</code>", "move all square waves by N octaves (-3 to 3)"],
        ["<code>--voller</code>, <code>--einfach</code>", "MOD: always use free voices as extra waves, or never"],
        [
            "<code>--huelle auto</code>",
            "modules: <code>sample</code> follows the loudness of the sample, <code>adsr</code> gives samples of even loudness a classic envelope with accented start; <code>auto</code>: <code>sample</code> for MOD, <code>adsr</code> for the other formats",
        ],
        ["<code>--ohne-instrumente 5,18</code>", "MOD: leave out these instruments"],
        ["<code>--ohne-kanaele 1</code>", "MOD and MIDI: leave out these channels (MIDI: 1 to 16, drums are 10)"],
        ["<code>--sekunden N</code>", "convert only the first N seconds"],
        [
            "<code>--alf</code>",
            "produce ALF format instead: MIDI is converted, ALF songs are copied unchanged",
        ],
    ],
    None,
    widths=[30, 70],
)
d.p(
    "All three kinds of source are first turned into the same intermediate form: timelines for up to nine voices and three sample tracks. The last stage fits this form into the memory of the Apple."
)
g = Svg(640, 214)
for i, (a, b, c) in enumerate(
    (
        ("MIDI", "voices, envelopes,", "drum mapping"),
        ("MOD", "simulated tracker,", "instrument analysis"),
        ("ALF", "simulated player,", "drum detection"),
    )
):
    g.box(8, 10 + 66 * i, 150, 56, [a, b, c], T0, size=11.5)
    g.arrow((158, 38 + 66 * i), (182, 38 + 66 * i), (182, 104), (206, 104))
g.box(208, 72, 124, 64, ["timelines", "up to 9 voices,", "3 sample tracks"], T1, size=11.5)
g.arrow((332, 104), (352, 104))
g.box(354, 72, 124, 64, ["fit to memory", "resolution, repeats,", "shortening"], T2, size=11.5)
g.arrow((478, 104), (498, 104))
g.box(500, 72, 132, 64, ["song and samples", "slot-exact timing"], T3, size=11.5)
d.fig(g, "Stages of the conversion.")
d.h2("From MIDI")
d.p("MIDI files of format 0 and 1 are accepted. The converter works in these steps:")
d.ul(
    "<b>Read notes</b> with tempo changes, volume, expression, pitch bend and sustain pedal. Files that contain the piece twice (an old Microsoft convention) are detected and the copy is ignored.",
    "<b>Drums on channel 10</b> become samples from the supplied kit (Table 2). Simultaneous strokes are spread over the three tracks.",
    "<b>Other notes are assigned to voices,</b> up to six next to three sample tracks, or nine without drums. If there are too many notes at once, the highest and the lowest have priority, because melody and bass are missed most.",
    "<b>Envelopes follow the instrument family.</b> Piano and guitar start at once and fade. Strings swell and hold. Brass starts with a short rise.",
    "<b>Stereo positions</b> are rounded to left, middle and right, and the voices are sorted by importance.",
    ol=True,
)
d.table(
    ["Sample file", "English", "MIDI keys", "Side"],
    [
        ["BASSDRUM", "bass drum", "35, 36", "middle"],
        ["SNARE", "snare", "37, 38, 40", "left"],
        ["KLATSCHEN", "hand clap", "39", "left"],
        ["HIHAT", "closed hi-hat", "42, 44; also rides (51, 53, 59) and shakers (54, 69, 70, 82)", "right"],
        ["HIHAT OFFEN", "open hi-hat", "46", "right"],
        ["TOM 1 … TOM 4", "toms, high to low", "48, 50 / 47 / 45 / 41, 43", "left to right"],
        ["BECKEN", "cymbal", "49, 52, 55, 57", "right"],
    ],
    "Drum kit for MIDI and ALF sources. Other percussion is left out and reported.",
    widths=[24, 22, 38, 16],
)
d.h2("From modules: MOD, S3M, XM and OctaMED")
d.p(
    "A module contains note patterns and samples. MOD files come from the Amiga, S3M files from Scream Tracker 3 and XM files from FastTracker 2 on the PC, MED files from OctaMED on the Amiga. All are played by a simulation of the tracker and then take the same way; the options for MOD also apply to the other formats. The notes are easy to use.  The samples need a decision, because on the MC16 a sample always plays at its recorded pitch. A melody of samples would need a separate file for every pitch, and the memory of a computer with 64 KB holds only three seconds in total."
)
g = Svg(640, 328)
g.box(200, 4, 240, 48, ["simulate the tracker tick by tick", "pitch, volume, effects, pattern jumps"], T1)
g.arrow((320, 52), (320, 68))
g.box(200, 70, 240, 34, "examine every instrument", T1)
g.arrow((320, 104), (320, 116))
g.diamond(320, 156, 300, 78, ["drum name, or few pitches", "and no loop?"])
g.arrow((170, 156), (110, 156), (110, 206))
g.text(140, 149, "yes", 11.5, "middle")
g.arrow((470, 156), (530, 156), (530, 206))
g.text(500, 149, "no", 11.5, "middle")
g.box(
    10,
    208,
    200,
    60,
    ["keep as sample", "convert each pitch to 13,790 Hz,", "at most 12 combinations"],
    T3,
    size=11.5,
)
g.box(
    430,
    208,
    200,
    60,
    ["play as square wave", "find the pitch of the sample,", "follow its loudness curve"],
    T2,
    size=11.5,
)
g.box(200, 286, 240, 36, "timelines for tracks and voices", T1)
g.arrow((110, 268), (110, 304), (198, 304))
g.arrow((530, 268), (530, 304), (442, 304))
d.fig(g, "Conversion of a module.")
d.p(
    "The converter finds the pitch of a melodic instrument by autocorrelation: it searches for the shift at which the waveform matches itself best. For a recorded chord this shift belongs to a tone one to three octaves below the chord, which nobody hears. The spectrum therefore decides about the octave: if the found tone is missing in it, the lowest clear partial counts, and the other partials within the next octave are the chord tones. Notes below 27.5 Hz are raised by octaves. The loudness curve of the sample is measured in short steps and multiplied by the volume from the pattern. A plucked bass thus still sounds plucked, although it is now a square wave."
)
d.p(
    "<b>Extra waves.</b> A square wave has only odd partials and sounds hollow. Voices that no channel needs can add a second wave: the other tones of a recorded chord, fifth and octave for a power chord, or a quiet octave for sounds with a strong second partial. By default as many voices do this as possible without making the song shorter; <code>--voller</code> always does it, <code>--einfach</code> never. The melodic instruments are also tuned to each other, because small errors of the original samples are more audible with square waves."
)
d.p(
    "<b>Samples from the module.</b> Noise and drums stay samples. Their memory is shared out by use and loudness, so a frequent snare may be long and a rare effect short. The least useful pairs of sample and pitch are replaced by a similar pitch or left out, which the program reports."
)
d.p(
    "Without a telling name, a drum is recognised by its use: nearly always the same pitch, and either short and deep or much noise. The program prints its decision for every instrument, for example <code>1:Sample, 4:Ton</code> (<i>Ton</i> = tone, square wave). If a sound is in the wrong group, <code>--samples</code> and <code>--toene</code> correct it."
)
d.p(
    "<b>More channels than voices.</b> S3M, XM and MED files often use 8 to 16 channels, but next to three sample tracks there are only six voices. The converter then assigns single notes instead of whole channels, in this order: melody, bass, accompaniment, echoes and doubled notes. The melody is the most prominent high tone, the bass the lowest one. An echo is a note that another channel has played shortly before at the same pitch and at least as loud. Drums have tracks of their own. In repeated patterns every note gets the same voice again, so they are stored only once. The program reports how many notes were left out and how many of them were echoes."
)
d.p(
    "<b>Fewer cards.</b> Without <code>--karten</code> a song is made for three cards, and the player leaves out what does not fit. With this option the converter decides, which sounds better and saves memory. One card has one sample track and two voices, two cards have two tracks and four voices. If two drums start together on the only track, a mixture of both is used for the most frequent pairs."
)
d.p(
    "<b>Envelopes.</b> Some samples are equally loud all the time, and only their sound shows where a note starts. As square waves, repeated notes would merge into one. In S3M, XM and MED files such an instrument gets a classic envelope: a fast attack, a fall within about 70 ms and a sustained level. The more even the sample is, the stronger is the accent."
)
d.p(
    "<b>Volume of samples.</b> The player has no volume for samples. In these files the strokes of an instrument are therefore divided into three classes: loud, about half as loud (a second, quieter sample file) and very quiet (left out). Long noises such as cymbals fade out and are not louder than in the module."
)
d.p(
    "<b>Calculated sounds.</b> AdLib instruments in S3M files become plain square waves that hold or fade. Synthesizer sounds in MED files consist of short waveforms and two small programs, one for the volume and one for waveform, vibrato and arpeggio. The simulation executes both, so the square wave follows their volume and pitch."
)
d.table(
    ["Property", "Support"],
    [
        ["Channels", "MOD: 4 to 8; also other channel counts with standard marks. S3M: up to 32. XM and MED: as many as the file has, up to 64"],
        ["Instruments", "MOD: 15 or 31. S3M: up to 99, 8 or 16 bits, mono or stereo (left half). XM: up to 128, with several samples per instrument, volume envelope and fade-out. MED: up to 63, also with samples for several octaves, hold and decay, synthesizer and hybrid sounds"],
        [
            "Effects",
            "the usual ones, including arpeggio, slides, vibrato, tremolo, sample offset, retrigger, note delay, pattern loop and tempo. MED: also several command pages, the 5–8 channel mode and tempo in beats per minute",
        ],
        ["File versions", "XM: 1.02 to 1.04. MED (also <code>.8med</code>): modules with the mark MMD0 to MMD3 (OctaMED and MED Soundstudio); of files with several songs the first one"],
        ["Not supported", "IT files, packed modules, the FLT8 variant, the oldest MED files (mark MED instead of MMD), MIDI instruments and backward samples in MED files, vibrato of the instrument and envelopes for the stereo position in XM files"],
    ],
    None,
    widths=[24, 76],
)
d.h2("From ALF songs")
d.p(
    "For playback alone no conversion is needed, because the player AMP plays ALF songs directly. A conversion is worthwhile if a song imitates drums, as many do. The original player is simulated and the parts are searched for drum sounds. Noise strokes and short, low tones with a fast decay are typical. These become samples, and the other parts keep their exact envelopes."
)
d.pre("""python3 mc16konv.py songs.1.po --song toccata --disk MYDISK.dsk         with samples
python3 mc16konv.py songs.1.po --song toccata --alf --disk MYDISK.dsk   unchanged copy""")
d.p("The second form copies a song without any change, for example from a ProDOS image to a DOS 3.3 disk.")
d.h2("Fitting into memory")
d.p(
    "Song and samples share 182 pages of 256 bytes (45 KB) in a computer with 64 KB, 120 pages (30 KB) with 48 KB and 329 pages (82 KB) with 128 KB. In the last case the samples need their space twice, except for 33 pages. ALF songs are small because the player calculates the envelopes. In the new format every change of volume is a stored event, so songs are larger: 1.7 times for “BIGCITY”, more than ten times for “Peter Piper”. If a song does not fit, the converter tries these measures in turn and stops at the first success:"
)
d.ul(
    "Store equal sections once. For MOD files several section lengths are tried (64, 32 and 16 rows), for MIDI 1, 2, 4 and 8 bars.",
    "Make fading notes coarser, in volume steps and in time (from 11 ms to 30 ms). The start of a note always stays accurate to 11 ms.",
    "Reduce the samples taken from a module to about two thirds of their memory, leaving out the least important ones, and use two toms instead of four.",
    "Make the fades coarser still, up to 80 ms.",
    "Cut the end of the song.",
    ol=True,
)
d.table(
    ["Test song", "48 KB", "64 KB", "128 KB"],
    [
        ["BIGCITY (MIDI, 101 s)", "first 48 s, 118 pages, grid 40 ms", "complete, 176 pages, grid 80 ms", "complete, 323 pages, grid 16 ms"],
        ["Ode to Joy (example, MIDI, 60 s)", "complete, 115 pages, grid 22 ms", "complete, 157 pages, grid 11 ms", "complete, 193 pages, grid 11 ms"],
        ["Sternenflug (example, MOD, 77 s, many repeats)", "complete, 105 pages, grid 11 ms", "complete, 105 pages, grid 11 ms", "complete, 106 pages, grid 11 ms"],
    ],
    "Converted songs on the three kinds of computer: pages for song and samples, and time grid of the fades.",
    widths=[31, 23, 23, 23],
)
d.p(
    "The converter reports the result, for example <code>Speicher 176 von 182 Seiten</code> (memory: 176 of 182 pages) and <code>Raster 80 ms</code> (time grid for fades). A line with <code>gekuerzt</code> means that something was shortened. <code>Text:</code> shows the description."
)
d.h3("Compressed files")
d.p(
    "On the disk, a song and its samples form one compressed file (Document 2, section 4). The player unpacks it while loading, so the memory limits above stay the same; compression saves space on the disk and loading time. Converted modules shrink to between one third and two thirds, because patterns and envelopes repeat."
)
d.table(
    ["Song", "Separate files", "One compressed file"],
    [
        ["module with 6 channels, 192 s, for 64 KB", "185 sectors", "69 sectors"],
        ["module with 8 channels, 185 s, for 128 KB", "296 sectors", "98 sectors"],
        ["MIDI file, 151 s, for 128 KB", "299 sectors", "120 sectors"],
        ["module with 16 channels, 181 s, for 128 KB", "327 sectors", "191 sectors"],
    ],
    "Space on the disk. A new disk with DOS 3.3 and MP8.MC has 437 free sectors.",
    widths=[50, 25, 25],
)
d.h2("The tool mc16werkzeug.py")
d.table(
    ["Command", "Function"],
    [
        ["<code>neu DISK.dsk [en] [MP8.MC] [AMP] [ohne-dos]</code>", "create a bootable disk with DOS 3.3, start menu and these players (without names: both), without songs; <code>en</code>: with English texts; <code>ohne-dos</code>: the first player starts without DOS"],
        ["<code>player DISK [en] [MP8.MC] [AMP]</code>", "put the current version of these players on a disk, remove the others and adapt the start menu; without names: the players that its songs need"],
        ["<code>neu DISK.po [en] [1600]</code>", "the same with ProDOS; the number of blocks is optional (1600 = 800 KB). Also <code>.hdv</code>"],
        ["<code>neu DISK [en] nur-songs</code>", "disk for songs only, without players and start menu, as DOS 3.3 or ProDOS disk for the second drive; 528 free sectors or 1593 free blocks"],
        ["<code>player DISK [en] nur-songs</code>", "remove the players and the start menu; <code>player</code> with names brings them back"],
        ['<code>ordner DISK.po "NAME"</code>', "ProDOS: create a directory"],
        ['<code>verschiebe DISK.po "NAME" [DIRECTORY]</code>', "ProDOS: move a file or directory to another directory, without DIRECTORY to the main one"],
        ["<code>uebernimm DISK SOURCE [DIRECTORY]</code>", "add all songs of another disk, compressed. Both may be DOS 3.3 or ProDOS disks; a directory only with ProDOS"],
        ["<code>dos DISK.dsk [en]</code>", "convert a disk without DOS to one with DOS 3.3 and start menu"],
        ["<code>liste DISK.dsk</code>", "show the directory and the free space"],
        ['<code>hole DISK.dsk "NAME" file</code>', "copy a file from the disk"],
        [
            '<code>setze DISK.dsk "NAME" file</code>',
            "copy a file to the disk, replacing one of the same name",
        ],
        ['<code>loesche DISK.dsk "NAME"</code>', "delete a file"],
        ["<code>packe DISK.dsk</code>", "compress all songs of a disk, each with its samples in one file"],
        ["<code>text song.bin song.txt</code>", "turn a song into readable text"],
        ["<code>song song.txt song.bin</code>", "turn the text back into a song"],
        ["<code>sample sound.wav sample.bin</code>", "turn a WAV file into a sample"],
        ["<code>wav sample.bin sound.wav</code>", "turn a sample into a WAV file"],
    ],
    None,
    widths=[42, 58],
)
d.p(
    "DOS 3.3 and ProDOS belong to Apple. The program takes them from the disks <code>ALFMP8.dsk</code> and <code>MP8.po</code>, which it looks for in its own folder and in <code>Binaries</code>."
)
d.p(
    "<b>ProDOS volumes</b> (<code>.po</code>, <code>.hdv</code>, <code>.2mg</code>) work with <code>liste</code>, <code>hole</code>, <code>setze</code> and <code>loesche</code> and with <code>--disk</code> of the converter. Songs have the same names as on a DOS 3.3 disk, if necessary with the directory in front, for example <code>ALF/M:SAINTS</code>. The converter writes into a directory with <code>--in-ordner NAME</code>. Names of ALF songs are cut to 15 characters, and only compressed songs are possible."
)
d.p(
    "To use your own sound, convert it with <code>sample</code> and store it on the disk under the name <code>SAMPLE &lt;name&gt;</code>. If you use an existing name such as <code>SAMPLE SNARE</code>, all songs on this disk that are not compressed play the new sound. Compressed songs contain their own copy; convert with <code>--getrennt</code> to exchange a sample and compress afterwards with <code>packe</code>."
)
d.h2("ALF songs, MIDI and MP3: alfconv.py")
d.p("This older tool works with the original ALF format in both directions and supports both cards.")
d.pre("""python3 alfconv.py liste songs.1.po                      list the songs of a disk
python3 alfconv.py nach-midi songs.1.po -o midi --mp3    ALF to MIDI, with MP3
python3 alfconv.py nach-alf song.mid --karte mc1 -o alf  MIDI to ALF for the MC1
python3 alfconv.py nach-mp3 song.alf --karte mc16        sound of the card as MP3""")
d.p(
    "The option <code>--karte</code> selects the card: <code>mc1</code>, <code>mc16</code> or <code>beide</code> (both)."
)
d.ul(
    "<b>ALF to MIDI.</b> The original player is simulated in steps of one time period. Loudness curves become expression controllers and quarter tones become pitch bends. Drums are recognised from noise, pitch and decay, and moved to channel 10.",
    "<b>MIDI to ALF.</b> Notes are assigned to parts and envelopes chosen by instrument. Drums are imitated: on the MC1 with noise and tones, on the MC16 only with tones. Snare, hi-hat and cymbals are therefore missing on the MC16. Repeated passages become subroutines.",
    "<b>Card simulation.</b> The MP3 output models the sound chips of the MC1 or MC16. It does not include the room or the tone controls of a real system.",
)
d.h2("Converting on the Apple II: MIDI2ALF")
d.p(
    "The disk <code>MIDI2ALF.dsk</code> converts MIDI files without a PC. It is an Applesoft BASIC program with a machine-language part for speed and runs under DOS 3.3."
)
d.p(
    "For copyright reasons the published disk does not contain DOS 3.3. Boot your own DOS 3.3 disk first, then insert <code>MIDI2ALF.dsk</code> and type <code>RUN HELLO</code>. A bootable disk with your own MIDI files is made on the PC, with DOS taken from a disk of yours:"
)
d.pre("python3 diskette.py MYMIDI.dsk song1.mid song2.mid --dos MY_DOS33.dsk")
d.table(
    ["Property", "Value"],
    [
        ["Computer", "Apple II+ with 48 KB, or IIe with 64 or 128 KB"],
        ["Result", "ALF song <code>M:NAME</code> for the MC1 or MC16"],
        ["Size", "up to 2,121 notes, with 128 KB up to 4,700"],
        ["Input", "MIDI files of format 0 or 1 as DOS files of type B, at most 65,000 bytes"],
    ],
    None,
    widths=[20, 80],
)
d.p(
    "The program asks for the card, drums, drives, file and song name, and shows the progress during the conversion. It is simpler than the PC version: tempo changes are averaged, there are no quarter tones and no subroutines, and envelopes depend only on the instrument group. It cannot produce songs with samples or read MOD files, because the memory of the Apple II is too small for that work. MP8 plays its ALF songs directly."
)
d.h3("English disk with menu: ALFMUSIC.dsk and ALFMP8.dsk")
d.p(
    "This disk combines MIDI2ALF and the players AMP and MP8.MC, all with English texts. A menu starts the programs and shows a description. Four short MIDI files and three songs for the player are included. The menu appears after booting, or after <code>RUN HELLO</code> if the disk has no DOS. <code>ALFMP8.dsk</code> has the same content and contains DOS 3.3, so it is bootable. The following command makes such a disk with your own DOS:"
)
d.pre("python3 build_dos_disk.py ALFMUSIC.dsk --dos MY_DOS33.dsk")
d.h2("How the results were checked")
d.table(
    ["Test", "Result"],
    [
        [
            "Tracker simulation compared with the reference program libopenmpt, 11 modules",
            "9 with a spectral similarity of 0.96 to 0.999; 2 deviate audibly (0.63 and 0.78)",
        ],
        [
            "The same comparison for 5 S3M files, with the slightly different speed of the reference program corrected",
            "spectral similarity 0.97 to 0.996",
        ],
        [
            "XM files compared with libopenmpt: 15 pieces of music with 4 to 24 channels",
            "spectral similarity 0.95 to 0.997",
        ],
        [
            "MED files compared with the player library libxmp: 9 pieces of music, MMD0, MMD1 and MMD3, one with synthesizer sounds",
            "spectral similarity 0.987 to 1.0",
        ],
        ["The effects of MED files one by one, 36 short test files, compared with libxmp", "pitch and loudness follow the same course"],
        ["Compressed songs unpacked by the PC program and by MP8 in the emulator", "identical to the original"],
        ["Converted songs played by MP8.MC in the emulator", "every write to the cards as predicted"],
        ["Song to text and back", "same events, repeats preserved"],
        ["Player simulation for ALF songs", "30 songs within 39 ms of the original program"],
    ],
    None,
    widths=[52, 48],
)
d.note(
    "<b>State of testing (December 2026).</b> The checks above were made in simulations and in the emulator. Converted songs also play correctly on a real Apple IIe with 128 KB and three MC16 cards. This includes S3M files. Songs from XM and MED files have so far been played only in the emulator."
)

d.h2("Files in the repository")
d.table(
    ["File", "Content"],
    [
        ["<code>PC Tools/</code>", "converter and tools with the drum samples, ready to use"],
        ["<code>…/dos33.py, midifile.py</code>", "disk images and MIDI files, used by all other programs"],
        ["<code>Apps/</code>", "VMM Disk Studio, the same converter with a window, and VMM Editor (section 13)"],
        ["<code>Binaries/MIDI2ALF.dsk</code>", "converter for the Apple II (section 10)"],
        ["<code>Binaries/ALFMUSIC.dsk</code>", "English disk with menu, converter and player (section 10); <code>ALFMP8.dsk</code>: the same with DOS 3.3"],
        ["<code>Binaries/Examples/</code>", "a MIDI file, a module and an ALF song to try"],
        [
            "<code>Source Code/MIDI2ALF/</code>",
            "sources of the Apple II converter, and <code>diskette.py</code>",
        ],
        [
            "<code>Source Code/DOS 3.3 Disk/</code>",
            "menu, description and build program of <code>ALFMUSIC.dsk</code>",
        ],
        ["<code>Source Code/Demo Songs/</code>", "programs that create the demo songs and examples"],
        ["<code>Source Code/Tests/</code>", "comparison with libopenmpt, checks in the emulator"],
    ],
    None,
    widths=[42, 58],
)

d.h2("The VMM Editor and files .VME")
d.p(
    "VMM Editor in the folder <code>Apps</code> shows a song as notes. The converter first makes timelines of tones and volumes for every voice, independent of the memory (section 7). The editor takes them at this point, so that all notes and envelopes are still there. <code>PC Tools/vme.py</code> turns them into notes and back. The import shortens nothing: samples have their full length, and all extra voices are there. Only the export fits the song into the memory of 48, 64 or 128 KB, by the same rules as the converter: shorter samples, no extra voices, coarser fades, and as the last means a shorter song."
)
d.p(
    "<b>Instruments.</b> Every instrument has one envelope. An imported source becomes one instrument; if some of its notes have a clearly different course, they get instruments of their own (B, C, D). Extra voices are marked with +. The import smooths the envelope: it takes the median of all notes, lets the curve rise once and fall once, and keeps at most five corner points if possible. Beats and tremolo of a sample disappear, because they sound restless as square waves and need much memory. A note then contains only its instrument and its loudness. With the choice “exactly as in the original” every note keeps its own course until somebody edits the envelope; the result then has the same notes as that of the converter."
)
d.p(
    "<b>Loudness.</b> Envelopes and volume curves are linear in the amplitude. The editor multiplies the envelope of the instrument, the loudness of the note and the volume curve of the voice, and turns only the result into the nearly logarithmic volume steps of the card. Changes of less than 1 dB within a note are left out. The export calculates the envelope of a sample into its waveform, so the Apple II has nothing to do for it, and every sample is stored once. Sample tracks have no volume curve, because the player has no volume for samples; a softer version of a sample is a copy of its instrument with a lower envelope."
)
d.p(
    "A file <code>.VME</code> is a ZIP archive with <code>song.json</code> and the samples as WAV files with 16 bits. Times are microseconds from the start of the song."
)
d.table(
    ["Entry in song.json", "Meaning"],
    [
        ["<code>vme</code>", "version of the format, 3; files of the versions 1 and 2 (VMM Editor 1.0 and 1.1) can still be read"],
        ["<code>titel, text</code>", "title and up to four lines of description"],
        ["<code>karten</code>", "number of cards"],
        ["<code>stereo, spuren</code>", "side (L, M, R) of every voice, the most important one first, and of every sample track"],
        ["<code>ende</code>", "length of the song"],
        ["<code>teile, raster</code>", "places at which the song may be divided into sections, in several choices; grid of the original"],
        ["<code>instrumente</code>", "number, name, colour, envelope as [time, 0 to 1000], fade at the end, sample or null, does the envelope apply, extra voice, envelope as imported"],
        ["<code>kennlinien</code>", "volume curves: voice, points as [time, 0 to 1500], 1000 = unchanged"],
        ["<code>noten</code>", "notes: voice, start, length, instrument, loudness, accuracy on the grid, tones as [time, divisor], own course as [time, 0 to 255] or null; the times count from the start of the note"],
        ["<code>samples, schlaege</code>", "names of the samples in the order of the WAV files; strokes: track, start, instrument"],
    ],
    "Content of a file .VME.",
    widths=[26, 74],
)
d.p(
    "<b>Reading songs for MP8.</b> MP8S and MP8C files contain only divisors and volume steps. The editor starts a note where the volume rises by more than 10 steps, or where the tone changes by more than 0.8 semitones; faster changes than every 70 ms count as an arpeggio within the note. Bars and instruments are missing, and there may be more notes than in the original. Use the original file whenever you have it."
)
