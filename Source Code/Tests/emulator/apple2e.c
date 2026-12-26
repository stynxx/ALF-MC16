/* (2026) VMM - Vintage Micro Music */
/* Small Apple IIe emulator for testing MP8 and MIDI2ALF.
 *
 * It simulates the 65C02/6502 instruction timing, the language card, 128K, the keyboard, and Disk II drives at
 * nibble level. Every write to a card in slots 1-5 is logged with its processor cycle: "cycle port value",
 * port = address - $C080. There is no sound; mc16.c turns such a log into audio.
 *
 *   apple2e ROM DISK1 DISK2|- KEYFILE MAXSECONDS LOGFILE|- [48k] [aux] [wpN]
 *
 * ROM: Apple IIe ROM image (16 KB) or Apple II+ (12 KB). Environment P5: ROM of the Disk II controller (256
 * bytes). CSLOT=n puts DISK2 on a second controller in slot n instead of drive 2 of slot 6. Neither is included in this repository; they are copyrighted by Apple.
 * HDD=image1[,image2] adds a card with two drives of 512-byte blocks in slot HDSLOT (5).
 * Keys are typed when the program waits for them. In KEYFILE, ^A prints the text screen, ^Bn; waits n seconds.
 * KEYAT=seconds presses a key at that time (to test stopping; KEYCODE=its ASCII code, default 32). TICKPC=hex logs each visit to an address.
 *
 * Documentation: "4 MP8 Manual and Internals.pdf", section 8 (checks)
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
static u8 M[65536], LC[2][4096], LCH[8192], ROM[12288], SL[256], A, X, Y, S = 0xff, P = 0x24;
static u16 PC;
static unsigned long long T;
static FILE *L;
static int nolc = 0, ram48 = 0, lr = 0, lw = 0, lb = 1, pre = 0;
static u8 *D[2];
static int DN[2];
static char *keys;
static size_t kp, kn;
static unsigned long long nextkey;
static u8 kbd;
static int wrd;
static u8 AX[65536], CX[4096], LCX[2][4096], LCHX[8192];
static int e2 = 0, ramrd = 0, ramwrt = 0, altzp = 0, st80 = 0, pg2 = 0, hires = 0, intcx = 0, c3 = 0, aux = 0;
static long polled = 0;
static int iosw(u16 a, int w) {
    a &= 0xf;
    int odd = a & 1;
    lb = (a & 8) ? 1 : 0; /*1=bank1*/
    int r = a & 3;
    lr = (r == 0 || r == 3);
    if (odd) {
        if (!w) {
            if (pre)
                lw = 1;
            pre = 1;
        } else
            pre = 0;
    } else {
        lw = 0;
        pre = 0;
    }
    return 0;
}
static u8 NBB[2][35][7000];
static int NLL[2][35], hss[2] = {34, 50}, on = 0, dr = 0, dda = 1;
#define NB NBB[dr]
#define NL NLL[dr]
#define hs hss[dr]
static long dreads = 0, steps = 0;
static unsigned long long lastoff = 0;
static void nibble(u8 *d) {
    static const char *t = "96979a9b9d9e9fa6a7abacadaeafb2b3b4b5b6b7b9babbbcbdbebfcbcdcecfd3d6d7d9dadbdcddded"
                           "fe5e6e7e9eaebecedeeeff2f3f4f5f6f7f9fafbfcfdfeff";
    u8 tb[64];
    for (int i = 0; i < 64; i++) {
        int x;
        sscanf(t + 2 * i, "%2x", &x);
        tb[i] = x;
    }
    static const int L2[16] = {0, 7, 14, 6, 13, 5, 12, 4, 11, 3, 10, 2, 9, 1, 8, 15};
    for (int tr = 0; tr < 35; tr++) {
        u8 *o = NB[tr];
        int n = 0;
        for (int s = 0; s < 16; s++) {
            for (int i = 0; i < (s ? 20 : 40); i++)
                o[n++] = 0xff;
            o[n++] = 0xd5;
            o[n++] = 0xaa;
            o[n++] = 0x96;
            int f[4] = {254, tr, s, 254 ^ tr ^ s};
            for (int i = 0; i < 4; i++) {
                o[n++] = f[i] >> 1 | 0xaa;
                o[n++] = f[i] | 0xaa;
            }
            o[n++] = 0xde;
            o[n++] = 0xaa;
            o[n++] = 0xeb;
            for (int i = 0; i < 6; i++)
                o[n++] = 0xff;
            o[n++] = 0xd5;
            o[n++] = 0xaa;
            o[n++] = 0xad;
            u8 *q = d + (tr * 16 + L2[s]) * 256, b[342];
            memset(b, 0, 342);
            for (int i = 0; i < 256; i++)
                b[86 + i] = q[i] >> 2;
            for (int i = 0; i < 256; i++) {
                int k = i % 86;
                int v = (q[i] & 1) << 1 | (q[i] >> 1 & 1);
                b[k] |= v << (2 * (i / 86));
            }
            u8 l = 0;
            for (int i = 0; i < 342; i++) {
                o[n++] = tb[l ^ b[i]];
                l = b[i];
            }
            o[n++] = tb[l];
            o[n++] = 0xde;
            o[n++] = 0xaa;
            o[n++] = 0xeb;
        }
        NL[tr] = n;
    }
}
/* Head as in a real drive: every magnet that is switched on pulls, with a force like the sine of the distance.
 * The head needs about 1.5 ms per quarter track. A magnet left on by mistake can hold the head, as in reality. */
