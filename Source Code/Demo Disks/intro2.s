; (2026) VMM - Vintage Micro Music
; INTRO, part 2 - runs at $0400-$07FF, the text page, which is not visible behind the picture.
; Reads the file INTRO DATA: pieces of memory that build_demos.py has prepared (picture, sample engine, tables, samples,
; event stream for three cards in slots 2, 3 and 4). In front of each piece: first page (0 = end), number of pages, kind
; (0 main memory, 1 auxiliary memory, 2 copy these pages from main to auxiliary memory). The pieces are compressed as in
; Document 2, section 4; build_demos.py adds the routines for reading and unpacking from ../MP8/loader.s.
MP8AB  = $3FFC            ; the 4 bytes in front of the program, address and length, lie before $4000
       ORG $0400
TITEL  LDX #NDATEN-NAMEN
       JSR FINDE
       BCS WEG
       JSR ANFG
       LDA #4             ; behind address and length of the file
       STA BO
TI1    LDA $C000
       BMI WEG
       JSR GETB
       TAX
       BEQ SPIEL
       PHA
       JSR GETB
       STA LEN+1
       JSR GETB
       STA BNK
       PLA
       LDX BNK
       CPX #2
       BEQ TI2
       STA ZIEL+1
       LDA #0
       STA ZIEL
       STA LEN
       JSR ENTP
       JMP TI1
TI2    PHA                ; A = first page, X = page behind the last one
       CLC
       ADC LEN+1
       TAX
       PLA
       JSR KOPB
       JMP TI1
SPIEL  LDX $2B            ; motor off
       LDA $C088,X
       JSR GO             ; until the end or a key; this program lies in both banks, too
       STA $C002
       STA $C004
; The player: black hi-res page 1, then load MP8 to $4000 and start it like DOS does
WEG    LDA $C010          ; the key that ended the title is not meant for the player
       LDA #$20
       STA PTR+1
       LDY #0
       STY PTR
       TYA
WE1    STA (PTR),Y
       INY
       BNE WE1
       INC PTR+1
       LDX PTR+1
       CPX #$40
       BNE WE1
       STA $C00C
       STA $C05F
       LDA $C054
       LDX #0
       JSR FINDE
       BCS FFORM
       JSR LTSL
       LDA #<MP8AB
       STA SQ
       LDA #>MP8AB
       STA SQ+1
WE2    LDA TI             ; until the end of the track/sector list
       BEQ WE3
       TAY
       LDA TSL,Y
       BEQ WE4
       JSR NSEK
       INC SQ+1
       BNE WE2
WE3    LDA TSL+1
       BEQ WE4
       JSR NSEK
       INC SQ+1
       BNE WE2
WE4    LDA $2B            ; where the start of MP8 expects the slot
       STA IOBSL
       LDX #ENDS-ENDE-1   ; the rest clears this page
WE5    LDA ENDE,X
       STA $0100,X
       DEX
       BPL WE5
       JMP $0100
ENDE   LDX #0
       LDA #$A0
EN1    STA $0400,X
       STA $0500,X
       STA $0600,X
       STA $0700,X
       INX
       BNE EN1
       JMP $4000
ENDS   = *
FFORM  JMP NEUST          ; damaged disk or no player: restart
; First sector of the file whose list is at LT/LS to BUF
ANFG   JSR LTSL
       LDA #0
       STA SQ
       LDA #>BUF
       STA SQ+1
       JMP NSEK
; Find the file with the name at NAMEN+X: LT/LS = its track/sector list; carry = not there
FINDE  STX IDX
       LDA #17
       STA LT
       LDA #0
       STA LS
FD1    LDA #0
       STA $26
       LDA #>BUF
       STA $27
       JSR RDSEC
       LDA BUF+1          ; next sector of the directory
       BEQ FD9
       STA LT
       LDA BUF+2
       STA LS
       LDA #0
       STA $26
       JSR RDSEC1
       LDX #11
FD2    LDA BUF,X
       BEQ FD9            ; never used: end
       CMP #$FF
       BEQ FD5
       STX CNT
       LDY IDX
FD3    LDA NAMEN,Y
       BEQ FD6
       CMP BUF+3,X
       BNE FD4
       INX
       INY
       BNE FD3
FD4    LDX CNT
FD5    TXA
       CLC
       ADC #35
       TAX
       BCC FD2
       LDA BUF+1          ; next sector
       BEQ FD9
       STA LT
       LDA BUF+2
       STA LS
       LDA #0
       STA $26
       JSR RDSEC1
       LDX #11
       BNE FD2
FD6    LDX CNT
       LDA BUF,X
       STA LT
       LDA BUF+1,X
       STA LS
       CLC
       RTS
FD9    SEC
       RTS
RDSEC1 LDA #>BUF
       STA $27
       JMP RDSEC
NAMEN  DB $CD,$D0,$B8,$A0,0                                   ; MP8
NDATEN DB $C9,$CE,$D4,$D2,$CF,$A0,$C4,$C1,$D4,$C1,$A0,0       ; INTRO DATA
