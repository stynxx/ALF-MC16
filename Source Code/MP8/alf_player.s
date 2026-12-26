; (2026) VMM - Vintage Micro Music
; MP8 (Music Player 8) for the ALF MC16 - player for original ALF songs
;
; Documentation: "1 ALF Music File Format.pdf", sections 3 to 8 (commands, envelopes, time, channels)
;                "4 MP8 Manual and Internals.pdf", section 3 (differences from the engine for samples)
; Independent implementation of the procedure in chapter 9 of the ALF manual. The original
; subtracts the time it needs from the delay loop, but never below zero. To keep the tempo of dense
; songs, this player subtracts the same amounts and waits where its own code is faster. The waiting
; times WRAMP, WCLAMP and WNOTE (units of 11 cycles) are set in build_player.py.
; ---- Plays original ALF songs on the MC16 (real-time envelopes as in chapter 9 of the ALF manual) ----
; Cards as set in the menu; stereo byte of the song. If cards are missing, the first parts have priority.
RATE   = $B8
DLY    = $B9
BAS    = $BA
AT1    = $BC
AT2    = $BD
AT3    = $BE
N      = $BF
PL     = $50              ; command pointer per part, low
PH     = $59              ; high
APT    = $62
N2     = $64
TMODE  = $65
N11    = $66
ATAUS  = $67              ; <>0: key pressed
; 9 bytes per part
PAR    = $0200            ; C1-C7: low, high
PGAL   = PAR
PGAH   = PAR+9
PTRL   = PAR+18           ; transpose
PTRH   = PAR+27           ; mask
PATL   = PAR+36
PATH   = PAR+45
PDEL   = PAR+54
PDEH   = PAR+63
PVOL   = PAR+72
PVOH   = PAR+81
PSUL   = PAR+90
PSUH   = PAR+99
PREL   = PAR+108
PREH   = PAR+117
CURL   = PAR+126
CURH   = PAR+135
DESL   = PAR+144
DESH   = PAR+153
CDEL   = PAR+162
CDEH   = PAR+171
CSUL   = PAR+180
CSUH   = PAR+189
TRL    = PAR+198
TRH    = PAR+207
PORT   = PAR+216          ; volume port, 0 = no channel
MUTE   = PAR+225
VARLEN = 234
; Entry: song is at ORD. Carry = no ALF song
ALFVOR LDA #0
       STA BAS
       LDA #>ORD
       STA BAS+1
       LDY #0
       LDA (BAS),Y
       BEQ AVF
       CMP #10
       BCS AVF
       STA N
       LDX #0             ; last part: run to END
       LDA N
       ASL A
       STA N2
       TAY
       DEY
       LDA (BAS),Y
       CLC
       ADC BAS
       STA APT
       INY
       LDA (BAS),Y
       ADC BAS+1
       STA APT+1
AV1    LDY #0
       LDA (APT),Y
       CMP #$FE
       BCS AV2
       LDA APT
       ADC #3             ; carry is 0
       STA APT
       BCC AV1
       INC APT+1
       LDA APT+1
       CMP #>DIR
       BCC AV1
AVF    SEC
       RTS
AV2    LDY #3             ; speed; 160 title characters follow
       LDA (APT),Y
       STA RATE
       LDX #0
       CMP #0
       BNE AV3
       INX                ; speed 0: timing mode
AV3    STX TMODE
       LDA N              ; rate = speed - 11 * parts
       ASL A
       STA AT2
       ASL A
       ASL A
       ADC AT2
       ADC N
       STA N11
       LDA RATE
       SEC
       SBC N11
       STA RATE
       LDX #0             ; show the title lines
AV4    LDA TITLO,X
       STA SCR
       LDA TITHI,X
       STA SCR+1
       LDA APT
       CLC
       ADC TITOF,X
       STA PTR
       LDA APT+1
       ADC #0
       STA PTR+1
       LDY #39
AV5    LDA (PTR),Y
       STA (SCR),Y
       DEY
       BPL AV5
       INX
       CPX #4
       BNE AV4
       CLC
       RTS
; Play. ATAUS = 1 if a key stopped playback
ALFSP  LDX #0
       TXA
AS1    STA PAR,X
       INX
       CPX #VARLEN
       BNE AS1
       STA ATAUS
       LDX #0             ; default parameters as in the original
       LDY #0
