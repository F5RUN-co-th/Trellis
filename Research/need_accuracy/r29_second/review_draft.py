"""The file list of Plan/reviews/GA-1.json, and a trial of the gate with it (plan 8.24 T2). Never calls `run`, never writes in this repository.
usage: review_draft.py list                                sha256 of every file the engineer must see, as JSON
       review_draft.py try <new empty folder>              clone of this commit there, made-up freeze.json and record, the gate must pass; then each file left out or changed must be refused"""
import ast, hashlib, io, json, os, re, subprocess, sys
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(os.path.join(HERE, "..", "..", "..")); REC, CARD, RUN = "Plan/reviews/GA-1.json", "Plan/TRELLIS-010_card_GA1_all_open_rows.md", "Scripts/ga1_open.py"


def load(root):
    sys.path[:0] = [os.path.join(root, "Scripts"), os.path.join(root, "Research", "need_accuracy", "r29_second")]
    import review_gate as G, pick_note as P
    return G, P


def unlisted(root, docs):
    """files of this project that a listed program loads or that open_day.sh starts, but that are not in the list used after the opening · modules of r29/ and Scripts/ are covered by the gate itself"""
    N = "Research/need_accuracy/"; seen, todo = set(), [x for x in docs if x.endswith((".py", ".sh"))]
    while todo:
        f = todo.pop()
        if f in seen: continue
        seen.add(f); code = io.open(os.path.join(root, f), encoding="utf-8").read()
        if f.endswith(".sh"): names = re.findall(r"(?:r29_second|\$S)/(\w+)\.py", "\n".join(x.split("#")[0] if x.lstrip().startswith("#") else x for x in code.split("\n")))
        else: names = [x.split(".")[0] for n in ast.walk(ast.parse(code)) for x in ([a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else [])]
        todo += [g for g in (f"{b}{x}.py" for x in names for b in (N + "r29_second/", N)) if os.path.isfile(os.path.join(root, g))]
    return sorted(seen - set(docs))


def files(root, G, P):
    use, _ = G.needed(root, RUN); docs = ["Research/need_accuracy/" + x for x in P.DOCS]; F = sorted({*G.lazy(root, use), *docs, CARD})
    return {f: G.sha(os.path.join(root, f), f == CARD) for f in F if os.path.isfile(os.path.join(root, f))}, [f for f in F if not os.path.isfile(os.path.join(root, f))], use, docs


def attempt(d):
    sh = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True, encoding="utf-8").stdout; git = lambda *a: sh("git", "-C", d, "-c", "user.name=trial", "-c", "user.email=trial@example.invalid", *a); sh("git", "clone", "-q", ROOT, d)
    frozen = os.path.join(d, "Research", "need_accuracy", "r29", "freeze.json"); os.path.exists(frozen) or open(frozen, "w").write("{}\n"); git("add", "-A"); git("commit", "-qm", "made-up freeze", "--allow-empty"); G, P = load(d); assert os.path.realpath(P.G.ROOT) == os.path.realpath(d); F, none, use, docs = files(d, G, P); more = [x for x in unlisted(d, docs) if x not in F]; print("files", len(F), "· not there", none, "· used but not listed", more); ok = not none and not more and unlisted(d, [x for x in docs if not x.endswith("/blind.py")]) == ["Research/need_accuracy/r29_second/blind.py"]; p = os.path.join(d, REC)
    def put(F, **k):
        r = dict(round=1, engineer="trial", utc="trial", verdict="PASS", stable_plan="", win_override="", open=[], files=F, changed={}, findings=[], proposals=[], numbers=[]); r.update(k); json.dump(dict(card="GA-1", script=RUN, card_file=CARD, gates_reviewed=1, rounds=[r, dict(r, round=2)]), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); git("add", "-A"); git("commit", "-qm", "trial record")
    def after():
        try: P.reviewed(dict(fake=None), d); return ""
        except SystemExit as e: return str(e)
    put(F); bad = G.check(p, RUN, d); print("full list:", bad or "passes", after() or "passes"); ok &= not bad and not after(); keep = G.needed(d, RUN); n = 0
    with mock.patch.object(G, "needed", lambda *a: keep):
        for f in F:
            put({k: v for k, v in F.items() if k != f}); r, a = G.check(p, RUN, d), after(); hit = any(f in x or "card" in x and f == CARD for x in r) or f in a
            put({**F, f: "0" * 64}); r, a = G.check(p, RUN, d), after(); hit2 = any(f in x for x in r); n += hit and hit2
            if not (hit and hit2): ok = False; print("NOT NOTICED", f, hit, hit2)
    print("TRIAL", "PASS" if ok else "FAIL", n, "of", len(F), "files noticed when left out and when changed"); return not ok


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["list"]: F, none, _, _ = files(ROOT, *load(ROOT)); more = [x for x in unlisted(ROOT, ["Research/need_accuracy/" + x for x in load(ROOT)[1].DOCS]) if x not in F]; print(json.dumps(F, ensure_ascii=False, indent=1)); (none or more) and print("NOT THERE", none, "USED BUT NOT LISTED", more, file=sys.stderr); sys.exit(bool(none or more))
    if sys.argv[1:2] == ["try"] and len(sys.argv) == 3: sys.exit(attempt(os.path.abspath(sys.argv[2])))
    print(__doc__); sys.exit(2)
