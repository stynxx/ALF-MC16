; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - part 2: menu, directory, card test
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 2 (keys, messages) and section 7 (disk)
; Runs in bank 1 of the language card at $D000, with 48K in main memory. The screen texts are in texts_de.s and texts_en.s.
; ==================== Part 2: menu, directory, card test, ALF player ====================
ZEILEN = 13               ; visible list lines (screen lines 5-17)
ANFANG JSR LIESDIR
MENU   LDX #$FF
       TXS
       LDA LOOP           ; a song has ended and the next one shall follow: move the selection
       BEQ MEN1
       LDX WAHL
       INX
       CPX LN
       BCC MEN2
       LDX #0             ; behind the last song comes the first one
MEN2   STX WAHL
MEN1   LDX #0
       LDA #$A0
;#IF PRODOS
MCL    TAY                ; the last 8 bytes of each half page belong to the cards
       TXA
       AND #$7F
       CMP #$78
       TYA
       BCS MCL2
       STA $0400,X
;#ELSE
MCL    STA $0400,X
;#END
       STA $0500,X
       LDY WAS            ; keep the text of the loaded song (screen lines 20-23)
       INY
       BEQ MCL1
       PHA
       TXA
       AND #$7F
       CMP #$50
       PLA
       BCS MCL2
MCL1   STA $0600,X
       STA $0700,X
MCL2   INX
       BNE MCL
       LDA #<TMENU
       LDX #>TMENU
       JSR PRINT
;#IF PRODOS
       JSR ORDNAM
;#END
       LDX #0             ; values in line 1
       JSR WERTE
       LDA MEM
       JSR KBYTE
       STA ZMEM
       STX ZMEM+1
       STY ZMEM+2
       LDA SEITE
       BEQ MLI
; ---- Second page: options, in the area of the list ----
       LDA #<TOPT
       LDX #>TOPT
       JSR PRINT
       LDX #WPL2-WPL
       JSR WERTE
       JMP MSH4
; Write the settings to the screen. X = 0: line 1, otherwise options page. WPL/WPH: the places
WERTE  LDA NC
       ORA #$B0
       JSR WZEICH
       LDY #0             ; slots
WR1    CPY NC
       LDA #$A0
       BCS WR2
       TYA
       ADC ST
       ORA #$B0
WR2    JSR WZEICH
       CPY #3
       BNE WR1
       LDA $2B            ; controller
       LSR A
       LSR A
       LSR A
       LSR A
       ORA #$B0
       JSR WZEICH
       LDA LW
       CLC
       ADC #$B1
       JSR WZEICH
       LDA WDH
       BEQ WR3
       LDA #4
WR3    STA TMP
WR4    LDY TMP            ; yes or no
       LDA TJN,Y
       ORA #$80
       JSR WZEICH
       INC TMP
       LDA TMP
       AND #3
       BNE WR4
       CPX #WPL2-WPL
       BEQ WR9            ; the sides only on the options page
       LDA #0
       STA IDX
WR5    LDX IDX
       CPX NC
       BCS WR9
       JSR KARTE
       TAY
       LDA TLMR,Y
       PHA
       LDA IDX
       ASL A
       TAY
       PLA
       STA ZSEITE,Y
       INC IDX
       BNE WR5
WR9    RTS
WZEICH PHA
       LDA WPL,X
       STA SCR
       LDA WPH,X
       STA SCR+1
       STY IDX
       LDY #0
       PLA
       STA (SCR),Y
       LDY IDX
       INX
       INY
       RTS
MLI    JSR ZEIGL
       LDA LN
       BNE MSH4
       LDA #<TLEER
       LDX #>TLEER
       JSR PRINT
MSH4   STA $C010
       LDA LOOP
       BEQ KEY
       JMP START1
KEY    LDA $C000
       BPL KEY
       STA $C010
       LDX SEITE
       BEQ KEY1
       CMP #$8D           ; options page: RETURN, ESC and O go back, no arrows
       BEQ KOPT
       CMP #$9B
       BEQ KOPT
       BNE KEY2
KEY1   CMP #$8D
       BEQ KRET
       CMP #$8A
       BEQ KAB
       CMP #$8B
       BEQ KAUF
       CMP #$95           ; the II+ has only the arrows left and right
       BEQ KAB
       CMP #$88
       BEQ KAUF
KEY2   AND #$DF
       CMP #$CF           ; O: options
       BEQ KOPT
       CMP #$CB           ; K: number of cards
       BEQ KKART
       CMP #$D3           ; S: first slot
       BEQ KSLOT
       CMP #$D0           ; P: swap sides
       BEQ KPAN
       CMP #$C6           ; F: go on with the next song
       BEQ KWDH
       CMP #$C4           ; D: drive
       BEQ KLAUF
       CMP #$C3           ; C: disk controller
       BEQ KCONT
       CMP #$CC           ; L: read directory
       BEQ KLES
       CMP #TWECHS        ; A or M: the other player
       BEQ KWECH
       CMP #$D4           ; T: card test
       BEQ KTEST
       CMP #$9B           ; ESC: leave the player
       BNE KEY
       JSR INITK
       JMP NEUST
