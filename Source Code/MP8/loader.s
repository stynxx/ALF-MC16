; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - part 1: loader, assignment to the cards
;
; Documentation: "4 MP8 Manual and Internals.pdf"
;   loading a song (HOLEN)             section 4, figure 2
;   assignment to 1-3 cards            section 5 (KONF, KANAL, ZUTEIL)
;   memory map                         section 6, figure 4
; File format: "2 MC16 Song and Sample Format.pdf", section 3
; With a language card it runs at $F100-$FDFF, which is always visible; bank 1 holds menu.s and alf_player.s,
; bank 2 samples. With 48K all of this lies at the end of main memory. build_player.py assembles both forms and
; sets PROG, TEIL2, BNKA, BNKB, LCANF, BUF, DIR and DIRG; setup.s chooses the form at the start.
; Lines between ;#IF and ;#END are only for one version: DOS or PRODOS (disk_prodos.s, dir_prodos.s), MP8 = player MP8.MC for
; songs with samples or AMP = player for original ALF songs. ;#INSERT x takes the lines of x_dos.s or x_prodos.s.
; KO = number of bytes in front of the content of a song file: 4 with DOS 3.3 (address, length), none with ProDOS.
;
; Label names are abbreviated German words. A few that help: HOLEN = fetch, SUCHE = search,
; OEFFNE = open, LESEN = read, KARTE = card, STIMME = voice, SPUR = track, LAUT = volume,
; TON = tone, EINST = set up.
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
WDH    = $E8              ; go on with the next song at the end
KAN    = $E9
KRT    = $EA
KN     = $EB
TMP    = $EC
CNT    = $ED
IDX    = $EE
MC     = $D0
MK     = $D3
VLO    = $D6
CLO    = $D9
AHI    = $DC
EST    = $DF
SEITEN = $C1              ; pages of the song data
TI     = $C3              ; index into the track/sector list
BO     = $C4              ; read position in BUF
LEN    = $C5
ZIEL   = $C7
MP     = $C9              ; next free page in main memory
LCP    = $CA              ; next free page in the language card
SN     = $CB              ; sample number
NP     = $CC              ; pages of the sample
DN     = $CE              ; number of directory entries
DI     = $CF
SQ     = $B0
OBEN   = $B2              ; first visible entry
WAHL   = $B3              ; selected entry
LN     = $B4              ; number of songs in the list
NLIT   = $8E              ; single bytes left
ART    = $B5
LOOP   = $B6              ; <>0: the next song follows
PAN    = $99              ; 0: lowest slot is left, 1: right
VN     = $9A              ; number of voices
TN     = $9B              ; number of sample tracks
NE     = $9C              ; cards in use
CN     = $9D              ; number of square-wave channels
EIGEN  = $9E              ; <>0: every track has its own DAC
UC     = $A0              ; channels used by samples, per card (3)
V      = $A3
C      = $A4
FREI   = $A5
S1     = $A6
T1     = $A8
NLW    = $92              ; drive and
NCS    = $93              ; controller (slot * 16) to change to
BED    = $94              ; memory class a song needs: 0 = 48K, 1 = 64K, 2 = 128K
AXP    = $CD              ; next free page in the auxiliary memory
BLEIB  = $AF              ; <>0: started by the other player (set by setup.s)
MEM    = $98              ; memory class of the computer: 0 = 48K, 1 = 64K, 2 = 128K (set by setup.s)
INF    = $97              ; <>0: four lines of text follow the song data
ZT1    = $28              ; clock digits, as in the engine: seconds, tens, minutes
ZT2    = $29
ZT3    = $2A
; Tables in front of the sample engine ($0900-$0964). DACT, PRT, PRV and SEK are read by the engine: sample_engine.py
HPOS   = $0900            ; from the song: sides of the voices (9) and of the sample tracks (2), 0 = left, 1 = middle, 2 = right
VPOS   = $090C            ; per voice: card (0 = left)
TPOS   = $0915            ; per track: card
TDAC   = $0918            ; per track: DAC
DACT   = $0920            ; per track, every second byte: DAC * 2
PRT    = $0928            ; per voice, every second byte: port of the divisor
PRV    = $0929            ; per voice, every second byte: port of the volume
SEK    = $093A            ; length of a second in ticks, by its last digit
TIM    = $0944            ; per voice, every second byte: steps until the next entry of the envelope
; only while the channels are given out, in the same place:
CPOS   = $0944            ; per channel: card (0 = left)
CPORT  = $094D            ; per channel: volume port
CHO    = $0956            ; per channel: voice, $FF = none
; Zero page of the engine, index = track * 2: see sample_engine.py
ORDL   = $36
PTL    = $4C
CNT1   = $62
POS1   = $78
;#IF DOS
TSL    = $0200
;#ELSE
TSL    = $FE00            ; blocks of the open file, low and high bytes
TSLH   = $FF00
;#END
HDR    = STILLE*256       ; first 256 bytes of the song file while loading, afterwards silence again
; Header of a song file: offsets
KKLASS = HDR+KO+9         ; memory class
KVN    = HDR+KO+10        ; voices, tracks
KSEIT  = HDR+KO+12        ; sides: 9 voices, 2 tracks
KZEIT  = HDR+KO+23        ; length m:ss
KPAG   = HDR+KO+27        ; pages of the song data
KNS    = HDR+KO+28        ; samples
KTEXT  = HDR+KO+29        ; <>0: text behind the song data
KTITEL = 30               ; title, 30 characters
KSPL   = HDR+KO+60        ; pages of each sample
KLANG  = 76               ; length of the header
DIRMAX = 64
; Directory DIR: track, sector, kind, 21 characters (bit 7 of the first nine: length of the file, see GROESS). Kinds: 0 song, $10 song for 48K,
; $20 song for 128K, 1 ALF song. A song must stay below page DIRG-1.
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
; With 128K the engine, its tables and the five tables of the song are copied to the same place in the auxiliary memory and
; run there. The clock stays on the screen because of 80STORE
SPIELS JSR BANK2
       LDX #7             ; way back after each access to the note lists: $C002 main, $C003 auxiliary memory
       LDA BED
       LSR A
       ORA #2
       STA TMP