static int mag[2], qpos[2] = {68, 100}; /* magnets on (bits), head position in quarter tracks */
static unsigned long long headt;
static void headrun(void) {
    while (T - headt >= 1530) {
        int moved = 0;
        for (int d = 0; d < 2; d++) {
            double f = 0;
            for (int p = 0; p < 4; p++)
                if (mag[d] >> p & 1)
                    f += sin((((2 * p - qpos[d]) % 8 + 8) % 8) * 3.14159265358979 / 4);
            int n = qpos[d] + (f > 1e-6) - (f < -1e-6);
            n = n < 0 ? 0 : n > 139 ? 139 : n;
            if (n != qpos[d]) {
                qpos[d] = n;
                moved = 1;
            }
        }
        if (!moved) {
            headt = T;
            return;
        }
        headt += 1530;
    }
}
static int cslot = 0, nodrive = 0;
static u8 video[16]; /* video switches: 6 = 80 columns ($C00C), 8 = $C050, 9 = $C052, 10 = $C054, 11 = $C056, 15 = $C05E */
static u8 dsk(u16 a) {
    int r = a & 15;
    headrun();
    if (cslot) { /* one drive on each controller */
        dr = (a >> 4 & 7) == cslot;
        if (r == 10 || r == 11) {
            nodrive = r == 11;
            return 0;
        }
        if (nodrive && r == 12)
            return T * 2654435761u >> 20 & 0x7f;
    }
    if (r < 8) {
        int p = r >> 1;
        if ((mag[dr] >> p & 1) != (r & 1)) {
            mag[dr] ^= 1 << p;
            steps++;
        }
    }
    hs = qpos[dr] & 1 ? qpos[dr] / 2 | 1 : qpos[dr] / 2; /* only whole tracks are readable */
    if (r == 9)
        on = 1;
    if (r == 8)
        on = 0;
    if (r == 10)
        dr = 0;
    if (r == 11)
        dr = 1;
    if (r == 12 && on) {
        dreads++;
        if (dr == 1 && !dda)
            return T * 2654435761u >> 20 & 0x7f;
        if (hs & 1)
            return 0x55;
        int tr = hs / 2;
        unsigned long long k = T / 32;
        int e = T % 32;
        u8 c = NB[tr][(k + NL[tr] - 1) % NL[tr]];
        return e < 9 ? c : c & 0x7f;
    }
    return 0;
}
/* Zero page, stack and language card of the auxiliary memory: exchange them with those of the main memory */
static void swap(u8 *a, u8 *b, int n) {
    while (n--) {
        u8 x = a[n];
        a[n] = b[n];
        b[n] = x;
    }
}
static void zpbank(int n) {
    if (aux && n != altzp) {
        swap(M, AX, 512);
        swap(LC[0], LCX[0], 8192);
        swap(LCH, LCHX, 8192);
    }
    altzp = n;
}
/* Card with two drives of 512-byte blocks (HDD=image or image1,image2; HDSLOT=slot, default 5). Its ROM has only the
 * signature; the start and the driver for ProDOS are done here. It changes all registers and
 * complains if a program has changed its screen holes. */
