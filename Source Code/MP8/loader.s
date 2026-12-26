; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - part 1: loader, assignment to the cards, preparation of the event stream
;
; Documentation: "4 MP8 Manual and Internals.pdf"
;   loading a song (HOLEN, SLAD)       section 4, figure 2
;   assignment to 1-3 cards            section 5 (KARTE, KONF, KANAL, ZUTEIL)
;   mixtures of two samples            section 5 (GLEICH, MISCH)
;   memory map                         section 6, figure 4
; File format: "2 MC16 Song and Sample Format.pdf", section 4 (codes $00-$90: table 3)
; With a language card it runs at $F100-$FDFF, which is always visible; bank 1 holds menu.s and alf_player.s,
; bank 2 samples. With 48K all of this lies at the end of main memory. build_player.py assembles both forms and
; sets PROG, TEIL2, BNKA, BNKB, LCANF, BUF, DIR and DIRG; setup.s chooses the form at the start.
; Lines between ;#IF and ;#END are only for one version: DOS or PRODOS (disk_prodos.s, dir_prodos.s), MP8 = player MP8.MC for
; songs with samples or AMP = player for original ALF songs. ;#INSERT x takes the lines of x_dos.s or x_prodos.s.
; KO = number of bytes in front of the content of a song file: 4 with DOS 3.3 (address, length), none with ProDOS.
; Songs for 128K (MC16SONG4) lie half in main and half in auxiliary memory, at the same addresses.
;
; Label names are abbreviated German words. A few that help: HOLEN = fetch, SUCHE = search,
; OEFFNE = open, LESEN = read, KARTE = card, STIMME = voice, SPUR = track, LAUT = volume,
; TON = tone, BINDE = bind (insert the hardware addresses), VERSCH = shift, EINST = set up.
; Zero page and tables, shared by all parts
;#IF DOS
LT     = $F0
LS     = $F1
;#END
LW     = $F2              ; current drive 0/1
;#IF DOS
CP     = $F3
;#ELSE
BLK    = $F0              ; block to read, see boot_prodos.s
UNIT   = $F3
HALB   = $F4              ; next half of the block in BUF
DIRB   = $F5              ; first block of the directory
SKIP   = $F7              ; entries of the directory in front of the list
;#END
PTR    = $E0
SCR    = $E2
NC     = $E4              ; number of cards selected, 1-3
ST     = $E5              ; first slot
WAS    = $E6              ; loaded song (directory number), $FF = none
ALT    = $E7              ; slot the event stream currently points to
WDH    = $E8              ; go on with the next song at the end
KAN    = $E9
KRT    = $EA
KN     = $EB
TMP    = $EC
CNT    = $ED
IDX    = $EE
OFF    = $EF              ; card in use for single-card songs
MC     = $D0
MK     = $D3
VLO    = $D6
CLO    = $D9
AHI    = $DC
EST    = $DF
EK     = $C0              ; <>0: song plays on one card (EINZELKARTE)
SEITEN = $C1              ; pages of code bytes
VLS    = $C2              ; first page of values
TI     = $C3              ; index into the track/sector list
BO     = $C4              ; read position in BUF
LEN    = $C5
ZIEL   = $C7
MP     = $C9              ; next free page in main memory
LCP    = $CA              ; next free page in the language card
SN     = $CB              ; sample number
NP     = $CC
DN     = $CE              ; number of directory entries
DI     = $CF
SQ     = $B0
OBEN   = $B2              ; first visible entry
WAHL   = $B3              ; selected entry
LN     = $B4              ; number of songs in the list
PACKT  = $B7              ; <>0: song and samples are compressed in one file
NLIT   = $8E              ; single bytes left
ART    = $B5
LOOP   = $B6              ; <>0: the next song follows
PAN    = $99              ; 0: lowest slot is left, 1: right
VN     = $9A              ; number of voices
TN     = $9B              ; number of sample tracks
NE     = $9C              ; cards in use
CN     = $9D              ; number of square-wave channels
EIGEN  = $9E              ; <>0: every track has its own DAC
MXN    = $9F              ; number of mixtures
UC     = $A0              ; channels used by samples, per card (3)
V      = $A3
C      = $A4
FREI   = $A5
S1     = $A6
S2     = $A7
T1     = $A8
K1     = $A9
BNK    = $90              ; bank being processed: 0 main, 1 auxiliary
BTB    = $91              ; page of the bank table for the engine; STILLE = song in main memory only
NLW    = $92              ; drive and
NCS    = $93              ; controller (slot * 16) to change to
BED    = $94              ; memory class a song needs
BLEIB  = $AF              ; <>0: started by the other player (set by setup.s)
MEM    = $98              ; memory class of the computer: 0 = 48K, 1 = 64K, 2 = 128K (set by setup.s)
NPL    = $95              ; last step of the page order that is used
STUFE  = $96              ; clock: steps of the page order per entry (1 or 2), 0 = no clock
INF    = $97              ; <>0: four lines of text follow the song data
ZT1    = $28              ; clock digits, as in the engine: seconds, tens, minutes
ZT2    = $29
ZT3    = $2A
SPG    = $50              ; first page of each sample (24)
NAM    = $70              ; name to search for (21)
; Tables in front of the sample engine ($0900-$0964)
VPOS   = $0900            ; per voice: position, later card
VSOLL  = $0909            ; per voice: current volume
VCH    = $0912            ; per voice: channel, $FF = none
CPOS   = $091B            ; per channel: card (0 = left)
CPORT  = $0924            ; per channel: volume port (as if in slot 1)
CHO    = $092D            ; per channel: voice, $FF = none
CHV    = $0936            ; per channel: volume written last
TPOS   = $093F            ; per track: position
TDAC   = $0942            ; per track: DAC
MXA    = $0945            ; mixtures: sample A, B and result
MXB    = $094A
MXS    = $094F
VNEU   = $0954            ; per voice: note has just started
VPT    = TPOS-VPOS
;#IF DOS
TSL    = $0200
;#ELSE
TSL    = $FE00            ; blocks of the open file, low and high bytes
TSLH   = $FF00
;#END
HDR    = $2300            ; song header while loading, afterwards silence again
DIRMAX = 64
; Directory DIR: track, sector, kind, 21 characters (bit 7 of the first nine: length of the file, see GROESS). Kinds: 0 song, $10 song for 48K, $20 song for 128K,
; 1 ALF song, 2 sample, 3 test song. A song must stay below page DIRG-1.
; ==================== Part 1 ====================
       ORG PROG
