"""Black-box tests. Usage: test.py COMMAND...   Same tests for the Blood and the Python version."""
import hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path
CMD = [os.path.abspath(c) if os.path.exists(c) else c for c in sys.argv[1:]]
class Box:
    def __init__(s): s.d = Path(tempfile.mkdtemp(prefix="nb-test-")); s.n = s.d / "notes"; s.n.mkdir(); s.i = s.n / "INDEX-NUMBERED.md"
    def put(s, name, text="# T\n", at=1_800_000_000):
        p = s.n / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text if isinstance(text, bytes) else text.encode()); os.utime(p, (at, at)); return p
    def run(s, *a, code=0, folder=None):
        p = subprocess.run([*CMD, str(folder or s.n), *a], capture_output=True, timeout=60); s.err = p.stderr.decode("utf-8", "replace")
        assert p.returncode == code, (p.returncode, s.err[-300:], p.stdout[-200:]); return p.stdout.decode()
    def rows(s): return s.i.read_text().split("\n")[6:-1]
def h(t): return hashlib.sha256(t.encode()).hexdigest()[:12]
tests = []
def test(f): tests.append(f); return f
def garden():
    x = Box(); x.put("plan-2026-03-01.md", "Status: superseded\n# Backyard idea\n"); x.put("plots.md", "Date: 2026-05-01\nStatus: superseded\nSupersedes: plan-2026-03-01.md\n# Plot map\n")
    x.put("beds.md", "Date: 2026-06-01\nStatus: current\nSupersedes: plots.md\n# Raised beds\n"); x.put("misc/shop.txt", "Garden shop list\n"); x.run("rebuild"); return x
@test
def index_looks_right():
    x = Box(); a = "Date: 2026-12-31\nStatus: current\nSupersedes: b.md\n# New\n"; x.put("a.md", a); x.put("b.md", "# Old\n12 Jan 2026 and 2026-01-12\n"); x.put("sub/c-20270105.TXT", "hello\n"); x.put("d.md", ""); x.put("e.md", "# E\nMarch 3, 2027\n"); x.put("f.pdf")
    assert x.run("rebuild") == "5 notes, 1 without a date.\n"
    assert x.i.read_text().startswith("# Numbered Index\n\n") and "\nTotal: 5 records\n\n" in x.i.read_text()
    assert x.rows()[0] == f"0001 | 2026-01-12 | content | b.md | Old | {h('# Old' + chr(10) + '12 Jan 2026 and 2026-01-12' + chr(10))}", x.rows()
    assert x.rows()[1] == f"0002 | 2026-12-31 | header | a.md | New | {h(a)} | Status: current | Supersedes: b.md"
    assert [r.split(" | ")[1:4] for r in x.rows()[2:]] == [["2027-01-05", "path", "sub/c-20270105.TXT"], ["2027-03-03", "content-month", "e.md"], ["UNDATED", "undated", "d.md"]]
@test
def rebuild_replaces_only_an_index():
    x = Box(); x.put("a.md"); x.run("rebuild"); one = x.i.read_text(); x.run("rebuild"); assert x.i.read_text() == one   # the index doesn't index itself
    mine = x.put("list.md", "my list\n"); x.run("--index", str(mine), "rebuild", code=1); assert mine.read_text() == "my list\n"
    out = x.d / "elsewhere.md"; x.run("--index", str(out), "rebuild"); assert out.exists() and sorted(os.listdir(x.d)) == ["elsewhere.md", "notes"]
    inside = x.n / "my-index.md"; x.run("--index", str(inside), "rebuild"); n = inside.read_text(); x.run("--index", str(inside), "rebuild"); assert inside.read_text() == n and "my-index" not in n
@test
def same_day_order_follows_supersedes():
    x = Box(); x.put("z.md", "Date: 2026-12-01\n# Z\n", 5); x.put("a.md", "Date: 2026-12-01\nSupersedes: z.md\n# A\n", 5); x.put("early.md", "Date: 2026-12-01\n# E\n", 1); x.run("rebuild")
    assert [r.split(" | ")[3] for r in x.rows()] == ["early.md", "z.md", "a.md"]
    y = Box(); y.put("a.md", "Date: 2026-12-01\nSupersedes: b.md\n"); y.put("b.md", "Date: 2026-12-01\nSupersedes: a.md\n"); y.run("rebuild", code=1); assert "circle" in y.err and not y.i.exists()
@test
def empty_folder():
    x = Box(); assert x.run("rebuild") == "0 notes, 0 without a date.\n" and x.run("search", "x") == "" and x.run("check") == "0 notes checked, 0 changed or missing.\n"
@test
def search_finds_the_current_one():
    x = garden(); out = x.run("search", "backyard").splitlines()
    assert ["beds.md", "plan-2026-03-01.md", "plots.md"] == [l.split(" | ")[3] for l in out], out
    assert out[0].endswith("| Linked via: plots.md") and out[2].endswith("| Linked via: plan-2026-03-01.md") and "Linked" not in out[1]
    assert x.run("search", "GARDEN", "Shop").count("\n") == 1 and x.run("search", "plan 2026") != "" and x.run("search", "nothing-like-it") == "" and x.run("search", " ") == ""
    x.run("search", code=2)
