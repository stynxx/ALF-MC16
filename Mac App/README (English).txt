MC16 Disk Studio 1.2
====================
Converts MIDI, MOD and ALF music for the ALF MC16 and edits disks for
Player 8. The language can be switched at the top right (Sprache > English).


1. Build the app (once)
-----------------------
You need Python 3.9 to 3.14 and an internet connection.
If Python is missing: install it from https://www.python.org/downloads/macos/

  a) Put this folder in a permanent place, for example "Documents".
  b) Open the program "Terminal".
  c) Type bash and a space, drag the file "App bauen.command" into the
     Terminal window and press Return.

The script loads the libraries it needs (about 150 MB) into the folder
".umgebung" and then builds "MC16 Disk Studio.app". The rest of your system
is not changed. You can drag the app to "Applications" and then delete this
folder.

The Terminal is needed because macOS blocks downloaded scripts when they are
double-clicked.

If the build fails: use "Ohne Bauen starten.command" in the same way. The
program then runs directly, without an app.


2. Use
------
Music is on the left, the disk on the right.

  1. Drop music files on the left side. They are converted at once.
  2. "Listen" plays a calculated preview.
  3. Choose "New" or "Open" on the right, or drop a disk image there.
  4. "Add to disk", then "Save".

Settings for the selected file:
  Title        name in the menu of the player (at most 21 characters)
  Sound        tones and samples: new format with samples
               tones only: new format without samples
               classic ALF song: needs little space, no samples
  Pitch        moves all square-wave tones by whole octaves
  Fullness     for MOD files: "fuller" adds free square-wave voices as a
               fifth, octave or chord tone. This needs memory, long pieces get
               shorter. "Simple" leaves them out. "Automatic" uses them only
               if the piece does not get shorter.
  Channels     for MOD files: channels without a tick are left out
  At most      shortens long pieces (MOD and ALF)
  Instruments  for MOD files: each instrument as a sample, as a tone or not at
               all ("leave out")
Every change starts a new conversion.

An ALF disk (.dsk, .do, .po) dropped on the left: select songs from it and
use them unchanged.

Songs on the disk can be played, renamed, exported and deleted. Deleting a
song also removes the samples that no other song needs. "Edit > Undo" takes
changes back.

Nothing is written until you save. The first time an existing disk is saved,
the old version stays next to it as ".dsk.bak".


3. Good to know
---------------
- "memory 160 of 182" is the number of memory pages the song needs on the
  Apple II. Songs that are too long are shortened, and the program says so.
- If the program reports an old boot sector, that disk hangs in real drives.
  "Update player" repairs it and keeps the songs.
- On demo disks with a title picture the first song is the title music. The
  program warns you before it is deleted or replaced.
- DOS 3.3 images of 140 KB (.dsk, .do) can be edited, ProDOS images cannot.
- The preview is calculated. Real cards can sound slightly different.

Origin and licence of the drum samples: programm/THIRD_PARTY.md
