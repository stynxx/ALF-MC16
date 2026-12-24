; Player 8 for the ALF MC16 - English screen texts
;
; Documentation: "4 Player 8 Manual and Internals.pdf", section 2
; Each list: screen address, text, 0 ... end: 0,0. The Z... constants are the places of variable digits.
ZKART  = $0480+9
ZSLOTS = $0480+20
ZSEITE = $0480+35
ZLAUF  = $0500+9
ZSLOT  = $05D0+7
ZKANAL = $05D0+18
ZFEHLT = $05D0+17
TMENU  DW $0400+4
       DB "ALF MC16 PLAYER 8 - ALF AND SAMPLES",0
       DW $0480+1
       DB "K:CARDS     S:SLOT        P:SIDES",0
       DW $0500+1
       DB "D:DRIVE     L:READ     W:REPEAT  NO",0
       DW $0580
       DB "----------------------------------------",0
       DW $0550
       DB "----------------------------------------",0
       DW $05D0+1
       DB "ARROWS:SELECT   RETURN:PLAY   T:TEST",0
       DW $0650+1
       DB "ESC:MENU",0
       DW 0
TEIN   DW $0500+34
       DB "YES",0
       DW 0
TLEER  DW $0728+4
       DB "NO SONGS FOUND. INSERT ANOTHER",0
       DW $07A8+4
       DB "DISK AND PRESS L",0
       DW 0
TDIR   DW $05D0
       DB " READING DIRECTORY ...                  ",0
       DW 0
TLADE  DW $05D0
       DB " LOADING FROM DISK ...                  ",0
       DW 0
TPLAY  DW $05D0
       DB " PLAYING - PRESS ANY KEY TO STOP        ",0
       DW 0
TSLOT  DW $05D0
       DB "  SLOT    PLAYING - ANY KEY STOPS       ",0
       DW 0
TTEST  DW $05D0
       DB "  SLOT    CHANNEL                       ",0
       DW 0
TFEHLT DW $05D0
       DB " SAMPLE MISSING:                        ",0
       DW 0
TGROSS DW $05D0
       DB " TOO BIG FOR 64K - PRESS A KEY          ",0
       DW 0
TFORM  DW $05D0
       DB " UNKNOWN FORMAT - PRESS A KEY           ",0
       DW 0
