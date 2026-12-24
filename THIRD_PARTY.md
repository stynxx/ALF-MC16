# Third-party content

## Instrument samples: GNU GPL version 2

The drum, bass and piano samples were rendered from the General MIDI SoundFont **TimGM6mb** by Tim Brechbill (2004)
and David Bolton (2010), which is published under the GNU General Public License, version 2
([full text](LICENSES/GPL-2.0.txt)). The source file `TimGM6mb.sf2` is available from the Debian package
`timgm6mb-soundfont` and from the MuseScore project.

Affected files:

- `Source Code/PC Tools/Samples/*.bin` and the copy in `Binaries/PC Tools/Samples`
- `Source Code/Demo Songs/Samples/BASS *.bin` and `KLAVIER *.bin`
- the same samples on `Binaries/MC16PLAYER8.dsk` and `Binaries/MC16SONGS.dsk`, and in `Binaries/Examples/sternenflug.mod`

How they were made: single notes and piano chords rendered with FluidSynth without reverb and chorus, cut to 0.05 to 0.26 s, faded
out, resampled to 13,790 Hz and coded for the DAC-76 (Document 2, section 3). General MIDI keys: bass drum 36, snare 38,
clap 39, closed hi-hat 42, open hi-hat 46, cymbal 49, toms 50, 48, 45, 41. Bass: program 34, piano: program 1.
The files `SYNTH *.bin` are not affected. `modsong.py` computes them from sawtooth waves.

## Music

- "Sternenflug" and "Drei Samples" are original pieces made for this project.
- "Ode to Joy" is by L. v. Beethoven (public domain); the arrangement was made for this project.

## Deliberately not included

- **Apple DOS 3.3** and the Apple ROMs. `MIDI2ALF.dsk` therefore needs your own DOS 3.3 disk, and the tests need
  your own ROM images. The player disks do not use DOS; they contain their own disk routine.
- **ALF software, ALF songs and the ALF manual.** The player for ALF songs is an independent implementation of the
  procedure described in the manual.

Names of products are used only to describe compatibility.