AG1    LDA #9
       STA AT2
AG2    LDA GRUND,Y
       STA PAR,X
       INX
       DEC AT2
       BNE AG2
       INY
       CPY #14
       BNE AG1
       LDX #8
AG3    LDA #50
       STA CDEL,X
       DEX
       BPL AG3
       LDX #0
       LDY #0
AS2    INY                ; pointers to the parts
       LDA (BAS),Y
       CLC
       ADC BAS
       STA PL,X
       INY
       LDA (BAS),Y
       ADC BAS+1
       STA PH,X
       LDA #$FF
       STA MUTE,X
       INX
       CPX N
       BNE AS2
       LDA RATE
       PHA
       LDA $C010
       JSR TICK
       PLA                ; restore the rate for a repeat
       STA RATE
       RTS
KEYEND INC ATAUS
QUIT   RTS
; One time period for all parts (Document 1, figure 3)
TICK   LDA $C000
       BMI KEYEND
       LDA RATE
       SEC
       SBC #1             ; fixed part of the calculation time
       BCS TICK1
       LDA #0
TICK1  STA DLY
       LDX #0
; Envelope: the loudness moves towards its target
ENV    LDA CURH,X
       CMP DESH,X
       BNE ENV1
       LDA CURL,X
       CMP DESL,X
       BNE ENV1
       LDA CSUL,X         ; target reached: the sustain level becomes the target
       STA DESL,X
       LDA CSUH,X
       STA DESH,X
       JSR W28            ; the original takes this long here
       JMP ENVN
ENV1   BCS DOWN
       LDA CURL,X         ; rise (C=0)
       ADC PATL,X
       STA AT1
       LDA CURH,X
       ADC PATH,X
       BCS CLAMP
       STA AT2
       LDA AT1
       CMP DESL,X
       LDA AT2
       SBC DESH,X
       BCS CLAMP
       BCC STORE
DOWN   LDA CURL,X         ; fall (C=1)
       SBC CDEL,X
       STA AT1
       LDA CURH,X
       SBC CDEH,X
       BCC CLAMP
       STA AT2
       LDA DESL,X
       CMP AT1
       LDA DESH,X
       SBC AT2
       BCS CLAMP
STORE  LDA AT1
       STA CURL,X
       LDA AT2
       STA CURH,X
       LDA #256-12        ; credit of the original for a step of the envelope
;#IF PRODOS
       NOP                ; lies differently in the pages than the version for DOS 3.3 and is a little faster
       NOP
;#END
       LDY #WRAMP
       BNE SEND
CLAMP  LDA DESL,X
       STA CURL,X
       LDA DESH,X
       STA CURH,X
       LDA CSUL,X
       STA DESL,X
       LDA CSUH,X
       STA DESH,X
       LDA #256-15        ; ... and for the last step
       LDY #WCLAMP
SEND   CLC
       ADC DLY
       BCS SEND1
       LDA #0
SEND1  STA DLY
       JSR WUNIT
       LDY PORT,X         ; 0 = part without channel
       BEQ ENVN
       STY SENDA+1
       LDA CURH,X
       AND MUTE,X
SENDA  STA $C0FF
ENVN   JSR W12
       INX
       CPX N
       BNE ENV
; Time and commands
       LDX #0
PART   LDA TRL,X
       CMP PGAL,X
       BNE CHK
       LDA TRH,X
       CMP PGAH,X
       BNE CHK
       JSR RELEAS
CHK    LDA TRL,X
       BNE DEC1
       LDA TRH,X
       BEQ CMD
DECH   DEC TRH,X
DEC1   DEC TRL,X
       INX
       CPX N
       BNE PART
       LDA DLY            ; remaining time: 11 cycles per unit
       SEC
WAIT   SBC #1
       NOP
       BIT $C064
       BCS WAIT
       JMP TICK
; Wait Y units of 11 cycles
WUNIT  NOP
       BIT $C064
       DEY
       BNE WUNIT
       RTS
; Fetch a command
CMD    JSR W28
       LDA PL,X
       STA APT
       LDA PH,X
       STA APT+1
       LDA #256-16        ; credit of the original for a command
       CLC
       ADC DLY
       BCS CMD1
       LDA #0
CMD1   STA DLY
       LDY #0
       LDA (APT),Y
       CMP #$C0
       BCC NOTE
       BEQ REST
       CMP #$C8
       BCC PARAM
       JMP OTHER
