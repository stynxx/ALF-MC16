; (2026) VMM - Vintage Micro Music
; MP8.MC (Music Player 8) and AMP for the ALF MC16 - German screen texts
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 2
; Each list: screen address, text, 0 ... end: 0,0. The Z... constants are the places of variable characters;
; those that are the same in both languages are at the end of menu.s.
ZKART  = $0480+7
ZGROSS = $05D0+15
ZBED   = $05D0+9
ZDA    = $05D0+26
ZKANAL = $05D0+16
TMENU  DW $0400
;#IF MP8
       DB "MP8.MC V2.2 (2026) VMM                 K",0
;#ELSE
       DB "AMP V1.3 (2026) VMM                    K",0
;#END
       DW $0480
       DB "KARTEN 3  SLOT 234  DISK S6 D1 FORT NEIN",0
       DW $0500
;#IF MP8
       DB "O:OPTIONEN  L:LESEN  A:AMP  ESC:NEUSTART",0
;#ELSE
       DB "O:OPTIONEN  L:LESEN  M:MP8  ESC:NEUSTART",0
;#END
       DW $0580
       DB "----------------------------------------",0
       DW $0550
       DB "----------------------------------------",0
       DW $05D0
       DB " PFEILE:WAEHLEN   RETURN:SPIELEN",0
       DW 0
TKOPF  DW $0600
;#IF MP8
       DB "DISK ART    TITEL              SPEICHER ",0
;#ELSE
       DB "DISK ART    TITEL",0
;#END
       DW 0
TOPT   DW $0681
       DB "OPTIONEN",0
       DW $0429
       DB "K  KARTEN .............  ",0
       DW $04A9
       DB "S  SLOTS ..............  ",0
       DW $0529
       DB "F  FORTSETZEN .........  ",0
       DW $05A9
       DB "C  CONTROLLER-SLOT ....  ",0
       DW $0629
       DB "D  LAUFWERK ...........  ",0
       DW $06A9
       DB "P  SEITEN .............  ",0
       DW $07A9
       DB "T  KARTENTEST",0
       DW $04D1
       DB "O  ZURUECK ZUR SONGLISTE",0
       DW $05D0
       DB " BUCHSTABE AENDERT DEN WERT",0
       DW 0
TJN    DB "NEINJA  "
TLEER  DW $072C
       DB "KEINE SONGS GEFUNDEN. ANDERE",0
       DW $07AC
       DB "DISKETTE EINLEGEN UND L DRUECKEN",0
       DW 0
TDIR   DW $05D0
       DB " LESE VERZEICHNIS ...",0
       DW 0
TLADE  DW $05D0
       DB " LADE VON DISKETTE ...",0
       DW 0
;#IF AMP
TPLAY  DW $05D0
       DB " SPIELT - JEDE TASTE STOPPT",0
       DW 0
;#END
TUHR   DW $05D0
       DB " SPIELT  0:00 / 0:00  JEDE TASTE STOPPT",0
       DW 0
TTEST  DW $05D0
       DB "  SLOT    KANAL",0
       DW 0
TGROSS DW $05D0
       DB " ZU GROSS FUER  64K - TASTE DRUECKEN",0
       DW 0
TKLEIN DW $05D0
       DB " BRAUCHT 128K - VORHANDEN  64K - TASTE",0
       DW 0
TFORM  DW $05D0
       DB " UNBEKANNTES FORMAT - TASTE DRUECKEN",0
       DW 0
; Key for the other player, and message if its file is missing
;#IF MP8
TWECHS = $C1
TKEIN  DW $05D0
       DB " DATEI AMP FEHLT AUF DER DISKETTE",0
;#ELSE
TWECHS = $CD
TKEIN  DW $05D0
       DB " DATEI MP8.MC FEHLT AUF DER DISKETTE",0
;#END
       DW 0