SP5    LDA SWL,X
       STA PTR
       LDA SWH,X
       STA PTR+1
       LDY #1
       LDA TMP
       STA (PTR),Y
       DEX
       BPL SP5
       LDA BED
       CMP #2
       BNE SP6
       LDX #$09
       TXA
       LDY #>DATEN+$500
       JSR INAUX
       STA $C001
       STA $C005
       STA $C003
SP6    JSR GO
       LDA BED
       CMP #2
       BNE SP7
       STA $C002
       STA $C004
       STA $C000
SP7    JMP BANK1
SWL    DB <SW0A,<SW1A,<SW2A,<SW3A,<SW0B,<SW1B,<SW2B,<SW3B
SWH    DB >SW0A,>SW1A,>SW2A,>SW3A,>SW0B,>SW1B,>SW2B,>SW3B
; Copy pages of the main memory from A on to the auxiliary memory, pages X to Y-1
INAUX  STA PTR+1
       STX ZIEL+1
       STY TMP
       LDY #0
       STY PTR
       STY ZIEL
       STA $C005
IA1    LDA (PTR),Y
       STA (ZIEL),Y
       INY
       BNE IA1
       INC PTR+1
       INC ZIEL+1
       LDA ZIEL+1
       CMP TMP
       BNE IA1
       STA $C004
       RTS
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
; Copy LEN bytes from BUF+BO and the following sectors to ZIEL
LESEN
LB1    LDA LEN
       ORA LEN+1
       BEQ LEE
       LDA BO             ; whole pages without a detour: the next sector is close behind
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
; Copy A bytes (0 = 256) from the buffer to ZIEL
PUFF   PHA
       JSR KOPIE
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
; Unpack LEN bytes to ZIEL (Document 2, section 3). A byte below 128: so many bytes + 1 follow. Otherwise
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
EP4    AND #127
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
       LDY #0
EPW    STA $C004          ; or auxiliary memory, see SLX. This program is in the language card
EPR    STA $C002
EP5    LDA (PTR),Y
       STA (ZIEL),Y
       INY
       CPY CNT
       BNE EP5
       STA $C004
       STA $C002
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
GESAMT DB 0,0,0,0         ; length of the song, m:ss
;#END
; Copy A bytes (1-255, 0 = 256) from BUF+BO to ZIEL, advance pointers
KOPIE  STA CNT
       LDX BO
       LDY #0
;#IF MP8
KOW    STA $C004
;#END
KO1    LDA BUF,X
       STA (ZIEL),Y
       INX
       INY
       CPY CNT
       BNE KO1
;#IF MP8
       STA $C004
;#END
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
       LDX #8             ; check the name of the format and its version
HO1    LDA BUF+KO,X
       CMP KENN,X
       BNE HOF
       DEX
       BPL HO1
       INX
