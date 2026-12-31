"""Black-box tests. Usage: test.py COMMAND...   Same tests for the Blood and the Python version."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
CMD = [os.path.abspath(c) if os.path.exists(c) else c for c in sys.argv[1:]]
class Box:
    def __init__(s): s.d = Path(tempfile.mkdtemp(prefix="news-test-")); s.n = s.d / "notes"; s.n.mkdir(); s.b = s.d / "mark"
    def put(s, name, text="# T\n"): p = s.n / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text if isinstance(text, bytes) else text.encode()); return p
    def run(s, *a, code=0, folder=None):
        p = subprocess.run([*CMD, str(folder or s.n), str(s.b), *a], capture_output=True, timeout=60)
        s.err = p.stderr.decode("utf-8", "replace"); assert p.returncode == code, (p.returncode, s.err[-300:], p.stdout[-200:]); return p.stdout.decode()
tests = []
def test(f): tests.append(f); return f
@test
def first_look_then_quiet():
    x = Box(); x.put("a.md"); x.put("sub/b.TXT"); x.put("c.pdf")
    assert x.run() == "First look: 2 notes. From now on I'll show what changes.\n"
    assert x.run() == "Nothing new in 2 notes.\n"
@test
def new_changed_gone():
    x = Box(); x.put("a.md", "# Apple\n"); x.put("b.md", "# Bee\n"); x.put("c.md", "# Sea\n"); x.run()
    x.put("a.md", "# Apple 2\n"); (x.n / "b.md").unlink(); x.put("z/d.md", "Status: current\nSupersedes: old/one.md\n\n# Dee\n")
    assert x.run() == ("1 new, 1 changed, 0 moved, 1 gone since last time.\n"
        "NEW      z/d.md | Dee | Status: current | Supersedes: old/one.md\nCHANGED  a.md | Apple 2\nGONE     b.md\n")
    assert x.run() == "Nothing new in 3 notes.\n"
@test
def peek_leaves_the_bookmark():
    x = Box(); x.put("a.md"); x.run(); before = x.b.read_bytes(); x.put("b.md", "# B\n")
    assert "NEW      b.md | B\n" in x.run("--peek") and x.b.read_bytes() == before
    assert "b.md" in x.run() and x.run() == "Nothing new in 2 notes.\n"
    y = Box(); y.put("a.md"); assert y.run("--peek") == "First look: 1 note. Nothing saved, because of --peek.\n" and not y.b.exists()
@test
def touching_or_copying_is_not_a_change():
    x = Box(); p = x.put("a.md"); x.run(); os.utime(p, (1, 1)); assert x.run() == "Nothing new in 1 note.\n"
@test
def moves():
    x = Box(); x.put("in/i.md", "# Idea\n"); x.put("k.md", "# Keep\n"); x.run(); (x.n / "ideas").mkdir(); (x.n / "in/i.md").rename(x.n / "ideas/i.md")
    assert x.run() == "0 new, 0 changed, 1 moved, 0 gone since last time.\nMOVED    in/i.md -> ideas/i.md | Idea\n"
    y = Box(); y.put("a.md", ""); y.put("b.md", ""); y.run(); (y.n / "a.md").unlink(); y.put("c.md", "")  # twins pair up in order
    assert "MOVED    a.md -> c.md\n" in y.run()
@test
def titles():
    x = Box(); x.run()
    x.put("1.md", "---\ntitle: \"My Title\"\n---\n# Other\n"); x.put("2.md", "\n\nplain first line " + "x" * 200 + "\n"); x.put("3.md", "Date: 2027-01-01\n## Two hashes\n")
    x.put("4.md", b"\xff\xfe# odd\n"); x.put("5.md", "# red \x1b[31m\x07alert\n"); x.put("6.md", "# caf\u00e9 \u2028 x\r\nmore\r\n"); x.put("7.md", "\u00e9" * 300); x.put("8.md", "# H\nStatus: \u2028\n")
    got = {l.split()[1]: l.split(" | ", 1)[1:] for l in x.run().splitlines()[1:]}
    assert got["1.md"] == ["My Title"] and got["2.md"][0] == ("plain first line " + "x" * 200)[:80] and got["3.md"] == ["Two hashes"], got
    assert "\x1b" not in got["5.md"][0] and "\x07" not in got["5.md"][0] and got["7.md"] == ["\u00e9" * 80] and got["8.md"] == ["H"], got
@test
def skipping():
    x = Box(); x.put("a.md"); x.put(".git/x.md"); x.put("node_modules/p/README.md"); x.put("old/z.md"); x.put("sub/old/y.md")
    os.symlink(x.d, x.n / "loop"); os.symlink(x.put("real.md"), x.n / "link.md")
    assert x.run("--skip", "old", "--peek").startswith("First look: 2 notes") and x.run().startswith("First look: 4 notes")
@test
def bookmark_is_never_someone_elses_file():
    x = Box(); x.put("a.md"); x.b.write_text("my shopping list\n"); x.run(code=1); assert x.b.read_text() == "my shopping list\n" and "bookmark" in x.err
    x.b.write_text(""); x.run(code=1); assert x.b.read_text() == ""
    x.b = x.n / "a.md"; x.run(code=1); assert (x.n / "a.md").read_text() == "# T\n"
@test
def damaged_bookmark_is_refused():
    x = Box(); x.put("a.md"); x.put("b.md"); x.run(); good = x.b.read_text()
    for bad in (good[:-10], good.replace("a.md", "a.md\nxyz"), good + "zz a.md\n"): x.b.write_text(bad); x.run(code=1); assert x.b.read_text() == bad
@test
def missing_folder_changes_nothing():
    x = Box(); x.put("a.md"); x.run(); before = x.b.read_bytes(); x.run(code=1, folder=x.d / "nope"); assert x.b.read_bytes() == before
    x.run(code=1, folder=x.n / "a.md")
@test
def unreadable_is_not_gone():
    x = Box(); x.put("a.md"); p = x.put("b.md"); x.put("deep/c.md"); x.run(); p.chmod(0); (x.n / "deep").chmod(0)
    try:
        assert x.run() == "Nothing new in 1 note.\n2 could not be read: b.md, deep\n"
        p.chmod(0o600); (x.n / "deep").chmod(0o700); assert x.run() == "Nothing new in 3 notes.\n"
    finally: (x.n / "deep").chmod(0o700)
@test
def funny_names():
    x = Box(); x.run(); x.put("new\nline %41.md", "# N\n"); x.put("sp ace \u00e9.md", "# S\n"); x.put("back\\slash.md", "# B\n")
    out = x.run(); assert "NEW      new line %41.md | N\n" in out and "NEW      sp ace \u00e9.md | S\n" in out, out
    assert x.run() == "Nothing new in 3 notes.\n"
@test
def a_name_that_is_not_text_is_reported():
    x = Box(); x.put("a.md"); open(os.fsencode(x.n) + b"/\xff\xfe.md", "w").close(); assert "1 could not be read" in x.run()
@test
def max_lines():
    x = Box(); x.run(); [x.put(f"n{i:03}.md", f"# {i}\n") for i in range(120)]
    out = x.run("--peek").splitlines(); assert out[0].startswith("120 new") and len(out) == 52 and out[-1] == "... and 70 more", out[-1]
    assert len(x.run("--max", "3").splitlines()) == 5
@test
def bad_options():
    x = Box()
    for a in (["--max"], ["--max", "x"], ["--skip"], ["--what"], ["extra"]): x.run(*a, code=2)
    p = subprocess.run([*CMD, "--help"], capture_output=True); assert p.returncode == 0 and b"news" in p.stdout; assert subprocess.run(CMD, capture_output=True).returncode == 2
@test
def nothing_else_is_written():
    x = Box(); x.put("a.md"); x.run(); x.put("b.md"); x.run()
    assert sorted(os.listdir(x.d)) == ["mark", "notes"] and sorted(os.listdir(x.n)) == ["a.md", "b.md"]
bad = 0
for t in tests:
    try: t(); print("ok  ", t.__name__)
    except Exception as e: bad += 1; print("FAIL", t.__name__, type(e).__name__, str(e)[:400])
for d in Path(tempfile.gettempdir()).glob("news-test-*"): shutil.rmtree(d, ignore_errors=True)
print(f"{len(tests) - bad} of {len(tests)} passed"); sys.exit(bool(bad))
