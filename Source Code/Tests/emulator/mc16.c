/* (2026) VMM - Vintage Micro Music */
/* Model of one ALF MC16: write log -> audio (32-bit float, mono, 204,097 values per second).
 *
 *   mc16 LOGFILE OUTPUT SLOT END_CYCLE
 *
 * Models the 8253 (modes 0 and 3), the curve of the DAC-76, the sum of the three channels and the coupling
 * capacitor. It does NOT model the property of the 8253 described in Document 3, section 6.
 * Documentation: "3 Playing Samples on the MC16.pdf", sections 1 to 4
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
int main(int c, char **v) {
    FILE *f = fopen(v[1], "r"), *o = fopen(v[2], "wb");
    int base = atoi(v[3]) * 16;
    long long end = atoll(v[4]);
    double A[256];
    for (int i = 0; i < 256; i++)
        A[i] = (pow(2, i / 32) * (i % 32 + 33) - 33) / 8159;
    int V[3] = {0}, md[3] = {3, 3, 3}, ld[3] = {0}, lo[3], out[3] = {1, 1, 1};
    double div[3] = {0}, ph[3] = {0}, nd[3] = {0};
    double r = 1782000.0 / 1020484.0, acc = 0, hp = 0, hx = 0, k = exp(-2 * M_PI * 7.8 / (1020484.0 / 5));
    long long T = 0, t;
    int p, b, n = 0;
    int go = 1;
    while (go) {
        if (fscanf(f, "%lld %d %d", &t, &p, &b) != 3) {
            t = end;
            go = 0;
        }
        if (t > end)
            t = end;
        for (; T < t; T++) {
            double s = 0;
            for (int i = 0; i < 3; i++) {
                if (md[i] == 3 && div[i] > 0) {
                    ph[i] += r;
                    if (ph[i] >= div[i]) {
                        ph[i] -= div[i];
                        if (nd[i] > 0)
                            div[i] = nd[i];
                    }
                    out[i] = ph[i] < div[i] / 2;
                }
                s += (out[i] ? 1 : -1) * A[V[i]];
            }
            acc += s;
            if (++n == 5) {
                double x = acc / 15;
                hp = k * (hp + x - hx);
                hx = x;
                float w = hp;
                fwrite(&w, 4, 1, o);
                acc = 0;
                n = 0;
            }
        }
        if (!go)
            break;
        p -= base;
        if (p < 0 || p > 7)
            continue;
        if (p < 3)
            V[p] = b;
        else if (p >= 4 && p < 7) {
            int i = p - 4;
            if (!ld[i]) {
                lo[i] = b;
                ld[i] = 1;
            } else {
                ld[i] = 0;
                double d = lo[i] | b << 8;
                if (!d)
                    d = 65536;
                if (md[i] == 3) {
                    nd[i] = d;
                    if (div[i] == 0) {
                        div[i] = d;
                        ph[i] = 0;
                    }
                }
            }
        } else if (p == 7) {
            int i = b >> 6;
            if (i < 3) {
                md[i] = (b >> 1) & 7;
                ld[i] = 0;
                div[i] = nd[i] = 0;
                out[i] = md[i] != 0;
            }
        }
    }
    fclose(o);
}