static u8 HR[256], *HD[2], hole[8];
static long HN[2], blocks;
static int hslot = 0;
static u8 rd(u16 a);
static void wr(u16 a, u8 v);
static int blockdev(void) {
    int u = M[0x43] >> 7, n = M[0x46] | M[0x47] << 8, b = M[0x44] | M[0x45] << 8, e = 0;
    for (int i = 0; i < 8; i++) {
        u8 *h = M + 0x478 + 128 * i + hslot;
        if (blocks && *h != hole[i])
            fprintf(stderr, "BRK screen hole %04x changed\n", 0x478 + 128 * i + hslot);
        hole[i] = *h = rand();
    }
    if ((M[0x43] >> 4 & 7) != hslot || ramrd || ramwrt)
        fprintf(stderr, "BRK block driver called wrongly: unit %02x ramrd %d ramwrt %d\n", M[0x43], ramrd, ramwrt);
    blocks++;
    if (!HD[u])
        e = 0x28;
    else if (M[0x42] == 0) {
        X = HN[u];
        Y = HN[u] >> 8;
    } else if (n >= HN[u])
        e = 0x27;
    else if (M[0x42] == 1)
        for (int i = 0; i < 512; i++)
            wr(b + i, HD[u][n * 512 + i]);
    else if (M[0x42] == 2)
        for (int i = 0; i < 512; i++)
            HD[u][n * 512 + i] = rd(b + i);
    if (M[0x42]) {
        X = rand();
        Y = rand();
    }
    T += 25000;
    A = e;
    P = P & ~1 | (e != 0);
    return e;
}
static double KEYAT = -1;
static u8 KEYV = 0x20;
static u8 io(u16 a, int w, u8 v) {
    if (KEYAT >= 0 && T > KEYAT * 1020484) {
        kbd = KEYV | 0x80;
        KEYAT = -1;
    }
    if ((a >= 0xc0e0 && a < 0xc0f0) || (cslot && a >> 4 == 0xc08 + cslot))
        return dsk(a);
    if (a >= 0xc090 && a < 0xc0e0 && !w)
        fprintf(stderr, "read access to card %04x PC %04x\n", a, PC);
    if (e2 && w) {
        switch (a) {
        case 0xc000:
            st80 = 0;
            return 0;
        case 0xc001:
            st80 = 1;
            return 0;
        case 0xc002:
            ramrd = 0;
            return 0;
        case 0xc003:
            ramrd = 1;
            return 0;
        case 0xc004:
            ramwrt = 0;
            return 0;
        case 0xc005:
            ramwrt = 1;
            return 0;
        case 0xc006:
            intcx = 0;
            return 0;
        case 0xc007:
            intcx = 1;
            return 0;
        case 0xc008:
            zpbank(0);
            return 0;
        case 0xc009:
            zpbank(1);
            return 0;
        case 0xc00a:
            c3 = 0;
            return 0;
        case 0xc00b:
            c3 = 1;
            return 0;
        }
    }
    if (e2 && !w)
        switch (a) {
        case 0xc013:
            return ramrd << 7;
        case 0xc014:
            return ramwrt << 7;
        case 0xc015:
            return intcx << 7;
        case 0xc016:
            return altzp << 7;
        case 0xc017:
            return c3 << 7;
        case 0xc018:
            return st80 << 7;
        case 0xc01c:
            return pg2 << 7;
        case 0xc011:
            return (!lb) << 7;
        case 0xc012:
            return lr << 7;
        }
    if (a == 0xc00c || a == 0xc00d ? w : a >= 0xc050 && a < 0xc060)
        video[(a >= 0xc050 ? 8 : 0) + (a >> 1 & 7)] = a & 1;
    if (a == 0xc054)
        pg2 = 0;
    if (a == 0xc055)
        pg2 = 1;
    if (a == 0xc000) {
        static unsigned long long lp;
        if (T - lp < 300)
            polled++;
        else
            polled = 0;
        lp = T;
        return kbd;
    }
    if (a == 0xc010) {
        kbd &= 0x7f;
        return kbd;
    }
    if (a >= 0xc080 && a < 0xc090) {
        iosw(a, w);
        return 0;
    }
    if (a >= 0xc090 && a < 0xc100) {
        if (w && L)
            fprintf(L, "%llu %d %d\n", T, a - 0xc080, v);
        return 0;
    }
    return 0;
}
static u8 rd(u16 a) {
    if (st80 && pg2 && a >= 0x400 && a < 0x800)
        return AX[a];
    if (a < 0xc000)
        return (ramrd && a >= 0x200 && !(st80 && a >= 0x400 && a < 0x800)) ? (aux ? AX[a] : 0xff) : M[a];
    if (a < 0xc100)
        return io(a, 0, 0);
    if (e2 && a < 0xd000 && (intcx || (a >= 0xc300 && a < 0xc400 && !c3) || a >= 0xc800))
        return CX[a & 0xfff];
    if ((a >= 0xc600 && a < 0xc700) || (cslot && a >> 8 == 0xc0 + cslot))
        return SL[a & 255];
    if (hslot && a >> 8 == 0xc0 + hslot)
        return HR[a & 255];
    if (a < 0xd000)
        return 0xff;
    if (!lr || nolc)
        return ROM[a - 0xd000];
    if (a < 0xe000)
        return LC[lb][a - 0xd000];
    return LCH[a - 0xe000];
}
static void wr(u16 a, u8 v) {
    if (st80 && pg2 && a >= 0x400 && a < 0x800) {
        AX[a] = v;
        return;
    }
    if (a < 0xc000) {
        if (ramwrt && a >= 0x200 && !(st80 && a >= 0x400 && a < 0x800)) {
            if (aux)
                AX[a] = v;
        } else
            M[a] = v;
        return;
    }
    if (a < 0xc100) {
        io(a, 1, v);
        return;
    }
    if (a < 0xd000)
        return;
    if (!lw || nolc)
        return;
    if (a < 0xe000)
        LC[lb][a - 0xd000] = v;
    else
        LCH[a - 0xe000] = v;
}
#define N(v) (P = (P & 0x7d) | ((v) & 0x80) | ((v) ? 0 : 2))
static u16 w(u16 a) { return rd(a) | rd((u16)(a + 1)) << 8; }
static u16 zw(u8 a) { return M[a] | M[(u8)(a + 1)] << 8; }
static void adc(u8 v) {
    if (P & 8) {
        int c = P & 1, l = (A & 15) + (v & 15) + c, h = (A >> 4) + (v >> 4);
        u8 b = A + v + c;
        if (l > 9) {
            l += 6;
            h++;
        }
        int nn = (h << 4);
        P = (P & 0x3c) | (b ? 0 : 2) | (nn & 0x80) | ((~(A ^ v) & (A ^ nn) & 0x80) ? 0x40 : 0);
        if (h > 9) {
            h += 6;
        }
        P = (P & ~1) | (h > 15);
        A = (h << 4) | (l & 15);
        return;
    }
    int r = A + v + (P & 1);
    P = (P & 0xbe) | (r > 255) | ((~(A ^ v) & (A ^ r) & 0x80) ? 0x40 : 0);
    A = r;
    N(A);
}
static void sbc(u8 v) {
    if (P & 8) {
        int c = P & 1, l = (A & 15) - (v & 15) - 1 + c, h = (A >> 4) - (v >> 4);
        int r = A - v - 1 + c;
        if (l < 0) {
            l -= 6;
            h--;
        }
        if (h < 0)
            h -= 6;
        u8 b = r;
        P = (P & 0x3c) | ((r >= 0) ? 1 : 0) | (b ? 0 : 2) | (b & 0x80) |
            (((A ^ v) & (A ^ b) & 0x80) ? 0x40 : 0);
        A = (h << 4) | (l & 15);
        return;
    }
    adc(~v);
}
static void cmp(u8 a, u8 v) {
    P = (P & 0xfe) | (a >= v);
    u8 r = a - v;
    N(r);
}
static void screen() {
    for (int r = 0; r < 24; r++) {
        int b = 0x400 + (r & 7) * 128 + (r >> 3) * 40;
        char l[41];
        for (int c = 0; c < 40; c++) {
            u8 q = M[b + c] & 0x7f;
            if ((M[b + c] & 0xc0) < 0x80) {
                q &= 0x3f;
                if (q < 32)
                    q += 64;
            }
            if (M[b + c] >= 0x80 && q < 32)
                q += 64;
            l[c] = q < 32 ? ' ' : q;
        }
        l[40] = 0;
        int e = 39;
        while (e >= 0 && l[e] == ' ')
            l[e--] = 0;
        printf("|%s\n", l);
    }
}
static const int PH2L[16] = {0, 7, 14, 6, 13, 5, 12, 4, 11, 3, 10, 2, 9, 1, 8, 15};
static int cyl = 0, dcur = 0;
static unsigned long long moff = 0;
static long secr = 0, secw = 0;
static int wp = 0;
static void mech(int dr, int t, int log, int wrt) { /* head movement and rotation as in a Disk II */
    double c = 1020484;
    if (T > moff || dr != dcur)
        T += (unsigned long long)(0.5 * c);
    dcur = dr;
    int d = abs(t - cyl);
    if (d)
        T += (unsigned long long)((0.006 * 2 * d + 0.025) * c);
    cyl = t;
    int ph = 0;
    while (PH2L[ph] != log)
        ph++;
    double rev = 0.2 * c, pos = (double)(T % (unsigned long long)rev) / rev * 16;
    double w = ph - pos;
    while (w < 0)
        w += 16;
    T += (unsigned long long)((w + 1) * rev / 16 + (wrt ? 0.012 : 0.008) * c);
    moff = T + (unsigned long long)c;
}
static void refresh(int d) { /* a sector was written: rebuild the nibble tracks read by the controller ROM */
    int o = dr;
    dr = d;
    nibble(D[d]);
    dr = o;
}
static void rwts() {
    int io = A << 8 | Y;
    int cmd = M[io + 12], dr = M[io + 2] - 1, t = M[io + 4], se = M[io + 5];
    u16 buf = M[io + 8] | M[io + 9] << 8;
    M[io + 13] = 0;
    P &= ~1;
    if (dr < 0 || dr > 1 || !D[dr]) {
        T += 2000000;
        M[io + 13] = 0x40;
        P |= 1;
        return;
    }
    if (cmd == 0) {
        return;
    }
    M[io + 14] = 254;
    if (cmd == 4) {
        memset(D[dr], 0, DN[dr] * 512);
        wrd |= 1 << dr;
        return;
    }
    mech(dr, t, se, cmd == 2);
    u8 *q = D[dr] + (t * 16 + se) * 256;
    if (cmd == 1) {
        for (int i = 0; i < 256; i++)
            M[(u16)(buf + i)] = q[i];
        secr++;
    } else {
        if (wp >> dr & 1) {
            M[io + 13] = 0x10;
            P |= 1;
            return;
        }
        for (int i = 0; i < 256; i++)
            q[i] = M[(u16)(buf + i)];
        wrd |= 1 << dr;
        if (dr == 0 || dda)
            refresh(dr);
        secw++;
    }
    M[io + 15] = t;
    M[io + 16] = dr + 1;
}
static void bootsec() {
    int ph = M[0x3d];
    mech(0, M[0x41], PH2L[ph], 0);
    u16 b = M[0x26] | M[0x27] << 8;
    for (int i = 0; i < 256; i++)
        M[b + i] = D[0][(M[0x41] * 16 + PH2L[ph]) * 256 + i];
    M[0x27]++;
    M[0x3d]++;
    X = 0x60;
}
static void load(int d, char *f) {
    FILE *q = fopen(f, "rb");
    D[d] = malloc(1 << 25);
    DN[d] = fread(D[d], 1, 1 << 25, q) / 512;
    fclose(q);
}
int main(int c, char **v) {
    FILE *f = fopen(v[1], "rb");
    fread(ROM, 1, 12288, f);
    fclose(f);
    load(0, v[2]);
    if (strcmp(v[3], "-"))
        load(1, v[3]);
    f = fopen(v[4], "rb");
    keys = malloc(1 << 20);
    kn = fread(keys, 1, 1 << 20, f);
    fclose(f);
    unsigned long long max = atof(v[5]) * 1020484;
    L = strcmp(v[6], "-") ? fopen(v[6], "w") : 0;
    for (int i = 7; i < c; i++) {
        if (!strcmp(v[i], "48k"))
            nolc = 1;
        if (!strcmp(v[i], "aux"))
            aux = 1;
        if (!strncmp(v[i], "wp", 2))
            wp = atoi(v[i] + 2);
    }
    f = fopen(v[1], "rb");
    fseek(f, 0, 2);
    long rs = ftell(f);
    if (rs == 16384) {
        e2 = 1;
        fseek(f, 0, 0);
        fread(CX, 1, 4096, f);
        fread(ROM, 1, 12288, f);
    }
    fclose(f);
    dda = D[1] != 0;
    if (dda) {
        dr = 1;
        nibble(D[1]);
        dr = 0;
    }
    nibble(D[0]);
    if (getenv("KEYAT"))
        KEYAT = atof(getenv("KEYAT"));
    if (getenv("KEYCODE"))
        KEYV = atoi(getenv("KEYCODE"));
    if (getenv("CSLOT"))
        cslot = atoi(getenv("CSLOT"));
    if (getenv("HDD")) {
        char *q = strdup(getenv("HDD")), *k = strchr(q, ',');
        u8 sig[] = {0xa2, 0x20, 0xa0, 0x00, 0xa2, 0x03, 0xa9, 0x3c};
        if (k)
            *k++ = 0;
        for (int i = 0; i < 2; i++, q = k)
            if (q) {
                f = fopen(q, "rb");
                fseek(f, 0, 2);
                HN[i] = ftell(f) / 512;
                rewind(f);
                HD[i] = malloc(HN[i] * 512);
                fread(HD[i], 512, HN[i], f);
                fclose(f);
            }
        hslot = getenv("HDSLOT") ? atoi(getenv("HDSLOT")) : 5;
        memcpy(HR, sig, 8);
        HR[0xfe] = 0xd7;
        HR[0xff] = 0x20;
    }
    if (getenv("HS"))
        qpos[0] = 2 * atoi(getenv("HS"));
    u8 bt[] = {0xa2, 0x20, 0xa0, 0x00, 0xa2, 0x03, 0x86, 0x3c, 0xa9, 0,    0x85, 0x26, 0x85, 0x3d,
               0x85, 0x41, 0xa9, 8,    0x85, 0x27, 0xa2, 0x60, 0x86, 0x2b, 0x4c, 0x5c, 0xc6};
    {
        FILE *q = fopen(getenv("P5"), "rb");
        fread(SL, 1, 256, q);
        fclose(q);
    }
    for (int i = 0; i < 0xc000; i++)
        M[i] = (i & 2) ? 0xff : 0;
    PC = ROM[0x2ffc] | ROM[0x2ffd] << 8;
    unsigned long long lastscr = 0;
    long polls = 0;
    static int WA[16], wn = 0;
    static char wh[16];
    if (getenv("WATCH")) {
        char *q = strtok(strdup(getenv("WATCH")), ",");
        while (q) {
            WA[wn++] = strtol(q, 0, 16);
            q = strtok(0, ",");
        }
    }
    int TP = getenv("TICKPC") ? strtol(getenv("TICKPC"), 0, 16) : -1;
    while (T < max) {
        if (PC == TP && L)
            fprintf(L, "%llu 250 0\n", T);
        for (int q = 0; q < wn; q++)
            if (PC == WA[q] && !wh[q]) {
                wh[q] = 1;
                printf("@%d %.1f\n", q, T / 1020484.0);
            }
        if (polled > 3 && !(kbd & 0x80) && T > nextkey) {
            polled = 0;
            if (kp < kn) {
                int k = (u8)keys[kp++];
                if (k == 1) {
                    printf("--- %.1f s, read %ld, written %ld sectors\n", T / 1020484.0, secr, secw);
                    screen();
                } else if (k == 2) {
                    double w = 0;
                    while (kp < kn && keys[kp] != ';')
                        w = w * 10 + keys[kp++] - '0';
                    kp++;
                    nextkey = T + w * 1020484;
                    continue;
                } else {
                    kbd = k | 0x80;
                }
                nextkey = T + 25000;
            } else if (T > nextkey + 4000000)
                break;
        }
        if (kbd & 0x80)
            polled = 0;
        if (!(PC & 255) && PC < 0xc000 && M[PC] == 0x84 && M[PC + 1] == 0x48 && M[PC + 2] == 0x85 &&
            M[PC + 3] == 0x49) {
            rwts();
            PC = (M[0x100 + (u8)(S + 1)] | M[0x100 + (u8)(S + 2)] << 8) + 1;
            S += 2;
            continue;
        }
        if (hslot && !(e2 && intcx)) {
            if (PC == 0xc008 + 256 * hslot) { /* start: block 0 to $0800 */
                memset(M + 0x42, 0, 6);
                M[0x42] = 1;
                M[0x43] = hslot << 4;
                M[0x45] = 8;
                blockdev();
                X = hslot << 4;
                PC = 0x801;
            } else if (PC == 0xc020 + 256 * hslot) { /* driver */
                blockdev();
                PC = (M[0x100 + (u8)(S + 1)] | M[0x100 + (u8)(S + 2)] << 8) + 1;
                S += 2;
            }
        }
        u8 o = rd(PC);
        u16 a = 0;
        int cy = 2, pg = 0, wrt = 0;
        u16 p1 = PC + 1;
        int cc = o & 3, mo = (o >> 2) & 7, op = o >> 5;
        if ((o & 0x1f) == 0x10) {
            static const u8 fl[4] = {0x80, 0x40, 1, 2};
            int t = ((P & fl[o >> 6]) != 0) == ((o >> 5) & 1);
            PC += 2;
            T += 2;
            if (t) {
                u16 d = PC + (signed char)rd(p1);
                T += 1 + ((d ^ PC) >> 8 ? 1 : 0);
                PC = d;
            }
            continue;
        }
        switch (o) {
        case 0x20: {
            u16 r = PC + 2;
            a = w(p1);
            M[0x100 + S--] = r >> 8;
            M[0x100 + S--] = r;
            PC = a;
            T += 6;
            continue;
        }
        case 0x60: {
            u8 l = M[0x100 + ++S];
            u8 h = M[0x100 + ++S];
            PC = (l | h << 8) + 1;
            T += 6;
            continue;
        }
        case 0x4c:
            PC = w(p1);
            T += 3;
            continue;
        case 0x6c:
            PC = w(w(p1));
            T += 5;
            continue;
        case 0x48:
            M[0x100 + S--] = A;
            PC++;
            T += 3;
            continue;
        case 0x08:
            M[0x100 + S--] = P | 0x30;
            PC++;
            T += 3;
            continue;
        case 0x68:
            A = M[0x100 + ++S];
            N(A);
            PC++;
            T += 4;
            continue;
        case 0x28:
            P = M[0x100 + ++S];
            PC++;
            T += 4;
            continue;
        case 0x18:
            P &= ~1;
            goto one;
        case 0x38:
            P |= 1;
            goto one;
        case 0x58:
            P &= ~4;
            goto one;
        case 0x78:
            P |= 4;
            goto one;
        case 0xd8:
            P &= ~8;
            goto one;
        case 0xf8:
            P |= 8;
            goto one;
        case 0xb8:
            P &= ~0x40;
            goto one;
        case 0xea:
        case 0x1a:
        case 0x3a:
        case 0x5a:
        case 0x7a:
        case 0xda:
        case 0xfa:
            goto one;
        case 0x40: {
            P = M[0x100 + ++S] | 0x30;
            u8 l = M[0x100 + ++S];
            PC = l | M[0x100 + ++S] << 8;
            T += 6;
            continue;
        }
        case 0x88:
            Y--;
            N(Y);
            goto one;
        case 0xc8:
            Y++;
            N(Y);
            goto one;
        case 0xca:
            X--;
            N(X);
            goto one;
        case 0xe8:
            X++;
            N(X);
            goto one;
        case 0xaa:
            X = A;
            N(X);
            goto one;
        case 0xa8:
            Y = A;
            N(Y);
            goto one;
        case 0x8a:
            A = X;
            N(A);
            goto one;
        case 0x98:
            A = Y;
            N(A);
            goto one;
        case 0xba:
            X = S;
            N(X);
            goto one;
        case 0x9a:
            S = X;
            goto one;
        case 0: /* BRK: show the state and stop */
            for (int i = 0x1100; i < 0x1140; i++)
                fprintf(stderr, "%02x ", LCH[i]);
            fprintf(stderr, " lr%d D000: %02x %02x\nBRK %04x T%.2f\n", lr, LC[0][0], LC[1][0], PC,
                    T / 1020484.0);
            screen();
            return 1;
        one:
            PC++;
            T += 2;
            continue;
        }
        if (o == 0x2c && 0) {
        }
        int len = 2;
        u8 z = rd(p1);
        if (cc == 1) {
            switch (mo) {
            case 0:
                a = zw(z + X);
                cy = 6;
                break;
            case 1:
                a = z;
                cy = 3;
                break;
            case 2:
                a = p1;
                cy = 2;
                break;
            case 3:
                a = w(p1);
                cy = 4;
                len = 3;
                break;
            case 4:
                a = zw(z) + Y;
                cy = 5;
                pg = (a ^ zw(z)) >> 8;
                break;
            case 5:
                a = (u8)(z + X);
                cy = 4;
                break;
            case 6:
                a = w(p1) + Y;
                cy = 4;
                pg = (a ^ w(p1)) >> 8;
                len = 3;
                break;
            case 7:
                a = w(p1) + X;
                cy = 4;
                pg = (a ^ w(p1)) >> 8;
                len = 3;
            }
            PC += len;
            if (op == 4) {
                if (mo == 4 || mo >= 6)
                    cy++;
                T += cy;
                wr(a, A);
                continue;
            }
            T += cy + (pg ? 1 : 0);
            u8 q = rd(a);
            switch (op) {
            case 0:
                A |= q;
                N(A);
                break;
            case 1:
                A &= q;
                N(A);
                break;
            case 2:
                A ^= q;
                N(A);
                break;
            case 3:
                adc(q);
                break;
            case 5:
                A = q;
                N(A);
                break;
            case 6:
                cmp(A, q);
                break;
            case 7:
                sbc(q);
            }
            continue;
        }
        int useY = (o == 0x96 || o == 0xb6 || o == 0xbe);
        switch (mo) {
        case 0:
            a = p1;
            cy = 2;
            break;
        case 1:
            a = z;
            cy = 3;
            break;
        case 2:
            if (cc != 2 || op > 3) {
                fprintf(stderr, "op %02x %04x\n", o, PC);
                return 1;
            }
            len = 1;
            break;
        case 3:
            a = w(p1);
            cy = 4;
            len = 3;
            break;
        case 5:
            a = (u8)(z + (useY ? Y : X));
            cy = 4;
            break;
        case 7: {
            u8 i = useY ? Y : X;
            a = w(p1) + i;
            pg = (a ^ w(p1)) >> 8;
            cy = 4;
            len = 3;
        } break;
        default:
            fprintf(stderr, "op? %02x %04x\n", o, PC);
            return 1;
        }
        PC += len;
        if (cc == 2 && (op < 4 || op > 5)) {
            u8 q = mo == 2 ? A : rd(a);
            int C = P & 1;
            switch (op) {
            case 0:
                P = (P & ~1) | q >> 7;
                q <<= 1;
                break;
            case 1:
                P = (P & ~1) | q >> 7;
                q = q << 1 | C;
                break;
            case 2:
                P = (P & ~1) | (q & 1);
                q >>= 1;
                break;
            case 3:
                P = (P & ~1) | (q & 1);
                q = q >> 1 | C << 7;
                break;
            case 6:
                q--;
                break;
            case 7:
                q++;
            }
            N(q);
            if (mo == 2) {
                A = q;
                T += 2;
            } else {
                T += cy + 2 + (mo == 7);
                wr(a, q);
            }
            continue;
        }
        if (op == 4) {
            T += cy;
            wr(a, cc == 2 ? X : Y);
            continue;
        }
        T += cy + (pg ? 1 : 0);
        u8 q = rd(a);
        if (cc == 2) {
            X = q;
            N(X);
            continue;
        }
        switch (op) {
        case 1:
            P = (P & 0x3d) | (q & 0xc0) | ((A & q) ? 0 : 2);
            break;
        case 5:
            Y = q;
            N(Y);
            break;
        case 6:
            cmp(Y, q);
            break;
        case 7:
            cmp(X, q);
            break;
        default:
            fprintf(stderr, "op! %02x %04x\n", o, PC);
            return 1;
        }
    }
    {
        FILE *q = fopen("mem.bin", "wb");
        fwrite(M, 1, 65536, q);
        fwrite(AX, 1, 65536, q);
        fwrite(video, 1, 16, q);
        fclose(q);
    }
    if (0)
    end:;
        if (L)
            fclose(L);
    printf("blocks %ld ", blocks);
    printf("motor %d steps %ld half track %d reads %ld zp26 %02x%02x 3d %02x 40 %02x 41 %02x X %02x; N0 "
           "%d: ",
           on, steps, hs, dreads, M[0x27], M[0x26], M[0x3d], M[0x40], M[0x41], X, NL[0]);
    for (int i = 36; i < 64; i++)
        printf("%02x ", NB[0][i]);
    puts("");
    printf("Time %.2f s PC %04x\n", T / 1020484.0, PC);
    screen();
    for (int d = 0; d < 2; d++)
        if (wrd >> d & 1) {
            FILE *q = fopen(v[2 + d], "wb");
            fwrite(D[d], 512, DN[d], q);
            fclose(q);
        }
    return 0;
}
