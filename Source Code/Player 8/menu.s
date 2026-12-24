; Player 8 for the ALF MC16 - part 2: menu, directory, card test
;
; Documentation: "4 Player 8 Manual and Internals.pdf", section 2 (keys, messages) and section 7 (disk)
; Runs in bank 1 of the language card at $D000. The screen texts are German; table 1 in
; Document 4 translates them.
; ==================== Part 2: $D000 in bank 1: menu, directory, card test, ALF player ====================
       ORG $D000
ZEILEN = 13               ; visible list lines (screen lines 5-17)
ANFANG JSR LIESDIR
MENU   LDX #$FF
       TXS
       INX
       LDA #$A0
MCL    STA $0400,X
       STA $0500,X
       STA $0600,X
       STA $0700,X
       INX
       BNE MCL
       LDA #<TMENU
       LDX #>TMENU
       JSR PRINT
       LDA NC
       ORA #$B0
       STA ZKART
       LDA LW
       CLC
       ADC #$B1
       STA ZLAUF
       LDX #0             ; slots and sides
MSH1   CPX NC
       BCS MSH2
       TXA
       ADC ST
       ORA #$B0
       LDY SPOS,X
       STA ZSLOTS,Y
       JSR KARTE
       TAY
       LDA TLMR,Y
       LDY SPOS,X
       STA ZSEITE,Y
MSH2   INX
       CPX #3
       BNE MSH1
       LDA WDH
       BEQ MSH3
       LDA #<TEIN
       LDX #>TEIN
       JSR PRINT
MSH3
MLI    JSR ZEIGL
       LDA LN
       BNE MSH4
       LDA #<TLEER
       LDX #>TLEER
       JSR PRINT
MSH4
       STA $C010
KEY    LDA $C000
       BPL KEY
       STA $C010
       CMP #$8D
       BEQ KRET
       CMP #$8A
       BEQ KAB
       CMP #$8B
       BEQ KAUF
       CMP #$95
       BEQ KVOR
       CMP #$88
       BEQ KZUR
       AND #$DF
       CMP #$CB           ; K: number of cards
       BEQ KKART
       CMP #$D3           ; S: first slot
       BEQ KSLOT
       CMP #$D0           ; P: swap sides
       BEQ KPAN
       CMP #$D7           ; W: repeat
       BEQ KWDH
       CMP #$C4           ; D: drive
       BEQ KLAUF
       CMP #$CC           ; L: read directory
       BEQ KLES
       CMP #$D4           ; T: card test
       BNE KEY
       JMP TEST
KRET   JMP START1
KAB    LDA #1
       BNE KSCH
KVOR   LDA #ZEILEN
       BNE KSCH
KAUF   LDA #255
       BNE KSCH
KZUR   LDA #256-ZEILEN
KSCH   CLC                ; move the selection by A, stop at the ends
       ADC WAHL
       CMP LN
       BCC KSC2
       CMP #200
       LDA #0
       BCS KSC2
       LDA LN
       BEQ KSC2
       SBC #0             ; carry is 0: LN-1
KSC2   STA WAHL
       JMP MLI
KPAN   LDA PAN
       EOR #1
       STA PAN
KNEU   LDA #$FF           ; different assignment: song must be loaded again
       STA WAS
KM     JMP MENU
KWDH   LDA WDH
       EOR #1
       STA WDH
       JMP MENU
KSLOT  INC ST
       LDA #6
       SEC
       SBC NC
       CMP ST
       BCS KM
       LDA #1
       STA ST
       BNE KM
KKART  LDX NC
       INX
       CPX #4
       BCC KK1
       LDX #1
KK1    STX NC
       LDA #6
       SEC
       SBC NC
       CMP ST
       BCS KNEU
       STA ST
       BCC KNEU
KLAUF  LDA LW             ; other drive, read the directory
       EOR #1
       JSR LAUFW
KLES   JSR LIESDIR
       JMP MENU
; Sides: card X -> 0-2 (L M R)
KARTE  TXA
       LDY PAN
       BEQ KA1
       STX TMP
       CLC
       LDA NC
       SBC TMP            ; NC-1-X
KA1    LDY NC             ; 2 cards: left and right, 1 card: middle
       CPY #2
       BNE KA2
       ASL A
