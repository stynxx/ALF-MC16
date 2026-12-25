# (2026) VMM - Vintage Micro Music
"""Read files from ProDOS disk images (.po). ALF songs are files of type INT ($FA), see
Document 1 ("1 ALF Music File Format.pdf"), section 1.
"""
def block(d, n):
    return d[n * 512 : (n + 1) * 512]


def data(d, st, key, eof):
    if st == 1:
        return block(d, key)[:eof]

    def index(k):
        b = block(d, k)
        return [b[i] | b[256 + i] << 8 for i in range(256)]

    if st == 2:
        blocks = index(key)
    else:
        blocks = [x for m in index(key)[:128] for x in (index(m) if m else [0] * 256)]
    n = (eof + 511) // 512
    return b"".join(block(d, x) if x else bytes(512) for x in blocks[:n])[:eof]


def files(d, key=2, path=""):
    n = key
    first = True
    while n:
        b = block(d, n)
        for i in range(13):
            e = b[4 + 39 * i : 43 + 39 * i]
            st = e[0] >> 4
            if first and i == 0:
                continue
            if st == 0:
                continue
            name = e[1 : 1 + (e[0] & 15)].decode("ascii", "replace")
            typ = e[16]
            kp = e[17] | e[18] << 8
            eof = e[21] | e[22] << 8 | e[23] << 16
            aux = e[31] | e[32] << 8
            if st == 13:
                yield from files(d, kp, path + name + "/")
            else:
                yield path + name, typ, aux, st, (data(d, st, kp, eof) if st < 4 else b"")
        first = False
        n = b[2] | b[3] << 8