@test
def search_ranks():
    x = Box(); x.put("cat/dog.md", "Date: 2026-01-01\n# Fish\n"); x.put("b.md", "Date: 2026-01-02\n# Dog food\n"); x.put("c.md", "Date: 2026-01-03\n# Food for a dog\n"); x.put("d.md", "Date: 2026-01-01\nStatus: historical\n# Dog food\n"); x.run("rebuild")
    assert [l.split(" | ")[3] for l in x.run("search", "dog").splitlines()] == ["c.md", "b.md", "cat/dog.md", "d.md"]
    assert [l.split(" | ")[3] for l in x.run("search", "dog", "food").splitlines()] == ["b.md", "c.md", "d.md"]
@test
def show():
    x = garden(); rows = x.rows(); out = x.run("show", "2")
    assert out == rows[1] + "\nSupersedes -> " + rows[0] + "\nSuperseded by -> " + rows[2] + "\n\n--- plots.md ---\n" + (x.n / "plots.md").read_text(), out
    assert x.run("show", "0002") == out == x.run("show", rows[1].split(" | ")[5]); x.run("show", "99", code=2); x.run("show", code=2); x.run("show", "zzz", code=2)
    (x.n / "plots.md").write_text("changed"); out = x.run("show", "2", code=1); assert "changed" not in out.split("\n", 3)[-1] and "changed" in x.err
@test
def show_is_byte_for_byte_and_twins_need_a_number():
    x = Box(); x.put("a.md", b"\xff\x00 raw\r\n"); x.put("b.md", b"\xff\x00 raw\r\n"); x.run("rebuild")
    p = subprocess.run([*CMD, str(x.n), "show", "1"], capture_output=True); assert p.stdout.endswith(b"---\n\xff\x00 raw\r\n")
    out = x.run("show", x.rows()[0].split(" | ")[5], code=2); assert out.count("\n") == 2
@test
def chains():
    x = Box(); x.put("a.md", "Date: 2026-01-01\nSupersedes: c.md\n"); x.put("b.md", "Date: 2026-01-02\nSupersedes: a.md; gone.md\n"); x.put("c.md", "Date: 2026-01-03\nSupersedes: b.md\n"); x.run("rebuild"); out = x.run("show", "2")
    assert "Not in the index: gone.md\n" in out and "Goes in a circle: b.md\n" in out, out
@test
def check():
    x = garden(); assert x.run("check") == "4 notes checked, 0 changed or missing.\n"
    (x.n / "beds.md").write_text("new"); (x.n / "misc/shop.txt").unlink(); out = x.run("check", code=1)
    assert "| beds.md | changed\n" in out and "| misc/shop.txt | missing\n" in out and out.endswith("4 notes checked, 2 changed or missing.\n"), out
@test
def broken_index_is_refused():
    x = garden(); good = x.i.read_text()
    for bad in (good[:-20], good.replace("Total: 4", "Total: 5"), good.replace("0002 |", "0003 |"), good.replace("plots.md |", "../plots.md |"), good.replace("beds.md", "/etc/x.md", 1), "hello\n", ""):
        x.i.write_text(bad); x.run("search", "x", code=2)
    x.i.unlink(); x.run("search", "x", code=1); assert "rebuild" in x.err
@test
def escapes_are_blocked():
    x = Box(); (x.d / "secret.md").write_text("secret\n"); x.put("a.md"); os.symlink(x.d / "secret.md", x.n / "link.md"); os.symlink(x.d, x.n / "up"); x.run("rebuild"); assert len(x.rows()) == 1
    (x.n / "a.md").unlink(); os.symlink(x.d / "secret.md", x.n / "a.md"); out = x.run("show", "1", code=1); assert "secret\n" not in out
@test
def skipping_and_awkward_names():
    x = Box(); x.put("a.md"); x.put(".git/b.md"); x.put("node_modules/c.md"); x.put("old/d.md"); x.put("s/old/e.md"); x.put("s/f.md")
    assert x.run("--skip", "old", "rebuild").startswith("2 notes"); assert x.run("--skip", "s/old", "rebuild").startswith("3 notes")
    x.put("we | ird.md"); x.put("new\nline.md"); out = x.run("rebuild"); assert out == "4 notes, 4 without a date.\n2 left out, because their names have | or a line break in them.\n", out
    x.run("search", "a")
@test
def titles_with_bars():
    x = Box(); x.put("a.md", "# One | two | 0123456789ab | three\n"); x.run("rebuild"); assert "One | two" in x.run("search", "three") and x.run("check").startswith("1 note checked, 0")
@test
def bad_use():
    x = Box()
    for a in ([], ["what"], ["rebuild", "extra"], ["--index"], ["--nope", "rebuild"], ["check", "x"]): x.run(*a, code=2)
    x.run("rebuild", code=1, folder=x.d / "nope"); assert subprocess.run([*CMD, "--help"], capture_output=True).returncode == 0
bad = 0
for t in tests:
    try: t(); print("ok  ", t.__name__)
    except Exception as e: bad += 1; print("FAIL", t.__name__, type(e).__name__, str(e)[:500])
for d in Path(tempfile.gettempdir()).glob("nb-test-*"): shutil.rmtree(d, ignore_errors=True)
print(f"{len(tests) - bad} of {len(tests)} passed"); sys.exit(bool(bad))