; setup.s has copied all parts to their places
START  LDA BLEIB          ; changed over from the other player: everything stays as it was set there
       BNE START2
       LDA #3             ; default settings
       STA NC
       LDA #2
       STA ST
       LDX #0
       STX WDH
       STX PAN
       STX LW
;#IF PRODOS
       JSR BANK1
       JSR ERSTES
;#END
START2 LDA #0
       STA LOOP
;#IF DOS
       LDX #15            ; head position of the other drives is unknown
       LDA #80
VO1    STA POS,X
       DEX
       BPL VO1
;#END
       JSR BANK1
       JMP ANFANG
; Bank 1 of the language card: menu and ALF player
BANK1  BIT BNKA           ; BIT: A is preserved
;#IF PRODOS
       PHA
       LDA #8
       STA BNKN
       PLA
;#END
       BIT BNKA
       RTS
; Bank 2 of the language card: samples
BANK2  BIT BNKB
;#IF PRODOS
       PHA
       LDA #0
       STA BNKN
       PLA
;#END
       BIT BNKB
       RTS
;#IF MP8
; Play a song with samples: the engine needs bank 2 (samples)
SPIELS JSR BANK2
       JSR GO
       JSR HAUPT          ; the last page may have been in the other bank
       JMP BANK1
;#END
PRINTB JSR BANK1          ; Show a message from bank 1, then return to bank 2
       JSR PRINT
       JMP BANK2
;#IF DOS
; Drive motor off
MOTAUS LDX $2B
       LDA $C088,X
       RTS
; Read sector LT/LS to BUF
INBUF  LDA #0
       STA $26
       LDA #>BUF
       STA $27
       JMP RDSEC
; Change to drive NLW of the controller NCS (slot * 16)
LAUFW  JSR POSX           ; remember the head position
       LDA CP
       STA POS,X
       JSR MOTAUS
       LDA NCS
       STA $2B
       LDA NLW
       STA LW
       JSR POSX
       LDA POS,X
       STA CP
       TXA                ; X = slot * 2 + drive
       LSR A
       ORA #$C0
       STA $F7            ; ROM routine of this controller, see boot.s
       LDA $2B
       ORA LW
       TAX
       LDA $C08A,X
       RTS
POSX   LDA $2B
       LSR A
       LSR A
       LSR A
       ORA LW
       TAX
       RTS
POS    DB 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
;#ELSE
MOTAUS RTS
;#END
;#IF MP8
; Access to the banks of a IIe with 128K. On other computers these addresses do nothing.
HAUPT  STA $C002          ; read and write main memory
       STA $C004
       STA $C000          ; 80STORE off
       RTS
HILF   STA $C003          ; read and write auxiliary memory
       STA $C005
       RTS
; Copy the pages A to X-1 from main to auxiliary memory, same addresses
KOPB   STA PTR+1
       STX TMP
       LDY #0
       STY PTR
       STA $C005
KB1    LDA (PTR),Y
       STA (PTR),Y
       INY
       BNE KB1
       INC PTR+1
       LDA PTR+1
       CMP TMP
       BNE KB1
       STA $C004
       RTS
;#END
;#IF DOS
; Is a readable disk turning? Carry = no
DISKDA LDX $2B
       LDA $C089,X
       LDA #0
       STA CNT
       STA TMP
       LDY #0
DD1    INC TMP
       BNE DD2
       INC CNT
       BEQ DDX            ; 65536 attempts without an address field
DD2    LDA $C08C,X
       BPL DD1
DD3    CMP #$D5
       BNE DD1
DD4    LDA $C08C,X
       BPL DD4
       CMP #$AA
       BNE DD3
DD5    LDA $C08C,X
       BPL DD5
       CMP #$96
       BNE DD3
       CLC
       RTS
DDX    SEC
       RTS
;#END
; PTR = directory entry A (24 bytes per entry)
EINTR  LDX #0
       STX PTR+1
       STA PTR
       ASL A              ; *3
       ADC PTR
       STA PTR
       LDX #3             ; *8
EN1    ASL PTR
       ROL PTR+1
       DEX
       BNE EN1
       LDA PTR+1
       CLC
       ADC #>DIR
       STA PTR+1
       RTS
;#IF MP8
;#IF DOS
; Find sample NAM: DI = number; carry = not found
SUCHE  LDA #0
       STA DI
FI1    LDA DI
       CMP DN
       BEQ FI4
       JSR EINTR
       LDY #2
       LDA (PTR),Y
       CMP #2
       BNE FI3
       LDY #23
FI2    LDA (PTR),Y
       CMP NAM-3,Y
       BNE FI3
       DEY
       CPY #2
       BNE FI2
       CLC
       RTS
FI3    INC DI
       BNE FI1
FI4    SEC
       RTS
;#ELSE
; Samples of their own exist only on disks for DOS 3.3
SUCHE  SEC
       RTS
