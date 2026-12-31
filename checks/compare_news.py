"""Makes up notes folders, changes them at random, and checks both versions say and save exactly the same. compare_news.py HOW_MANY SEED"""
import os, random, shutil, subprocess, sys, tempfile
from pathlib import Path
n, seed = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed); top = Path(tempfile.mkdtemp(prefix="news-cmp-"))
bits = ["# Title", "#", "##  Two ", "title: \"Q\"", "title:\"\"", "---", "", " ", "Status: current", "# Status: old", "Status:", "Supersedes: a/b.md; c.md", "Date: 2027-01-02", "\t x \r", "caf\u00e9 \U0001f986", "\u202eevil", "\x85 \x1b[31m", "z" * 5000, "\u00e9" * 90, "#title: x", "Status: \u2028"]
def body():
    b = "\n".join(R.choice(bits) for _ in range(R.randrange(20))).encode()
    if R.random() < .2: b = b[:R.randrange(len(b) + 1)] + bytes(R.randrange(256) for _ in range(5)) + b[-9:]
    return b
names = ["a.md", "b.MD", "c.txt", "d.Txt", "e.md.bak", "f", ".md", ".hid.md", "% 25%0A.md", "g\n.md", "\u00e9.md", "\U0001f986.md", "\uffee.md", "x\r.txt", "tab\t.md", "-dash.md"]
dirs = ["", "p", "p/q", "old", ".git", "p.q", "p q", "z/z/z"]
def change(root):
    for _ in range(R.randrange(8)):
        f = root / R.choice(dirs) / R.choice(names)
        r = R.random()
        if r < .6: f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(body())
        elif f.exists() and r < .8: f.unlink()
        elif f.exists(): g = root / R.choice(dirs) / R.choice(names); g.parent.mkdir(parents=True, exist_ok=True); f.rename(g)
try:
    for k in range(n):
        root = top / str(k); root.mkdir(); m = [top / f"m{k}-0", top / f"m{k}-1"]
        for step in range(4):
            change(root); a = R.choice(([], ["--peek"], ["--max", "2"], ["--skip", "old"], []))
            r = [subprocess.run([*c, str(root), str(m[i]), *a], capture_output=True) for i, c in enumerate((["python3", "news.py"], ["./news"]))]
            s = [x.read_bytes() if x.exists() else None for x in m]
            if r[0].stdout != r[1].stdout or r[0].returncode != r[1].returncode or s[0] != s[1]:
                print("DIFFERENT", k, step, a); print(r[0].stdout.decode(), r[0].stderr.decode()[-300:], "-----", r[1].stdout.decode(), r[1].stderr.decode()[-300:], s[0] == s[1], sep="\n"); sys.exit(1)
    print("same every time:", n, "folders,", n * 4, "looks")
finally: shutil.rmtree(top)