KOPT   LDA SEITE
       EOR #1
       STA SEITE
       JMP MENU
SEITE  DB 0               ; 0: songs, 1: options
KTEST  JMP TEST
KWECH  JMP WECHSL
KRET   JMP START1
KAB    LDA #1
       BNE KSCH
KAUF   LDA #255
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
;#IF PRODOS
KLA0   STA NLW
;#ELSE
       STA NLW
;#END
       LDA $2B
       STA NCS
KLA1   JSR LAUFW
;#IF DOS
KLES   JSR LIESDIR
;#ELSE
       JSR LIESDIR
;#END
       JMP MENU
;#IF PRODOS
KLES   LDA LW
       JMP KLA0
;#END
; Next slot with a disk controller, drive 1
KCONT  LDA $2B
       STA NCS
KC1    LDA NCS
       CLC
       ADC #$10
       BPL KC2
       LDA #$10           ; behind slot 7 comes slot 1
KC2    STA NCS
       CMP $2B
       BEQ KC4
       JSR DISK2
       BNE KC1
KC4    LDA #0
       STA NLW
       BEQ KLA1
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
       LDY #39            ; clear the line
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
       LDA #0             ; length: bits 8-0 from the names, see GROESS; doubled as decimal number
       STA TMP
       STA CNT
       LDY #3
       SED
ZL1    LDA (PTR),Y
       EOR #$80
       ASL A
       LDA TMP
       ADC TMP
       STA TMP
       LDA CNT
       ADC CNT
       STA CNT
       INY
       CPY #12
       BNE ZL1
       CLD
       LDX #0
       LDY #1             ; columns 1-3
       LDA CNT
       JSR ZIFFER
       LDA TMP
       LSR A
       LSR A
       LSR A
       LSR A
       JSR ZIFFER
       LDA TMP
       AND #15
       JSR ZIFFER
       LDY #2
       LDA (PTR),Y
       LDX #10
       ASL A              ; bit 7: compressed
       BCS ZG4B
;#IF PRODOS
       LDX #15
       AND #4             ; kind 2: directory
       BNE ZG4B
       LDA (PTR),Y
       ASL A
;#END
       LDX #0
       AND #2             ; kind 1: ALF song
       BEQ ZG4B
       LDX #5
ZG4B   STX KRT
       LDY #4
ZG5    LDX KRT            ; "MP8S ", "ALF  " or "MP8C "
       LDA TART,X
       ORA #$80
       INY
       STA (SCR),Y
       INC KRT
       CPY #9
       BNE ZG5
       LDA SCR
       CLC
       ADC #9
       STA SCR
       LDY #3
ZG6    LDA (PTR),Y
       ORA #$80
       STA (SCR),Y
       INY
       CPY #24
       BNE ZG6
       LDY #2             ; memory the song is made for
       LDA (PTR),Y
       LSR A
;#IF PRODOS
       BCC ZG6D
       LDY #22            ; ALF song: here is the length
       LDA #$A0
       STA (SCR),Y
       INY
       STA (SCR),Y
       BNE ZG6B
ZG6D   LSR A
       BCS ZG6B           ; directory
;#ELSE
       BCS ZG6B           ; ALF song: any
       LSR A
;#END
       LSR A
       LSR A
       AND #3
       TAX
       LDA TKB,X
       TAX
       LDY #26
ZG6A   LDA KBZ,X
       STA (SCR),Y
       INX
       INY
       CPY #29
       BNE ZG6A
       LDA #$CB           ; K
       STA (SCR),Y
ZG6B
       PLA
       CMP WAHL
       BNE ZG8
       LDX IDX            ; selected line inverse
       LDA ZLO,X
       STA SCR
       LDY #39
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
; One digit A of the length to column Y; X = 0: no digit yet, zeros stay blank
ZIFFER BNE ZI1
       CPX #0
       BEQ ZI2
ZI1    ORA #$B0
       LDX #1
       STA (SCR),Y
ZI2    INY
       RTS
; Length of a file in sectors or blocks (TMP, KRT) into entry PTR: its bits 8-0 are the inverted bits 7 of the characters
; 1-9 of the name. Entries without a length have bit 7 set everywhere, that is 0
GROESS LDY #11
GR1    LSR KRT
       ROR TMP
       BCC GR2
       LDA (PTR),Y
       AND #$7F
       STA (PTR),Y
GR2    DEY
       CPY #2
       BNE GR1
       RTS
; ---- Play the selection ----
START1 LDA LN
       BNE S1A
       JMP MENU