HO2    LDA BUF,X
       STA HDR,X
       TXA                ; table of following pages: every page points to itself
       STA NXT,X
       INX
       BNE HO2
       LDA KKLASS
       STA BED
       LDA MEM
       CMP BED
       BCC HOK
HO3    LDA KTEXT
       STA INF
       LDA KVN
       STA VN
       LDA KVN+1
       STA TN
       LDX #10
HO4    LDA KSEIT,X
       STA HPOS,X
       DEX
       BPL HO4
       LDX #3
HO5    LDA KZEIT,X
       STA GESAMT,X
       DEX
       BPL HO5
       LDA #KO+KLANG
       STA BO
       LDA KPAG           ; song data
       STA SEITEN
       STA LEN+1
       CLC
       ADC #>DATEN
       BCS HOG
       CMP #DIRG
       BCS HOG
       STA MP
       LDA #>DATEN
       STA ZIEL+1
       LDA #0
       STA ZIEL
       STA LEN
       JSR ENTP
       JSR ADRESS
       JSR TEXT
       LDA #LCANF
       STA LCP
       LDA #>DATEN+$500
       STA AXP
       LDA #0
       STA SN
HO6    LDX SN             ; the samples follow in the same file
       CPX KNS
       BEQ HO7
       JSR SLAD
       INC SN
       BNE HO6
HO7    JSR MOTAUS
       LDX #0             ; the header was on the page of silence
       TXA
HO8    STA HDR,X
       INX
       BNE HO8
       JMP BANK1
HOF    JMP FFORM
HOK    JMP FKLEIN
HOG    JMP FGROSS
; The addresses in the song data count from its start: add the page. The page behind the five tables starts with the number
; of addresses, then they follow; high byte 0 marks an end
ADRESS LDA DATEN+$500
       STA LEN
       LDA DATEN+$501
       STA LEN+1
       LDA #<DATEN+$502
       STA PTR
       LDA #>DATEN+$502
       STA PTR+1
AD1    LDA LEN
       BNE AD2
       LDA LEN+1
       BEQ AD9
       DEC LEN+1
AD2    DEC LEN
       LDY #1
       LDA (PTR),Y
       BEQ AD3
       CLC
       ADC #>DATEN
       STA (PTR),Y
AD3    LDA PTR
       CLC
       ADC #2
       STA PTR
       BCC AD1
       INC PTR+1
       BNE AD1
AD9    RTS
; Load sample SN
SLAD   LDA KSPL,X
       STA NP
       CLC                ; does it fit into the language card ($D000-$F0FF)? With 48K never
       ADC LCP
       BCS SL1
       CMP #$F2
       BCS SL1
       LDX LCP
       STA LCP
       BNE SL2
SL1    LDY BED
       CPY #2
       BEQ SLX
       LDA NP
       CLC
       ADC MP
       BCS HOG
       CMP #DIRG
       BCS HOG
       LDX MP
       STA MP
SL2    STX ZIEL+1
       TXA
       LDY SN
       STA NXT+9,Y        ; first page, see slot TX of the engine
       LDA #0
       STA ZIEL
       STA LEN
       LDY NP             ; chain of pages: x -> x+1, last -> silence
       STY LEN+1
SL3    TXA
       CLC
       ADC #1
       DEY
       BNE SL4
       LDA #STILLE
SL4    STA NXT,X
       INX
       CPY #0
       BNE SL3
       JMP ENTP
SLX    LDA NP             ; 128K: into the auxiliary memory
       CLC
       ADC AXP
       BCS HOG
       CMP #$C1
       BCS HOG
       LDY AXP
       STA AXP
       LDX #5             ; $C005, $C003
       JSR SLX1
       TYA
       TAX
       JSR SL2
       LDX #4             ; $C004, $C002
SLX1   STX KOW+1
       STX EPW+1
       DEX
       DEX
       STX EPR+1
       RTS
;#END
;#IF AMP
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
; Assign cards and DACs to the sample tracks, cards to the voices (Document 4, section 5)
KONF   LDX #2
KO10   LDA #0
       STA UC,X
       LDA #$FF
       STA MC,X
       DEX
       BPL KO10
       LDA NC
       STA NE
       LDX #0
KO11A  CPX VN
       BEQ KO11B
       LDA HPOS,X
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
       LDA HPOS+9,X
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
KO20   LDX #1             ; DAC of each track, for the engine
KO20B  TXA
       ASL A
       TAY
       LDA TDAC,X
       ASL A
       STA DACT,Y
       DEX
       BPL KO20B
; The remaining channels play square waves
       LDY #0
       STY CN
       STY C
KO20A  LDY C
       LDA UC,Y