;#END
FEHLT  LDA #<TFEHLT
       LDX #>TFEHLT
       JSR PRINTB
       LDX #20
FE1    LDA NAM,X
       STA ZFEHLT,X
       DEX
       BPL FE1
;#END
FWART  JSR MOTAUS
       LDA #$FF
       STA WAS
       LDA $C010
       JSR BANK1
       LDA LOOP           ; between two songs the message stays for 3 seconds
       BEQ FW1
       LDY #230
       JSR PAUSE
       LDA $C000
       BPL FW2
FW1    LDA $C000
       BPL FW1
       LDA #0
       STA LOOP
FW2    JMP MENU
FGROSS LDA #<TGROSS       ; too large for this computer
       LDX #>TGROSS
       JSR PRINTB
       LDA MEM
       JSR KBYTE
       STA ZGROSS
       STX ZGROSS+1
       STY ZGROSS+2
       JMP FWART
;#IF MP8
FKLEIN LDA #<TKLEIN       ; needs class BED
       LDX #>TKLEIN
       JSR PRINTB
       LDA BED
       JSR KBYTE
       STA ZBED
       STX ZBED+1
       STY ZBED+2
       LDA MEM
       JSR KBYTE
       STA ZDA
       STX ZDA+1
       STY ZDA+2
       JMP FWART
;#END
; Digits of the memory size of class A in A, X, Y
KBYTE  STA TMP
       ASL A
       ADC TMP
       TAX
       LDA KBZ+2,X
       TAY
       LDA KBZ+1,X
       PHA
       LDA KBZ,X
       STA TMP
       PLA
       TAX
       LDA TMP
       RTS
KBZ    DB $A0,$B4,$B8,$A0,$B6,$B4,$B1,$B2,$B8   ; 48, 64, 128
FFORM  LDA #<TFORM
       LDX #>TFORM
FMELD  JSR PRINTB
       JMP FWART
;#IF DOS
; Open file DI, first sector to BUF
OEFFNE LDA DI
       JSR EINTR
       LDY #0
       LDA (PTR),Y
       STA LT
       INY
       LDA (PTR),Y
       STA LS
       JSR LTSL
       LDA #0
       STA SQ
       STA PACKT
       LDA #>BUF
       STA SQ+1
; Read the next data sector to (SQ)
NSEK   LDA TI
       BNE NS1
       LDA TSL+1          ; next track/sector list
       STA LT
       LDA TSL+2
       STA LS
       JSR LTSL
NS1    LDY TI
       LDA TSL,Y
       BEQ FFORM
       STA LT
       LDA TSL+1,Y
       STA LS
       INY
       INY
       STY TI
       LDA SQ
       STA $26
       LDA SQ+1
       STA $27
       JMP RDSEC
; Load the track/sector list LT/LS to TSL
LTSL   LDA LT
       BEQ FFORM
       LDA #0
       STA $26
       LDA #>TSL
       STA $27
       JSR RDSEC
       LDA #12
       STA TI
       RTS
;#END
; Copy or unpack LEN bytes from BUF+BO and the following sectors to ZIEL
LESEN  LDA #0
       STA BNK
;#IF MP8
       BEQ LES1
; The same for A pages to page X of bank Y (songs for 128K)
LESENB STX ZIEL+1
       STY BNK
       STA LEN+1
       LDA #0
       STA ZIEL
       STA LEN
LES1   LDA PACKT
       BNE ENTP
;#END
LB1    LDA LEN
       ORA LEN+1
       BEQ LEE
       LDA BO             ; whole pages of main memory without a detour: the next sector is close behind
       ORA BNK
       BNE LB2
       LDA LEN+1
       BEQ LB2
       LDA ZIEL
       STA SQ
       LDA ZIEL+1
       STA SQ+1
       JSR NSEK
       INC ZIEL+1
       DEC LEN+1
       JMP LB1
LB2    JSR FUELL
       LDA LEN+1          ; 256-BO bytes, but at most LEN
       BNE LB3
       LDA BO
       EOR #$FF
       CMP LEN
       BCC LB3
       LDA LEN
       BNE LB4
LB3    LDA #0
       SEC
       SBC BO
LB4    JSR PUFF
       JMP LB1
; Copy A bytes (0 = 256) from the buffer to ZIEL in bank BNK
PUFF   PHA
       LDX BNK
       STA $C004,X        ; the disk routine needs main memory, so only this copy writes to the other bank
       JSR KOPIE
       STA $C004
       PLA
       CLC
       ADC BO
       STA BO
       RTS
; Next sector if the buffer is used up
FUELL  LDY BO
       BNE FL1
       STY SQ
       LDA #>BUF
       STA SQ+1
       JSR NSEK
       LDY #0
FL1    RTS
; Next byte of the file
GETB   JSR FUELL
       LDA BUF,Y
       INC BO
       RTS
;#IF MP8
; Unpack LEN bytes to ZIEL in bank BNK (Document 2, section 4). A byte below 128: so many bytes + 1 follow. Otherwise
; copy (byte AND 127) + 3 bytes that are already in memory, from ZIEL + the negative distance that follows (2 bytes).
ENTP   LDA LEN
       ORA LEN+1
       BEQ FL1
       JSR GETB
       TAX
       BMI EP4
       INX
       STX NLIT
EP1    JSR FUELL          ; single bytes: as many as there are in the buffer
       LDA #0
       SEC
       SBC BO
       BEQ EP2            ; 256
       CMP NLIT
       BCC EP3
EP2    LDA NLIT
EP3    STA TMP
       LDA NLIT
       SEC
       SBC TMP
       STA NLIT
       LDA TMP
       JSR PUFF
       LDA NLIT
       BNE EP1
       BEQ ENTP
