"""Makes up notes folders and checks both notebooks write the same index and answer the same. compare_notebook.py HOW_MANY SEED"""
import os, random, shutil, subprocess, sys, tempfile
from pathlib import Path
n, seed = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed); top = Path(tempfile.mkdtemp(prefix="nb-cmp-"))
W = "garden Plan tall-tree km/h caf\u00e9 \u0130stanbul STRASSE stra\u00dfe \u039f\u03a3 a_b 2027 | x \u1e9e \ufb01sh \U0001f986 #".split()
def day(): return R.choice(["2026-12-31", "2027-01-02", "20270102", "2027_1_2", "2027-02-3\u0661", "1999-01-01", "2099-12-31", "2027-13-01", "3 Jan 2027", "Jan 3, 2027", "Sept  9 2027", "May\n5 2026"])
names = [f"{d}{f}" for d in ("", "a/", "a/b/", "old/", "x y/") for f in ("one.md", "two-2027-01-05.md", "three.TXT", "four.txt", "tall_tree.md", "\u00e9.md", "a.b.md", "p|q.md", "l\nm.md")]
def line():
    return R.choice([lambda: "Date: " + day(), lambda: "# Date:" + day(), lambda: "Status: " + R.choice(["current", "superseded ", "historical", "odd"]), lambda: "Supersedes: " + "; ".join(R.choice(names) for _ in range(R.randrange(1, 4))),
        lambda: "# " + " ".join(R.choice(W) for _ in range(4)), lambda: "title: \"" + R.choice(W) + "\"", lambda: "---", lambda: "", lambda: " ".join(R.choice(W) for _ in range(30)), day, lambda: "x | y | 0123456789ab | Status: current"])()
def go(k, args, i):
    p = subprocess.run([*k, *args], capture_output=True); return p.returncode, p.stdout.replace(b"index-%d" % i, b""), p.stderr
cmds = (["python3", "notebook.py"], ["./notebook"])
try:
    for k in range(n):
        root = top / str(k); root.mkdir(); ix = [top / f"index-{i}" for i in (0, 1)]
        for f in R.sample(names, R.randrange(len(names))):
            p = root / f; p.parent.mkdir(parents=True, exist_ok=True); b = R.choice(["\n", "\n", "\r\n", "\r"]).join(line() for _ in range(R.randrange(22))).encode()
            if R.random() < .1: b = b[:7] + bytes(R.randrange(256) for _ in range(6)) + b[7:]
            p.write_bytes(b); t = R.choice([1, 5, 5.25, 1.8e9]); os.utime(p, (t, t))
        def both(*a):
            got = [go(c, [str(root), "--index", str(ix[i]), *a], i) for i, c in enumerate(cmds)]
            if got[0] != got[1]: print("DIFFERENT", k, a); print(*got, sep="\n"); shutil.copy(ix[0], "notebook-difference.md") if ix[0].exists() else 0; sys.exit(1)
        def same():
            s = [x.read_bytes() if x.exists() else None for x in ix]
            if s[0] != s[1]:
                a, b = ([l for l in x.split(b"\n")] for x in s); d = [(p, q) for p, q in zip(a, b) if p != q][:2]; print("DIFFERENT INDEX", k, *d, sep="\n"); sys.exit(1)
        for x in ix: x.unlink(missing_ok=True)
        both(*R.choice(([], ["--skip", "old"], ["--skip", "a/b"])), "rebuild"); same()
        if not ix[0].exists(): continue
        for _ in range(3): both("search", *(R.choice(W + ["one", "tree", "TALL", "two", "jan"]) for _ in range(R.randrange(1, 3))))
        for _ in range(3): both("show", str(R.randrange(1, 12)))
        both("check")
        for p in list(root.rglob("*.md"))[:2]: p.write_text("different")
        both("check"); both("show", "1")
        t = bytearray(ix[0].read_bytes())
        for _ in range(R.randrange(1, 3)): t[R.randrange(len(t))] = R.randrange(256)
        for x in ix: x.write_bytes(t)
        both("search", "a"); both("check"); both("rebuild"); same()
    print("same every time:", n, "folders,", n * 13, "commands")
finally: shutil.rmtree(top)
