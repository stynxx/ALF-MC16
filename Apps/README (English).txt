VMM Disk Studio 4.4 and VMM Editor 2.2       (2026) VMM - Vintage Micro Music
==========
Earlier names: MC16 Disk Studio, VMM Studio.
For macOS, Windows and Linux.
Converts MIDI files, modules (MOD, S3M, XM, MED) and ALF songs for the ALF
MC16 and edits disks for the players MP8.MC (songs with samples) and AMP
(original ALF songs). VMM Editor changes notes, envelopes and samples of a
song, see section 3. The language can be
switched at the top right (Sprache > English).


1. Build the apps (once)
------------------------
You need Python 3.9 to 3.14 and an internet connection.
If Python is missing: install it from https://www.python.org/downloads/
Put this folder in a permanent place, for example "Documents". If you
downloaded the repository, keep all of it: the app needs the folder
"PC Tools" next to this one.

macOS    a) Open the program "Terminal".
         b) Type bash and a space, drag the file "build.command" into the
            Terminal window and press Return.
         This builds "VMM Disk Studio.app" and "VMM Editor.app". You can
         drag both to "Applications"
         and then delete this folder. The Terminal is needed because macOS
         blocks downloaded scripts when they are double-clicked.

Windows  Double-click "build.bat". This builds the folders "VMM Disk Studio"
         and "VMM Editor", each with a program of the same name. Keep each
         folder together; you can move it. If Windows shows a warning about an
         unknown publisher: "More info", then "Run anyway".

Linux    Run: bash build.command
         This builds the folders "VMM Disk Studio" and "VMM Editor".
         For sound one of paplay, pw-play or aplay is needed.

The script loads the libraries it needs (about 150 MB) into the folder
".umgebung". The rest of your system is not changed.

If the build fails: use "start.command" (macOS, Linux) or "start.bat"
(Windows) in the same way. VMM Disk Studio then runs directly, without
an app. For VMM Editor use "start_editor.command" or "start_editor.bat".


2. Use of VMM Disk Studio
-------------------------
Three columns: import, edit, save.

  1. Import: drop music files there, also several at once.
     "Listen to the original" plays the file before the conversion. MIDI
     files contain only notes, their sound is simplified here.
  2. Edit: settings for the selected piece. "Convert" converts the selected
     pieces, "Convert all" below the list all that are new or changed.
     "Listen" plays the result as it should sound on the Apple II.
  3. Save: choose "New" or "Open", or drop a disk image there. Then "Add to
     disk" and "Save".

A click into the bar at the bottom jumps to another position.

General settings, for all pieces; the program remembers them:
  Cards        1, 2 or 3 ALF MC16. The converter arranges the piece for 3, 6 or 9
               channels. Other cards are listed, but not available yet.
  Computer     memory of the Apple: 48K (II+), 64K or 128K. The song also runs
               on every larger one. Most songs fit into 48K; then this setting
               makes no difference. Songs with long samples sound much better
               in the version for 128K.

Settings for the selected file:
  Title        name in the menu of the player (at most 21 characters)
  Sound        tones and samples: new format with samples
               tones only: new format without samples
               classic ALF song: needs little space, no samples
  Description  up to four lines that the player shows below the list. They come
               from the file (MOD: names of the instruments, MIDI: texts and
               track names) and can be changed.
  Part         start and end, for example 0:12.5 to 2:30. "here" takes the
               position that is being played.
  Pitch        moves all square-wave tones by whole octaves
  Fullness     for modules: "automatic" adds free square-wave voices as a fifth,
               octave or chord tone if there is room. "Simple" leaves them out.
  Envelope     for modules: "accented start" gives samples of even loudness a
               classic envelope, so that repeated notes do not merge
  Priority     what matters if the song does not fit into the memory. More
               complex: long samples, but up to a third may be missing at the
               end. Longer: the whole song if possible, with short samples or
               none, and with fewer voices if necessary. Balanced: in between.
               If everything fits, all sound the same.
  Channels     for modules and MIDI: channels without a tick are left out
  Instruments  for modules: each instrument as a sample or as a tone. A tick at
               "Mute" leaves it out. "Position" shows after the conversion where
               it is heard: L left, M middle, R right, "L+R" on both sides.
Changes take effect with the next "Convert". Until then the list shows
"changed": the last result can still be played, but not be put on the disk.

An ALF disk (.dsk, .do, .po) dropped on the import field: select songs from it
and use them unchanged.

Song and samples are always one compressed file. The list shows the kind of
each file as the player does: MP8 with 48K, 64K or 128K (the smallest memory
that is enough), or ALF for original ALF songs. Songs marked "old" are from
versions before MP8.MC 2.1. The present player does not play them: convert the
music file again. The earlier player and programs are in the folder "Archiv"
of the project.

"Load files" puts finished files on the disk without a conversion: exported
songs (.bin) and ALF songs (.alf). You can also drop them on the list.

