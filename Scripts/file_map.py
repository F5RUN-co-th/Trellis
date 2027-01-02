"""Which files belong to which piece of research: writes Research/FILE_MAP.md from the files of the repo (new ones too, ignored ones not).
usage: file_map.py          write the map
       file_map.py --check  exit 1 when the map is not what the files give now
       file_map.py --selftest"""
import collections, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = "Research/FILE_MAP.md"; REG = "Research/RESEARCH_REGISTER.md"; LEDGER = "Plan/TRELLIS-010_LEDGER.md"
GATE = "review_gate.py"                                                                                     # named in reproduce lines as the way to run, never the maker of a result
FLAT = ("Research/need_accuracy/", "Research/find/", "Scripts/")                                              # folders where files of many cards lie side by side
NEW = re.compile(r"^Research/([a-z]{2}\d+)/")                                                                 # from the card after GA-1 on: one folder per card
CARD = re.compile(r"^Plan/(?:done/)?TRELLIS-010_card_([A-Za-z0-9]+)_")


def read(f):
    with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as h: return h.read()


def group(f):
    """→ name of the research a file belongs to (first word of the file or folder name), None = not in a flat folder"""
    m = CARD.match(f)
    if m: return m[1].lower()
    m = NEW.match(f)
    if m: return m[1]
    for top in FLAT:
        if f.startswith(top): return re.split(r"[_.]", f[len(top):].split("/")[0])[0].lower()


def place(f, g):
    """→ where the map says a grouped file is"""
    m = NEW.match(f)
    if m: return m[0]
    top = next(t for t in FLAT if f.startswith(t)); sub = f[len(top):].split("/"); return top + (sub[0] + "/" if len(sub) > 1 else f"{sub[0][:len(g)]}*")


def linked(ledger, owner):
    """→ {group: claims}, claims no file could be found for · by the script index, and by the scripts a claim names in its observed and reproduce lines"""
    C, seen, now = collections.defaultdict(set), set(), None
    for name, x in re.findall(r"^- `(\w+)` ::(.*)$", ledger, re.M):
        if f"{name}.py" in owner: C[owner[f"{name}.py"]] |= set(re.findall(r"→CLAIM-(\d{4})", x))
    for x in ledger.split("\n"):
        m = re.match(r"#+ .*?CLAIM-(\d{4})", x)
        if m: now = m[1]; seen.add(now)
        elif x.startswith("## "): now = None
        elif now and re.match(r"- \*\*(?:observed|reproduce):", x):
            for w in re.findall(r"\w+\.py", x):
                if w in owner and w != GATE: C[owner[w]].add(now)
    return C, sorted(seen - set().union(*C.values()))


def cited(x, known):
    """→ claims a register row cites, the short form (0025, 0029) too, never the digits of 0.0033"""
    return {c for c in re.findall(r"(?<![\d.\w])(?:CLAIM-)?(\d{4})(?![\d.\w])", x) if c in known}


def title(fs):
    """→ first heading of the card, else of a note, else first line of a script's docstring"""
    for f in sorted((f for f in fs if f.endswith(".md")), key=lambda f: (not CARD.match(f), f)):
        m = re.search(r"^#+ +(.+)$", read(f), re.M)
        if m: return m[1]
    for f in sorted(f for f in fs if f.endswith(".py")):
        m = re.search(r'^(?:#![^\n]*\n|#[^\n]*\n|\s)*[rR]?"""\s*([^\n"]+)', read(f))
        if m: return m[1]
    return "ไม่มีหัวเรื่องในไฟล์"


def cell(x, n=150): x = re.sub(r"\s+", " ", x.replace("|", "/").replace("**", "").replace("`", "")).strip(); return x if len(x) <= n else x[:n].rstrip() + "…"


def owners(D):
    """→ ({file name: group}, names that more than one group holds: nobody can tell which file a text means)"""
    at = collections.defaultdict(set); [at[os.path.basename(f)].add(g) for g, fs in D.items() for f in fs]
    return {n: min(g) for n, g in at.items() if len(g) == 1}, sorted(n for n, g in at.items() if len(g) > 1)