PARAM  TAY                ; parameters C1-C7: store the 16-bit value
       TXA
       CLC
       ADC POFF-$C1,Y
       STA AT1
       LDY #1
       LDA (APT),Y
       PHA
       INY
       LDA (APT),Y
       LDY AT1
       STA PAR+9,Y
       PLA
       STA PAR,Y
NEXT   LDA APT            ; next command
       CLC
       ADC #3
       STA PL,X
       LDA APT+1
       ADC #0
       STA PH,X
       JMP CHK
REST   JSR RELEAS
DUR    LDY #1
       LDA (APT),Y
       STA TRL,X
       INY
       LDA (APT),Y
       STA TRH,X
       JMP NEXT
; Note: pitch = (command AND mask) + transpose
NOTE   LDY #21
NOT0   DEY
       BNE NOT0
       AND PTRH,X
       CLC
       ADC PTRL,X
       LDY #0
NOT1   CMP #24
       BCC NOT2
       SBC #24
       INY
       BNE NOT1
NOT2   STY AT3
       TAY
       LDA DIVH,Y
       STA AT2
       LDA DIVL,Y
       LDY AT3
       BEQ NOT4
NOT3   LSR AT2
       ROR A
       DEY
       BNE NOT3
       ADC #0             ; round
       BCC NOT4
       INC AT2
NOT4   LDY PORT,X
       BNE NOT4A
       STA AT1
       JSR SUCHK          ; part without channel: is there a quiet or less important one?
       LDA AT1
       LDY PORT,X
       BEQ NOT5
NOT4A  INY
       INY
       INY
       INY
       STY NOTA+1
       STY NOTB+1
NOTA   STA $C0FF          ; divisor low, high
       LDA AT2
NOTB   STA $C0FF
NOT5   LDA PVOL,X
       STA DESL,X
       LDA PVOH,X
       STA DESH,X
       LDA PSUL,X
       STA CSUL,X
       LDA PSUH,X
       STA CSUH,X
       LDA PDEL,X
       STA CDEL,X
       LDA PDEH,X
       STA CDEH,X
       LDY #WNOTE
       JSR WUNIT
       LDA #256-39        ; credit of the original for a note: 55 in total
       CLC
       ADC DLY
       BCS NOT6
       LDA #0
NOT6   STA DLY
       JMP DUR
; Channel for part X: first from a part that has died away, otherwise from the last part after X
SUCHK  LDY N
       STY AT3
SUK1   DEY
       BMI SUK3
       LDA PORT,Y
       BEQ SUK1
       LDA CURH,Y
       CMP #$30
       BCS SUK2
       LDA DESH,Y
       BEQ SUK4           ; died away
SUK2   LDA AT3
       CMP N
       BNE SUK1
       STY AT3            ; last part with a channel
       BEQ SUK1
SUK3   LDY AT3
       CPY N
       BEQ SUK5
       STX AT3
       CPY AT3            ; only if less important (higher number)
       BCC SUK5
SUK4   LDA PORT,Y
       STA PORT,X
       LDA #0
       STA PORT,Y
SUK5   RTS
; Start the release phase: target 0, rate RELEASE
RELEAS LDA PREL,X
       STA CDEL,X
       LDA PREH,X
       STA CDEH,X
       LDA #0
       STA DESL,X
       STA DESH,X
       STA CSUL,X
       STA CSUH,X
       RTS
; Control commands
OTHER  CMP #$FE
       BCS FIN
       CMP #$C9
       BEQ CALLS
       BCC CHAN
       CMP #$CB
       BCC RET
       BNE OT1
       JMP DECH           ; STOP: time runs on below zero
OT1    CMP #$CD
       BEQ FUZZ
       BCC TEMPO
NEXTJ  JMP NEXT
FIN    PLA                ; no return address pending: TICK was called with JSR
       PHA
       RTS
CHAN   JSR WOHIN
       STA PORT,X
       JMP NEXT
CALLS  JSR TARGET         ; APT = subroutine, AT1/AT2 = return address
       TXA
       ASL A
       TAY
       LDA AT1
       STA (APT),Y
       INY
       LDA AT2
       STA (APT),Y
       LDA APT
       CLC
       ADC N2
       STA PL,X
       LDA APT+1
       ADC #0
       STA PH,X
       JMP CHK
