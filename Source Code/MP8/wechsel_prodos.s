; ---- Change to the other player without a restart (inserted into menu.s) ----
; It is a SYSTEM file in the directory shown, in the main directory of this drive or in that of drive 1. It is loaded to
; $3F00, so that its program lies at $4000, and started at $4006; there it finds the disk routine in page $0800 and all
; settings as they are.
WECHSL LDA UNIT
       PHA
       LDA DIRB
       LDX DIRB+1
       JSR FINDPL
       BCC WL2
       LDA #2
       LDX #0
       JSR FINDPL
       BCC WL2
       LDA UNIT
       AND #$7F
       STA UNIT
       LDA #2
       LDX #0
       JSR FINDPL
       BCC WL2
       PLA
       STA UNIT
       LDA #<TKEIN
       LDX #>TKEIN
       JMP FMELD
WL2    LDA #<TLADE
       LDX #>TLADE
       JSR PRINT
       LDA #63            ; last place of the list
       STA DI
       JSR OEFFNE
       LDY #22
       LDA (PTR),Y
       CMP #1
       INY
       LDA (PTR),Y
       ADC #0
       STA KN             ; pages
       LDA #0
       STA TI
       STA HALB
       LDA #$3F
       STA SQ+1
WL3    JSR NSEK
       INC SQ+1
       DEC KN
       BNE WL3
       PLA
       STA UNIT
       JMP $4006
; Look for the other player in the directory with the first block A/X. It gets the last place of the list; carry = not there
FINDPL STA BLK
       STX BLK+1
FP1    JSR RDBLK
       BCS FP9
       LDA #4
       STA SCR
       LDA #>BUF
       STA SCR+1
       LDA #13
       STA CNT
FP2    LDY #0
       LDA (SCR),Y
       AND #$0F
       CMP #NAMLEN
       BNE FP4
       TAY
FP3    LDA (SCR),Y
       CMP NAMEN-1,Y
       BNE FP4
       DEY
       BNE FP3
       LDA (SCR),Y
       AND #$F0
       CMP #$20           ; with one index block
       BEQ FP5
FP4    LDA SCR
       CLC
       ADC #39
       STA SCR
       BCC FP4A
       INC SCR+1
FP4A   DEC CNT
       BNE FP2
       LDA BUF+2          ; next block
       STA BLK
       LDA BUF+3
       STA BLK+1
       ORA BLK
       BNE FP1
FP9    SEC
       RTS
FP5    LDA #63
       JSR EINTR
       LDX #4
FP6    LDY FPV,X
       LDA (SCR),Y
       LDY FPN,X
       STA (PTR),Y
       DEX
       BPL FP6
       LDY #2
       LDA #4
       STA (PTR),Y
       CLC
       RTS
FPV    DB 17,18,17,21,22  ; key block, length: from the directory of ProDOS ...
FPN    DB 0,1,2,22,23     ; ... to the list
;#IF MP8
NAMEN  DB "AMP.SYSTEM"
NAMLEN = 10
;#ELSE
NAMEN  DB "MP8.MC.SYSTEM"
NAMLEN = 13
;#END