EP4    AND #127           ; copy: code and data are visible in both banks, so the bank can stay for the whole run
       CLC
       ADC #3
       STA CNT
       JSR GETB
       STA PTR
       JSR GETB
       TAX
       LDA PTR
       CLC
       ADC ZIEL
       STA PTR
       TXA
       ADC ZIEL+1
       STA PTR+1
       LDX BNK
       LDY #0
       STA $C002,X
       STA $C004,X
EP5    LDA (PTR),Y
       STA (ZIEL),Y
       INY
       CPY CNT
       BNE EP5
       STA $C002
       STA $C004
       TYA
       JSR KO2
       JMP ENTP
; Four lines of 40 characters behind the song data -> screen lines 20-23; without text the lines become empty
TEXT   LDA #$50
       LDX #6
TX1    STA ZIEL
       STX ZIEL+1
       LDA INF
       BEQ TX2
       LDA #40
       STA LEN
       LDA #0
       STA LEN+1
       STA BNK
       JSR LB1
       LDA ZIEL
       SEC
       SBC #40
       STA ZIEL
       JMP TX4
TX2    LDY #39
       LDA #$A0
TX3    STA (ZIEL),Y
       DEY
       BPL TX3
TX4    LDX ZIEL+1
       LDA ZIEL
       EOR #$80
       BMI TX1            ; second line on this page
       INX
       CPX #8
       BNE TX1
       RTS
; Hexadecimal digit A -> value
HEX    CMP #58
       BCC HX1
       SBC #7
HX1    AND #15
       RTS
GESAMT DB 0,0,0,0         ; length of the song, m:ss
;#END
; Copy A bytes (1-255, 0 = 256) from BUF+BO to ZIEL, advance pointers
KOPIE  STA CNT
       LDX BO
       LDY #0
KO1    LDA BUF,X
       STA (ZIEL),Y
       INX
       INY
       CPY CNT
       BNE KO1
       TYA
       BNE KO2
       INC ZIEL+1
       DEC LEN+1
LEE    RTS
KO2    CLC
       ADC ZIEL
       STA ZIEL
       BCC KO3
       INC ZIEL+1
KO3    LDA LEN
       SEC
       SBC CNT
       STA LEN
       BCS LEE
       DEC LEN+1
       RTS
;#IF MP8
; ---- Load song DI: format with samples ----
HOLEN  JSR BANK2
       JSR OEFFNE
       LDX #7             ; check the format name
HO1    LDA BUF+KO,X
       CMP KENN,X
       BNE HOF
       DEX
       BPL HO1
       LDA BUF+KO+8       ; version 3, or 4 for 128K; 5 and 6: the same, compressed
       SEC
       SBC #51
       CMP #4
       BCS HOF
       LSR A
       STA PACKT
       LDA #0
       ROL A
       ASL A
       STA BED
       LDX #STILLE
       STX BTB
       LDX #255
       STX NPL
       INX
       STX STUFE
       STX INF
       STX GESAMT
       STX EK
       STX VN
       STX TN
       STX MXN
       STX SN
HO2    LDA BUF,X
       STA HDR,X
       INX
       BNE HO2
       LDX #KO            ; interpret the header lines
HO3    LDY #0
       LDA BUF,X
       CMP #69            ; E = EINZELKARTE (single card)
       BNE HO4
       STA EK
HO4    CMP #68            ; D = DATEN (data)
       BEQ HO8
       CMP #66            ; B = BEDARF=48, 64 or 128 (memory needed)
       BNE HO4A
       LDA BUF+7,X
       LSR A              ; first digit 4, 6 or 1
       AND #3
       TAY
       LDA KLT,Y
       STA BED
       BPL HO7
HO4A   LDA BUF,X
       CMP #73            ; I = INFO (text behind the song data)
       BNE HO4B
       STA INF
HO4B   CMP #90            ; Z = ZEIT=m:ss,n,hh: length, steps per entry of the clock, last step (hexadecimal)
       BNE HO4C
       LDA BUF+10,X
       AND #15
       STA STUFE
       LDA BUF+12,X
       JSR HEX
       ASL A
       ASL A
       ASL A
       ASL A
       STA NPL
       LDA BUF+13,X
       JSR HEX
       ORA NPL
       STA NPL
       LDY #0
HO4D   LDA BUF+5,X
       ORA #$80
       STA GESAMT,Y
       INX
       INY
       CPY #4
       BNE HO4D
       BEQ HO7            ; X is still in the same line
HO4C   LDA BUF,X
       CMP #83            ; S: first slot
       BNE HO7
       LDA BUF+1,X
       CMP #84            ; ST = STEREO= (sides of the voices)
       BEQ HO5
       CMP #80            ; SP = SPUREN= (sides of the tracks)
       BNE HO7
       LDY #VPT
HO5    LDA BUF+7,X
       INX
       CMP #13
       BEQ HO9
       CMP #76            ; L = 0, M = 1, R = 2
       BCC HOF
       SBC #76
       CMP #3
       BCC HO6
       LDA #2
HO6    STA VPOS,Y
       INY
       CPY #VPT
       BCC HO5A
       INC TN
       BCS HO5
HO5A   INC VN
       BCC HO5
HO9    TXA                ; is behind the end of the line
       CLC
       ADC #7
       TAX
       BNE HO3
HO7    JSR ZEILE
       BCC HO3