def build():
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0")[:-1]
    files = sorted({f for f in files if f != OUT and os.path.exists(os.path.join(ROOT, f))}); D = collections.defaultdict(list); rest = collections.defaultdict(list)
    for f in files:
        g = group(f)
        if g: D[g].append(f)
        else: rest["/".join(f.split("/")[:2]) + "/" if f.count("/") > 1 else (f.split("/")[0] + "/" if "/" in f else "(ชั้นบนสุด)")].append(os.path.basename(f))
    rows = collections.defaultdict(set); owner, both = owners(D)
    if both: print(len(both), "file names are in more than one group, so a claim or register row that names them is given to none:", ", ".join(both[:10]))
    claims, lost = linked(read(LEDGER), owner); by = collections.defaultdict(set); [by[c].add(g) for g, cs in claims.items() for c in cs]
    for n, x in enumerate(read(REG).split("\n"), 1):
        if x.startswith("|"):
            for w in re.findall(r"[\w\-]+\.[A-Za-z0-9]{1,5}", x):
                if w in owner: rows[owner[w]].add(n)
            for c in cited(x, by):
                for g in by[c]: rows[g].add(n)
            for a, b in re.findall(r"(?<![A-Za-z0-9])([A-Z]{2})-(\d)(?![0-9])", x):                            # card name as the register writes it, DB-1
                if (a + b).lower() in D: rows[(a + b).lower()].add(n)
    L = ["# แผนที่ไฟล์ของโปรเจกต์", "", "สร้างด้วย `python Scripts/file_map.py` จากไฟล์ใน git และไฟล์ใหม่ที่ยังไม่ `git add` · ห้ามแก้ด้วยมือ · ผลวิจัยอยู่ที่ LEDGER และสมุดเท่านั้น หน้านี้บอกแค่ที่อยู่", "",
         "- ชื่อกลุ่ม = คำแรกของชื่อไฟล์หรือชื่อโฟลเดอร์ เช่น `db1_gaps.py` อยู่กลุ่ม `db1`", "- แถวสมุด = เลขบรรทัดใน `RESEARCH_REGISTER.md` ที่เอ่ยชื่อไฟล์ ชื่อใบ หรือเลข CLAIM ของกลุ่ม · ว่าง = ไม่มีแถวใดเอ่ยถึง", "- CLAIM = เลขผลใน `TRELLIS-010_LEDGER.md` · ผ่านหรือไม่ดูที่ LEDGER เท่านั้น · CLAIM ที่หาไฟล์ไม่เจอ: " + (", ".join(lost) or "ไม่มี"), "",
         f"## งานวิจัยและเครื่องมือ {len(D)} กลุ่ม", "", "| กลุ่ม | เรื่อง (หัวเรื่องจากไฟล์) | ใบวิจัย | ไฟล์อยู่ที่ (จำนวน) | CLAIM | แถวสมุด |", "|---|---|---|---|---|---|"]
    for g in sorted(D, key=lambda g: (not any(CARD.match(f) for f in D[g]), re.sub(r"\d+", lambda m: m[0].zfill(4), g))):
        fs = D[g]; cards = [f for f in fs if CARD.match(f)]; where = collections.Counter()
        for f in fs:
            if f in cards: continue
            where[place(f, g)] += 1
        r = sorted(rows[g]); L.append(f"| {g} | {cell(title(fs))} | {'<br>'.join(f'`{c}`' for c in cards)} | {'<br>'.join(f'`{k}` ({v})' for k, v in sorted(where.items()))} | {', '.join(sorted(claims[g]))} | {', '.join(map(str, r))} |")
    L += ["", "## โฟลเดอร์อื่น", "", "| ที่อยู่ | จำนวน | ชื่อไฟล์ (ไม่เกิน 25) |", "|---|---|---|"] + [f"| `{k}` | {len(v)} | {', '.join(sorted(v)) if len(v) <= 25 else ''} |" for k, v in sorted(rest.items())]
    assert sum(map(len, D.values())) + sum(map(len, rest.values())) == len(files); return "\n".join(L) + "\n", len(files), len(D)


def selftest():
    own = {"walk_x.py": "walk", "ma_x.py": "ma1"}; C, lost = linked("- `walk_x` :: EXPERIMENT=live→CLAIM-0001\n### CLAIM-0001 a\n### CLAIM-0002 b\n- **reproduce:** python Research/find/ma_x.py\n### CLAIM-0003 c\n- **supported:** ma_x.py\n## next\n", own)
    ok = {"a name in two groups has no owner": owners({"a": ["x/a.py", "x/b.py"], "b": ["y/b.py"]}) == ({"a.py": "a"}, ["b.py"]), "new folder has a group": group("Research/db2/x.py") == "db2", "its place": place("Research/db2/sub/x.py", "db2") == "Research/db2/", "older folders have none": group("Research/h0/x.py") is None and group("Research/stageb/x.py") is None,
          "flat file": group("Research/find/db1_gaps.py") == "db1" and place("Research/find/db1_gaps.py", "db1") == "Research/find/db1*", "card": group("Plan/TRELLIS-010_card_DB1_x.md") == "db1", "claim by index": C["walk"] == {"0001"}, "claim by reproduce": C["ma1"] == {"0002"}, "claim without a file is told": lost == ["0003"],
          "the gate makes no claim": not linked("### CLAIM-0004 d\n- **reproduce:** python Scripts/review_gate.py run\n", {GATE: "review"})[0],
          "short claim numbers": cited("CLAIM-0025 (0029, 0036) 0.0033R 2012 10033", {"0025", "0029", "0036", "0033"}) == {"0025", "0029", "0036"}}
    [print("OK  " if v else "FAIL", k) for k, v in ok.items()]; return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    p = os.path.join(ROOT, OUT); text, n, g = build(); new = subprocess.run(["git", "ls-files", "-o", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0")[:-1]
    if new: print(len(new), "files not added to git yet, in the map:", ", ".join(new[:20]))
    if sys.argv[1:] == ["--check"]: same = os.path.exists(p) and read(OUT) == text; print("PASS" if same else "FAIL map is old: run Scripts/file_map.py", n, "files", g, "groups"); sys.exit(not same)
    with open(p, "w", encoding="utf-8", newline="\n") as h: h.write(text)
    print("written", OUT, n, "files", g, "groups")
