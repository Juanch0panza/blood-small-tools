#!/usr/bin/env python3
"""news: what changed in a notes folder since you last looked. Plain Python version, no extras needed."""
import hashlib, os, re, stat, sys, tempfile
HELP = """news: what changed in a notes folder since you last looked
  news NOTES_FOLDER BOOKMARK_FILE [--peek] [--max LINES] [--skip FOLDER_NAME]
  --peek leaves the bookmark where it is.
"""
FIRST = "news bookmark 1"
class Stop(Exception): pass

def tidy(raw, most=80):
    """Text that is safe to print on one line."""
    s = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else raw
    s = "".join(c for c in s if not (c < " " or "\x7f" <= c <= "\x9f" or c in "\u2028\u2029" or "\u202a" <= c <= "\u202e" or "\u2066" <= c <= "\u2069"))
    return s[:most] if most else s
def shown(path): return tidy(re.sub("[\n\r\t]", " ", path), 0)

SPACE = b" \t\r"
def about(data):
    """Title, Status: and Supersedes: from the top of a note."""
    lines = [l.strip(SPACE) for l in data[:4000].split(b"\n")]; title = b""; found = {}
    for l in lines[:16]:
        bare = l[2:] if l.startswith(b"# ") else l
        for k in (b"Status:", b"Supersedes:"):
            if bare.startswith(k) and not found.get(k): found[k] = tidy(bare[len(k):].strip(SPACE))
    for l in lines:
        bare = l[2:] if l.startswith(b"# ") else l
        if not l or l == b"---" or bare.startswith((b"Date:", b"Status:", b"Supersedes:")): continue
        if l.startswith(b"title:"): title = l[6:].strip(SPACE).strip(b'"')
        elif l.startswith(b"#"): title = l.lstrip(b"#").strip(SPACE)
        else: title = l
        break
    out = tidy(title); out = " | " + out if out else ""
    for k in (b"Status:", b"Supersedes:"):
        if found.get(k): out += " | " + k.decode() + " " + found[k]
    return out

def look(root, skip):
    """(notes: path -> (hash, about), trouble: list of paths)"""
    notes = {}; trouble = []
    def walk(rel):
        try: names = [(e.name, e.is_symlink(), e.is_dir(follow_symlinks=False), e.is_file(follow_symlinks=False)) for e in os.scandir(os.path.join(root, rel))]
        except OSError:
            if not rel: raise Stop("can't read that folder")
            trouble.append(rel); return
        for name, link, folder, file in names:
            path = rel + "/" + name if rel else name
            if link or (folder and name in skip): continue
            try: name.encode()
            except UnicodeEncodeError:
                if folder or name[-3:].lower() == ".md" or name[-4:].lower() == ".txt": trouble.append((rel + "/" if rel else "") + "(a name that is not text)")
                continue
            if folder: walk(path)
            elif file and (name[-3:].lower() == ".md" or name[-4:].lower() == ".txt"):
                try:
                    with open(os.path.join(root, path), "rb") as f: data = f.read()
                except OSError: trouble.append(path); continue
                notes[path] = (hashlib.sha256(data).hexdigest(), about(data))
    walk(""); return notes, sorted(trouble)

def pack(path): return path.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
def unpack(s):
    if re.search("%(?!25|0A|0D)", s): raise Stop("the bookmark is damaged")
    return re.sub("%(25|0A|0D)", lambda m: {"25": "%", "0A": "\n", "0D": "\r"}[m[1]], s)