Songs on the disk can be played, renamed, exported and deleted.
"Edit > Undo" takes changes back.

Nothing is written until you save. The first time an existing disk is saved,
the old version stays next to it as ".dsk.bak".


3. VMM Editor
-------------
Open a file or drop it on the window:
  - MIDI, modules (MOD, S3M, XM, MED) and ALF songs (.alf). A dialog asks for
    the number of cards and the sound. Nothing is shortened here. Every
    instrument gets one smoothed envelope.
  - .VME: your work in the format of the editor. Save in this format to
    continue later. Files from version 1.2 on can be read.
  - .bin: finished songs for MP8.MC from version 2.1 on. They contain the notes,
    instruments and samples, but not the names of the instruments.

Every voice is a lane, every bar a note. It shows the name of the tone, the
instrument and the volume; "~" means that the tone changes within the note
(arpeggio, slide). The sample tracks are below, at most two. The import puts
them on the left and on the right; click L, M or R at the beginning of a track
to move it to another card. Older files with three sample tracks get two when
they are opened.
  Click          select; with Shift several; from empty space draw a frame
  Drag           move, also to another voice; at the right end: length
  Double click   into empty space: new note, on a note: hear it
  Arrow keys     up and down: semitone, with Shift octave; left and right:
                 along the grid, with Shift in steps of 11 ms
  Delete, Space  delete; play from the cursor
  Ctrl or Cmd    with the mouse wheel: zoom; with C, X, V, Z, A as usual;
                 with I: select all notes with this instrument
At the left: side of the voice (L, M, R as a menu), loudspeaker (mute), S (only
this voice).

Instruments: the list at the top right contains all instruments, tones and
samples, each with its colour. A double click opens the window of an instrument
with its envelope, which applies to all of its notes. Samples have an envelope
as well; the export calculates it into the waveform, and every sample is stored
only once. If the envelope of a sample ends at 0, the silence after it needs no
memory. For a softer version make a copy of the instrument and lower its
envelope. "Assign" gives the selected instrument to the selected notes, "New"
makes a copy, a new tone or a new sample instrument. Instruments with "+" are
extra voices for a fuller sound.

Volume curves: the line below each voice changes its volume in the course of the
song. A click sets a point, drag it to move it, the right mouse button removes
it. The dotted line is 100 %, the top 150 %. All curves are linear.

A voice plays only one note at a time: a note ends at the latest where the
next one starts.

"Memory" shows for 48K, 64K and 128K how many kilobytes the song needs or how
many are too much, and which computers it runs on. The tool tip divides the
value into notes and samples. It is calculated in the background after each
change. The editor shortens nothing by itself, neither the song nor the
samples: if a song is too large, you decide what to leave out. "Export" writes
the song for MP8.MC as it is, to one file for the smallest computer that has
room for it and all larger ones. VMM Disk Studio puts it on a disk with "Load
files".

Loading your own WAV files and editing samples will come in a later version.


4. Good to know
---------------
- "memory 20 of 44.25 K" is the memory the song needs on the Apple II. The
  converter always reads the whole piece, one hour at most. If it does not fit
  into the memory, the end is left out: the list then shows "⚠︎" in front of
  the length, and the middle for example "8:02 of 10:15".
- There are two players: MP8.MC plays songs with samples, AMP plays original
  ALF songs. A new disk gets those that your songs need. You can select them
  above the list of files. If one is missing, the program says so. Without any
  tick the disk contains only songs. On the Apple, A and M change between them.
- New disks contain DOS 3.3, a start menu (HELLO), the players as files
  and your songs. Common programs can copy them. Older disks that start
  MP8 without DOS are converted with "Edit > Convert to a DOS 3.3 disk";
  this needs 11 K more.
- The player on a new disk uses the language of the program. You can change
  it above the list of files ("Player language").
- If the program reports an earlier player, "Update player" puts the current
  versions of MP8.MC and AMP on the disk and keeps the songs. Songs in
  the earlier format cannot be played after that.
- On older demo disks with a title picture (before 26 December 2026) the
  first song is the title music. The program warns you before it is deleted
  or replaced. Newer ones have the title in files of its own (INTRO).
- "New" asks for the kind of disk: DOS 3.3 (140 KB, for the Disk II) or
  ProDOS (800 KB, for 3.5-inch drives, hard disks and memory cards, 64K or
  more). Without the tick "With player and start menu" you get a disk for
  songs only. It has more space but does not boot: put it into drive 2 and
  press D in the player. The program opens .dsk, .do, .po, .hdv and .2mg.
- ProDOS disks can have folders: "New folder", a double click opens one, ".."
  leads back, "Move" puts files and folders into another folder. New songs go
  into the folder that is open. Names of ALF songs have at most 15 characters.
- "Edit > Add the songs of another disk" copies all songs of another image,
  for example of your .dsk files.
- The preview is calculated. Real cards can sound slightly different.

Origin and licence of the drum samples: THIRD_PARTY.md
