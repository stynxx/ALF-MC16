; ---- ProDOS: directories (inserted into menu.s; EINTRAG, ZUSATZ and ORDNAM: disk_prodos.s) ----
SEITEN_E = 60             ; entries of one page of a long directory
; Read the directory DIRB from entry SKIP on: directories, ALF songs (type INT) and songs (type BIN, by their first line).
; The first entry of a subdirectory leads back, the last one of a full list to the following entries.
LIESDIR LDA #0
       STA DN
       STA LN
       STA OBEN
       STA WAHL
       STA ONAME
       LDA #$FF
       STA WAS
       LDA #<TDIR
       LDX #>TDIR
       JSR PRINT
       LDA $2B
       STA NCS
       JSR DISK2
       BNE LD9
       LDA DIRB
       STA BLK
       LDA DIRB+1
       STA BLK+1
       JSR RDBLK
       BCS LD9
       LDA BUF            ; a key block has none before it and starts with a header
       ORA BUF+1
       BNE LD9
       LDA BUF+4
       CMP #$E0
       BCC LD9
       AND #$0F
       STA ONAME
       TAX
LD0    LDA BUF+4,X
       STA ONAME,X
       DEX
       BNE LD0
       LDA BUF+4
       CMP #$F0
       BCC LD1
       LDA SKIP
       BEQ LD2
LD1    LDA #0             ; entry ".."
       JSR ZUSATZ
LD2    LDA #0
       STA CNT2           ; number of suitable entries so far
       LDX #43            ; second entry of the block; the first one is the header
       BNE LD4
LD9    RTS
LD3    LDX #4
LD4    STX SCR            ; SCR = entry in the block
       LDA #>BUF
       STA SCR+1
LD5    JSR EINTRAG
       BCS LD8            ; list full
       LDA SCR
       CLC
       ADC #39
       STA SCR
       BCC LD6
       INC SCR+1
LD6    LDA SCR+1          ; behind the 13th entry: offset 511
       CMP #>BUF
       BEQ LD5
       LDA SCR
       CMP #255
       BNE LD5
       LDA BUF+2          ; next block
       STA BLK
       LDA BUF+3
       STA BLK+1
       ORA BLK
       BEQ LD7
       JSR RDBLK
       BCC LD3
LD7    JMP PRUEFE
LD8    LDA #1             ; entry for the following ones
       JSR ZUSATZ
       JMP LD7
;#IF MP8
; Look into the files of type BIN: songs get their title and their kind, all others leave the list
PRUEFE LDA #0
       STA DI
PR11   LDA DI
       CMP DN
       BEQ PR19
       JSR EINTR
       LDY #2
       LDA (PTR),Y
       AND #3
       BNE PR17           ; ALF song or directory
       JSR OEFFNE         ; keeps PTR
       LDX #7
PR12   LDA BUF,X
       CMP KENN,X
       BNE PR18
       DEX
       BPL PR12
       LDX #0             ; go through the lines of the header
       STX KN             ; 64K
PR13   JSR ZEILE
       BCS PR16
       LDA BUF,X
       CMP #68            ; D = DATEN: end of the header
       BEQ PR16
       CMP #66            ; B = BEDARF=48, 64 or 128
       BNE PR14
       LDA BUF+7,X
       CMP #$34
       BNE PR13
       LDA #$10
       STA KN
       BNE PR13
PR14   CMP #84            ; TI = TITEL=
       BNE PR13
       LDA BUF+1,X
       CMP #73
       BNE PR13
       LDY #3
PR15   LDA BUF+6,X
       CMP #13
       BNE PR15A
       LDA #32
       DEX
PR15A  STA TMP            ; bit 7 stays, see GROESS
       LDA (PTR),Y
       AND #$80
       ORA TMP
       STA (PTR),Y
       INX
       INY
       CPY #24
       BNE PR15
       BEQ PR13
PR16
       LDA BUF+8          ; MC16SONG3: 64K, 4: 128K, 5 and 6: the same, compressed
       SEC
       SBC #$33
       LSR A
       BCC PR16C
       LDX #$20
       STX KN
PR16C  LSR A
       LDA KN
       BCC PR16D
       ORA #$80
PR16D  LDY #2
       ORA (PTR),Y
       STA (PTR),Y
PR17   LDA LN             ; the entry stays: move it to the end of those that stay
       INC LN
       CMP DI
       BEQ PR18
       LDX PTR
       STX SCR
       LDX PTR+1
       STX SCR+1
       JSR EINTR
       LDY #23
PR17A  LDA (SCR),Y
       STA (PTR),Y
       DEY
       BPL PR17A
PR18   INC DI
       BNE PR11
PR19   LDA LN
       STA DN
       RTS
;#ELSE
PRUEFE LDA DN
       STA LN
       RTS
;#END
; RETURN on a directory
ORDNER LDA LOOP           ; "continue": go on with the next entry
       BNE OR9
       LDY #1
       LDA (PTR),Y
       BNE OR1
       DEY
       LDA (PTR),Y
       CMP #2
       BCS OR1
       TAX                ; block 0: "..", 1: following entries
       BEQ OR3
       LDA SKIP
       CLC
       ADC #SEITEN_E
       BCS OR9
       STA SKIP
       JMP OR8
OR3    LDA SKIP
       BEQ OR4
       SEC                ; previous page
       SBC #SEITEN_E
       STA SKIP
       JMP OR8
OR4    LDA DIRB           ; directory above: the header names a block of it; look for its first block
       LDX DIRB+1
       JSR OR7
       LDA BUF+39
       LDX BUF+40
OR5    JSR OR7
       LDA BUF
       LDX BUF+1
       BNE OR5
       TAY
       BNE OR5
       LDA BLK
       STA DIRB
       LDA BLK+1
       STA DIRB+1
       JMP OR8
OR1    LDY #0             ; into the directory
       STY SKIP
       LDA (PTR),Y
       STA DIRB
       INY
       LDA (PTR),Y
       STA DIRB+1
OR8    JSR LIESDIR
OR9    JMP MENU
OR7    STA BLK
       STX BLK+1
       JSR RDBLK
       BCC OR7A
       JMP FFORM
OR7A   RTS
