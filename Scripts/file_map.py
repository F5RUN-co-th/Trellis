"""Which files belong to which piece of research: writes Research/FILE_MAP.md from the files git tracks.
usage: file_map.py          write the map
       file_map.py --check  exit 1 when the map is not what the tracked files give now"""
import collections, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = "Research/FILE_MAP.md"; REG = "Research/RESEARCH_REGISTER.md"; LEDGER = "Plan/TRELLIS-010_LEDGER.md"
FLAT = ("Research/need_accuracy/", "Research/find/", "Scripts/")                                              # folders where files of many cards lie side by side
CARD = re.compile(r"^Plan/(?:done/)?TRELLIS-010_card_([A-Za-z0-9]+)_")


def read(f):
    with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as h: return h.read()


def group(f):
    """→ name of the research a file belongs to (first word of the file or folder name), None = not in a flat folder"""
    m = CARD.match(f)
    if m: return m[1].lower()
    for top in FLAT:
        if f.startswith(top): return re.split(r"[_.]", f[len(top):].split("/")[0])[0].lower()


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


def build():
    files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0")[:-1]
    files = sorted(f for f in files if f != OUT); D = collections.defaultdict(list); rest = collections.Counter()
    for f in files:
        g = group(f)
        if g: D[g].append(f)
        else: rest["/".join(f.split("/")[:2]) + "/" if f.count("/") > 1 else (f.split("/")[0] + "/" if "/" in f else "(ชั้นบนสุด)")] += 1
    rows = collections.defaultdict(set); owner = {os.path.basename(f): g for g, fs in D.items() for f in fs}
    claims = collections.defaultdict(set)
    for name, x in re.findall(r"^- `(\w+)` ::(.*)$", read(LEDGER), re.M):                                     # script index of the ledger: script -> claim
        if f"{name}.py" in owner: claims[owner[f"{name}.py"]] |= set(re.findall(r"→CLAIM-(\d{4})", x))
    for n, x in enumerate(read(REG).split("\n"), 1):
        if x.startswith("|"):
            for w in re.findall(r"[\w\-]+\.[A-Za-z0-9]{1,5}", x):
                if w in owner: rows[owner[w]].add(n)
            for a, b in re.findall(r"(?<![A-Za-z0-9])([A-Z]{2})-(\d)(?![0-9])", x):                            # card name as the register writes it, DB-1
                if (a + b).lower() in D: rows[(a + b).lower()].add(n)
    L = ["# แผนที่ไฟล์ของโปรเจกต์", "", "สร้างด้วย `python Scripts/file_map.py` จากไฟล์ที่อยู่ใน git · ห้ามแก้ด้วยมือ · ผลวิจัยอยู่ที่ LEDGER และสมุดเท่านั้น หน้านี้บอกแค่ที่อยู่", "",
         "- ชื่อกลุ่ม = คำแรกของชื่อไฟล์หรือชื่อโฟลเดอร์ เช่น `db1_gaps.py` อยู่กลุ่ม `db1`", "- แถวสมุด = เลขบรรทัดใน `RESEARCH_REGISTER.md` ที่เอ่ยชื่อไฟล์หรือชื่อใบ เช่น DB-1 · ว่าง = ไม่มีแถวใดเอ่ยชื่อ", "- CLAIM = เลขผลใน `TRELLIS-010_LEDGER.md` ตาม SCRIPT INDEX · สมุดบางแถวอ้างเลข CLAIM แทนชื่อใบ", "",
         f"## งานวิจัยและเครื่องมือ {len(D)} กลุ่ม", "", "| กลุ่ม | เรื่อง (หัวเรื่องจากไฟล์) | ใบวิจัย | ไฟล์อยู่ที่ (จำนวน) | CLAIM | แถวสมุด |", "|---|---|---|---|---|---|"]
    for g in sorted(D, key=lambda g: (not any(CARD.match(f) for f in D[g]), re.sub(r"\d+", lambda m: m[0].zfill(4), g))):
        fs = D[g]; cards = [f for f in fs if CARD.match(f)]; where = collections.Counter()
        for f in fs:
            if f in cards: continue
            top = next(t for t in FLAT if f.startswith(t)); sub = f[len(top):].split("/"); where[top + (sub[0] + "/" if len(sub) > 1 else f"{sub[0][:len(g)]}*")] += 1
        r = sorted(rows[g]); L.append(f"| {g} | {cell(title(fs))} | {'<br>'.join(f'`{c}`' for c in cards)} | {'<br>'.join(f'`{k}` ({v})' for k, v in sorted(where.items()))} | {', '.join(sorted(claims[g]))} | {', '.join(map(str, r))} |")
    L += ["", "## โฟลเดอร์อื่น", "", "| ที่อยู่ | ไฟล์ |", "|---|---|"] + [f"| `{k}` | {v} |" for k, v in sorted(rest.items())]
    assert sum(map(len, D.values())) + sum(rest.values()) == len(files); return "\n".join(L) + "\n", len(files), len(D)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); text, n, g = build(); p = os.path.join(ROOT, OUT)
    if sys.argv[1:] == ["--check"]: same = os.path.exists(p) and read(OUT) == text; print("PASS" if same else "FAIL map is old: run Scripts/file_map.py", n, "files", g, "groups"); sys.exit(not same)
    with open(p, "w", encoding="utf-8", newline="\n") as h: h.write(text)
    print("written", OUT, n, "files", g, "groups")
