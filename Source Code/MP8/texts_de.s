; (2026) VMM - Vintage Micro Music
; MP8 (Music Player 8) for the ALF MC16 - German screen texts
;
; Documentation: "4 MP8 Manual and Internals.pdf", section 2
; Each list: screen address, text, 0 ... end: 0,0. The Z... constants are the places of variable characters;
; those that are the same in both languages are at the end of menu.s.
ZKART  = $0480+7
ZGROSS = $05D0+15
ZBED   = $05D0+9
ZDA    = $05D0+26
ZKANAL = $05D0+16
ZFEHLT = $05D0+15
TMENU  DW $0400
       DB "MP8 V1.5 (2026) VMM                    K",0
       DW $0480
       DB "KARTEN 3  SLOT 234  DISK S6 D1 FORT NEIN",0
       DW $0500
       DB "O:OPTIONEN   L:DISK LESEN   ESC:NEUSTART",0
       DW $0580
       DB "----------------------------------------",0
       DW $0550
       DB "----------------------------------------",0
       DW $05D0
       DB " PFEILE:WAEHLEN   RETURN:SPIELEN",0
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
TPLAY  DW $05D0
       DB " SPIELT - JEDE TASTE STOPPT",0
       DW 0
TUHR   DW $05D0
       DB " SPIELT  0:00 / 0:00  JEDE TASTE STOPPT",0
       DW 0
TSLOT  DW $05D0
       DB "  SLOT    SPIELT - TASTE STOPPT",0
       DW 0
TTEST  DW $05D0
       DB "  SLOT    KANAL",0
       DW 0
TFEHLT DW $05D0
       DB " SAMPLE FEHLT:",0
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
