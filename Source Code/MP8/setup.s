; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - setup: recognises the memory and puts the player into its place
;
; Documentation: "4 MP8 Manual and Internals.pdf", sections 6 (memory) and 7 (disk)
; Runs at $4000. Behind it follow the pages of the player: engine and tables from $0900 on, part 1, part 2, and the list
; of changes that moves parts 1 and 2 from the language card to the end of main memory (48K), all compressed.
; Entries: $4000 from DOS 3.3 or ProDOS, page $0800 follows at BOOTQ; $4003 from the boot sector; $4006 from the other player.
; ProDOS starts at $2000 and moves the program first.
MEM    = $98              ; result: 0 = 48K, 1 = 64K, 2 = 128K
FROM   = $06
ANFT   = $8E              ; unpacking: place behind the last byte
PT1    = $E0
TO     = $08
CHG    = $1A
BLEIB  = $AF              ; see loader.s
;#IF DOS
CP     = $F3              ; head position, as in boot.s
JV     = $F6
IOBSL  = $B7E9            ; slot * 16 of the last disk access (parameter list of DOS 3.3)
;#ELSE
DEVNUM = $BF30            ; ProDOS: drive * $80 + slot * 16 of the last disk access
NLW    = $92
; Start as SYSTEM file at $2000: move everything behind this page (ANZ pages) to $4000 and up, from the end on
       ORG $2000
       SEI
       CLD
       LDX #ANZ
       LDY #0
VS1    LDA ANZ*256+$2000,Y
VS2    STA ANZ*256+$3F00,Y
       INY
       BNE VS1
       DEC VS1+2
       DEC VS2+2
       DEX
       BNE VS1
       JMP $4000
UMZE   = *
;#END
       ORG $4000
       JMP DOS
       JMP DIREKT
       SEI                ; from the other player: page $0800, slot, drive and settings stay
       CLD
       LDA #1
       BNE MEM0
DIREKT SEI
       CLD
       JMP MEM00
DOS    SEI
       CLD
;#IF DOS
       LDA IOBSL
       STA $2B
;#ELSE
       LDA #0
       LDY DEVNUM
       BPL DOS1
       LDA #1
DOS1   STA NLW
       TYA
       AND #$70
       STA $2B
       STA $C000          ; 80STORE off, 40 columns
       STA $C00C
       STA $C00E
;#END
       LDX #0
       STX $03F4          ; RESET reboots
CP1    LDA BOOTQ,X        ; boot sector: disk routine
       STA $0800,X
       INX
       BNE CP1
;#IF DOS
       LDA #$60           ; the ROM read routine returns with RTS, see boot.s
       STA ENT
; Table for decoding disk bytes, X = 3-127. Normally the controller ROM creates it when booting,
; but the program that ran before may have overwritten page 3. A disk byte is valid if it has two
; adjacent one bits and at most one pair of zero bits.
       LDY #0
       LDX #3
DT1    STX TO
       TXA
       ASL A
       BIT TO
       BEQ DT3
       ORA TO
       EOR #$FF
       AND #$7E
DT2    BCS DT3
       LSR A
       BNE DT2
       TYA
       STA $0356,X
       INY
DT3    INX
       BPL DT1
       LDA $2B
       LSR A
       LSR A
       LSR A
       LSR A
       ORA #$C0
       STA JV+1
       LDA #$5C
       STA JV
       LDA #80            ; head position unknown: the player moves it to track 0 first
       STA CP
       LDX $2B
       LDA $C08A,X        ; drive 1
;#END
       LDA $C051          ; text, page 1
       LDA $C054
; ---- How much memory? ----
MEM00  LDA #0
MEM0   STA BLEIB
       LDX #0
       STX FROM
       STX TO
       STX MEM
       LDA $C083          ; RAM at $D000 (language card or IIe)?
       LDA $C083
       LDA $D000
       TAY
       EOR #$FF
       STA $D000
       CMP $D000
       BNE PUT
       STY $D000
       INC MEM
       LDA $C082
       LDA $FBB3          ; auxiliary memory: only a IIe or later has the switches
       CMP #$06
       BNE PUT
       LDX #AUXE-AUXR-1   ; reading it needs a routine outside the switched area
AM1    LDA AUXR,X
       STA $0100,X
       DEX
       BPL AM1
       STA $C000          ; 80STORE off
       LDY #$55
       JSR AUXT
       BNE PUT
       LDY #$AA
       JSR AUXT
       BNE PUT
       INC MEM
