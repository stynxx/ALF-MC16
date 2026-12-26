; (2026) VMM - Vintage Micro Music
; INTRO - title picture and title music of the demo disks; then it starts MP8
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 7
; Part 1, the start: DOS 3.3 loads it to $2000 (BRUN INTRO). In front of it build_demos.py puts "dos_start" from
; ../MP8/setup.s, which sets up the disk routine at $0800. Constants: DHGR = 1 for the picture with 560 x 192 points
; (needs 128K), LAENGE = pages of part 2, PROGL = where part 2 lies here.
       LDX #0
INA    LDA PROGL,X        ; part 2 to $0400-$07FF; the picture hides it
       STA $0400,X
       LDA PROGL+$100,X
       STA $0500,X
       LDA PROGL+$200,X
       STA $0600,X
       LDA PROGL+$300,X
       STA $0700,X
       INX
       BNE INA
       LDA #0             ; the head position is unknown: go to track 0 first
       STA LT
       STA LS
       STA $26
       LDA #>BUF
       STA $27
       JSR RDSEC
       LDA #DHGR
       BEQ IN1
       LDA $C082
       LDA $FBB3          ; IIe or later?
       CMP #$06
       BNE OHNE
       LDX #AUXE-AUXR-1
IN2    LDA AUXR,X
       STA $0100,X
       DEX
       BPL IN2
       STA $C000
       LDY #$55
       JSR AUXT
       BNE OHNE
       LDY #$AA
       JSR AUXT
       BNE OHNE
       LDA $C083          ; samples in the language card, bank 2
       LDA $C083
       STA $C005
       JSR LEER
       STA $C004
IN1    JSR LEER
       LDA $C055          ; page 2
       LDA $C057
       LDA $C052
       LDA #DHGR
       BEQ IN3
       STA $C00D          ; 80 columns
       STA $C05E          ; double hi-res
IN3    LDA $C050
       JMP TITEL
OHNE   JMP WEG            ; not enough memory for the picture: only the player
; Black page 2
LEER   LDA #$40
       STA PTR+1
       LDY #0
       STY PTR
       LDX #$20
       TYA
LE1    STA (PTR),Y
       INY
       BNE LE1
       INC PTR+1
       DEX
       BNE LE1
       RTS