RET    JSR TARGET
       TXA
       ASL A
       TAY
       LDA (APT),Y
       STA PL,X
       INY
       LDA (APT),Y
       STA PH,X
       JMP CHK
; Take the address in a CALL or RETURN command
TARGET LDA APT
       CLC
       ADC #3
       STA AT1
       LDA APT+1
       ADC #0
       STA AT2
       LDY #1
       LDA (APT),Y
       ADC BAS
       PHA
       INY
       LDA (APT),Y
       ADC BAS+1
       STA APT+1
       PLA
       STA APT
       RTS
FUZZ   LDY #1             ; CD 00: noise, CD 01: rate
       LDA (APT),Y
       BEQ FU1
       CMP #1
       BNE NEXTJ
       INY
       LDA (APT),Y
       STA RATE
       JMP NEXT
FU1    INY                ; the MC16 has no noise: part is silent meanwhile
       LDA (APT),Y
       CMP #1
       LDA #$FF
       ADC #0             ; 0 -> $FF, otherwise 0
       STA MUTE,X
       JMP NEXT
TEMPO  LDA TMODE          ; only with speed 0 (timing mode)
       BEQ NEXTJ
       LDY #1
       LDA (APT),Y
       STA AT1
       INY
       LDA (APT),Y
       STA AT2
       LDY #5             ; rate = T/32 + T/64 + T/256 + T/1024 - 11 * parts
       JSR SHIFT
       STA AT3
       LDY #1
       JSR SHIFT
       JSR ADDT
       LDY #2
       JSR SHIFT
       JSR ADDT
       LDY #2
       JSR SHIFT
       JSR ADDT
       SEC
       SBC N11
       BCS TE1A
       LDA #0
TE1A   STA RATE
       JMP NEXT
; Wait 28 or 12 cycles
W28    JSR W12            ; 28 cycles including the call
       NOP
       NOP
W12    RTS
; AT1/AT2 divided by 2^Y
SHIFT  LSR AT2
       ROR AT1
       DEY
       BNE SHIFT
       LDA AT1
       RTS
; Add A to AT3, limit 255
ADDT   CLC
       ADC AT3
       BCC AD1
       LDA #$FF
AD1    STA AT3
       RTS
; Port for part X from the stereo byte (3 cards: lower 4 bits, 2 cards: upper 4 bits), otherwise in sequence
WOHIN  LDA NC
       CMP #1
       BEQ WO3
       LDY #2
       CMP #2
       BEQ WO2
       LDA (APT),Y
       AND #$0F
       BPL WOC
WO2    LDA N
       CMP #7
       BCS WO3
       LDA (APT),Y
       LSR A
       LSR A
       LSR A
       LSR A
WOC    STA AT1
       AND #3
       CMP #3             ; there is no channel 3
       BEQ WO3
       STA AT2
       LDA AT1
       LSR A
       LSR A
       CMP NC
       BCC WO5
WO3    TXA                ; parts 0-2 card 1, 3-5 card 2 ...
       LDY #0
WO4    CMP #3
       BCC WO4A
       SBC #3
       INY
       BNE WO4
WO4A   STA AT2
       TYA
       CMP NC
       BCC WO5
       LDA #0
       RTS
WO5    LDY PAN            ; card A (0 = left) -> slot
       BEQ WO6
       STA AT1
       CLC
       LDA NC
       SBC AT1
WO6    CLC
       ADC ST
       ASL A
       ASL A
       ASL A
       ASL A
       ORA #$80
       ORA AT2
       RTS
POFF   DB 0,18,36,54,72,90,108
DIVL   DB <64800,<62956,<61164,<59422,<57731,<56088,<54491,<52940,<51433,<49969,<48547,<47165,<45821,<44517,<43249,<42018,<40822,<39660,<38531,<37434,<36369,<35333,<34327,<33350
DIVH   DB >64800,>62956,>61164,>59422,>57731,>56088,>54491,>52940,>51433,>49969,>48547,>47165,>45821,>44517,>43249,>42018,>40822,>39660,>38531,>37434,>36369,>35333,>34327,>33350
GRUND  DB $FF,$FF,0,$FF,0,$20,50,0,$D8,$D6,0,0,50,0
TITOF  DB 4,44,84,124
TITLO  DB $50,$D0,$50,$D0
TITHI  DB 6,6,7,7
