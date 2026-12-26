; ---- Change to the other player without a restart (inserted into menu.s) ----
; It is a file on the same disk, or on the one in drive 1. It is loaded to $4000 and started at $4006; there it finds the disk
; routine in page $0800 and all settings as they are.
WECHSL LDA LW
       PHA
       JSR FINDPL
       BCC WL2
       LDA LW
       BEQ WL9            ; not on the disk in drive 1
       LDA #0
       JSR WLAUFW
       JSR FINDPL
       BCC WL2
       PLA
       JSR WLAUFW
       PHA
WL9    PLA
       LDA #<TKEIN
       LDX #>TKEIN
       JMP FMELD
WL2    LDA #<TLADE
       LDX #>TLADE
       JSR PRINT
       JSR LTSL
       LDA #<$3FFC        ; the 4 bytes in front of the program lie before $4000
       STA SQ
       LDA #>$3FFC
       STA SQ+1
WL3    LDY TI
       LDA TSL,Y
       BEQ WL4            ; end of the file, always within one list
       JSR NSEK
       INC SQ+1
       BNE WL3
WL4    PLA
       CMP LW
       BEQ WL5
       JSR WLAUFW
WL5    JSR MOTAUS
       JMP $4006
; Change to drive A of this controller; A stays
WLAUFW STA NLW
       LDA $2B
       STA NCS
       JSR LAUFW
       LDA NLW
       RTS
; Look for the other player: LT/LS = its track/sector list; carry = not there
FINDPL JSR BEREIT
       BCS FP9
       LDX #0
       JMP FINDE
FP9    RTS
; Is there a disk in the drive? If it is used for the first time, move the head to track 0. Carry = no
BEREIT JSR DISKDA
       BCS FP9
       LDA CP
       CMP #80
       CLC
       BNE FP9
       LDA #0
       STA LT
       STA LS
       JSR INBUF
       CLC
       RTS
;#IF MP8
NAMEN  DB $C1,$CD,$D0,$A0,0                     ; AMP
;#ELSE
NAMEN  DB $CD,$D0,$B8,$AE,$CD,$C3,$A0,0         ; MP8.MC
;#END
; Find the file with the name at NAMEN+X: LT/LS = its track/sector list; carry = not there
FINDE  STX IDX
       LDA #17
       STA LT
       LDA #0
       STA LS
       JSR INBUF
FD1    LDA BUF+1          ; next sector of the directory
       BEQ FD9
       STA LT
       LDA BUF+2
       STA LS
       JSR INBUF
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
       BCS FD1
FD6    LDX CNT
       LDA BUF,X
       STA LT
       LDA BUF+1,X
       STA LS
       CLC
       RTS
FD9    SEC
       RTS