KO21   CMP #3
       BEQ KO22
       STA T1
       LDA C
       JSR STECK
       CLC
       ADC EST
       JSR SLOTAD
       ORA T1
       LDX CN
       STA CPORT,X
       LDA C
       STA CPOS,X
       LDA #$FF
       STA CHO,X
       INC CN
       LDX T1
       INX
       TXA
       BNE KO21
KO22   INC C
       LDA C
       CMP NE
       BNE KO20A
; Channels for the voices, the most important one first. If there are too few channels, the last voices are left out
       LDX #8             ; without a channel the envelope writes to $02F0
ZU0    LDA #$F0
       LDY #$02
       JSR ZUSCHR
       DEX
       BPL ZU0
       INX
ZU1    CPX VN
       BEQ ZU6
       CPX CN
       BEQ ZU6
       LDA #$FF
       STA FREI
       LDY #0
ZU2    LDA CHO,Y
       BPL ZU3
       LDA CPOS,Y
       CMP VPOS,X
       BEQ ZU4            ; free channel on its own card
       LDA FREI
       BPL ZU3
       STY FREI           ; otherwise the first free one
ZU3    INY
       CPY CN
       BNE ZU2
       LDY FREI
ZU4    TXA
       STA CHO,Y
       LDA CPORT,Y
       PHA
       TXA
       ASL A
       TAY
       PLA
       STA PRV,Y
       CLC
       ADC #4
       STA PRT,Y
       SBC #3             ; carry is 0: minus 4
       LDY #$C0
       JSR ZUSCHR
       INX
       BNE ZU1
ZU6    TXA                ; number of tracks for the engine, * 2
       CLC
       ADC #2
       ASL A
       STA QNA+1
       STA QNB+1
       RTS
; Volume port $YYAA for the envelopes of voice X, in both copies of the engine
ZUSCHR STX TMP
       JSR ZUS1
       PHA
       TXA
       CLC
       ADC #9
       TAX
       PLA
       JSR ZUS1
       LDX TMP
       RTS
ZUS1   PHA
       LDA VADL,X
       STA PTR
       LDA VADH,X
       STA PTR+1
       TYA
       LDY #1
       STA (PTR),Y
       TAY
       PLA
       PHA
       STX C
       LDX #0
       STA (PTR,X)
       LDX C
       PLA
       RTS
VADL   DB <PV0A+1,<PV1A+1,<PV2A+1,<PV3A+1,<PV4A+1,<PV5A+1,<PV6A+1,<PV7A+1,<PV8A+1
       DB <PV0B+1,<PV1B+1,<PV2B+1,<PV3B+1,<PV4B+1,<PV5B+1,<PV6B+1,<PV7B+1,<PV8B+1
VADH   DB >PV0A+1,>PV1A+1,>PV2A+1,>PV3A+1,>PV4A+1,>PV5A+1,>PV6A+1,>PV7A+1,>PV8A+1
       DB >PV0B+1,>PV1B+1,>PV2B+1,>PV3B+1,>PV4B+1,>PV5B+1,>PV6B+1,>PV7B+1,>PV8B+1
; Zero page of the engine: pointers to the lists of sections, all envelopes silent
NULL   LDA VN
       CLC
       ADC #2
       ASL A
       TAX
NU1    DEX
       BMI NU2
       LDA DATEN+$502,X
       STA ORDL,X
       JMP NU1
NU2    LDX #20
NU3    LDA #0             ; a byte 0 on the page of silence: every track starts with its first section
       STA PTL,X
       LDA #STILLE
       STA PTL+1,X
       LDA #1
       STA CNT1,X
       CPX #18
       BCS NU4
       LDA #0
       STA POS1,X
       STA POS1+1,X
       LDA #1
       STA TIM,X
NU4    DEX
       DEX
       BPL NU3
       LDX #9
NU5    LDA SEKT,X
       STA SEK,X
       DEX
       BPL NU5
       LDA #$B0
       STA ZT1
       STA ZT2
       STA ZT3
       RTS
SEKT   DB 125,125,124,125,124,125,124,125,124,125
; Patch the engine: addresses of the two sample DACs and control word tables
EINST  LDX #1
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
       CPX #2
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
KENN   DB "MC16SONG8"
KSPUR  DB 0,0,0,0,0,1,0,1,2      ; card for each position: tracks, 1/2/3 cards
KSTIM  DB 0,0,0,0,1,1,0,1,2      ; the same for voices
;#END
;#IF PRODOS
;#INSERT disk
;#END
ENDEH  = *
