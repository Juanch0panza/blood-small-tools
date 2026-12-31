#!/usr/bin/env python3
"""notebook: number a folder of notes and find the current one fast. Plain Python version, no extras needed."""
import hashlib, io, os, re, sys, tempfile
HELP = """notebook: number a folder of notes and find the current one fast
  notebook NOTES [--index FILE] [--skip FOLDER]... rebuild
  notebook NOTES [--index FILE] search WORDS | show NUMBER | check
"""
NAME = "INDEX-NUMBERED.md"; TITLE = "# Numbered Index"; UNDATED = "9999-99-99"
WHAT = "Oldest to newest. A higher number is newer. Superseded notes are history: follow Supersedes to the current one. Numbers can shift when this is rebuilt, the 12 letters and digits are the note's fingerprint."
class Stop(Exception):
    def __init__(s, why, code=1): super().__init__(why); s.code = code

DAY = re.compile(r"(20[0-9]{2})[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
LONG = re.compile(r"(" + "|".join(MONTHS) + r")[a-z]*\s+(\d{1,2}),?\s+(20[0-9]{2})")
def is_note(name): return name[-3:].lower() == ".md" or name[-4:].lower() == ".txt"

def make_row(path, mtime, data):
    head = io.TextIOWrapper(io.BytesIO(data), "utf-8", "ignore").read(4000); lines = head.splitlines(); title = ""
    for line in map(str.strip, lines):
        if re.match(r"(?:# )?(?:Date|Status|Supersedes):", line) or not line or line == "---": continue
        if line.startswith("title: "): title = line[7:].strip().strip('"')
        elif line.startswith("#"): title = line.lstrip("#").strip()
        else: title = line[:80]
        break
    front = "\n".join(lines[:16])
    date = re.search(r"^(?:# )?Date:\s*(20[0-9]{2}-\d{2}-\d{2})\b", front, re.M); status = re.search(r"^(?:# )?Status:\s*(current|superseded|historical)\s*$", front, re.M); old = re.search(r"^(?:# )?Supersedes:\s*(.+)$", front, re.M)
    def day(text): m = DAY.search(text); return m and "-".join(m.groups())
    if date: date, source = date[1], "header"
    elif day(path): date, source = day(path), "path"
    elif day(head): date, source = day(head), "content"
    else:
        m = LONG.search(head)
        date, source = (f"{m[3]}-{MONTHS.index(m[1]) + 1:02d}-{int(m[2]):02d}", "content-month") if m else (UNDATED, "undated")
    return dict(date=date, mtime=mtime, path=path, title=title, source=source, hash=hashlib.sha256(data).hexdigest()[:12], status=status[1] if status else "", old=old[1] if old else "")

def scan(root, skip, own):
    rows = []; odd = 0
    def walk(rel):
        nonlocal odd
        for e in os.scandir(os.path.join(root, rel)):
            path = rel + "/" + e.name if rel else e.name
            if e.is_symlink(): continue
            if e.is_dir(follow_symlinks=False):
                if e.name not in skip and path not in skip: walk(path)
            elif e.is_file(follow_symlinks=False) and is_note(e.name) and e.name != NAME:
                full = os.path.join(root, path)
                if os.path.realpath(full) == own: continue
                try: path.encode()
                except UnicodeEncodeError: odd += 1; continue
                if "|" in path or "\n" in path or "\r" in path: odd += 1; continue
                with open(full, "rb") as f: data = f.read()
                rows.append(make_row(path, os.stat(full).st_mtime, data))
    try: walk("")
    except OSError as e: raise Stop(f"can't read {os.path.relpath(e.filename or root, root)}")
    return rows, odd

def sort_rows(rows):
    rows.sort(key=lambda r: (r["date"], r["mtime"], r["path"]))
    # Same day: a note goes after the ones it replaces.
    for _ in range(len(rows) + 1):
        at = {r["path"]: i for i, r in enumerate(rows)}
        for i, r in enumerate(rows):
            later = [at[p] for p in r["old"].split("; ") if p in at and at[p] > i and rows[at[p]]["date"] == r["date"]]
            if later: rows.insert(max(later), rows.pop(i)); break
        else: return
    raise Stop("notes from the same day replace each other in a circle")

def rebuild(root, file, skip):
    if os.path.lexists(file):
        try:
            with open(file, "rb") as f: mine = f.read(len(TITLE) + 1) == (TITLE + "\n").encode()
        except OSError: mine = False
        if not mine: raise Stop("that file is not a notebook index, so I left it alone")
    rows, odd = scan(root, skip, os.path.realpath(file)); sort_rows(rows)
    out = [TITLE, "", WHAT, "", f"Total: {len(rows)} records", ""]
    for i, r in enumerate(rows, 1):
        out.append(f"{i:04d} | {'UNDATED' if r['date'] == UNDATED else r['date']} | {r['source']} | {r['path']} | {r['title']} | {r['hash']}" + (f" | Status: {r['status']}" if r["status"] else "") + (f" | Supersedes: {r['old']}" if r["old"] else ""))
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(file) or ".", prefix=".notebook-")
        with os.fdopen(fd, "wb") as f: f.write(("\n".join(out) + "\n").encode())
        os.replace(tmp, file)
    except OSError:
        if tmp and os.path.exists(tmp): os.unlink(tmp)
        raise Stop("can't save the index")
    say(f"{count(len(rows))}, {sum(r['date'] == UNDATED for r in rows)} without a date.\n")
    if odd: say(f"{odd} left out, because their names have | or a line break in them.\n")
    return 0

