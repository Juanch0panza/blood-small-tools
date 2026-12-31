"""Feeds the same made-up input to two versions of squeeze and stops at the first difference. compare_squeeze.py HOW_MANY SEED"""
import random, subprocess, sys
n, seed = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed)
bits = [b"error", b"Fail", b"warning: x", b"step 12 of 90", b"step 7", b"\x1b[3", b"\x1b[1;31m", b"\x1b]0;t\x07", b"\x1b]8;;u\x1b\\", b"\x1b(B", b"\x1b", b"\x1b\x1b[K", b"\r", b"\r\r", b"\t", b"\x00", b"\x7f", b"", b" ", "\u00e9".encode() * 1100, "\U0001f986".encode() * 520, b"z" * 1999, b"\xff\xfe", b"9" * 30, b"0a1", b"timed OUT", b"not found", b"kille", b"\xe2\x82"]
def line():
    if R.random() < .35: return b"copy %d/%d" % (R.randrange(999), R.randrange(9))
    return b"".join(R.choice(bits) if R.random() < .9 else bytes([R.randrange(256)]) for _ in range(R.randrange(5)))
for k in range(n):
    out = []
    while len(out) < R.choice((3, 30, 200, 900)):
        l = line(); out += [l] * R.choice((1, 1, 1, 2, 3, 4, 5, 9))
        if R.random() < .02: out += [b"tick %d" % i for i in range(R.randrange(60))]
    data = (b"\r\n" if R.random() < .2 else b"\n").join(out) + R.choice((b"", b"\n"))
    a = ["--max", str(R.choice((10, 11, 13, 50, 200)))] if R.random() < .7 else []
    x, y = (subprocess.run([*c, *a], input=data, capture_output=True) for c in (["python3", "squeeze.py"], ["./squeeze"]))
    if (x.stdout, x.returncode) != (y.stdout, y.returncode):
        open("squeeze-difference.log", "wb").write(data); print("DIFFERENT at", k, a, len(data), y.returncode, y.stderr[-200:])
        for i, (p, q) in enumerate(zip(x.stdout.split(b"\n"), y.stdout.split(b"\n"))):
            if p != q: print(i, p[:200], q[:200]); break
        sys.exit(1)
print("same every time:", n, "made-up logs")
