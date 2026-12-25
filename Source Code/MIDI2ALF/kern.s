; (2026) VMM - Vintage Micro Music
; MIDIKERN - machine-language core of MIDI2ALF (Apple II+ 48K, //e, //c; DOS 3.3)
; Called by the Applesoft program in small steps. All rules (drums, envelopes, levels)
; are DATA lines in the BASIC program midi2alf.bas.txt; this code only looks them up.
;
; Documentation: "5 Converters and Tools.pdf", section 10
; Output format: "1 ALF Music File Format.pdf"
; Uses the file manager of DOS 3.3 ($03D6/$03DC). Label names are partly abbreviated German words.
;
         ORG $2500
; ---- Zero page (is saved)
Z0       = $80
AP       = $80        ; address of a note record
IX       = $82        ; record number
T0       = $84        ; 24-bit time in the track
V0       = $87        ; 24-bit length from the MIDI file
ST       = $8A        ; running status
CH       = $8B
D1       = $8C
D2       = $8D
P0       = $8E        ; 48-bit product
W0       = $94
W1       = $95
W2       = $96
R        = $97        ; note record: start(3) duration(2) key kind attenuation successor(2)
RS       = $97
RD       = $9A
RK       = $9C
RF       = $9D
RA       = $9E
RN       = $9F
Q0       = $A1        ; next record during output
QS       = $A1
QK       = $A4
B0       = $A5
B1       = $A6
B2       = $A7
E0       = $A8        ; 24-bit end
SV       = $AB
BST      = $AC
CNT      = $AD
C0       = $AE        ; length left in the track: see TL below
NZ       = $30
; ---- Entry table
         JMP OPENIN   ; +0  open the input file, read the header
         JMP PARSE    ; +3  read a portion of MIDI
         JMP ALLOC    ; +6  assign up to 96 notes to voices
         JMP OPENOUT  ; +9  create the output file
         JMP PUTS     ; +12  write bytes from PB
         JMP EMIT     ; +15  write up to 96 notes of a part
         JMP FINISH   ; +18  write the header, close
         JMP CLOSEIN  ; +21  close the input file
         JMP MEMTEST  ; +24  look for 128K
         JMP FREESEC  ; +27  count free sectors
         JMP PARTGO   ; +30  start a part
; ---- Exchange with BASIC
ERR      DB 0         ; error code: 0 ok, otherwise DOS code, 20 no MIDI, 21 format, 22 full
RC       DB 0         ; return value
DRIN     DB 1
SLIN     DB 6
DROUT    DB 1
SLOUT    DB 6
AUX      DB 0         ; 1 = note table in auxiliary memory
MC16     DB 0
NV       DB 9         ; melody voices
NPART    DB $FF       ; noise part or $FF
TPART    DB $FF       ; drum tone part or $FF
FMT      DW 0
NTRK     DW 0
DIV      DW 0
NREC     DW 0         ; notes in the table
MAXREC   DW 0
LOST     DW 0         ; not stored (table full)
NODRUM   DW 0         ; drums without a counterpart
STOLEN   DW 0
DROPPED  DW 0
DONE     DW 0
SECS     DW 0         ; sectors read
TNOW     DS 3         ; time of the reported event
TEND     DS 3         ; end of the last note
EV       DS 4         ; tempo (3) or time signature (2)
TXTLEN   DB 0
AMIN     DB 255       ; smallest attenuation = loudest note
FR       DS 3         ; factor MIDI time -> ALF time periods, 8.16
TOTAL    DS 3         ; total length in ALF time periods
GAPT     DB 6
CURP     DB 0         ; part being written
PBL      DB 0         ; number of bytes in PB
OCNT     DW 0         ; bytes written
NPARTS   DB 0
HASDR    DB 0         ; bit 0 noise, bit 1 drum tone
FREES    DW 0
POLY     DB 0         ; largest number of open notes
; ---- Tables
         DS 5
FNAME    DS 30
PB       DS 168       ; bytes from BASIC, also the title
HDR      DS 21        ; length, parts, addresses
TXT      DS 40
FAM      DS 16        ; kind per instrument group (program/8)
KEYT     DS 128       ; MIDI key -> ALF pitch
DRT      DS 128       ; drum -> kind, $FF ignore, $FE not playable
KIND     DS 48        ; 0 melody, 1 noise, 2 drum tone
TPIT     DS 48        ; pitch of drums
TDUL     DS 48        ; duration of the drum in time periods
TDUH     DS 48
TATL     DS 48        ; ATTACK, DECAY, RELEASE per kind
TATH     DS 48
TDEL     DS 48
TDEH     DS 48
TREL     DS 48
TREH     DS 48
TSUS     DS 48        ; 0 no sustain, 1 full, 2 three quarters
VOLL     DS 16        ; VOLUME per step
VOLH     DS 16
VPOS     DS 9         ; stereo side per voice 0,1,2
VUSE     DS 11        ; voice in use
VLSL     DS 11        ; last record
VLSH     DS 11
VFSL     DS 11        ; first record
VFSH     DS 11
VS0      DS 11
VS1      DS 11
VS2      DS 11
VE0      DS 11
VE1      DS 11
VE2      DS 11
VK       DS 11
VF       DS 11
; Attenuation in half dB: 40*log10(127/x)
ATT      DB 255
         DB 168,144,130,120,112,106,101,96,92,88,85,82,79,77,74,72
         DB 70,68,66,64,63,61,59,58,57,55,54,53,51,50,49,48
         DB 47,46,45,44,43,42,41,40,39,38,38,37,36,35,35,34
         DB 33,32,32,31,30,30,29,28,28,27,27,26,25,25,24,24
         DB 23,23,22,22,21,21,20,20,19,19,18,18,17,17,16,16
         DB 16,15,15,14,14,14,13,13,12,12,12,11,11,10,10,10
         DB 9,9,9,8,8,8,7,7,7,6,6,6,5,5,5,4
         DB 4,4,3,3,3,3,2,2,2,1,1,1,1,0,0
; ---- State per MIDI channel
CPRG     DS 16
CVOL     DS 16
CEXP     DS 16
CPAN     DS 16
CPED     DS 16
; ---- Open notes
NOP      = 24
OCH      DS 24        ; $FF free
OKEY     DS 24
OS0      DS 24
OS1      DS 24
OS2      DS 24
OPIT     DS 24
OF       DS 24
OV       DS 24        ; attenuation from the velocity
OA       DS 24
OI0      DS 24
OI1      DS 24
OHLD     DS 24
; ---- Tracks with notes (sorted runs)
NRUN     DB 0
RI0      DS 32
RI1      DS 32
RE0      DS 32
RE1      DS 32
RH0      DS 32
RH1      DS 32
RH2      DS 32
; ---- Read state
TL       DS 3         ; bytes left in the track
INTRK    DB 0
IP       DB 0         ; position in the sector
OP       DB 0
BUDGET   DB 0
NEXTI    DS 2         ; next record of the part
LASTE    DS 3         ; end of the last command (ALF time periods)
TMASK    DB 0
CHON     DB 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1 ; use this channel?
ZSAVE    DS 48
SPS      DB 0
; ---------------------------------------------------------------- Frame
ENTER    LDX #NZ-1    ; Save the zero page, the return address stays on the stack
EN1      LDA Z0,X
         STA ZSAVE,X
         DEX
         BPL EN1
         LDA #0
         STA ERR
         STA RC
         TSX          ; for leaving from any depth
         INX
         INX
         STX SPS
         RTS
FAIL     STA ERR
LEAVE    LDX SPS
         TXS
         LDX #NZ-1
LE1      LDA ZSAVE,X
         STA Z0,X
         DEX
         BPL LE1
         RTS
; ---------------------------------------------------------------- DOS file manager
; X = parameter set (0 input, 1 output)
FMPREP   JSR $03DC    ; Y/A = parameter list
         STY AP
         STA AP+1
         LDY #$0C
FP1      LDA FMBUF,X  ; enter work area and sector buffers
         STA (AP),Y
         INX
         INY
         CPY #$12
         BNE FP1
         RTS
; Call the DOS file manager; error code to ERR
FMGO     LDX FMX      ; 0 = creating is allowed
         JSR $03D6
         JSR $03DC
         STY AP
         STA AP+1
         LDY #$0A
         LDA (AP),Y
         BCS FMG1
         LDA #0
FMG1     CMP #0
         RTS
FMX      DB 0
FMBUF    DW IWORK,ITS,ISEC
         DW OWORK,OTS,OSEC
PUTP     STA (AP),Y   ; Set parameter Y, Y+1
         INY
         RTS
; Open a file: X=0/6 buffer, A=drive, Y=slot, W0=type, FMX
FOPEN    STA W1
         STY W2
         JSR FMPREP
         LDY #0
         LDA #1
         JSR PUTP
         INY
         LDA #1       ; record length 1
         JSR PUTP
         LDA #0
         JSR PUTP
         JSR PUTP     ; any volume
         LDA W1
         JSR PUTP
         LDA W2
         JSR PUTP
         LDA W0
         JSR PUTP
         LDA #<FNAME
         JSR PUTP
         LDA #>FNAME
         JSR PUTP
         JMP FMGO
; Read 256 bytes
READSEC  LDX #0
         JSR FMPREP
         LDY #0
         LDA #3
         JSR PUTP
         LDA #2
         JSR PUTP
         LDY #6       ; read: exact length (write: length - 1)
         LDA #0
         JSR PUTP
         LDA #1
         JSR PUTP
         LDA #<IBUF
         JSR PUTP
         LDA #>IBUF
         JSR PUTP
         JSR FMGO
         BEQ RS1
         CMP #5       ; end of file: the rest does not count
         BEQ RS1
         JMP FAIL
RS1      INC SECS
         BNE RS2
         INC SECS+1
RS2      LDA #0
         STA IP
         RTS
; Next byte of the track to A
GETB     LDA TL
         BNE GB1
         LDA TL+1
         BNE GB2
         LDA TL+2
         BEQ GB9
         DEC TL+2
GB2      DEC TL+1
GB1      DEC TL
; Next byte of the file, without counting the track length
RAWB     LDY IP
         LDA IBUF,Y
         INC IP
         BNE GB9
         PHA
         TXA
         PHA
         JSR READSEC
         LDA BUDGET
         BEQ GB8
         DEC BUDGET   ; return to BASIC after a few sectors
GB8
         PLA
         TAX
         PLA
GB9      RTS
OPENIN   JSR ENTER
         JSR ZERO
         LDA #0
         STA W0
         LDA #1
         STA FMX
         LDX #0
         LDA DRIN
         LDY SLIN
         JSR FOPEN
         BEQ OI2
         JMP FAIL
OI2      JSR READSEC
         LDX #0       ; look for "MThd": type T at 0, type B at 4
OI3      LDA IBUF,X
         CMP #$4D
         BNE OI4
         LDA IBUF+1,X
         CMP #$54
         BNE OI4
         LDA IBUF+2,X
         CMP #$68
         BEQ OI5
OI4      INX
         BPL OI3
         LDA #20
         JMP FAIL
OI5      TXA
         CLC
         ADC #8
         STA IP
         JSR RAWB
         STA FMT+1
         JSR RAWB
         STA FMT
         JSR RAWB
         STA NTRK+1
         JSR RAWB
         STA NTRK
         JSR RAWB
         STA DIV+1
         LDA DIV+1
         BMI OI6
         JSR RAWB
         STA DIV
         LDA FMT
         CMP #2
         BCC OI7
OI6      LDA #21
         JMP FAIL
OI7      LDA IBUF     ; file length (type B) for the display
         STA EV
         LDA IBUF+1
         STA EV+1
         LDA IBUF+2
         STA EV+2
         LDA IBUF+3
         STA EV+3
         JMP LEAVE
; Reset the state of all MIDI channels
ZERO     LDX #0
         TXA
ZE1      STA CPRG,X
         STA RI0,X
         INX
         CPX #80
         BNE ZE1
         LDX #15
ZE2      LDA #100
         STA CVOL,X
         LDA #127
         STA CEXP,X
         LDA #1
         STA CPAN,X
         DEX
         BPL ZE2
         LDX #NOP-1
         LDA #$FF
ZE3      STA OCH,X
         DEX
         BPL ZE3
         STA AMIN
         LDX #10
         LDA #0
ZE4      STA VUSE,X
         STA VS0,X
         STA VS1,X
         STA VS2,X
         STA VE0,X
         STA VE1,X
         STA VE2,X
         DEX
         BPL ZE4
         LDX #15
ZE5      STA NREC-4,X  ; depends on the order NTRK..DONE
         DEX
         CPX #3
         BNE ZE5
         LDX #7
         LDA MAXSV
         STA MAXREC
         LDA MAXSV+1
         STA MAXREC+1
         LDA #0
ZE6      STA DONE,X    ; DONE, SECS, TNOW, part of TEND
         DEX
         BPL ZE6
         STA TEND+1
         STA TEND+2
         STA NRUN
         STA INTRK
         STA HASDR
         STA POLY
         STA TRKNO
         STA STSAVE
         RTS
MAXSV    DW 2000
; ---------------------------------------------------------------- Read MIDI
; RC: 0 continue, 1 finished, 2 text, 3 track name, 4 tempo, 5 time signature
PARSE    JSR ENTER
         LDA #6
         STA BUDGET
         LDX #2
PA1      LDA TNOW,X
         STA T0,X
         DEX
         BPL PA1
         LDA STSAVE
         STA ST
PLOOP    LDA BUDGET
         BNE PL1
         JMP PRET
PL1      LDA INTRK
         BNE EVENT
         LDA NTRK     ; next track
         ORA NTRK+1
         BNE PT0
         LDA #1
         STA RC
         JMP PRET
PT0      LDA #8       ; header: name and length
         STA TL
         LDA #0
         STA TL+1
         STA TL+2
         JSR GETB
         STA W0
         JSR GETB
         JSR GETB
         STA W1
         JSR GETB
         JSR GETB
         JSR GETB
         STA V0+2
         JSR GETB
         STA V0+1
         JSR GETB
         STA TL
         LDA V0+1
         STA TL+1
         LDA V0+2
         STA TL+2
         LDA W0
         CMP #$4D
         BNE PT8
         LDA W1
         CMP #$72
         BNE PT8
         LDA #0
         STA T0
         STA T0+1
         STA T0+2
         STA ST
         INC INTRK
         LDX NRUN     ; start a run
         LDA NREC
         STA RI0,X
         LDA NREC+1
         STA RI1,X
         LDA NTRK
         BNE PT5
         DEC NTRK+1
PT5      DEC NTRK
         INC TRKNO
         JMP PLOOP
PT8      LDA TL        ; unknown chunk: skip
         ORA TL+1
         ORA TL+2
         BNE PT9
         LDA W0        ; zero bytes instead of a track: end of file
         BNE PT0J
         LDA #0
         STA NTRK
         STA NTRK+1
PT0J     JMP PLOOP
PT9      JSR GETB
         JMP PT8
TRKNO    DB 0
STSAVE   DB 0
EVENT    LDA TL
         ORA TL+1
         ORA TL+2
         BNE EV1
         JMP TRKEND
EV1      JSR VLQ      ; delta time
         LDA V0
         CLC
         ADC T0
         STA T0
         LDA V0+1
         ADC T0+1
         STA T0+1
         LDA V0+2
         ADC T0+2
         STA T0+2
         JSR GETB
         CMP #$F0
         BCC EV2
         JMP META
EV2      CMP #$80
         BCS EV3
         STA D1       ; running status
         BCC EV4
EV3      STA ST
         JSR GETB
         STA D1
EV4      LDA ST
         AND #$0F
         STA CH
         LDA ST
         AND #$F0
         CMP #$C0
         BEQ PROG
         CMP #$D0
         BEQ EVX
         PHA
         JSR GETB
         STA D2
         PLA
         CMP #$90
         BEQ NOTEV
         CMP #$80
         BEQ OFFEV
         CMP #$B0
         BEQ CTRL
EVX      JMP PLOOP
PROG     LDX CH
         LDA D1
         STA CPRG,X
         JMP PLOOP
NOTEV    LDA D2
         BEQ OFFEV
         JSR NOTEON
         JMP PLOOP
OFFEV    JSR NOTEOFF
         JMP PLOOP
CTRL     LDX CH
         LDA D1
         CMP #7
         BEQ CT7
         CMP #11
         BEQ CT11
         CMP #10
         BEQ CT10
         CMP #64
         BNE EVX
         LDA D2
         AND #$40
         STA CPED,X
         BNE EVX
         JSR PEDUP
         JMP PLOOP
CT7      LDA D2
         STA CVOL,X
         JMP CTV
CT11     LDA D2
         STA CEXP,X
CTV      JSR LOUDER
         JMP PLOOP
CT10     LDA D2       ; side: 0 left, 1 middle, 2 right
         LDY #0
         CMP #43
         BCC CT12
         INY
         CMP #86
         BCC CT12
         INY
CT12     TYA
         STA CPAN,X
         JMP PLOOP
; variable length to V0
VLQ      LDA #0
         STA V0
         STA V0+1
         STA V0+2
VL1      JSR GETB
         STA W0
         AND #$7F
         LDX #7
VL2      ASL V0
         ROL V0+1
         ROL V0+2
         DEX
         BNE VL2
         ORA V0
         STA V0
         LDA W0
         BMI VL1
         RTS
META     CMP #$FF
         BEQ ME1
         JSR VLQ      ; SysEx
         JMP SKIP
ME1      JSR GETB
         STA W1
         JSR VLQ
         LDA W1
         CMP #$2F
         BNE ME2
         LDA #0       ; end of track
         STA TL
         STA TL+1
         STA TL+2
         JMP PLOOP
ME2      CMP #$51
         BEQ TEMPOEV
         CMP #$58
         BEQ SIGEV
         LDY #2
         CMP #1
         BEQ TEXTEV
         INY
         CMP #3
         BNE SKIP
         LDA TRKNO    ; track name only from the first track
         CMP #1
         BNE SKIP
TEXTEV   STY RC
         LDX #0
TX1      LDA V0
         ORA V0+1
         ORA V0+2
         BEQ TX3
         JSR GETB
         CPX #40
         BCS TX2
         STA TXT,X
         INX
TX2      JSR DECV
         JMP TX1
TX3      STX TXTLEN
         JMP PRET
TEMPOEV  JSR GETB
         STA EV
         JSR GETB
         STA EV+1
         JSR GETB
         STA EV+2
         LDA #4
         STA RC
         JMP PRET
SIGEV    JSR GETB
         STA EV
         JSR GETB
         STA EV+1
         JSR GETB
         JSR GETB
         LDA #5
         STA RC
         JMP PRET
SKIP     LDA V0
         ORA V0+1
         ORA V0+2
         BEQ SK1
         JSR GETB
         JSR DECV
         JMP SKIP
SK1      JMP PLOOP
; V0 = V0 - 1
DECV     LDA V0
         BNE DV1
         LDA V0+1
         BNE DV2
         DEC V0+2
DV2      DEC V0+1
DV1      DEC V0
         RTS
PRET     LDX #2
PR1      LDA T0,X
         STA TNOW,X
         DEX
         BPL PR1
         LDA ST
         STA STSAVE
         JMP LEAVE
TRKEND   LDX #NOP-1   ; end open notes
TE1      LDA OCH,X
         BMI TE2
         JSR CLOSEN
TE2      DEX
         BPL TE1
         LDA #0
         STA INTRK
         LDX #15
TE3      STA CPED,X
         DEX
         BPL TE3
         LDX NRUN     ; keep the run only if it has notes
         LDA NREC
         STA RE0,X
         LDA NREC+1
         STA RE1,X
         CMP RI1,X
         BNE TE4
         LDA NREC
         CMP RI0,X
         BEQ TE5
TE4      CPX #31
         BCS TE5
         INC NRUN
TE5      JMP PLOOP
; ---- Notes
NOTEOFF  LDX #NOP-1
NF1      LDA OCH,X
         CMP CH
         BNE NF2
         LDA OKEY,X
         CMP D1
         BNE NF2
         LDA OHLD,X
         BNE NF2
         LDY CH
         LDA CPED,Y
         BEQ NF3
         CPY #9
         BEQ NF3
         INC OHLD,X   ; the pedal holds it
         RTS
NF3      JMP CLOSEN
NF2      DEX
         BPL NF1
         RTS
; Pedal released: end the notes it holds
PEDUP    LDX #NOP-1
PU1      LDA OCH,X
         CMP CH
         BNE PU2
         LDA OHLD,X
         BEQ PU2
         JSR CLOSEN
PU2      DEX
         BPL PU1
         RTS
; Finish record X and store it; X is preserved
CLOSEN   STX SV
         LDA T0
         SEC
         SBC OS0,X
         STA RD
         LDA T0+1
         SBC OS1,X
         STA RD+1
         LDA T0+2
         SBC OS2,X
         BEQ CN1
         LDA #$FF
         STA RD
         STA RD+1
CN1      LDA RD
         ORA RD+1
         BNE CN2
         INC RD
CN2      LDA OS0,X
         STA RS
         LDA OS1,X
         STA RS+1
         LDA OS2,X
         STA RS+2
         LDA OPIT,X
         STA RK
         LDA OF,X
         STA RF
         LDA OA,X
         STA RA
         CMP AMIN
         BCS CN3
         STA AMIN
CN3      LDA #$FF
         STA RN
         STA RN+1
         STA OCH,X
         LDA OI0,X
         STA IX
         LDA OI1,X
         STA IX+1
         JSR PUTREC
         LDA TEND     ; remember the latest end
         CMP T0
         LDA TEND+1
         SBC T0+1
         LDA TEND+2
         SBC T0+2
         BCS CN4
         LDA T0
         STA TEND
         LDA T0+1
         STA TEND+1
         LDA T0+2
         STA TEND+2
CN4      LDX SV
         RTS
; Note on: open a new note
NOTEON   LDY CH       ; channel switched off
         LDA CHON,Y
         BNE NN0
         RTS
NN0      LDX #NOP-1   ; same key still sounding: end it
         LDA #$FF
         STA W2
         LDY #0
NN1      LDA OCH,X
         BPL NN2
         STX W2       ; free place
         BMI NN3
NN2      INY
         CMP CH
         BNE NN3
         LDA OKEY,X
         CMP D1
         BNE NN3
         STY CNT
         JSR CLOSEN
         STX W2
         LDY CNT
NN3      DEX
         BPL NN1
         CPY POLY
         BCC NN4
         STY POLY
NN4      LDA CH
         CMP #9
         BNE NMEL
         LDY D1
         LDA DRT,Y
         CMP #$FE
         BCC ND1
         BNE NDX
         INC NODRUM   ; playable with noise only
         BNE NDX
         INC NODRUM+1
NDX      RTS
ND1      STA W0
         TAY
         LDA KIND,Y
         ORA HASDR
         STA HASDR
         LDA TPIT,Y
         JMP NADD
NMEL     LDY CH
         LDA CPRG,Y
         LSR A
         LSR A
         LSR A
         TAY
         LDA FAM,Y
         LDY CH
         LDX CPAN,Y
         BEQ NM2
NM1      CLC
         ADC #$40
         DEX
         BNE NM1
NM2      STA W0
         LDY D1
         LDA KEYT,Y
NADD     LDX W2       ; no place left
         BMI NLOST
         STA OPIT,X
         LDA NREC
         CMP MAXREC
         LDA NREC+1
         SBC MAXREC+1
         BCS NLOST
         LDA NREC
         STA OI0,X
         LDA NREC+1
         STA OI1,X
         INC NREC
         BNE NA1
         INC NREC+1
NA1      LDA CH
         STA OCH,X
         LDA D1
         STA OKEY,X
         LDA W0
         STA OF,X
         LDA T0
         STA OS0,X
         LDA T0+1
         STA OS1,X
         LDA T0+2
         STA OS2,X
         LDA #0
         STA OHLD,X
         LDY D2
         LDA ATT,Y
         STA OV,X
         JSR LEVEL
         STA OA,X
         RTS
NLOST    INC LOST
         BNE NL1
         INC LOST+1
NL1      RTS
; attenuation = velocity + volume + expression, at most 255
LEVEL    LDY CH
         LDA CVOL,Y
         TAY
         LDA ATT,Y
         CLC
         ADC OV,X
         BCS LV1
         STA W1
         LDY CH
         LDA CEXP,Y
         TAY
         LDA ATT,Y
         ADC W1
         BCC LV2
LV1      LDA #255
LV2      RTS
; Volume changed: sounding notes count with their loudest value
LOUDER   LDX #NOP-1
LO1      LDA OCH,X
         CMP CH
         BNE LO2
         JSR LEVEL
         CMP OA,X
         BCS LO2
         STA OA,X
LO2      DEX
         BPL LO1
         RTS
; ---------------------------------------------------------------- Note table
; AP = start of table + IX * 10
RECADR   LDA IX
         ASL A
         STA AP
         LDA IX+1
         ROL A
         STA AP+1     ; *2
         LDA AP
         STA W0
         LDA AP+1
         STA W1
         ASL AP
         ROL AP+1
         ASL AP
         ROL AP+1     ; *8
         LDA AP
         CLC
         ADC W0
         STA AP
         LDA AP+1
         ADC W1
         STA AP+1
         LDA AUX
         BNE RA1
         LDA AP
         ADC #<TABLE  ; C=0
         STA AP
         LDA AP+1
         ADC #>TABLE
         STA AP+1
         RTS
RA1      LDA AP+1
         CLC
         ADC #$08     ; auxiliary memory from $0800
         STA AP+1
         RTS
; Store record R in the note table
PUTREC   JSR RECADR
         LDY #9
         LDA AUX
         BEQ PC1
         STA $C005    ; write to auxiliary memory
PC1      LDA R,Y
         STA (AP),Y
         DEY
         BPL PC1
         LDA AUX
         BEQ PC2
         STA $C004
PC2      RTS
; Load record R from the note table
GETREC   JSR RECADR
         LDA AUX
         BNE GR2
         LDY #9
GR1      LDA (AP),Y
         STA R,Y
         DEY
         BPL GR1
         RTS
GR2      LDX #7       ; the ROM routine AUXMOVE uses $3C-$43
GR3      LDA $3C,X
         PHA
         DEX
         BPL GR3
         LDA AP
         STA $3C
         CLC
         ADC #9
         STA $3E
         LDA AP+1
         STA $3D
         ADC #0
         STA $3F
         LDA #<RTMP
         STA $42
         LDA #>RTMP
         STA $43
         CLC
         JSR $C311
         LDY #9
GR4      LDA RTMP,Y
         STA R,Y
         DEY
         BPL GR4
         LDX #0
GR5      PLA
         STA $3C,X
         INX
         CPX #8
         BNE GR5
         RTS
RTMP     DS 10
; ---------------------------------------------------------------- Assign voices
; RC 1 = finished
ALLOC    JSR ENTER
         LDA DONE
         ORA DONE+1
         BNE AL0
         LDX NRUN     ; load the starts of the runs
AI1      DEX
         BMI AL0
         STX BST
         JSR HEAD
         LDX BST
         JMP AI1
AL0      LDA #96
         STA CNT
AL1      LDX NRUN     ; find the earliest note
         LDY #$FF
AL2      DEX
         BMI AL5
         LDA RH2,X
         CMP #$FF
         BEQ AL2      ; run finished
         CPY #$FF
         BEQ AL3
         LDA RH0,Y
         CMP RH0,X
         LDA RH1,Y
         SBC RH1,X
         LDA RH2,Y
         SBC RH2,X
         BCC AL2      ; Y is earlier
AL3      TXA
         TAY
         JMP AL2
AL5      CPY #$FF
         BNE AL6
         LDA #1
         STA RC
         JMP LEAVE
AL6      STY BST
         LDA RI0,Y
         STA IX
         LDA RI1,Y
         STA IX+1
         JSR GETREC
         JSR PLACE
         LDX BST
         INC RI0,X
         BNE AL7
         INC RI1,X
AL7      JSR HEAD
         INC DONE
         BNE AL8
         INC DONE+1
AL8      DEC CNT
         BNE AL1
         JMP LEAVE
; Load the next start time of run X
HEAD     LDA RI0,X
         CMP RE0,X
         BNE HE1
         LDA RI1,X
         CMP RE1,X
         BNE HE1
         LDA #$FF
         STA RH2,X
         RTS
HE1      LDA RI0,X
         STA IX
         LDA RI1,X
         STA IX+1
         JSR GETREC
         LDX BST
         LDA RS
         STA RH0,X
         LDA RS+1
         STA RH1,X
         LDA RS+2
         STA RH2,X
         RTS
; Find a place for note R (number IX)
PLACE    LDA RF
         AND #$3F
         TAY
         LDA KIND,Y
         BEQ PMEL
         LSR A
         LDX NPART
         BCS PD1
         LDX TPART
PD1      CPX #$FF
         BEQ PDROP
         LDA VUSE,X
         BEQ PD9
         LDA VS0,X    ; at the same time as another drum?
         CMP RS
         BNE PD9
         LDA VS1,X
         CMP RS+1
         BNE PD9
         LDA VS2,X
         CMP RS+2
         BNE PD9
         LDA VF,X     ; the smaller kind number has priority
         CMP RF
         BEQ PDROP
         BCC PDROP
         LDA RF       ; replace the previous record
         STA VF,X
         STA SV
         LDA RA
         STA QK
         LDA RK
         STA B0
         LDA VLSL,X
         STA IX
         LDA VLSH,X
         STA IX+1
         JSR GETREC
         LDA SV
         STA RF
         LDA QK
         STA RA
         LDA B0
         STA RK
         JSR PUTREC
PDROP    INC DROPPED
         BNE PD8
         INC DROPPED+1
PD8      RTS
PD9      JMP LINK
; melody: free voice, preferably same sound, otherwise same side
PMEL     LDX #0
         LDA #0
         STA B0       ; best score
         STX SV
PM1      CPX NV
         BCS PM5
         LDA RS       ; free if end <= start
         CMP VE0,X
         LDA RS+1
         SBC VE1,X
         LDA RS+2
         SBC VE2,X
         BCC PM4
         LDA VUSE,X
         BEQ PM2
         LDA VF,X
         CMP RF
         BEQ PM6      ; perfect match
PM2      LDA RF
         ASL A
         ROL A
         ROL A
         AND #3
         LDY #2
         CMP VPOS,X
         BEQ PM3
         DEY
PM3      CPY B0
         BEQ PM4
         BCC PM4
         STY B0
         STX SV
PM4      INX
         BNE PM1
PM5      LDX SV
         LDA B0
         BEQ STEAL
PM6      JMP LINK
; no voice free: the highest and the lowest note stay
STEAL    LDA RK
         STA B1       ; lowest
         STA B2       ; highest
         LDX NV
SL1      DEX
         BMI SL3
         LDA VK,X
         CMP B1
         BCS SL2
         STA B1
SL2      CMP B2
         BCC SL1
         STA B2
         JMP SL1
SL3      LDA #$FF
         STA SV
         JSR OLDEST   ; oldest inner voice
         LDX SV
         BPL SL7
         LDA RK       ; new note is outermost: oldest of all
         CMP B1
         BEQ SL5
         CMP B2
         BNE PDROP
SL5      LDA #$FF
         STA B1
         LDA #0
         STA B2
         JSR OLDEST
         LDX SV
         BPL SL7
         JMP PDROP
SL7      INC STOLEN
         BNE LINK
         INC STOLEN+1
; Append the record to voice X
LINK     STX SV
         LDA RS
         STA VS0,X
         CLC
         ADC RD
         STA VE0,X
         LDA RS+1
         STA VS1,X
         ADC RD+1
         STA VE1,X
         LDA RS+2
         STA VS2,X
         ADC #0
         STA VE2,X
         LDA RK
         STA VK,X
         LDA RF
         STA VF,X
         LDA IX
         STA B1
         LDA IX+1
         STA B2
         LDA VUSE,X
         BNE LK1
         INC VUSE,X
         LDA B1
         STA VFSL,X
         LDA B2
         STA VFSH,X
         JMP LK2
LK1      LDA VLSL,X   ; the predecessor points to this note
         STA IX
         LDA VLSH,X
         STA IX+1
         JSR GETREC
         LDA B1
         STA RN
         LDA B2
         STA RN+1
         JSR PUTREC
LK2      LDX SV
         LDA B1
         STA VLSL,X
         LDA B2
         STA VLSH,X
         RTS
; Oldest voice with B1 < key < B2 and a start before the new note
OLDEST   LDX NV
OD1      DEX
         BMI OD9
         LDA B2
         BEQ OD2      ; without restriction
         LDA VK,X
         CMP B1
         BEQ OD1
         CMP B2
         BEQ OD1
OD2      LDA VS0,X
         CMP RS
         LDA VS1,X
         SBC RS+1
         LDA VS2,X
         SBC RS+2
         BCS OD1
         LDY SV
         BMI OD3
         LDA VS0,X
         CMP VS0,Y
         LDA VS1,X
         SBC VS1,Y
         LDA VS2,X
         SBC VS2,Y
         BCS OD1
OD3      STX SV
         JMP OD1
OD9      RTS
; ---------------------------------------------------------------- Output
OPENOUT  JSR ENTER
         LDX #6       ; delete the old file
         JSR FMPREP
         LDY #0
         LDA #5
         JSR PUTP
         LDY #4
         LDA #0
         JSR PUTP
         LDA DROUT
         JSR PUTP
         LDA SLOUT
         JSR PUTP
         INY
         LDA #<FNAME
         JSR PUTP
         LDA #>FNAME
         JSR PUTP
         LDA #1
         STA FMX
         JSR FMGO
         BEQ OO1
         CMP #6
         BEQ OO1
         JMP FAIL
OO1      LDA #0
         STA FMX      ; create
         LDA #1
         STA W0       ; type I, as ENTRY and PLAY expect
         LDX #6
         LDA DROUT
         LDY SLOUT
         JSR FOPEN
         BEQ OO2
         JMP FAIL
OO2      LDA #1
         STA FMX
         LDA #0
         STA OP
         STA OCNT
         STA OCNT+1
         LDA NPARTS   ; room for length, count, addresses
         ASL A
         ADC #3
         TAX
OO3      LDA #0
         JSR OUTB
         DEX
         BNE OO3
         JMP LEAVE
; Write byte A; X and Y are preserved
OUTB     STY YSV
         LDY OP
         STA OBUF,Y
         INC OCNT
         BNE OB1
         INC OCNT+1
OB1      INC OP
         BNE OB2
         TXA
         PHA
         LDA #0
         LDY #1
         JSR FLUSH
         PLA
         TAX
OB2      LDY YSV
         RTS
YSV      DB 0
; Append A/Y bytes from OBUF
FLUSH    STA W0
         STY W1
         LDX #6
         JSR FMPREP
         LDY #0
         LDA #4
         JSR PUTP
         LDA #2
         JSR PUTP
         LDY #6       ; length - 1
         LDA W0
         SEC
         SBC #1
         PHP
         JSR PUTP
         PLP
         LDA W1
         SBC #0
         JSR PUTP
         LDA #<OBUF
         JSR PUTP
         LDA #>OBUF
         JSR PUTP
         JSR FMGO
         BEQ FL1
         JMP FAIL
FL1      RTS
PUTS     JSR ENTER
         LDX #0
PS1      CPX PBL
         BEQ PS2
         LDA PB,X
         JSR OUTB
         INX
         BNE PS1
PS2      JMP LEAVE
; Start part CURP: remember its address; BASIC writes the preamble next
PARTGO   JSR ENTER
         LDA CURIDX
         ASL A
         TAY
         LDA OCNT
         SEC
         SBC #2       ; addresses count without the length word
         STA HDR+3,Y
         LDA OCNT+1
         SBC #0
         STA HDR+4,Y
         LDX CURP
         LDA VFSL,X
         STA NEXTI
         LDA VFSH,X
         STA NEXTI+1
         LDA #0
         STA LASTE
         STA LASTE+1
         STA LASTE+2
         LDX #4
PG1      STA PSET,X   ; A=0
         DEX
         BPL PG1
         LDA #$3F
         STA TMASK
         JMP LEAVE
CURIDX   DB 0
; Write up to 96 notes; RC 1 = part finished
EMIT     JSR ENTER
         LDA #96
         STA CNT
         LDA NEXTI
         STA IX
         LDA NEXTI+1
         STA IX+1
         JSR LOADQ    ; next note to Q, time converted
EM1      LDA NEXTI+1
         CMP #$FF
         BNE EM2
         JMP EMEND
EM2      LDA NEXTI
         STA IX
         LDA NEXTI+1
         STA IX+1
         JSR GETREC
         LDA QS       ; start of this note
         STA RS
         LDA QS+1
         STA RS+1
         LDA QS+2
         STA RS+2
         LDA RF
         AND TMASK
         STA BST
         TAY
         LDA KIND,Y
         BEQ EM3
         LDA RS       ; drum: fixed length
         CLC
         ADC TDUL,Y
         STA E0
         LDA RS+1
         ADC TDUH,Y
         STA E0+1
         LDA RS+2
         ADC #0
         STA E0+2
         JMP EM4
EM3      LDA QE       ; converted end
         STA E0
         LDA QE+1
         STA E0+1
         LDA QE+2
         STA E0+2
EM4      LDA RK
         STA B0
         LDA RA
         STA B1
         LDA RN
         STA NEXTI
         STA IX
         LDA RN+1
         STA NEXTI+1
         STA IX+1
         LDA RS       ; Q is overwritten
         STA B2
         LDA RS+1
         STA SV
         LDA RS+2
         PHA
         JSR LOADQ
         PLA
         STA RS+2
         LDA SV
         STA RS+1
         LDA B2
         STA RS
         LDA E0       ; at most up to the next note
         CMP QS
         LDA E0+1
         SBC QS+1
         LDA E0+2
         SBC QS+2
         BCC EM5
         LDX #2
EM6      LDA QS,X
         STA E0,X
         DEX
         BPL EM6
EM5      SEC          ; duration to V0
         LDX #0
         LDY #3
EM7      LDA E0,X
         SBC RS,X
         STA V0,X
         INX
         DEY
         BNE EM7
         LDA V0
         ORA V0+1
         ORA V0+2
         BNE EM8
         JMP EM20     ; duration 0: leave out
EM8      LDY BST      ; same pitch follows directly: short gap
         LDA KIND,Y
         BNE EM10
         LDA QK
         CMP B0
         BNE EM10
         LDA E0
         CMP QS
         BNE EM10
         LDA V0+1
         ORA V0+2
         BNE EM9
         LDA GAPT
         ASL A
         CMP V0
         BCS EM10
EM9      LDA V0
         SEC
         SBC GAPT
         STA V0
         BCS EM10
         LDA V0+1
         SBC #0
         STA V0+1
         BCS EM10
         DEC V0+2
EM10     JSR PARAMS
         JSR GAPREST  ; rest from LASTE to RS
         LDA B0
         JSR LONGCMD  ; note with duration V0
         LDA V1       ; LASTE = RS + duration
         CLC
         ADC RS
         STA LASTE
         LDA V1+1
         ADC RS+1
         STA LASTE+1
         LDA V1+2
         ADC RS+2
         STA LASTE+2
EM20     INC DONE
         BNE EM21
         INC DONE+1
EM21     DEC CNT
         BEQ EM22
         JMP EM1
EM22     JMP LEAVE
EMEND    LDX #2       ; rest until the end of the song
EE1      LDA TOTAL,X
         STA RS,X
         DEX
         BPL EE1
         JSR GAPREST
         LDA #1
         STA RC
         JMP LEAVE
V1       DS 3
QE       DS 3
; Sound commands, as far as changed. BST = kind, B1 = attenuation
PARAMS   LDA B1       ; step 1-15 (2 dB each)
         SEC
         SBC AMIN
         LSR A
         LSR A
         EOR #$FF
         CLC
         ADC #16
         BEQ PQ0
         BPL PQ1
PQ0      LDA #1
PQ1      STA W2
         LDY BST      ; write each value only if it changes
         LDA TATL,Y
         STA W0
         LDA TATH,Y
         STA W1
         LDX #0
         JSR SETP
         LDY BST
         LDA TDEL,Y
         STA W0
         LDA TDEH,Y
         STA W1
         LDX #1
         JSR SETP
         LDY BST
         LDA TREL,Y
         STA W0
         LDA TREH,Y
         STA W1
         LDX #2
         JSR SETP
         LDY W2
         LDA VOLL,Y
         STA W0
         LDA VOLH,Y
         STA W1
         LDX #3
         JSR SETP
         LDY BST
         LDA TSUS,Y   ; sustain level
         BNE PQ7
         STA W0
         STA W1
         BEQ PQ10
PQ7      CMP #2
         BNE PQ10
         LDA W1       ; three quarters
         LSR A
         STA W1
         LSR A
         CLC
         ADC W1
         STA W1
PQ10     LDX #4
; Command PCMD,X with value W0/W1, if new
SETP     LDA W0
         CMP PVL,X
         BNE SP1
         LDA W1
         CMP PVH,X
         BNE SP1
         LDA PSET,X
         BNE SP2
SP1      INC PSET,X
         LDA W0
         STA PVL,X
         LDA W1
         STA PVH,X
         LDA PCMD,X
         JSR OUTB
         LDA W0
         JSR OUTB
         LDA W1
         JMP OUTB
SP2      RTS
PCMD     DB $C3,$C4,$C7,$C5,$C6
PVL      DS 5
PVH      DS 5
PSET     DS 5
; Write a rest if RS is after LASTE
GAPREST  LDA V0
         PHA
         LDA V0+1
         PHA
         LDA V0+2
         PHA
         SEC
         LDX #0
         LDY #3
GP1      LDA RS,X
         SBC LASTE,X
         STA V0,X
         INX
         DEY
         BNE GP1
         BCC GP2
         LDA V0
         ORA V0+1
         ORA V0+2
         BEQ GP2
         LDA #$C0
         JSR LONGCMD
GP2      PLA
         STA V0+2
         PLA
         STA V0+1
         PLA
         STA V0
         RTS
; Command A with duration V0 (24 bits) in pieces up to $C000; duration stays in V1
LONGCMD  STA W2
         LDX #2
LC0      LDA V0,X
         STA V1,X
         DEX
         BPL LC0
LC1      LDA V0+2
         BNE LC2
         LDA V0+1
         CMP #$C0
         BCC LC3
LC2      LDA W2
         JSR OUTB
         LDA #0
         JSR OUTB
         LDA #$80
         JSR OUTB
         LDA V0+1
         SEC
         SBC #$80
         STA V0+1
         BCS LC1
         DEC V0+2
         JMP LC1
LC3      LDA W2
         JSR OUTB
         LDA V0
         JSR OUTB
         LDA V0+1
         JMP OUTB
; Load record IX: start to QS, end to QE, key to QK. $FFFF: very late
LOADQ    LDA IX+1
         CMP #$FF
         BNE LQ1
         STA QS
         STA QS+1
         STA QS+2
         STA QK
         RTS
LQ1      JSR GETREC
         LDA RK
         STA QK
         LDA RS
         STA V0
         CLC
         ADC RD
         STA QE
         LDA RS+1
         STA V0+1
         ADC RD+1
         STA QE+1
         LDA RS+2
         STA V0+2
         ADC #0
         STA QE+2
         JSR SCALE
         LDX #2
LQ2      LDA P0+2,X
         STA QS,X
         LDA QE,X
         STA V0,X
         DEX
         BPL LQ2
         JSR SCALE
         LDX #2
LQ3      LDA P0+2,X
         STA QE,X
         DEX
         BPL LQ3
         RTS
; P0 (48 bits) = V0 * FR + 0.5; result in P0+2..4
SCALE    LDA #0
         STA P0+3
         STA P0+4
         STA P0+5
         LDA V0
         STA P0
         LDA V0+1
         STA P0+1
         LDA V0+2
         STA P0+2
         LDX #24
         LSR P0+2
         ROR P0+1
         ROR P0
SC1      BCC SC2
         LDA P0+3
         CLC
         ADC FR
         STA P0+3
         LDA P0+4
         ADC FR+1
         STA P0+4
         LDA P0+5
         ADC FR+2
         STA P0+5
SC2      ROR P0+5
         ROR P0+4
         ROR P0+3
         ROR P0+2
         ROR P0+1
         ROR P0
         DEX
         BNE SC1
         LDA P0+1     ; round
         BPL SC3
         INC P0+2
         BNE SC3
         INC P0+3
         BNE SC3
         INC P0+4
SC3      RTS
; Write the rest, fill in the header, close
FINISH   JSR ENTER
         LDA OP
         BEQ FI1
         LDY #0
         JSR FLUSH
FI1      LDA OCNT
         SEC
         SBC #2
         STA HDR
         LDA OCNT+1
         SBC #0
         STA HDR+1
         LDA NPARTS
         STA HDR+2
         ASL A
         ADC #3
         STA SV
         LDX #6
         JSR FMPREP
         LDY #0
         LDA #4
         JSR PUTP
         JSR PUTP     ; 4: at position, range
         LDA #0
         JSR PUTP
         JSR PUTP
         JSR PUTP
         JSR PUTP
         LDX SV
         DEX
         TXA
         JSR PUTP
         LDA #0
         JSR PUTP
         LDA #<HDR
         JSR PUTP
         LDA #>HDR
         JSR PUTP
         JSR FMGO
         BEQ FI2
         JMP FAIL
FI2      LDX #6
FCLOSE   JSR FMPREP
         LDY #0
         LDA #2
         JSR PUTP
         JSR FMGO
         BEQ FC1
         JMP FAIL
FC1      JMP LEAVE
CLOSEIN  JSR ENTER
         LDX #0
         JMP FCLOSE
; Is there auxiliary memory? RC 1 = yes
MEMTEST  JSR ENTER
         LDA $FBB3
         CMP #$06
         BNE MT9
         LDA $0800
         PHA
         LDA AUX
         PHA
         LDA #1
         STA AUX
         LDX #9       ; test pattern there and back
MT1      TXA
         EOR #$5A
         STA R,X
         DEX
         BPL MT1
         LDA #0
         STA IX
         STA IX+1
         JSR PUTREC
         LDX #9
         LDA #0
MT2      STA R,X
         DEX
         BPL MT2
         JSR GETREC
         LDX #9
MT3      TXA
         EOR #$5A
         CMP R,X
         BNE MT4
         DEX
         BPL MT3
         INC RC
MT4      PLA
         STA AUX
         PLA
         CMP $0800    ; main memory untouched?
         BEQ MT9
         LDA #0
         STA RC
MT9      JMP LEAVE
; Free sectors after the last file access (VTOC buffer of DOS)
FREESEC  JSR ENTER
         LDA #0
         STA FREES
         STA FREES+1
         LDX #0
FS1      LDA $B3F3,X
FS2      ASL A
         BCC FS3
         INC FREES
         BNE FS3
         INC FREES+1
FS3      CMP #0
         BNE FS2
         INX
         CPX #140
         BNE FS1
         JMP LEAVE
; ---------------------------------------------------------------- Buffers
KEND     = *
IWORK    = KEND
ITS      = IWORK+45
ISEC     = ITS+256
IBUF     = ISEC+256
OWORK    = IBUF+256
OTS      = OWORK+45
OSEC     = OTS+256
OBUF     = OSEC+256
TABLE    = OBUF+256   ; note table up to HIMEM of DOS ($9600)