def parse(line):
    p = line.split(" | ")
    if len(p) < 6 or not re.fullmatch("[0-9]{4,18}", p[0]) or p[2] not in ("header", "path", "content", "content-month", "undated"): return None
    if not is_note(p[3]) or any(x in ("", ".", "..") for x in p[3].split("/")): return None
    for h in range(len(p) - 1, 4, -1):
        if not re.fullmatch("[0-9a-f]{12}", p[h]): continue
        n = h + 1; status = old = ""
        if n < len(p) and p[n].startswith("Status: "):
            status = p[n][8:]; n += 1
            if status not in ("current", "superseded", "historical"): continue
        if n < len(p) and p[n].startswith("Supersedes: "): old = " | ".join(p[n:])[12:]; n = len(p)
        if n == len(p): return dict(number=int(p[0]), path=p[3], title=" | ".join(p[4:h]), hash=p[h], status=status, old=old, line=line, via="")
    return None
def load(file):
    try:
        with open(file, "rb") as f: text = f.read().decode()
    except OSError: raise Stop("no index yet. Run rebuild first")
    except UnicodeDecodeError: raise Stop("the index is damaged. Run rebuild", 2)
    lines = text.split("\n"); rows = [parse(l) for l in lines[6:-1]]
    if len(lines) < 7 or lines[0] != TITLE or lines[-1] or lines[4] != f"Total: {len(rows)} records" or any(r is None or r["number"] != i for i, r in enumerate(rows, 1)): raise Stop("the index is damaged. Run rebuild", 2)
    return rows

def replacers(rows):
    """old path -> the notes that say they replace it, in index order"""
    by = {}
    for r in rows:
        if r["old"]:
            for p in dict.fromkeys(r["old"].split("; ")): by.setdefault(p, []).append(r)
    return by
def flat(s): return s.lower().replace("-", " ").replace("_", " ")
RANK = {"current": 3, "": 2, "historical": 1, "superseded": 0}
def search(rows, words):
    want = flat(" ".join(words)).split(); hits = []
    if not want: return []
    for r in rows:
        title, path = flat(r["title"]), flat(r["path"])
        if all(w in title or w in path for w in want): hits.append((r, sum(3 if w in title else 1 for w in want) + (5 if " ".join(want) in title else 0)))
    seen = {r["path"] for r, _ in hits}; by = replacers(rows)
    for r, _ in hits:   # grows while we go: follow each match to whatever replaced it
        for new in by.get(r["path"], ()):
            if new["path"] not in seen: seen.add(new["path"]); hits.append((dict(new, via=r["path"]), 0))
    hits.sort(key=lambda x: (-RANK[x[0]["status"]], -x[1], -x[0]["number"]))
    return [r["line"] + (f" | Linked via: {r['via']}" if r["via"] else "") for r, _ in hits]
