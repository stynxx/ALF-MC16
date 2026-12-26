; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - part 3: search for disk controllers
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 6
; Lies in the free space behind the engine ($0900-$1EFF), in main memory. Must not contain addresses of parts 1 and 2,
; because these differ with 48K.
       ORG TEIL3
;#IF DOS
; Is there a Disk II controller in slot NCS? Z = yes. Its ROM starts with A2 20 A0 00 A2 03; the routine
; that boot.s uses starts at $5C with 18 08.
DISK2  LSR A
       LSR A
       LSR A
       LSR A
       ORA #$C0
       STA PTR+1
       LDA #0
       STA PTR
       LDX #4
DK1    LDY DKO,X
       LDA (PTR),Y
       CMP DKW,X
       BNE DK2
       DEX
       BPL DK1
       LDA #0
DK2    RTS
DKO    DB 1,3,5,$5C,$5D
DKW    DB $20,$00,$03,$18,$08
;#ELSE
; Is there a card with a driver for blocks of 512 bytes in slot NCS? Z = yes. Byte $FF of its ROM is the address of the driver;
; $00: Disk II, $FF: only 13 sectors.
DISK2  LSR A
       LSR A
       LSR A
       LSR A
       ORA #$C0
       STA PTR+1
       LDA #0
       STA PTR
       LDX #2
DK1    LDY DKO,X
       LDA (PTR),Y
       CMP DKW,X
       BNE DK2
       DEX
       BPL DK1
       LDY #$FF
       LDA (PTR),Y
       BEQ DK3
       CMP #$FF
       BEQ DK3
       LDA #0
DK2    RTS
DK3    LDA #1
       RTS
DKO    DB 1,3,5
DKW    DB $20,$00,$03
;#END