KA2    CPY #1
       BNE KA3
       LDA #1
KA3    RTS
; ---- Draw the list; selection inverse ----
ZEIGL  LDA WAHL           ; move the window
       CMP OBEN
       BCS ZG1
       STA OBEN
ZG1    SEC
       SBC OBEN
       CMP #ZEILEN
       BCC ZG2
       LDA WAHL
       SBC #ZEILEN-1
       STA OBEN
ZG2    LDX #0
ZG3    STX IDX
       LDA ZLO,X
       STA SCR
       LDA ZHI,X
       STA SCR+1
       LDY #30            ; clear the line
       LDA #$A0
ZG4    STA (SCR),Y
       DEY
       BPL ZG4
       TXA
       CLC
       ADC OBEN
       CMP LN
       BCS ZG8
       PHA
       JSR EINTR
       LDY #2
       LDA (PTR),Y
       TAX
       LDA TARTLO,X
       STA KRT
       LDY #0
ZG5    LDX KRT            ; "SONG  " or "ALF   "
       LDA TART,X
       ORA #$80
       INY
       STA (SCR),Y
       INC KRT
       CPY #5
       BNE ZG5
       LDA SCR
       CLC
       ADC #5
       STA SCR
       LDY #3
ZG6    LDA (PTR),Y
       STA (SCR),Y
       INY
       CPY #24
       BNE ZG6
       PLA
       CMP WAHL
       BNE ZG8
       LDX IDX            ; selected line inverse
       LDA ZLO,X
       STA SCR
       LDY #30
ZG7    LDA (SCR),Y
       AND #$3F
       STA (SCR),Y
       DEY
       BPL ZG7
ZG8    LDX IDX
       INX
       CPX #ZEILEN
       BNE ZG3
       RTS
; ---- Play the selection ----
START1 LDA LN
       BNE S1A
       JMP MENU
S1A    LDA WAHL
       JSR EINTR          ; songs come first in the directory
       LDY #2
       LDA (PTR),Y
       STA ART
       LDA WAHL
       STA DI
       JSR LADEN
       LDA WDH
       STA LOOP
       LDA ART
       BNE S1B
       JSR SPIELE
       JMP MENU
S1B    JSR ALFVOR
       BCC S1C
       JMP FFORM
S1C    LDA ST
       STA EST
       JSR INITK
       LDA #<TPLAY
       LDX #>TPLAY
       JSR PRINT
S1D    JSR ALFSP
       JSR INITK
       LDA ATAUS
       BNE S1E
       LDA LOOP
       BNE S1D
S1E    LDA $C010
       JMP MENU
; Load file DI unless it is already there
LADEN  LDA DI
       CMP WAS
       BNE LAD1
       RTS
LAD1   PHA
       LDA #$FF
       STA WAS
       LDA #<TLADE
       LDX #>TLADE
       JSR PRINT
       LDA ART
       CMP #1
       BEQ LAD2
       JSR HOLEN
       JMP LAD3
LAD2   JSR HOLALF
LAD3   PLA
       STA WAS
       RTS
; Play the loaded song with samples. EINZELKARTE: on each card in turn.
SPIELE LDA #<TPLAY
       LDX #>TPLAY
       JSR PRINT
SP0    LDA #0
       STA OFF
SP1    LDA ST
       CLC
       ADC OFF
       STA EST
       LDX EK
       BEQ SP2
       JSR SLOTAD
       STA KRT
       LDA #<TSLOT
       LDX #>TSLOT
       JSR PRINT
       JSR ZEIGE
SP2    JSR EINST
       JSR VERSCH
       JSR INITK
       LDA SEITEN
       STA GMA+1
       STA GMB+1
       JSR SPIELS
       LDA $C000
       BMI SPE
       LDA EK
       BEQ SP3
       INC OFF
       LDA OFF
       CMP NC
       BNE SP1
SP3    LDA LOOP
       BNE SP0
SPE    JSR INITK
       LDA $C010
       RTS
; ---- Read the DOS 3.3 directory: songs first, then samples ----
LIESDIR LDA #0
       STA DN
       STA LN
       STA OBEN
       STA WAHL
       LDA #$FF
       STA WAS
       LDA #<TDIR
       LDX #>TDIR
       JSR PRINT
       LDA LW
       JSR LAUFW
       JSR DISKDA
       BCC LD0
       JMP MOTAUS