def chain(rows, r):
    by = {x["path"]: x for x in reversed(rows)}; out = [r["line"]]; seen = {r["path"]}; todo = r["old"].split("; ") if r["old"] else []
    for p in todo:
        if p in seen: out.append(f"Goes in a circle: {p}"); continue
        seen.add(p)
        if p in by:
            out.append("Supersedes -> " + by[p]["line"])
            if by[p]["old"]: todo += by[p]["old"].split("; ")
        else: out.append(f"Not in the index: {p}")
    seen = {r["path"]}; todo = [r["path"]]; after = replacers(rows)
    for p in todo:
        for new in after.get(p, ()):
            if new["path"] not in seen: seen.add(new["path"]); todo.append(new["path"]); out.append("Superseded by -> " + new["line"])
    return out
def read(root, r):
    """(what's wrong or empty, the note's bytes). A link that leads out of the folder counts as missing."""
    full = os.path.join(root, r["path"]); base = os.path.realpath(root)
    if not os.path.realpath(full).startswith(base.rstrip("/") + "/") or not os.path.isfile(full): return "missing", b""
    try:
        with open(full, "rb") as f: data = f.read()
    except OSError: return "missing", b""
    return ("", data) if hashlib.sha256(data).hexdigest()[:12] == r["hash"] else ("changed", b"")

def count(n): return f"{n} note" + ("" if n == 1 else "s")
def say(text): sys.stdout.buffer.write(text.encode() if isinstance(text, str) else text)
def main(args):
    if args and args[0] in ("-h", "--help"): say(HELP); return 0
    def usage(): sys.stderr.write(HELP); return 2
    if not args or args[0].startswith("--"): return usage()
    root = args.pop(0); file = None; skip = {".git", "node_modules"}
    while len(args) > 1 and args[0] in ("--index", "--skip"):
        a = args.pop(0)
        if a == "--index": file = args.pop(0)
        else: skip.add(args.pop(0))
    if not args or args[0] not in ("rebuild", "search", "show", "check"): return usage()
    verb, rest = args[0], args[1:]
    if (verb in ("rebuild", "check") and rest) or (verb == "search" and not rest) or (verb == "show" and len(rest) != 1): return usage()
    try:
        if not os.path.isdir(root): raise Stop("no such folder")
        file = file or os.path.join(root, NAME)
        if verb == "rebuild": return rebuild(root, file, skip)
        rows = load(file)
        if verb == "search": say("".join(l + "\n" for l in search(rows, rest))); return 0
        if verb == "show":
            key = rest[0]
            pick = [r for r in rows if r["hash"] == key] if len(key) == 12 else [r for r in rows if re.fullmatch("[0-9]{1,18}", key) and r["number"] == int(key)]
            if len(pick) != 1: say("".join(r["line"] + "\n" for r in pick)); raise Stop("more than one note is the same, use its number" if pick else "no such note", 2)
            say("\n".join(chain(rows, pick[0])) + "\n"); wrong, data = read(root, pick[0])
            if wrong: raise Stop(f"that note is {wrong} since the index was made")
            say(f"\n--- {pick[0]['path']} ---\n"); say(data); return 0
        bad = 0
        for r in rows:
            wrong, _ = read(root, r)
            if wrong: bad += 1; say(f"{r['number']:04d} | {r['path']} | {wrong}\n")
        say(f"{count(len(rows))} checked, {bad} changed or missing.\n"); return 1 if bad else 0
    except Stop as e: sys.stdout.flush(); sys.stderr.write(f"notebook: {e}\n"); return e.code
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
