#!/usr/bin/env python3
"""squeeze: make a long log short without losing the errors. Plain Python version, no extras needed."""
import re, sys
CAP = 256 * 1024 * 1024
CUT = 2000
TROUBLE = re.compile(rb"error|fail|warn|fatal|panic|traceback|exception|denied|refused|not found|timed out|killed|segfault")
CODES = re.compile(rb"\x1b(?:\[[\x20-\x3f]*[\x40-\x7e]?|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[\x20-\x2f]+[\x30-\x7e]?|[^\x1b\x20-\x2f]?)", re.S)
OTHER = bytes(i for i in range(32) if i != 9) + b"\x7f"
DIGITS = re.compile(rb"[0-9]+")

def clean(line):
    if line.endswith(b"\r"): line = line[:-1]
    if b"\x1b" in line: line = CODES.sub(b"", line)
    if b"\r" in line: line = line.rstrip(b"\r").rpartition(b"\r")[2]
    return line.translate(None, OTHER)

def plural(n, word): return b"%d %s%s" % (n, word, b"" if n == 1 else b"s")

def squeeze(data, most):
    raw = data.split(b"\n")
    if raw[-1] == b"": raw.pop()
    # each item: text, how many input lines it stands for, is it trouble
    items = []; last = None; run = 0
    def close():
        nonlocal run
        if run >= 4:
            del items[-(run - 1):]
            items.append((b"  ... %d more like it" % (run - 1), run - 1, False))
        run = 0
    for line in raw:
        text = clean(line); bad = TROUBLE.search(text.lower()) is not None
        shape = (bad, text if bad else DIGITS.sub(b"#", text))
        if shape != last: close(); last = shape
        run += 1; items.append((text, 1, bad))
    close()
    trouble = [i for i, x in enumerate(items) if x[2]]; hidden = 0
    if len(items) > most:
        shown = trouble
        if len(trouble) > most:
            first = most // 2; shown = trouble[:first] + trouble[len(trouble) - (most - first):]; hidden = len(trouble) - most
        head = most // 5; tail = len(items) - most * 2 // 5
        keep = bytearray(len(items))
        for i in range(head): keep[i] = 1
        for i in range(tail, len(items)): keep[i] = 1
        for i in shown:
            for k in range(max(0, i - 2), min(len(items), i + 3)):
                if k == i or not items[k][2]: keep[k] = 1
        hidden = sum(1 for i in trouble if not keep[i])
        short = []; gone = 0
        for i, x in enumerate(items):
            if keep[i]:
                if gone: short.append((b"  ... %s left out" % plural(gone, b"line"), 0, False)); gone = 0
                short.append(x)
            else: gone += x[1]
        items = short
    out = []
    for text, _, _ in items:
        if len(text) > CUT:
            at = CUT
            while at > CUT - 3 and 0x80 <= text[at] <= 0xBF: at -= 1
            text = text[:at] + b" ... %d bytes cut" % (len(text) - at)
        out.append(text)
    made = b"\n".join(out) + b"\n" if out else b""
    if made == data or made == data + b"\n": return data
    foot = b"[squeeze: %s in, %d out" % (plural(len(raw), b"line"), len(out))
    if trouble: foot += b", " + plural(len(trouble), b"trouble line")
    if hidden: foot += b", %d of them left out" % hidden
    return made + foot + b"]\n"

HELP = """squeeze: make a long log short without losing the errors
  some-command 2>&1 | squeeze [--max LINES]     (LINES is 200 unless you say, 10 or more)
"""
def main(args):
    most = 200
    while args:
        if args[0] in ("-h", "--help"): sys.stdout.write(HELP); return 0
        if args[0] == "--max" and len(args) > 1 and re.fullmatch(r"[0-9]{1,9}", args[1]) and int(args[1]) >= 10: most = int(args[1]); args = args[2:]
        else: sys.stderr.write(HELP); return 2
    data = sys.stdin.buffer.read(CAP + 1)
    if len(data) > CAP: sys.stderr.write("squeeze: more than 256 MB, not reading that\n"); return 1
    try: sys.stdout.buffer.write(squeeze(data, most)); sys.stdout.flush()
    except BrokenPipeError: sys.stderr.close()
    return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