HOF    JMP FFORM
HOK    JMP FKLEIN
HO8    LDA MEM
       CMP BED
       BCC HOK
       JSR ZEILE          ; behind DATEN: number of code pages, length, data
       LDA BUF,X
       STA SEITEN
       CLC
       ADC #STROM
       STA VLS
       LDA BUF+1,X
       STA LEN
       LDA BUF+2,X
       STA LEN+1
       TXA
       CLC
       ADC #3
       STA BO
       LDA BUF+KO+8
       LSR A
       BCC HO13
       JSR PLATZ
       JSR LESEN
       LDX #0             ; page order: page numbers from 0 -> memory pages
HO12   CPX NPL            ; behind the last step: times for the clock, see UHRTAB
       BEQ HO12A
       BCS HO12B
HO12A  LDA ORD,X
       CLC
       ADC #STROM
       STA ORD,X
HO12B  TXA                ; table of following pages: every page points to itself
       STA NXT,X
       INX
       BNE HO12
       BEQ HO16
HO13   JSR LADE4
HO16   JSR TEXT
       LDA #LCANF
       STA LCP
; load the samples named in the header, one by one
SA1    JSR NAMEN0
       LDA SN
       JSR NAMEDZ
       BCS SA2            ; no more SAMPLE lines
       JSR NAMEZU
       LDA PACKT
       BEQ SA1A
       JSR SLADP          ; the samples follow in the same file
       JMP SA1B
SA1A   JSR SUCHE
       BCS FEHLT1
       JSR SLAD
SA1B   BCS HOG
       INC SN
       LDA SN
       CMP #16
       BNE SA1
SA2    JSR KONF           ; assign cards, channels and DACs
       LDA EIGEN
       BNE SA5
       JSR GLEICH         ; look for simultaneous samples on one DAC
       LDA #0
       STA K1
SA3    LDX K1             ; load ready-made mixtures "A+B" for them, if present
       CPX MXN
       BEQ SA5
       LDA #$FF
       STA MXS,X
       JSR NAMEN0
       LDX K1
       LDA MXA,X
       JSR NAMEDZ
       LDA #$AB           ; +
       STA NAM,Y
       INY
       LDX K1
       LDA MXB,X
       JSR NAMEDZ
       JSR NAMEZU
       JSR SUCHE
       BCS SA4
       JSR SLAD
       BCS SA4
       LDX K1
       LDA SN
       STA MXS,X
       INC SN
SA4    INC K1
       BNE SA3
SA5    JSR MOTAUS
       LDX #0             ; the header was on the page of silence
       TXA
SA6    STA HDR,X
       INX
       BNE SA6
       JSR BINDE
       LDA #1
       STA ALT
       JMP BANK1
FEHLT1 JMP FEHLT
; Song for 128K: half of the code pages and half of the value pages in each bank, at the same addresses.
; The engine reads both banks alike; the table on page BTB holds the bank for each step of the page order.
LADE4  LSR SEITEN         ; the number of pages is even
       LDA SEITEN
       CLC
       ADC #STROM
       STA VLS
       ADC SEITEN
       STA BTB
       ADC #1
       STA MP
       CMP #DIRG
       BCS HOG1
       LDA #1
       LDX #>ORD
       LDY #0
       JSR LESENB
       LDA SEITEN
       LDX #STROM
       LDY #0
       JSR LESENB
       LDA SEITEN
       LDX #STROM
       LDY #1
       JSR LESENB
       LDA SEITEN
       LDX VLS
       LDY #0
       JSR LESENB
       LDA SEITEN
       LDX VLS
       LDY #1
       JSR LESENB
       LDA BTB
       STA PTR+1
       LDY #0
       STY PTR
L41    CPY NPL
       BEQ L40
       BCS L43
L40    LDX #0             ; page number -> memory page and bank
       LDA ORD,Y
       CMP SEITEN
       BCC L42
       SBC SEITEN
       INX
L42    CLC
       ADC #STROM
       STA ORD,Y
       TXA
       STA (PTR),Y
L43    TYA                ; table of following pages: every page points to itself
       STA NXT,Y
       INY
       BNE L41
       RTS
HOG1   JMP FGROSS
;#END
; Is there room for LEN bytes from page ORD? Sets ZIEL and MP
PLATZ  LDA #0
       STA ZIEL
       LDA #>ORD
       STA ZIEL+1
       LDA LEN
       CMP #1
       LDA LEN+1
       ADC #>ORD
       BCS HOG
       STA MP
       CMP #DIRG
       BCS HOG
       RTS
HOG    JMP FGROSS
;#IF MP8
; Clear NAM, Y = 0
NAMEN0 LDY #0
       RTS
; Append the name of sample number A at NAM+Y; carry = does not exist
NAMEDZ STA CNT
       LDX #KO
NA2    LDA HDR,X
       CMP #68            ; DATEN: finished
       BEQ NA6
       CMP #83
       BNE NA3
       LDA HDR+1,X
       CMP #65            ; SA = SAMPLE=
       BNE NA3
       DEC CNT
       BMI NA4
NA3    LDA HDR,X
       INX
       BEQ NA6
       CMP #13
       BNE NA3
       BEQ NA2
NA4    LDA HDR+7,X
       CMP #13
       BEQ NA5
       ORA #$80
       CPY #21
       BCS NA5
       STA NAM,Y
       INX
       INY
       BNE NA4
NA5    CLC
NA6    RTS
; Fill the rest with spaces
NAMEZU LDA #$A0
NA7    CPY #21
       BCS NA8
       STA NAM,Y
       INY
       BNE NA7
NA8    RTS
; Load sample DI as number SN; carry = no room
;#IF DOS
SLAD   JSR OEFFNE
       LDX #6
SA8    LDA BUF+4,X
       CMP KENS,X
       BEQ SA8A
       JMP FFORM
SA8A   DEX
       BPL SA8
       LDA #14
       STA BO
