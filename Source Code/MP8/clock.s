; (2026) VMM - Vintage Micro Music
; MP8 (Music Player 8) for the ALF MC16 - part 3: tables for the clock
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 6; "2 MC16 Song and Sample Format.pdf", section 4
; Lies in the free space behind the engine ($0900-$1EFF), in main memory. Must not contain addresses of parts 1 and 2,
; because these differ with 48K.
       ORG TEIL3
; Tables for the clock: BUF seconds, $0200 tens, $0100 minutes, entry X = step X-1 of the page order. The times
; (4 bits, seconds until the next step or pair of steps) lie behind the page order.
UHRTAB LDA UEA+2          ; page BUF, not the same with 48K
       STA UHB+2
       LDA #$B0
       STA ZT1
       STA ZT2
       STA ZT3
       LDY NPL
       INY                ; first entry
       LDX #0
UH1    INX
       LDA ZT1
UHB    STA $FF00,X
       LDA ZT2
       STA $0200,X
       LDA ZT3
       STA $0100,X
       DEX                ; X = step
       CPX NPL
       BEQ UH9
       TXA
       INX
       STX S1
       LSR A              ; C = 1: odd step
       LDX STUFE
       DEX
       BEQ UH2            ; one entry for each step
       BCC UH5            ; one entry for two steps: counts behind the second
       LSR A
UH2    LDA ORD,Y
       BCC UH3A           ; first entry in the upper half of the byte
       INY
       BCS UH3B
UH3A   LSR A
       LSR A
       LSR A
       LSR A
UH3B   AND #15
       STA TMP
UH4    DEC TMP
       BMI UH5
       INC ZT1
       LDA ZT1
       CMP #$BA
       BCC UH4
       LDA #$B0
       STA ZT1
       INC ZT2
       LDA ZT2
       CMP #$B6
       BCC UH4
       LDA #$B0
       STA ZT2
       INC ZT3
       BNE UH4
UH5    LDX S1
       BNE UH1
UH9    LDA #$B0
       STA ZT1
       STA ZT2
       STA ZT3
       RTS
