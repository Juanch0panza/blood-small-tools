"""Black-box tests. Usage: test.py COMMAND...   Same tests for the Blood and the Python version."""
import subprocess, sys
CMD = sys.argv[1:]
def run(data, *args, code=0):
    p = subprocess.run([*CMD, *args], input=data if isinstance(data, bytes) else data.encode(), capture_output=True, timeout=60)
    assert p.returncode == code, (p.returncode, p.stderr[-400:])
    return p.stdout.decode("utf-8", "surrogateescape")
def lines(n, f): return "".join(f(i) + "\n" for i in range(n))
WORDS = "ash bay cod dew elm fog gum hay ivy jet kin log mud net oak pea rye sea tin urn".split()
def plain(i): return "step " + WORDS[i % 20] + " " + WORDS[i // 20 % 20] + " " + WORDS[i // 400 % 20]
tests = []
def test(f): tests.append(f); return f

@test
def nothing_to_do_is_byte_for_byte():
    for s in ("", "\n", "one", "one\n", "a\n\nb\n", "tab\there\n", "caf\u00e9 \U0001f986\n", "7\n8\n9\n"): assert run(s) == s, s
    assert run(b"bad \xff\xfe bytes\n").encode("utf-8", "surrogateescape") == b"bad \xff\xfe bytes\n"
@test
def colors_and_cursor_codes_go():
    assert run("\x1b[31mred\x1b[0m\n") == "red\n[squeeze: 1 line in, 1 out]\n"
    assert run("\x1b]0;title\x07hi\x1b]8;;http://x\x1b\\link\x1b(B\n").splitlines()[0].startswith("hilink")
    assert run("a\x1b[").splitlines()[0] == "a"          # cut off in the middle
    assert run("bell\x07 back\x08space\x00\n").splitlines()[0] == "bell backspace"
@test
def progress_bars_keep_the_last_state():
    assert run("10%\r50%\r100% done\nnext\n").splitlines()[:2] == ["100% done", "next"]
    assert run("a\r\nb\r\n").splitlines()[:2] == ["a", "b"]           # Windows line ends
    assert run("50%\r100%\r\n").splitlines()[0] == "100%"
@test
def repeats_fold():
    out = run(lines(1000, lambda i: f"copied file {i} of 1000")).splitlines()
    assert out == ["copied file 0 of 1000", "  ... 999 more like it", "[squeeze: 1000 lines in, 2 out]"]
    assert run("x 1\nx 2\nx 3\n") == "x 1\nx 2\nx 3\n"               # three is not worth folding
    assert run("x 1\nx 2\nx 3\nx 4\n").splitlines()[1] == "  ... 3 more like it"
    assert run("a1\nb1\na2\nb2\na3\nb3\na4\nb4\n").count("\n") == 8   # only lines in a row
@test
def trouble_only_folds_when_identical():
    s = lines(6, lambda i: f"ERROR in file {i}"); assert run(s) == s
    out = run("Error: disk\n" * 9).splitlines(); assert out[:2] == ["Error: disk", "  ... 8 more like it"]
    assert "2 trouble" not in out[-1]
@test
def long_logs_keep_start_end_and_trouble():
    body = [plain(i) for i in range(5000)]; body[2500] = "Permission DENIED: /x/secret"; body[3000] = "Traceback (most recent call last):"
    out = run("\n".join(body) + "\n").splitlines()
    assert out[:40] == body[:40] and out[-81:-1] == body[-80:]
    for near in (2500, 3000): assert all(body[k] in out for k in range(near - 2, near + 3))
    assert body[2497] not in out and body[2503] not in out
    assert "  ... 2458 lines left out" in out, [l for l in out if "left out" in l]
    assert out[-1] == "[squeeze: 5000 lines in, 133 out, 2 trouble lines]", out[-1]
    left = sum(int(l.split()[1]) for l in out if "lines left out" in l)
    assert left + 130 == 5000
@test
def max_is_respected():
    body = "\n".join(plain(i) for i in range(900)) + "\n"
    out = run(body, "--max", "50").splitlines(); assert len(out) == 10 + 1 + 20 + 1, len(out)
    assert run(body, "--max", "900") == body
@test
def too_much_trouble_is_still_short():
    out = run(lines(5000, lambda i: "error at " + plain(i)), "--max", "100").splitlines()
    assert len(out) < 700, len(out)
    assert "trouble lines" in out[-1] and "left out" in out[-1], out[-1]
@test
def long_lines_are_cut_between_letters():
    out = run("\u00e9" * 5000 + "\n").splitlines(); assert out[0] == "\u00e9" * 1000 + " ... 8000 bytes cut", out[0][-60:]
    out = run("a" + "\u00e9" * 5000 + "\n").splitlines(); assert out[0] == "a" + "\u00e9" * 999 + " ... 8002 bytes cut", out[0][-60:]
    assert run("y" * 2000 + "\n") == "y" * 2000 + "\n"
@test
def bad_options_say_so():
    for a in (["--max"], ["--max", "x"], ["--max", "0"], ["--max", "-5"], ["--nope"], ["file.txt"]): assert run("hi\n", *a, code=2) == ""
    assert "squeeze" in run("", "--help")
@test
def big_input():
    out = run("\n".join(plain(i) for i in range(400000)) + "\n"); assert out.splitlines()[-1].startswith("[squeeze: 400000 lines in, ")
bad = 0
for t in tests:
    try: t(); print("ok  ", t.__name__)
    except Exception as e: bad += 1; print("FAIL", t.__name__, type(e).__name__, str(e)[:300])
print(f"{len(tests) - bad} of {len(tests)} passed"); sys.exit(bool(bad))
