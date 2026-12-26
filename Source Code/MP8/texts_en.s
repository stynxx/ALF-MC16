; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - English screen texts
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 2
; Each list: screen address, text, 0 ... end: 0,0. The Z... constants are the places of variable characters;
; those that are the same in both languages are at the end of menu.s.
ZKART  = $0480+6
ZGROSS = $05D0+13
ZBED   = $05D0+7
ZDA    = $05D0+20
ZKANAL = $05D0+18
ZFEHLT = $05D0+17
TMENU  DW $0400
;#IF MP8
       DB "MP8.MC V1.6 (2026) VMM                 K",0
;#ELSE
       DB "AMP V1.0 (2026) VMM                    K",0
;#END
       DW $0480
       DB "CARDS 3   SLOT 234  DISK S6 D1 CONT NO  ",0
       DW $0500
;#IF MP8
       DB "O:OPTIONS  L:READ DISK  A:AMP  ESC:QUIT ",0
;#ELSE
       DB "O:OPTIONS  L:READ DISK  M:MP8  ESC:QUIT ",0
;#END
       DW $0580
       DB "----------------------------------------",0
       DW $0550
       DB "----------------------------------------",0
       DW $05D0
       DB " ARROWS:SELECT   RETURN:PLAY",0
       DW 0
TOPT   DW $0681
       DB "OPTIONS",0
       DW $0429
       DB "K  CARDS ..............  ",0
       DW $04A9
       DB "S  SLOTS ..............  ",0
       DW $0529
       DB "F  CONTINUE ...........  ",0
       DW $05A9
       DB "C  CONTROLLER SLOT ....  ",0
       DW $0629
       DB "D  DRIVE ..............  ",0
       DW $06A9
       DB "P  SIDES ..............  ",0
       DW $07A9
       DB "T  CARD TEST",0
       DW $04D1
       DB "O  BACK TO THE SONG LIST",0
       DW $05D0
       DB " THE LETTER CHANGES THE VALUE",0
       DW 0
TJN    DB "NO  YES "
TLEER  DW $072C
       DB "NO SONGS FOUND. INSERT ANOTHER",0
       DW $07AC
       DB "DISK AND PRESS L",0
       DW 0
TDIR   DW $05D0
       DB " READING DIRECTORY ...",0
       DW 0
TLADE  DW $05D0
       DB " LOADING FROM DISK ...",0
       DW 0
TPLAY  DW $05D0
       DB " PLAYING - PRESS ANY KEY TO STOP",0
       DW 0
TUHR   DW $05D0
       DB " PLAYING 0:00 / 0:00  ANY KEY STOPS",0
       DW 0
TSLOT  DW $05D0
       DB "  SLOT    PLAYING - ANY KEY STOPS",0
       DW 0
TTEST  DW $05D0
       DB "  SLOT    CHANNEL",0
       DW 0
TFEHLT DW $05D0
       DB " SAMPLE MISSING:",0
       DW 0
TGROSS DW $05D0
       DB " TOO BIG FOR  64K - PRESS A KEY",0
       DW 0
TKLEIN DW $05D0
       DB " NEEDS 128K - FOUND  64K - PRESS A KEY",0
       DW 0
TFORM  DW $05D0
       DB " UNKNOWN FORMAT - PRESS A KEY",0
       DW 0
; Key for the other player, and message if its file is missing
;#IF MP8
TWECHS = $C1
TKEIN  DW $05D0
       DB " THE FILE AMP IS NOT ON THIS DISK",0
;#ELSE
TWECHS = $CD
TKEIN  DW $05D0
       DB " THE FILE MP8.MC IS NOT ON THIS DISK",0
;#END
       DW 0
