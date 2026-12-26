# Fastest RLE decoder: stdin 'a3b2c1' -> stdout 'aaabbc'
# (mirrored to /output/entry.txt when writable). Shape is
# detected via C-speed strided slices, then dispatched to
# the fastest measured path per shape; see README. Code is
# kept compact because compile time counts as CPU.
import sys


def manual(d):
    p, i, L = [], 0, len(d)
    a = p.append
    while i < L:
        c, n = d[i], 0
        i += 1
        while i < L and 48 <= d[i] <= 57:
            n = n * 10 + d[i] - 48
            i += 1
        a(bytes([c]) * n)
    return p


def decode(d):
    L = len(d)
    if L < 512:
        return manual(d), None
    try:
        if L % 2 == 0:
            g = d[1::2]
            if g.isdigit() and d[0::2].isalpha():
                if g[:32] == b"1" * 32 and g.count(49) == L // 2:
                    return None, d[0::2]
                t = {c | (48 + x) << 8: bytes([c]) * x
                     for c in range(97, 123) for x in range(10)}
                return list(map(t.__getitem__,
                                memoryview(d).cast("H"))), None
        if L % 3 == 0 and d[0::3].isalpha() and d[1::3].isdigit() \
                and d[2::3].isdigit():
            t = {(c, 48 + x, 48 + y): bytes([c]) * (x * 10 + y)
                 for c in range(97, 123)
                 for x in range(10) for y in range(10)}
            return list(map(t.__getitem__,
                            zip(d[0::3], d[1::3], d[2::3]))), None
        if L % 4 == 0 and d[0::4].isalpha() and d[1::4].isdigit() \
                and d[2::4].isdigit() and d[3::4].isdigit():
            if L > 600000:
                get = {c | (48 + x) << 8 | (48 + y) << 16
                       | (48 + z) << 24: bytes([c]) * (x * 100 + y * 10 + z)
                       for c in range(97, 123) for x in range(10)
                       for y in range(10) for z in range(10)}.__getitem__
            else:
                class QuadCache(dict):
                    def __missing__(s, k):
                        v = bytes([k & 255]) * (
                            (k >> 8 & 255) * 100 + (k >> 16 & 255) * 10
                            + (k >> 24 & 255) - 5328)
                        s[k] = v
                        return v
                get = QuadCache().__getitem__
            return list(map(get, memoryview(d).cast("I"))), None
    except KeyError:
        pass
    if L > 60000:
        import re

        class PairCache(dict):
            def __missing__(s, k):
                v = k[:1] * int(k[1:])
                s[k] = v
                return v
        return list(map(PairCache().__getitem__,
                        re.findall(rb"[A-Za-z]\d+", d))), None
    return manual(d), None


def write(buf, p, o):
    if o is not None:
        buf.write(o)
    elif len(p) > 8192:
        buf.write(b"".join(p))
    else:
        buf.writelines(p)


def main():
    d = sys.stdin.buffer.read().strip()
    if d and not d.isalnum():
        d = b"".join(d.split())
    p, o = decode(d)
    write(sys.stdout.buffer, p, o)
    try:
        with open("/output/entry.txt", "wb") as f:
            write(f, p, o)
    except OSError:
        pass


if __name__ == "__main__":
    main()
