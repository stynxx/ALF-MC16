# Third-party content

## Instrument samples: GNU GPL version 2

The drum, bass and piano samples were rendered from the General MIDI SoundFont **TimGM6mb** by Tim Brechbill (2004)
and David Bolton (2010), which is published under the GNU General Public License, version 2
([full text](LICENSES/GPL-2.0.txt)). The source file `TimGM6mb.sf2` is available from the Debian package
`timgm6mb-soundfont` and from the MuseScore project.

Affected files:

- `Source Code/PC Tools/Samples/*.bin` and the copy in `Binaries/PC Tools/Samples`
- `Source Code/Demo Songs/Samples/BASS *.bin` and `KLAVIER *.bin`
- the same samples on `MC16PLAYER8.dsk`, `MC16SONGS.dsk` and `ALFMUSIC.dsk` in `Binaries`, and in `Binaries/Examples/sternenflug.mod`
- the copy in `Mac App/programm/tools/Samples`, and the drum samples on the disks in `Demos` and on `ALFMP8.dsk`

How they were made: single notes and piano chords rendered with FluidSynth without reverb and chorus, cut to 0.05 to 0.26 s, faded
out, resampled to 13,790 Hz and coded for the DAC-76 (Document 2, section 3). General MIDI keys: bass drum 36, snare 38,
clap 39, closed hi-hat 42, open hi-hat 46, cymbal 49, toms 50, 48, 45, 41. Bass: program 34, piano: program 1.
The files `SYNTH *.bin` are not affected. `modsong.py` computes them from sawtooth waves.

## ALF Products Inc.

Source: **ALF Products Inc.** The company no longer exists. The owner of this repository has the permission of the
rights holder to use, change and distribute the ALF material as long as the source is named. This covers:

- the original software (`Binaries/ALF MC16 Software.woz`) and the manual in `ALF Manuals`
- the ALF songs on the disks in `Demos`, written or arranged by Craig Crossman. "When the Saints Go Marching In" is
  traditional; "William Teller" is based on G. Rossini (public domain)

The player for ALF songs is an independent implementation of the procedure described in the manual.

## Music

- "Sternenflug" and "Drei Samples" are original pieces made for this project.
- "Ode to Joy" (L. v. Beethoven), "Jingle Bells" (J. Pierpont), "Silent Night" (F. X. Gruber) and "Frère Jacques"
  are in the public domain; the arrangements were made for this project.

## Not part of the generated files

- **Apple DOS 3.3** and the Apple ROMs. `MIDI2ALF.dsk` and `ALFMUSIC.dsk` therefore need your own DOS 3.3 disk, and the tests need
  your own ROM images. The player disks do not use DOS; they contain their own disk routine. Exception: `ALFMP8.dsk`
  is bootable and contains **DOS 3.3, copyright Apple Computer, Inc.** It is not covered by the licence of this project
  and is included only so that the disk starts on historic computers.

Names of products are used only to describe compatibility.
