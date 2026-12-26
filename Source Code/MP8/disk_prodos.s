; ---- ProDOS: files (inserted into loader.s) ----
; At the start: the drive MP8 comes from, or the first one that can be used
ERSTES LDA $2B
       STA NCS
       JSR DISK2
       BEQ ER2
       LDA #0
       STA NLW
       LDA #$70
ER1    STA NCS
       JSR DISK2
       BEQ ER2
       LDA NCS
       SEC
       SBC #$10
       BNE ER1
ER2    JSR LAUFW
       LDA TREIB+2
       STA STEU+2         ; ESC boots from here
       RTS
; Change to drive NLW of the card NCS (slot * 16)
LAUFW  LDA NCS
       STA $2B
       JSR DISK2          ; sets PTR = ROM of the card
       BNE LAF9
       LDY #$FF
       LDA (PTR),Y
       STA TREIB+1
       LDA PTR+1
       STA TREIB+2
       LDA NLW
       STA LW
       LSR A              ; bit 7: drive
       LDA $2B
       BCC LAF1
       ORA #$80
LAF1   STA UNIT
       LDA #2             ; its main directory
       STA DIRB
       LDA #0
       STA DIRB+1
       STA SKIP
LAF9   RTS
; Open file DI, first 256 bytes to BUF; keeps PTR. Bit 2 of the kind: there is an index block
OEFFNE LDA DI
       JSR EINTR
       LDY #0
       STY PACKT
       STY HALB
       STY TI
       STY SQ
       LDA (PTR),Y
       STA BLK
       STA TSL
       INY
       LDA (PTR),Y
       STA BLK+1
       STA TSLH
       LDA #0
       STA TSL+1
       STA TSLH+1
       INY
       LDA (PTR),Y
       AND #4
       BEQ OE2
       JSR RDBLK
       BCS NSF
       LDY #0
OE1    LDA BUF,Y
       STA TSL,Y
       CPY #$F0           ; 240 blocks = 120 KB; behind them are the vectors of the processor
       BCS OE3
       LDA BUF+256,Y
       STA TSLH,Y
OE3    INY
       BNE OE1
OE2    LDA #>BUF
       STA SQ+1
; Read the next 256 bytes to (SQ)
NSEK   LDA HALB
       BNE NS2
       LDY TI
       LDA TSL,Y
       STA BLK
       LDA TSLH,Y
       STA BLK+1
       ORA BLK
       BEQ NSF            ; end of the file
       INC TI
       JSR RDBLK
       BCS NSF
NS2    LDA #>BUF
       CLC
       ADC HALB
       STA NS3+2
       LDY #0
NS3    LDA BUF,Y
       STA (SQ),Y
       INY
       BNE NS3
       LDA HALB
       EOR #1
       STA HALB
       RTS
NSF    JMP FFORM
; ---- Parts of dir_prodos.s for which there is no room in part 2 ----
; Add entry (SCR) to the list, unless it is not suitable; carry = no room
EINTRAG LDY #0
       LDA (SCR),Y
       LSR A
       LSR A
       LSR A
       LSR A
       BEQ EGN            ; deleted
       CMP #3
       BCC EG1
       CMP #13
       BNE EGN
       LDA #2             ; directory
       BNE EG2
EG1    LSR A
       TAX                ; 0: one block, 1: with index block
       LDY #16
       LDA (SCR),Y
;#IF AMP
       CMP #$FA           ; INT: ALF song
       BNE EGN
       LDA #1
;#ELSE
       CMP #$06           ; BIN: perhaps a song, see PRUEFE
       BNE EGN
       LDA #0
;#END
       DEX
       BNE EG2
       ORA #4
EG2    STA KN
       LDA CNT2
       INC CNT2
       BNE EG2A
       DEC CNT2
EG2A
       SEC
       SBC SKIP
       BCC EGN            ; on an earlier page
       CMP #SEITEN_E
       BCS EG9
       LDA DN
       JSR EINTR
       LDY #17
       LDA (SCR),Y
       PHA
       INY
       LDA (SCR),Y
       LDY #1
       STA (PTR),Y
       DEY
       PLA
       STA (PTR),Y
       LDY #2
       LDA KN
       STA (PTR),Y
       LDY #0             ; name; a period becomes a space
       LDA (SCR),Y
       AND #$0F
       STA KRT
EG3    INY
       CPY KRT
       BEQ EG4
       LDA #$A0
       BCS EG6
EG4    LDA (SCR),Y
       CMP #46
       BNE EG5
       LDA #32
EG5    ORA #$80
EG6    INY
       INY
       STA (PTR),Y
       DEY
       DEY
       CPY #21
       BNE EG3
       LDY #19            ; number of blocks
       LDA (SCR),Y
       STA TMP
       INY
       LDA (SCR),Y
       STA KRT
       JSR GROESS
       LDA KN
       LSR A
       BCC EG7
       LDY #21            ; ALF song: length
       LDA (SCR),Y
       PHA
       INY
       LDA (SCR),Y
       INY
       STA (PTR),Y
       DEY
       PLA
       STA (PTR),Y
EG7    INC DN
EGN    CLC
EG9    RTS
; Additional entry: A = 0 "..", 1 "MORE"; block number 0 or 1
ZUSATZ PHA
       LDA DN
       JSR EINTR
       LDY #1
       LDA #0
       STA (PTR),Y
       DEY
       PLA
       STA (PTR),Y
       TAX
       BEQ ZS1
       LDX #TMEHR-TOBEN
ZS1    LDY #2
       TYA
       STA (PTR),Y
ZS2    INY
       LDA TOBEN,X
       BNE ZS3
       DEX
       LDA #32
ZS3    ORA #$80
       STA (PTR),Y
       INX
       CPY #23
       BNE ZS2
       INC DN
       RTS
TOBEN  DB "..",0
TMEHR  DB ">>>",0
; Name of the directory in screen line 3
ORDNAM LDX ONAME
       BEQ ON9
       LDA #$A0
       STA $0582
       STA $0584,X
       LDA #$AF           ; /
       STA $0583
ON1    LDA ONAME,X
       ORA #$80
       STA $0583,X
       DEX
       BNE ON1
ON9    RTS
ONAME  DS 16             ; length and name
CNT2   DB 0
