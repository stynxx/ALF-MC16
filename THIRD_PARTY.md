# Third-party content

**Deutsch, kurz gefasst:** Verbindlich sind die englischen Angaben und Lizenztexte unten.

- **Schlagzeug- und Klavier-Samples** stammen aus dem SoundFont TimGM6mb von Tim Brechbill und David Bolton (GNU GPL, Version 2).
- **Originalsoftware, Handbuch und ALF-Songs** stammen von **ALF Products Inc.** und sind mit Erlaubnis des Rechteinhabers enthalten, solange die
  Quelle genannt wird.
- **Die Regeln für OctaMED-Dateien** folgen den Quellen von OpenMPT (BSD-Lizenz) und libxmp (MIT-Lizenz).
- **DOS 3.3 und ProDOS** gehören Apple Computer, Inc. Sie fallen nicht unter die Lizenz dieses Projekts und sind nur enthalten, damit die Disketten
  auf historischen Rechnern starten.
- **Nicht enthalten** sind die ROMs von Apple.

## Instrument samples: GNU GPL version 2

The drum and piano samples were rendered from the General MIDI SoundFont **TimGM6mb** by Tim Brechbill (2004)
and David Bolton (2010), which is published under the GNU General Public License, version 2
([full text](LICENSE)). The source file `TimGM6mb.sf2` is available from the Debian package
`timgm6mb-soundfont` and from the MuseScore project.

Affected files:

- `PC Tools/Samples/*.bin`
- the drums and piano chords in `Source Code/Demo Songs/*.vme`
- the same samples on `MP8.dsk`, `MC16SONGS.dsk` and `ALFMUSIC.dsk` in `Binaries`, and in `Binaries/Examples/sternenflug.mod`
- the same samples on `MP8.po`
- the copy in the ZIP file of the apps (`programm/tools/Samples`), and the drum samples on the disks in `Demos` and on `ALFMP8.dsk`

How they were made: single notes and piano chords rendered with FluidSynth without reverb and chorus, cut to 0.05 to 0.26 s, faded
out, resampled to 15,945 Hz and coded for the DAC-76 (Document 2, section 7), see `Source Code/Samples/make_samples.py`. General MIDI keys: bass drum 36, snare 38,
clap 39, closed hi-hat 42, open hi-hat 46, cymbal 49, toms 50, 48, 45, 41. Piano: program 1.
The synthesizer sounds in these songs are not affected. They were computed from sawtooth waves.

## ALF Products Inc.

Source: **ALF Products Inc.** The company no longer exists. The owner of this repository has the permission of the
rights holder to use, change and distribute the ALF material as long as the source is named. This covers:

- the original software (`Binaries/ALF MC16 Software.woz`) and the manual in `ALF Manuals`
- the ALF songs on the disks in `Demos` and on `Binaries/MP8.po`, written or arranged by Craig Crossman. "When the Saints Go Marching In" is
  traditional; "William Teller" is based on G. Rossini (public domain)

The player for ALF songs is an independent implementation of the procedure described in the manual.

## Rules for OctaMED files: OpenMPT and libxmp

`PC Tools/tracker.py` is a program of its own. For OctaMED files, the tables of tempos and of samples for several octaves
and the rules for hold, decay and synthesizer sounds follow the sources of [OpenMPT](https://openmpt.org) (BSD licence)
and [libxmp](https://github.com/libxmp/libxmp) (MIT licence, copyright 1996-2026 Claudio Matsuoka and Hipolito Carraro Jr).
Licence of OpenMPT:

> Copyright (c) 2004-2026, OpenMPT Project Developers and Contributors
> Copyright (c) 1997-2003, Olivier Lapicque
> All rights reserved.
>
> Redistribution and use in source and binary forms, with or without
> modification, are permitted provided that the following conditions are met:
>     * Redistributions of source code must retain the above copyright
>       notice, this list of conditions and the following disclaimer.
>     * Redistributions in binary form must reproduce the above copyright
>       notice, this list of conditions and the following disclaimer in the
>       documentation and/or other materials provided with the distribution.
>     * Neither the name of the OpenMPT project nor the
>       names of its contributors may be used to endorse or promote products
>       derived from this software without specific prior written permission.
>
> THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
> AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
> IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
> DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
> FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
> DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
> SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
> CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
> OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
> OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

Licence of libxmp:

> Permission is hereby granted, free of charge, to any person obtaining a
> copy of this software and associated documentation files (the "Software"),
> to deal in the Software without restriction, including without limitation
> the rights to use, copy, modify, merge, publish, distribute, sublicense,
> and/or sell copies of the Software, and to permit persons to whom the
> Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in
> all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
> THE SOFTWARE.

## Music

- "Sternenflug" and "Zwei Samples" are original pieces made for this project.
- "Ode to Joy" (L. v. Beethoven), "Jingle Bells" (J. Pierpont), "Silent Night" (F. X. Gruber) and "Frère Jacques"
  are in the public domain; the arrangements were made for this project.

## Not part of the generated files

- **Apple DOS 3.3** and the Apple ROMs. `MIDI2ALF.dsk` and `ALFMUSIC.dsk` therefore need your own DOS 3.3 disk, and the tests need
  your own ROM images. The disks `ALFMP8.dsk`, `MP8.dsk` and `MC16SONGS.dsk`, the disks in `Demos`, and new disks made with the tools and VMM Disk Studio,
  are bootable and contain **DOS 3.3, copyright Apple Computer, Inc.** It is not covered by the licence of this project
  and is included only so that the disks start on historic computers. The player itself does not use DOS while it runs.

- **Apple ProDOS 8.** `MP8.po` and new ProDOS volumes made with the tools and VMM Disk Studio are bootable and contain the start
  blocks, `PRODOS` and `BASIC.SYSTEM` of **ProDOS 2.4.3, copyright Apple Computer, Inc.**, continued by John Brooks
  ([ProDOS-8/ProDOS8-Releases](https://github.com/ProDOS-8/ProDOS8-Releases)). The same applies as for DOS 3.3.

Names of products are used only to describe compatibility.
