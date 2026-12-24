; Player 8 for the ALF MC16 - boot sector and disk routine
;
; Documentation: "4 Player 8 Manual and Internals.pdf", section 7 (the disk) and section 6 (memory)
; Track 0, sector 0. The ROM of the Disk II controller loads it to $0800. RDSEC reuses the read
; routine of that ROM, so the player needs no DOS.
; Boot sector: loads the system from tracks 0-2 (which DOS 3.3 keeps free anyway) and stays at $0800 as disk routine.
; RDSEC reads track LT, sector LS (DOS numbering) to ($26). No DOS needed.
LT     = $F0
LS     = $F1
CP     = $F3              ; head position in half tracks
SEITE  = $F4
JV     = $F6
       ORG $0800
       DB 1
ENT    JMP INIT           ; becomes RTS: the ROM jumps here after every sector
; Move the head to track LT, then let the controller ROM read sector LS
RDSEC  LDX $2B
       LDA $C089,X        ; motor on
SEEK   LDA LT
       ASL A
       CMP CP
       BEQ DA
       BCS REIN
       DEC CP
       DEC CP
REIN   INC CP
       LDA CP
       AND #3
       ASL A
       ORA $2B
       TAX
       LDA $C081,X
       LDY #20            ; about 20 ms
WA1    LDA #146
WA2    SEC
       SBC #1
       BNE WA2
       DEY
       BNE WA1
       LDA $C080,X
       JMP SEEK
DA     LDX LS
       LDA PHYS,X
       STA $3D
       LDA LT
       STA $41
       LDX $2B
       JMP (JV)
PHYS   DB 0,13,11,9,7,5,3,1,14,12,10,8,6,4,2,15
INIT   SEI
       LDX $2B            ; the controller ROM leaves magnet 0 of the head switched on. In a real drive it
       LDA $C080,X        ; would hold the head on track 0, and the ROM would then wait for track 1 forever
       LDX #0
       STX $03F4          ; RESET reboots
       STX CP
       STX LT
       LDA #$60
       STA ENT
       LDA #$A0
CLR    STA $0400,X
       STA $0500,X
       STA $0600,X
       STA $0700,X
       INX
       BNE CLR
       TXA
CLS    STA $2300,X        ; page of silence
       INX
       BNE CLS
TX     LDA TEXT,X
       BEQ TXE
       ORA #$80
       STA $05B0,X
       INX
       BNE TX
TXE    LDA $2B
       LSR A
       LSR A
       LSR A
       LSR A
       ORA #$C0
       STA JV+1
       LDA #$5C
       STA JV
       LDA $C083          ; read and write RAM, bank 2
       LDA $C083
       LDA #15
       STA LS
       LDA #9
       STA SEITE
LAD    LDA SEITE
       CMP #$20
       BCC LA1
       ADC #$D0           ; $20.. -> $F1..  (carry is set)
LA1    CMP #$FE
       BCS FERTIG
       STA $27
       LDA #0
       STA $26
       JSR RDSEC
       INC SEITE
       DEC LS
       BMI LA2
       BNE LAD
       LDA LT             ; track 0, sector 0 is this boot sector
       BNE LAD
LA2    LDA #15
       STA LS
       INC LT
       BNE LAD
FERTIG JMP $F100
; Leave the player: switch the ROM on and boot the disk in drive 1 (this code must be below $C000)
NEUST  LDA $C082
       LDA #0
       STA JV
       JMP (JV)
TEXT   DB "MC16-PLAYER WIRD GELADEN",0
