; Player 8 for the ALF MC16 - German screen texts
;
; Documentation: "4 Player 8 Manual and Internals.pdf", section 2
; Each list: screen address, text, 0 ... end: 0,0. The Z... constants are the places of variable digits.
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
       DW $0650+1
       DB "ESC:NEUSTART",0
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
