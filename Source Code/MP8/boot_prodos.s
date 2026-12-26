; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - ProDOS: reading of blocks and restart
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 7
; Page $0800, always visible. MP8 needs the memory of ProDOS for itself. It therefore calls the driver that every card for
; 3.5" drives, hard disks or memory cards has in its ROM for ProDOS: command, unit, buffer and block in $42-$47.
BLK    = $F0
UNIT   = $F3              ; drive * $80 + slot * 16
       ORG $0800
; Read block BLK to BUF (512 bytes); carry = error
RDBLK  LDA #1
       STA $42
       LDA UNIT
       STA $43
       LDA #0
       STA $44
       LDA #>BUF
       STA $45
       LDA BLK
       STA $46
       LDA BLK+1
       STA $47
       LDA $C082          ; the driver may use the ROM of the computer
TREIB  JSR $C500          ; set by LAUFW
       LDX BNKN           ; back to the same bank of the language card
       LDA $C083,X
       LDA $C083,X
       RTS
BNKN   DB 8               ; 8: bank 1 (menu), 0: bank 2 (samples)
; Leave the player: boot from the card that MP8 was started from
NEUST  LDA $C082
STEU   JMP $C500          ; set by setup.s