; ---- Copy the player ----
PUT    LDA #<PACK         ; engine: compressed
       STA FROM
       LDA #>PACK
       STA FROM+1
       LDA #0
       LDY #$09
       JSR ZIELAN
       LDA #<ENDE1
       LDX #>ENDE1
       JSR ENTP
       LDA #0             ; parts 1 and 2 and the list, one after the other from IMAGE on
       LDY #>IMAGE
       JSR ZIELAN
       LDA #<ENDE2
       LDX #>ENDE2
       JSR ENTP
       LDA #0
       STA FROM
       STA TO
       LDA #>IMAGE
       STA FROM+1
       LDX #0
       TXA
CLS    STA STILLE*256,X        ; page of silence
       INX
       BNE CLS
;#IF DOS
       LDA MEM
       BEQ PUT48
;#END
       LDA $C083          ; part 1: always visible part of the language card
       LDA $C083
       LDY #>P64
       LDX #>P64+N1*256
       JSR COPY
       LDA $C08B          ; part 2: bank 1
       LDA $C08B
       LDY #$D0
       LDX #$D0+N2
       JSR COPY
       JMP P64
;#IF DOS
; 48K: first apply the changes. List: number of bytes to skip (255: skip 254, no change), new value
PUT48  LDA $C082
       LDA #<LIST
       STA CHG
       LDA #>LIST
       STA CHG+1
       LDA FROM+1
       STA TO+1
       LDY #0
CH1    LDA (CHG),Y
       INC CHG
       BNE CH2
       INC CHG+1
CH2    TAX
       CPX #255
       BNE CH3
       DEX
CH3    CLC
       TXA
       ADC TO
       STA TO
       BCC CH4
       INC TO+1
CH4    CPX #254
       BEQ CH1
       LDA (CHG),Y
       INC CHG
       BNE CH5
       INC CHG+1
CH5    STA (TO),Y
       LDA TO+1
       CMP #>LASTB
       BNE CH1
       LDA TO
       CMP #<LASTB
       BNE CH1
       LDA #0
       STA TO
       LDY #>P48
       LDX #0
       STX FROM
       LDX #$C0
       JSR COPY
       JMP P48
;#END
ZIELAN STA TO
       STY TO+1
       RTS
; Unpack from (FROM) to (TO) until address XA. The same method as in loader.s, but from memory
ENTP   STA ANFT
       STX ANFT+1
EN1    LDA TO
       CMP ANFT
       LDA TO+1
       SBC ANFT+1
       BCS EN9
       JSR HOLB
       TAX
       BMI EN3
       INX                ; X single bytes
EN2    JSR HOLB
       JSR LEG
       DEX
       BNE EN2
       BEQ EN1
EN3    AND #127           ; copy X bytes from TO + negative distance
       CLC
       ADC #3
       TAX
       JSR HOLB
       CLC
       ADC TO
       STA PT1
       PHP
       JSR HOLB
       PLP
       ADC TO+1
       STA PT1+1
EN4    LDY #0
       LDA (PT1),Y
       INC PT1
       BNE EN5
       INC PT1+1
EN5    JSR LEG
       DEX
       BNE EN4
       BEQ EN1
EN9    RTS
HOLB   LDY #0
       LDA (FROM),Y
       INC FROM
       BNE HL9
       INC FROM+1
HL9    RTS
LEG    LDY #0
       STA (TO),Y
       INC TO
       BNE LG9
       INC TO+1
LG9    RTS
; Copy pages Y to X-1 from (FROM)
COPY   STY TO+1
       STX LAST+1
       LDY #0
CO1    LDA (FROM),Y
       STA (TO),Y
       INY
       BNE CO1
       INC FROM+1
       INC TO+1
       LDA TO+1
LAST   CMP #0
       BNE CO1
       RTS
; Write Y to $2000 and its complement to $2400 of the auxiliary memory and read them back. Z = memory is there.
; A card with 1 KB shows the same byte at both addresses.
AUXT   STA $C005
       STY $2000
       TYA
       EOR #$FF
       STA $2400
       STA $C004
       STA TO+1
       JSR $0100
       CPX TO+1
       BNE AU9
       STY TO+1
       CMP TO+1
AU9    RTS
AUXR   STA $C003
       LDX $2400
       LDA $2000
       STA $C002
       RTS
AUXE   = *