;#ELSE
SLAD   = FFORM
;#END
SLADP  JSR GETB           ; length
       STA LEN
       JSR GETB
       STA LEN+1
       LDA LEN
       CMP #1
       LDA LEN+1
       ADC #0
       STA NP             ; pages
       CLC                ; does it fit into the language card ($D000-$F0FF)? With 48K never
       ADC LCP
       BCS SA9
       CMP #$F2
       BCS SA9
       LDX LCP
       STA LCP
       BNE SA10
SA9    LDA NP
       CLC
       ADC MP
       BCS SA9A
       CMP #DIRG
       BCC SA9B
SA9A   RTS
SA9B   LDX MP
       STA MP
SA10   TXA
       LDY SN
       STA SPG,Y
       STA ZIEL+1
       LDA #0
       STA ZIEL
       LDY NP             ; page chain: x -> x+1, last -> silence
SA11   TXA
       CLC
       ADC #1
       DEY
       BNE SA12
       LDA #STILLE
SA12   STA NXT,X
       INX
       CPY #0
       BNE SA11
       JSR LESEN
       LDY ZIEL           ; fill the rest of the last page with silence
       BEQ SA14
       LDA #0
       STA ZIEL
SA13   STA (ZIEL),Y
       INY
       BNE SA13
SA14   CLC
       RTS
;#END
;#IF AMP
; ---- Load ALF song DI ----
HOLALF JSR BANK2
       JSR OEFFNE
;#IF DOS
       LDA BUF
       STA LEN
       LDA BUF+1
       STA LEN+1
       LDA #2
       STA BO
;#ELSE
       LDY #22            ; length from the directory, see dir_prodos.s
       LDA (PTR),Y
       STA LEN
       INY
       LDA (PTR),Y
       STA LEN+1
       LDA #0             ; BO = 0 means an empty buffer: start again at the beginning of the file
       STA BO
       STA TI
       STA HALB
;#END
       JSR PLATZ
       JSR LESEN
       JSR MOTAUS
       JMP BANK1
;#END
;#IF MP8
; ---- Assignment to the cards ----
; Card A (0 = left) -> slot, counted from the first slot
STECK  LDX PAN
       BEQ ST1
       STA TMP
       CLC
       LDA NE
       SBC TMP
ST1    RTS
; Table row for the number of cards: Y = (NE-1)*3 + A
KZEILE STA TMP
       LDA NE
       ASL A
       ADC NE
       SEC
       SBC #3
       ADC TMP            ; carry is set ...
       TAY
       DEY                ; ... therefore one back
       RTS
; Assign cards and DACs to the sample tracks, cards to the voices (Document 4, section 5, rule 1)
KONF   LDX #2
KO10   LDA #0
       STA UC,X
       LDA #$FF
       STA MC,X
       DEX
       BPL KO10
       LDA NC
       LDX EK
       BEQ KO11
       LDA #1
KO11   STA NE
       LDX #0
KO11A  CPX VN
       BEQ KO11B
       LDA VPOS,X
       JSR KZEILE
       LDA KSTIM,Y
       STA VPOS,X
       INX
       BNE KO11A
KO11B  LDA NE
; separate DACs if there are enough channels: tracks <= max(cards, 3*cards - voices)
       ASL A
       ADC NE
       SEC
       SBC VN
       BCC KO12
       CMP NE
       BCS KO13
KO12   LDA NE
KO13   LDX #0
       CMP TN
       BCC KO14
       INX
KO14   STX EIGEN
       LDX #0
KO15   CPX TN
       BEQ KO20
       STX T1
       LDA TPOS,X
       JSR KZEILE
       LDA KSPUR,Y
       LDX T1
       STA TPOS,X
       LDY EIGEN
       BNE KO18
       LDY #0             ; does an earlier track already have a DAC on this card?
KO16   CPY T1
       BEQ KO18
       CMP TPOS,Y
       BEQ KO17
       INY
       BNE KO16
KO17   LDA TDAC,Y
       STA TDAC,X
       BPL KO19
KO18   TAY
       LDA UC,Y
       STA MK,X
       TXA
       STA TDAC,X
       LDA UC,Y
       CLC
       ADC #1
       STA UC,Y
       TYA
       JSR STECK
       LDX T1
       STA MC,X
KO19   LDX T1
       INX
       BNE KO15
KO20   RTS
; The remaining channels play square waves; called again for every section
KANAL  LDY #0
       STY CN
       STY C
KO20A  LDY C
       LDA UC,Y
KO21   CMP #3
       BEQ KO22
       STA T1
       PHA
       LDA C
       JSR STECK
       ASL A
       ASL A
       ASL A
       ASL A
       ADC #$90
       STA TMP
       PLA
       ORA TMP
       LDX CN
       STA CPORT,X
       LDA C
       STA CPOS,X
       LDA #$FF
       STA CHO,X
       LDA #0
       STA CHV,X
       INC CN
       LDX T1
       INX
       TXA
       BNE KO21
KO22   INC C
       LDA C
       CMP NE
       BNE KO20A
; put the voices on free channels, in order of importance
       LDX #0
KO23   CPX VN
       BEQ KO24
       STX V
       LDA #$FF           ; counts as busy during the first assignment
       STA VSOLL,X
       STA VCH,X
       JSR ZUTEIL
       LDX V
       INX
       BNE KO23
KO24   LDX #8
       LDA #0
KO25   STA VSOLL,X
       STA VNEU,X
       DEX
       BPL KO25
       RTS
; Voice V looks for a channel: quiet channel on its own card, quiet channel anywhere,
; otherwise the channel of the least important voice, if that is less important
ZUTEIL LDA #$FF
       STA FREI
       LDA V
       STA S1             ; least important voice so far
       STA S2             ; S2 = S1 -> no candidate
       LDX #0