LD0    LDA CP             ; drive used for the first time: head to track 0
       CMP #80
       BNE LD0A
       LDA #0
       STA LT
       STA LS
       JSR INBUF
LD0A   LDA #0
       STA ART            ; pass 0: songs, 1: samples and test song
       JSR LDURCH
       LDA DN
       STA LN
       INC ART
       JSR LDURCH
       JMP MOTAUS
; One pass through the directory (track 17)
LDURCH LDA #17
       STA LT
       LDA #0
       STA LS
       JSR INBUF
       LDA #16            ; at most 16 sectors
       STA CNT
LD1    LDA BUF+1
       BEQ LDE
       CMP #35
       BCS LDE
       STA LT
       LDA BUF+2
       CMP #16
       BCS LDE
       STA LS
       DEC CNT
       BMI LDE
       JSR INBUF
       LDX #11
LD2    LDA BUF,X
       BEQ LDE            ; never used: end
       CMP #$FF
       BEQ LD4            ; deleted
       JSR ARTVON
       BCS LD4
       LDA DN
       CMP #DIRMAX
       BEQ LDE
       STX IDX
       JSR EINTR
       LDX IDX
       LDY #0
       LDA BUF,X
       STA (PTR),Y
       INY
       LDA BUF+1,X
       STA (PTR),Y
       INY
       LDA KN
       STA (PTR),Y
       TXA                ; name without prefix
       CLC
       ADC KRT
       TAX
       LDA #30
       SEC
       SBC KRT
       STA TMP            ; number of characters left
LD3    INY
       LDA #$A0
       DEC TMP
       BMI LD3A
       LDA BUF+3,X
       INX
LD3A   STA (PTR),Y
       CPY #23
       BNE LD3
       INC DN
       LDX IDX
LD4    TXA
       CLC
       ADC #35
       TAX
       BNE LD2
       JMP LD1
LDE    RTS
; Entry BUF+X: KN = kind, KRT = length of the prefix; carry = not wanted in this pass
ARTVON LDA BUF+3,X
       CMP #$CD           ; M:
       BNE AR1
       LDA BUF+4,X
       CMP #$BA
       BNE ARN
       LDA #1
       LDY #2
       BNE ARS
AR1    LDA BUF+7,X
       CMP #$A0
       BNE AR3
       LDA BUF+4,X
       CMP #$CF           ; SONG_
       BNE AR2
       LDA #0
       LDY #5
ARS    STA KN
       STY KRT
       LDA ART
       BNE ARN
       CLC
       RTS
AR2    CMP #$C5           ; TEST_
       BNE ARN
       LDA #3
       LDY #5
       BNE ARX
AR3    LDA BUF+4,X
       CMP #$C1           ; SAMPLE_
       BNE ARN
       LDA BUF+9,X
       CMP #$A0
       BNE ARN
       LDA #2
       LDY #7
ARX    STA KN
       STY KRT
       LDA ART
       BEQ ARN
       CLC
       RTS
ARN    SEC
       RTS
; ---- Card test ----
TEST   LDA ST
       STA EST
       JSR INITK
       LDA #<TTEST
       LDX #>TTEST
       JSR PRINT
       LDA ST
       JSR SLOTAD
       STA KRT
       LDA NC
       STA KN
TK1    JSR ZEIGE
       LDA #0
       STA KAN
TK4    LDA KAN
       CLC
       ADC #$B1
       STA ZKANAL
       LDA KRT
       ORA #4
       ORA KAN
       TAX
       LDY KAN
       LDA DLO,Y
       JSR OUT
       LDA DHI,Y
       JSR OUT
       LDA KRT
       ORA KAN
       TAX
       LDA #220
       JSR OUT
       LDY #30
       JSR PAUSE
       LDA KRT
       ORA KAN
       TAX
       LDA #0
       JSR OUT
       LDY #5
       JSR PAUSE
       LDA $C000
       BMI TKE
       INC KAN
       LDA KAN
       CMP #3
       BNE TK4
       LDY #15
       JSR PAUSE
       LDA KRT
       CLC
       ADC #$10
       STA KRT
       DEC KN
       BNE TK1
       LDA LN             ; test song with samples, if on the disk
       STA DI