S1A    LDA WAHL
       JSR EINTR          ; songs come first in the directory
       LDY #2
       LDA (PTR),Y
;#IF PRODOS
       AND #3
       STA ART
       CMP #2
       BNE S1D
       JMP ORDNER
S1D
;#ELSE
       AND #$0F
       STA ART
;#END
       LDA WAHL
       STA DI
       JSR LADEN
       LDA WDH
       STA LOOP           ; stays set until a key is pressed: MENU then starts the next song
;#IF MP8
       JSR SPIELE
       JMP MENU
;#END
;#IF AMP
       JSR ALFVOR
       BCC S1C
       JMP FFORM
S1C    LDA ST
       STA EST
       JSR INITK
       LDA #<TPLAY
       LDX #>TPLAY
       JSR PRINT
       JSR ALFSP
       JSR INITK
       LDA ATAUS
       BEQ S1F
S1E    LDA #0
       STA LOOP
S1F    JMP MENU
;#END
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
;#IF MP8
       JSR HOLEN
;#ELSE
       JSR HOLALF
;#END
       PLA
       STA WAS
       RTS
;#IF MP8
; Play the loaded song with samples. EINZELKARTE: on each card in turn.
SPIELE LDA #<TPLAY
       LDX #>TPLAY
       JSR PRINT
       LDX #5             ; clock: where the engine writes the digits
SPU1   LDA UADL,X
       STA SCR
       LDA UADH,X
       STA SCR+1
       LDA STUFE
       BEQ SPU2
       LDA UZL,X
SPU2   BNE SPU3
       LDA #$F8           ; no clock: unused memory
SPU3   LDY #1
       STA (SCR),Y
       INY
       LDA STUFE
       BEQ SPU4
       LDA #>ZUHR
       BNE SPU5
SPU4   LDA #2
SPU5   STA (SCR),Y
       DEX
       BPL SPU1
       LDA #>UBUF
       STA UEA+2
       STA UEB+2
       LDA STUFE
       BEQ SP0
       LDA #<TUHR
       LDX #>TUHR
       JSR PRINT
       LDX #3
SPU6   LDA GESAMT,X
       STA ZGES,X
       DEX
       BPL SPU6
       JSR UHRTAB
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
       LDA BTB
       STA GBA+2
       STA GBB+2
       CMP #STILLE
       BEQ SP4
       STA $C001          ; 80STORE: the screen memory stays that of the main memory
       LDA #2             ; table of the clock
       LDX #3
       JSR KOPB
       LDA #9             ; 128K: program, tables and samples also to the auxiliary memory
       LDX #STROM
       JSR KOPB
       LDA BTB
       LDX MP
       JSR KOPB
SP4
       JSR SPIELS
       LDA $C000
       BMI SPE
       LDA EK
       BEQ SP3
       INC OFF
       LDA OFF
       CMP NC
       BNE SP1
SP3    JMP INITK
SPE    LDA #0             ; key pressed
       STA LOOP
       BEQ SP3
;#END
;#IF DOS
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
       STA NLW
       LDA $2B
       STA NCS
       JSR LAUFW
       JSR BEREIT
       BCC LD0A
       JMP MOTAUS
LD0A   LDA #0
       STA ART            ; pass 0: songs, 1: samples and test song
       JSR LDURCH
       LDA DN
       STA LN
;#IF MP8
       JSR KENNG
       INC ART
       JSR LDURCH
;#END
       JMP MOTAUS
;#IF MP8
; Which songs are compressed? Their first line is MC16SONG5 or 6; bit 7 of the kind is set.
KENNG  LDA #0
       STA DI
KE1    LDA DI
       CMP LN
       BEQ KE9
       JSR EINTR
       LDY #2
       LDA (PTR),Y
       AND #$0F
       BNE KE2            ; ALF song
       JSR OEFFNE         ; first sector to BUF, keeps PTR
       LDA BUF+12
       CMP #$35
       BCC KE2
       LDY #2
       LDA (PTR),Y
       ORA #$80
       STA (PTR),Y
KE2    INC DI
       BNE KE1
KE9    RTS
;#END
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
       LDA ART
       BNE LD3B           ; samples are not in the list
       LDX IDX
       LDA BUF+33,X
       STA TMP
       LDA BUF+34,X
       STA KRT
       JSR GROESS
LD3B
;#IF MP8
       JSR FASSNG
;#ELSE
       INC DN
;#END
       LDX IDX
LD4    TXA
       CLC
       ADC #35
       TAX
       BNE LD2
       JMP LD1
LDE    RTS
;#IF MP8
; New entry DN at PTR. If the list already has another version of this song, only the one that suits
; the memory better stays.
FASSNG LDA KN
       AND #$0F
       BNE FA9
       LDA PTR
       STA SCR
       LDA PTR+1
       STA SCR+1
       LDA #0
       STA CNT2