ZU1    CPX CN
       BEQ ZU5
       LDY CHO,X
       BMI ZU2
       LDA VNEU,Y
       BNE ZU3
       LDA VSOLL,Y
       CMP #64
       BCC ZU2
ZU3        CPY S1             ; busy: remember it if less important
       BCC ZU4
       BEQ ZU4
       STY S1
       STX C
       BCS ZU4
ZU2    LDY V
       LDA CPOS,X
       CMP VPOS,Y
       BEQ ZU7            ; matching card
       LDA FREI
       BPL ZU4
       STX FREI
ZU4    INX
       BNE ZU1
ZU5    LDX FREI
       BPL ZU7
       LDA S1
       CMP S2
       BEQ ZU9
       LDX C
ZU7    LDY CHO,X          ; take over channel X
       BMI ZU8
       LDA #$FF
       STA VCH,Y
ZU8    LDY V
       TYA
       STA CHO,X
       TXA
       STA VCH,Y
ZU9    RTS
; ---- Event stream ----
SANF   LDA #0
       STA PTR
       STA SQ
       LDA #STROM
       STA PTR+1
       LDA VLS
       STA SQ+1
       RTS
; Advance to the next entry of the event stream; carry = end
WEITER INC PTR
       INC SQ
       BNE WE1
       INC PTR+1
       INC SQ+1
WE1    LDA PTR+1
       CMP VLS            ; carry = end
       RTS
; Two sample starts in a row on the same DAC? Z = yes; T1 = track, S1/S2 = samples
DOPPEL LDY #0
       LDA (PTR),Y
       SEC
       SBC #$10
       LSR A
       STA T1
       TAX
       LDA (SQ),Y
       STA S1
       INY
       LDA (PTR),Y
       SEC
       SBC #$10
       CMP #6
       BCS DO1
       LSR A
       TAY
       LDA TDAC,Y
       CMP TDAC,X
       BNE DO1
       LDY #1
       LDA (SQ),Y
       STA S2
       LDA #0
       RTS
DO1    LDA #1
       RTS
; Find mixture S1+S2 in the list; Z = found, X = number
MISCH  LDX #0
MI1    CPX MXN
       BEQ MI3
       LDA MXA,X
       CMP S1
       BNE MI2
       LDA MXB,X
       CMP S2
       BEQ MI4
MI2    INX
       BNE MI1
MI3    LDA #1
MI4    RTS
; Collect all pairs of samples that start together on one DAC (at most 5)
GLEICH JSR SANF
       JSR GL1
       LDA BTB
       CMP #STILLE
       BEQ GLE
       LDA #9             ; the tables lie in the switched area: take them along and back
       LDX #10
       JSR KOPB
       JSR HILF
       JSR SANF
       JSR GL1
       STA $C004          ; read auxiliary, write main memory
       LDX #0
GL0    LDA $0900,X
       STA $0900,X
       INX
       BNE GL0
       JMP HAUPT
GL1    LDY #0
       LDA (PTR),Y
       SEC
       SBC #$10
       CMP #6
       BCS GL2
       JSR DOPPEL
       BNE GL2
       JSR MISCH
       BEQ GL2
       CPX #5
       BEQ GL2
       LDA S1
       STA MXA,X
       LDA S2
       STA MXB,X
       INC MXN
GL2    JSR WEITER
       BCC GL1
GLE    RTS
; Replace the logical voices and tracks in the event stream by ports and start pages.
; The duration of every entry stays the same, so the song stays in time.
BINDE  JSR SANF
       JSR BI1
       LDA BTB
       CMP #STILLE
       BEQ BIE
       LDA #9
       LDX #10
       JSR KOPB
       JSR HILF
       JSR SANF
       JSR BI1
       JMP HAUPT
BI1    LDY #0
       LDA (PTR),Y
       BMI BLAUT
       CMP #$40
       BEQ BTON
       CMP #3
       BEQ BIAB
       BCS BI0
       CMP #1             ; end (1) or end of page (2): continue with the next page
       BCC BI9
       LDA #$FF
       STA PTR
       STA SQ
       BNE BI9
BIAB   JSR KANAL          ; new section: assign from scratch, so that it fits at any place
       LDY #0
       TYA
       STA (PTR),Y
       LDA #1
       STA (SQ),Y
       BNE BI9
BI0    CMP #$10
       BCC BI9
       JSR DOPPEL         ; sample start
       BNE BI4
       JSR MISCH
       BNE BI2
       LDA MXS,X
       BMI BI2
       STA S1
BI2    LDY #0             ; the first start becomes a wait of the same length, the second takes over
       TYA                ; the winner; this also compares three simultaneous starts correctly
       STA (PTR),Y
       LDA #5
       STA (SQ),Y
       INY
       LDA T1
       ASL A
       ORA #$10
       STA (PTR),Y
       LDA S1
       STA (SQ),Y
       BPL BI9
BI4    LDX S1
       LDA SPG,X
       LDY #0
       STA (SQ),Y
       LDX T1
       LDA TDAC,X
       ASL A
       ORA #$10
       STA (PTR),Y
BI9    JSR WEITER
       BCC BI1
BIE    RTS
BLAUT  AND #$0F
       TAX
       LDA (SQ),Y
       STA VSOLL,X
       LDA #0
       STA VNEU,X
       LDY VCH,X
       BMI BL2
       TYA
       TAX
       JSR KSCHR
       JMP BI9
BL2    JSR AUFFR
       JMP BI9
; Channel X: write the current volume of its voice to the entry at (PTR)
KSCHR  LDY CHO,X
       BMI KS1
       LDA VSOLL,Y
       STA CHV,X