def load(file):
    """None when there is no bookmark yet."""
    if file[-3:].lower() == ".md" or file[-4:].lower() == ".txt": raise Stop("pick a bookmark name that doesn't end in .md or .txt")
    try:
        with open(file, "rb") as f: raw = f.read()
    except FileNotFoundError: return None
    except OSError: raise Stop("can't read the bookmark")
    if not raw.startswith((FIRST + "\n").encode()): raise Stop("that file is not a news bookmark, so I left it alone")
    try: lines = raw.decode().split("\n")
    except UnicodeDecodeError: raise Stop("the bookmark is damaged")
    if len(lines) < 4 or lines[-1] or lines[-2] != "end" or lines[1] != str(len(lines) - 4): raise Stop("the bookmark is damaged")
    old = {}
    for l in lines[2:-2]:
        if not re.fullmatch("[0-9a-f]{64} [^\r]+", l): raise Stop("the bookmark is damaged")
        old[unpack(l[65:])] = l[:64]
    if len(old) != len(lines) - 4: raise Stop("the bookmark is damaged")
    return old
def save(file, notes):
    text = f"{FIRST}\n{len(notes)}\n" + "".join(f"{notes[p]} {pack(p)}\n" for p in sorted(notes)) + "end\n"
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(file) or ".", prefix=".news-")
        with os.fdopen(fd, "wb") as f: f.write(text.encode())
        os.replace(tmp, file)
    except OSError:
        if tmp and os.path.exists(tmp): os.unlink(tmp)
        raise Stop("can't save the bookmark")

def news(root, file, peek, most, skip):
    try: ok = stat.S_ISDIR(os.stat(root).st_mode)
    except OSError: ok = False
    if not ok: raise Stop("no such folder")
    old = load(file); now, trouble = look(root, skip); out = []
    count = f"{len(now)} note" + ("" if len(now) == 1 else "s"); marks = {p: v[0] for p, v in now.items()}
    if old is None:
        out.append(f"First look: {count}. " + ("Nothing saved, because of --peek." if peek else "From now on I'll show what changes."))
    else:
        # What couldn't be read keeps its old mark, so it never looks deleted.
        for p, h in old.items():
            if p not in marks and any(p == t or p.startswith(t + "/") for t in trouble): marks[p] = h
        new = [p for p in sorted(marks) if p not in old]; changed = [p for p in sorted(now) if p in old and old[p] != marks[p]]; gone = [p for p in sorted(old) if p not in marks]
        waiting = {}
        for p in new: waiting.setdefault(marks[p], []).append(p)
        moved = []
        for p in gone:
            if waiting.get(old[p]): moved.append((p, waiting[old[p]].pop(0)))
        went = {a for a, _ in moved}; came = {b for _, b in moved}; new = [p for p in new if p not in came]; gone = [p for p in gone if p not in went]
        rows = [f"NEW      {shown(p)}{now[p][1]}" for p in new] + [f"CHANGED  {shown(p)}{now[p][1]}" for p in changed]
        rows += [f"MOVED    {shown(a)} -> {shown(b)}{now[b][1]}" for a, b in moved] + [f"GONE     {shown(p)}" for p in gone]
        if rows:
            out.append(f"{len(new)} new, {len(changed)} changed, {len(moved)} moved, {len(gone)} gone since last time.")
            out += rows[:most]
            if len(rows) > most: out.append(f"... and {len(rows) - most} more")
        else: out.append(f"Nothing new in {count}.")
    if trouble:
        out.append(f"{len(trouble)} could not be read: " + ", ".join(shown(t) for t in trouble[:5]) + (", ..." if len(trouble) > 5 else ""))
    if not peek: save(file, marks)
    return "\n".join(out) + "\n"

def main(args):
    names = []; peek = False; most = 50; skip = {".git", "node_modules"}
    while args:
        a = args.pop(0)
        if a in ("-h", "--help"): sys.stdout.write(HELP); return 0
        if a == "--peek": peek = True
        elif a == "--max" and args and re.fullmatch("[0-9]{1,9}", args[0]): most = int(args.pop(0))
        elif a == "--skip" and args: skip.add(args.pop(0))
        elif not a.startswith("--") and len(names) < 2: names.append(a)
        else: names = []; break
    if len(names) != 2: sys.stderr.write(HELP); return 2
    try: text = news(names[0], names[1], peek, most, skip)
    except Stop as e: sys.stderr.write(f"news: {e}\n"); return 1
    sys.stdout.buffer.write(text.encode()); return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
