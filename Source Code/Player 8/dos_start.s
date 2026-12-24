; Player 8 for the ALF MC16 - start from DOS 3.3 (BRUN PLAYER8)
;
; Documentation: "4 Player 8 Manual and Internals.pdf", sections 6 (memory) and 7 (disk)
; Loaded to $4000. Behind this page follow the pages of the player: $0800-$1FFF, $F100-$FDFF and
; $D000-$DFFF (bank 1). They are copied to their places; then the player runs without DOS, exactly
; like the self-starting version. ESC in the player boots the disk again.
CP     = $F3              ; head position, as in boot.s
JV     = $F6
FROM   = $06
TO     = $08
IOBSL  = $B7E9            ; slot * 16 of the last disk access (parameter list of DOS 3.3)
       ORG $4000
       SEI
       CLD
; Is there RAM at $D000 (language card or IIe)?
       LDA $C083
       LDA $C083
       LDA $D000
       TAX
       EOR #$FF
       STA $D000
       CMP $D000
       BNE NORAM
       STX $D000
       LDA IOBSL
       STA $2B
       LDA #0
       STA $03F4          ; RESET reboots
       STA FROM
       STA TO
       LDA #$41
       STA FROM+1
       LDY #$08           ; boot page and engine
       LDX #$20
       JSR COPY
       LDY #$F1           ; part 1
       LDX #$FE
       JSR COPY
       LDA $C08B          ; part 2: bank 1
       LDA $C08B
       LDY #$D0
       LDX #$E0
       JSR COPY
       LDA #$60           ; the ROM read routine returns with RTS, see boot.s
       STA ENT
       LDX #0
       TXA
CLS    STA $2300,X        ; page of silence
       INX
       BNE CLS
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
       LDA $C051          ; text, page 1
       LDA $C054
       JMP STARTD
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
NORAM  LDA $C082
       CLI
       LDX #0
NR1    LDA MSG,X
       BEQ NR2
       ORA #$80
       JSR $FDF0          ; screen output without DOS, which is still active here
       INX
       BNE NR1
NR2    RTS
MSG    DB 13,"PLAYER 8 NEEDS 64K",13,0