KS1    LDY #0
       LDA CHV,X
       STA (SQ),Y
       LDA CPORT,X
       STA (PTR),Y
       RTS
; Use the entry of a dropped voice: update another channel, or repeat a value
AUFFR  LDX CN
       DEX
AU1    LDY CHO,X
       BMI AU2
       LDA VSOLL,Y
       CMP CHV,X
       BNE KSCHR
AU2    DEX
       BPL AU1
       INX
       BEQ KSCHR
; Divisor pair: start of a note, here a voice may get a channel
BTON   INY
       LDA (PTR),Y
       AND #$0F
       STA V
       TAX
       LDA #1
       STA VNEU,X
       LDA VCH,X
       BPL BT1
       JSR ZUTEIL
       LDX V
       LDA VCH,X
       BMI BT2
BT1    TAX
       LDA CPORT,X
       CLC
       ADC #4
       LDY #1
       STA (PTR),Y
       JSR WEITER
       JMP BI9
BT2    JSR AUFFR          ; 3 + 12 slots, as long as a divisor pair
       LDY #1
       LDA #0
       STA (PTR),Y
       LDA #6
       STA (SQ),Y
       JSR WEITER
       JMP BI9
; Move X behind the next line end in BUF; carry = end of the sector
ZEILE  LDA BUF,X
       INX
       BEQ ZE1
       CMP #13
       BNE ZEILE
       CLC
       RTS
ZE1    SEC
       RTS
; Shift the port bytes in the event stream by (new-old)*16
VERSCH        LDA EST
       SEC
       SBC ALT
       BEQ SOX
       ASL A
       ASL A
       ASL A
       ASL A
       STA TMP
       LDA EST
       STA ALT
       JSR SCHIEB
       LDA BTB
       CMP #STILLE
       BEQ SOX
       JSR HILF
       JSR SCHIEB
       JMP HAUPT
SCHIEB LDA #STROM
       LDX SEITEN
       STA PTR+1
       STX CNT
       LDY #0
       STY PTR
SC1    LDA (PTR),Y
       BPL SC2
       CLC
       ADC TMP
       STA (PTR),Y
SC2    INY
       BNE SC1
       INC PTR+1
       DEC CNT
       BNE SC1
SOX    RTS
; Patch the engine: addresses of the three sample DACs and control word tables
EINST  LDX #2
EI1    LDA MC,X
       BMI EI2
       CLC
       ADC EST
       ASL A
       ASL A
       ASL A
       ASL A
       ORA #$80
       ORA MK,X
       STA VLO,X
       ORA #7
       STA CLO,X
       LDA #$C0
       BNE EI3
EI2    LDA #$F0           ; unused: writes to $02F0 (RAM)
       STA VLO,X
       LDA #$F7
       STA CLO,X
       LDA #$02
EI3    STA AHI,X
       TXA                ; table CTx: even = +, odd = -
       CLC
       ADC #>CT0
       STA PTR+1
       LDA #0
       STA PTR
       LDY MK,X
       LDA CTL,Y
       STA TMP
       LDY #0
EI4    LDA TMP
       STA (PTR),Y
       INY
       SEC
       SBC #6             ; $36 -> $30
       STA (PTR),Y
       INY
       BNE EI4
       DEX
       BPL EI1
       LDA #<ENG0
       STA PTR
       LDA #>ENG0
       STA PTR+1
       LDX #0
EI6    LDY #0             ; pattern: STX adr / STA adr
       LDA (PTR),Y
       CMP #$8E
       BNE EI8
       LDY #3
       LDA (PTR),Y
       CMP #$8D
       BNE EI8
       LDY #1
       LDA VLO,X
       STA (PTR),Y
       INY
       LDA AHI,X
       STA (PTR),Y
       LDY #4
       LDA CLO,X
       STA (PTR),Y
       INY
       LDA AHI,X
       STA (PTR),Y
       INX
       CPX #3
       BCC EI7
       LDX #0
EI7    LDA #6
       BNE EI9
EI8    LDA #1
EI9    CLC
       ADC PTR
       STA PTR
       BCC EI10
       INC PTR+1
EI10   LDA PTR+1
       CMP #>TABX
       BCC EI6
       RTS
;#END
; All selected cards: volume 0, timer outputs constant
INITK  LDA ST
       JSR SLOTAD
       STA KRT
       LDA NC
       STA KN
IN1    LDX #0
IN2    STX IDX
       TXA
       ORA KRT
       TAX
       LDA #0
       JSR OUT
       LDX IDX
       LDA CTL,X
       PHA
       LDA KRT
       ORA #7
       TAX
       PLA
       JSR OUT
       LDX IDX
       INX
       CPX #3
       BNE IN2
       LDA KRT
       ORA #3
       TAX
       LDA #3
       JSR OUT
       LDA KRT
       CLC
       ADC #$10
       STA KRT
       DEC KN
       BNE IN1
       RTS
; A = slot -> $80 + 16*slot, the low byte of the card address
SLOTAD ASL A
       ASL A
       ASL A
       ASL A
       ORA #$80
       RTS
; Write A to port X of a card ($C0xx)
OUT    STX OUT1+1         ; A to $C0xx, without a read access to the card
OUT1   STA $C0A0
       RTS
CTL    DB $36,$76,$B6
;#IF MP8
KLT    DB 2,0,0,1         ; memory class for the first digit of BEDARF
KENN   DB "MC16SONG"
KENS   DB "MC16SMP"
KSPUR  DB 0,0,0,0,0,1,0,1,2      ; card for each position: tracks, 1/2/3 cards
KSTIM  DB 0,0,0,0,1,1,0,1,2      ; the same for voices
;#END
;#IF PRODOS
;#INSERT disk
;#END
ENDEH  = *