TE1    LDA DI
       CMP DN
       BEQ TKE
       JSR EINTR
       LDY #2
       LDA (PTR),Y
       CMP #3
       BEQ TE2
       INC DI
       BNE TE1
TE2    STA ART
       JSR LADEN
       LDA #0
       STA LOOP
       JSR SPIELE
       JMP MENU
TKE    JSR INITK
       LDA $C010
       JMP MENU
; Show the slot number
ZEIGE  LDA KRT
       LSR A
       LSR A
       LSR A
       LSR A
       AND #7
       ORA #$B0
       STA ZSLOT
       RTS
; Wait
PAUSE  LDX #0             ; Y times about 13 ms
PA1    LDA #7
PA2    SEC
       SBC #1
       BNE PA2
       DEX
       BNE PA1
       DEY
       BNE PAUSE
       RTS
; Print a list of texts at fixed screen addresses
PRINT  STA PTR            ; list: screen address, text, 0 ... end: 0,0
       STX PTR+1
PR0    LDY #0
       LDA (PTR),Y
       STA SCR
       INY
       LDA (PTR),Y
       BEQ PRE
       STA SCR+1
       CLC
       LDA PTR
       ADC #2
       STA PTR
       BCC PR1
       INC PTR+1
PR1    LDY #0
PR2    LDA (PTR),Y
       BEQ PR3
       ORA #$80
       STA (SCR),Y
       INY
       BNE PR2
PR3    TYA
       SEC
       ADC PTR
       STA PTR
       BCC PR0
       INC PTR+1
       BNE PR0
PRE    RTS
DLO    DB <4050,<3214,<2703
DHI    DB >4050,>3214,>2703
SPOS   DB 0,2,4
TLMR   DB $CC,$CD,$D2
TARTLO DB 0,5
TART   DB "SONG ALF  "
ZLO    DB $80+4,$00+4,$80+4,$28+4,$A8+4,$28+4,$A8+4,$28+4,$A8+4,$28+4,$A8+4,$50+4,$D0+4
ZHI    DB 6,7,7,4,4,5,5,6,6,7,7,4,4
ZKART  = $0480+10
ZSLOTS = $0480+20
ZSEITE = $0480+35
ZLAUF  = $0500+12
ZSLOT  = $05D0+7
ZKANAL = $05D0+16
ZFEHLT = $05D0+17
TMENU  DW $0400+4
       DB "ALF MC16 PLAYER 8 - ALF UND SAMPLES",0
       DW $0480+1
       DB "K:KARTEN    S:SLOT        P:SEITE",0
       DW $0500+1
       DB "D:LAUFWERK    L:LESEN  W:WIEDERH. NEIN",0
       DW $0580
       DB "----------------------------------------",0
       DW $0550
       DB "----------------------------------------",0
       DW $05D0+1
       DB "PFEILE:WAEHLEN  RETURN:SPIELEN  T:TEST",0
       DW 0
TEIN   DW $0500+35
       DB "JA  ",0
       DW 0
TLEER  DW $0728+4
       DB "KEINE SONGS GEFUNDEN. ANDERE",0
       DW $07A8+4
       DB "DISKETTE EINLEGEN UND L DRUECKEN",0
       DW 0
TDIR   DW $05D0
       DB " LESE VERZEICHNIS ...                   ",0
       DW 0
TLADE  DW $05D0
       DB " LADE VON DISKETTE ...                  ",0
       DW 0
TPLAY  DW $05D0
       DB " SPIELT - JEDE TASTE STOPPT             ",0
       DW 0
TSLOT  DW $05D0
       DB "  SLOT    SPIELT - TASTE STOPPT         ",0
       DW 0
TTEST  DW $05D0
       DB "  SLOT    KANAL                         ",0
       DW 0
TFEHLT DW $05D0
       DB " SAMPLE FEHLT:                          ",0
       DW 0
TGROSS DW $05D0
       DB " ZU GROSS FUER 64K - TASTE DRUECKEN     ",0
       DW 0
TFORM  DW $05D0
       DB " UNBEKANNTES FORMAT - TASTE DRUECKEN    ",0
       DW 0