FA1    LDA CNT2
       CMP DN
       BEQ FA9
       JSR EINTR
       LDY #2
       LDA (PTR),Y
       AND #$0F
       BNE FA3
       LDY #23
FA2    LDA (PTR),Y        ; without bit 7, see GROESS
       EOR (SCR),Y
       ASL A
       BNE FA3
       DEY
       CPY #2
       BNE FA2
       LDA (PTR),Y        ; same title: compare the ranks
       JSR RANG
       STA TMP
       LDA KN
       JSR RANG
       CMP TMP
       BCC FA5
       LDY #23            ; the better version
FA4    LDA (SCR),Y
       STA (PTR),Y
       DEY
       BPL FA4
FA5    RTS
FA3    INC CNT2
       BNE FA1
FA9    INC DN
       RTS
CNT2   DB 0
; Rank of kind A (0 = 64K, $10 = 48K, $20 = 128K) on this computer
RANG   LSR A
       LSR A
       LSR A
       LSR A
       STA RA1+1
       LDA MEM
       ASL A
       ADC MEM
RA1    ADC #0
       TAX
       LDA RTAB,X
       RTS
RTAB   DB 2,3,1, 3,2,1, 2,1,3
;#END
; Entry BUF+X: KN = kind, KRT = length of the prefix; carry = not wanted in this pass
;#IF AMP
ARTVON LDA BUF+3,X
       CMP #$CD           ; M:
       BNE ARN
       LDA BUF+4,X
       CMP #$BA
       BNE ARN
       LDA #1
       STA KN
       LDA #2
       STA KRT
       CLC
       RTS
;#ELSE
ARTVON
AR1    LDA BUF+7,X
       CMP #$B4           ; SONG48_
       BNE AR1A
       LDA BUF+9,X
       LDY #$17
       BNE AR1B
AR1A   CMP #$B1           ; SONG128_
       BNE AR1C
       LDA BUF+10,X
       LDY #$28
AR1B   CMP #$A0
       BNE ARN
       LDA BUF+4,X
       CMP #$CF
       BNE ARN
       TYA
       AND #$F0
       STA KN
       TYA
       AND #$0F
       STA KRT
       LDA ART
       BNE ARN
       CLC
       RTS
AR1C   CMP #$A0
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
;#END
ARN    SEC
       RTS
;#ELSE
;#INSERT dir
;#END
;#INSERT wechsel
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
;#IF MP8
;#IF DOS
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
;#END
;#END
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
       LDA SCR
       CMP #$D0           ; status line: clear it first
       BNE PR0A
       LDY #39
       LDA #$A0
PR0B   STA (SCR),Y
       DEY
       BPL PR0B
PR0A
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
TLMR   DB $CC,$CD,$D2
TART   DB "MP8S ALF  MP8C "
;#IF PRODOS
       DB "DIR  "
;#END
TKB    DB 3,0,6           ; places of 64, 48 and 128 in KBZ
;#IF MP8
UADL   DB <ZA1A,<ZA2A,<ZA3A,<ZA1B,<ZA2B,<ZA3B
UADH   DB >ZA1A,>ZA2A,>ZA3A,>ZA1B,>ZA2B,>ZA3B
UZL    DB <ZUHR+3,<ZUHR+2,<ZUHR,<ZUHR+3,<ZUHR+2,<ZUHR
;#END
; Places of the values: cards, 3 slots, controller, drive, 4 characters for repeat; first for line 1
WPL    DB <ZKART,<ZSLOTS,<ZSLOTS+1,<ZSLOTS+2,<ZCONT,<ZLAUF,<ZWDH,<ZWDH+1,<ZWDH+2,<ZWDH+3
WPL2   DB $28+OPX,$A8+OPX,$AA+OPX,$AC+OPX,$A8+OPX,$28+OPX,$28+OPX,$29+OPX,$2A+OPX,$2B+OPX
WPH    DB 4,4,4,4,4,4,4,4,4,4
       DB 4,4,4,4,5,6,5,5,5,5
ZLO    DB $80,$00,$80,$28,$A8,$28,$A8,$28,$A8,$28,$A8,$50,$D0
ZHI    DB 6,7,7,4,4,5,5,6,6,7,7,4,4
; The screen texts follow in texts_de.s or texts_en.s
; ---- places of variable characters on the screen; the others are in texts_de.s and texts_en.s ----
ZSLOTS = $0480+15
ZCONT  = $0480+26
ZLAUF  = $0480+29
ZWDH   = $0480+36
ZMEM   = $0400+36
OPX    = 26              ; column of the values on the options page
ZSEITE = $06A8+OPX
ZUHR   = $05D0+9
ZGES   = $05D0+16
ZSLOT  = $05D0+7
