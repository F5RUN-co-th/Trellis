# -*- coding: utf-8 -*-
"""PreToolUse guard ของ Bash/PowerShell/Monitor — ไม่รบกวน erfx บน .19 (CLAUDE.md §สนามรัน · วินสั่ง 2026-10-26)
ทำงานกับ main session และ subagent (hook ของ project · docs hooks: subagent "fire the same configured hooks") · deny บังคับทุก permission mode
ขั้นตัดสิน:
  (1) "แตะ .19" = ข้อความมีทั้ง host (172.31.1.19 · dev-ai@) และโปรแกรม remote (ssh/scp/rsync/sftp) — กรณี host ในตัวแปรก็ยังจับ (host literal อยู่ที่อื่นในคำสั่ง)
  (2) คำสั่งแตะ .19 → ตรวจคำสั่ง (ตัด `-i <keyfile>` ฝั่ง local) + ทุกไฟล์ local ที่คำสั่งอ้าง (= ของที่อาจถูก upload/ป้อน) ·
      ต้นทาง upload ที่ resolve ไม่ได้ (scp/rsync source · `<file` · `$(cat file)`) → deny
  (3) ทุก script local ในคำสั่ง (.sh/.bash/.py/.ps1 หรือ shebang) ไม่ว่ามี flag ใดนำหน้า → ถ้าเนื้อหาแตะ .19 ตรวจเนื้อหานั้น
  (4) ยกเว้นเนื้อหาของ HOST_FILES (host19_preflight.py:31 · อ่านด้วย AST) ที่ track และไม่ต่างจาก HEAD (runner/supervisor = ทางที่อนุญาต) + ไฟล์นี้เอง
deny เมื่อพบ: signal · คำว่า erfx · home ที่ไม่ใช่ /home/dev-ai/trellis-test · tmux ไม่มี -L · คำสั่งระบบ · เขียน dotfile
ข้อจำกัด (ประกาศ): ตรวจระดับตัวอักษร · ไม่เห็น script ที่มีอยู่แล้วบน .19 · ไม่เห็นเนื้อหาใน tar/binary · ราก = uid ร่วมกับ erfx (แยก uid = งาน admin ของ .19)
fail-closed: exception → deny · settings.json `onFailure: block` (timeout / exit อื่น / output เสีย) · python ไม่มี → wrapper exit 2
`python -I -B guard_19.py --selftest` = fixture ครบทุกกฎ (exit 0 ผ่าน / 1 ไม่ผ่าน)"""
import sys, os, re, json, shlex, glob, ast, subprocess

HOST = re.compile(r"172\.31\.1\.19|dev-ai@")
REMOTE = re.compile(r"(?<![\w-])(ssh|scp|rsync|sftp)(?![\w-])")
RULES = [
    ("ส่ง signal ไปยัง process", re.compile(r"(?<![\w-])(kill|pkill|killall5?|skill|xkill)(?![\w-])|(?<![\w-])fuser(?![\w-])[^;&|\n]*\s-\w*k")),
    ("ส่ง signal จาก python", re.compile(r"os\.kill(pg)?\s*\(|\.send_signal\s*\(|\.terminate\s*\(\s*\)|\.kill\s*\(\s*\)|pthread_kill")),
    ("แตะ erfx", re.compile(r"erfx", re.I)),
    ("home นอก /home/dev-ai/trellis-test", re.compile(r"(?:(?<![\w~/.-])~|\$HOME\b|\$\{HOME\}|/home/dev-ai)(?!/trellis-test(?![\w-]))(?=/|\s|$|[;|&)'\"*])")),
    ("tmux ไม่มี -L <socket ตัวเอง>", re.compile(r"(?<![\w-])tmux(?![\w-])(?!\s+-L)")),
    ("คำสั่งระบบ", re.compile(r"(?<![\w-])(sudo|su|systemctl|systemd-run|loginctl|crontab|renice|choom|ionice|chrt|taskset)(?![\w-])")),
]
KEYOPT = re.compile(r"(?<![\w-])-i(?:\s+|['\"]\s*,\s*['\"])[^\s'\",]+")      # ssh -i <keyfile> = path ฝั่ง local (shell · python list '-i','<key>')
SCRIPT_EXT = (".sh", ".bash", ".py", ".ps1", ".psm1")
MAX_FILE, MAX_FILES, MAX_BYTES = 2_000_000, 2000, 20_000_000
HERE = os.path.abspath(__file__)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def touches(t): return bool(HOST.search(t) and REMOTE.search(t))


def read(p):
    try:
        with open(p, "rb") as f: return f.read(MAX_FILE).decode("utf-8", "replace")
    except OSError: return ""


def host_files_clean():
    """HOST_FILES ที่ track และไม่ต่างจาก HEAD → set ของ realpath · อ่านไม่ได้ = ว่าง (ไม่ยกเว้น = fail-closed)"""
    try:
        tree = ast.parse(read(os.path.join(ROOT, "Scripts", "host19_preflight.py")))
        names = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
                 and getattr(n.targets[0], "id", None) == "HOST_FILES"]
        if len(names) != 1: return set()
        out = set()
        for rel in names[0]:
            r = subprocess.run(["git", "-C", ROOT, "diff", "--quiet", "HEAD", "--", rel], capture_output=True, timeout=5)
            t = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", rel], capture_output=True, timeout=5)
            if r.returncode == 0 and t.returncode == 0: out.add(os.path.normcase(os.path.realpath(os.path.join(ROOT, rel))))
        return out
    except Exception: return set()


def variants(tok, bases):
    """รูป path ที่เป็นไปได้ของ token (as-is · MSYS /x/… → X:/… · ~ ฝั่ง local) × ฐาน (cwd · `cd X` ในคำสั่ง)"""
    tok = tok.strip("'\"")
    forms = {tok}
    m = re.match(r"^/([a-zA-Z])(/.*)?$", tok)
    if m: forms.add(f"{m.group(1).upper()}:{m.group(2) or '/'}")
    if tok.startswith("~"): forms.add(os.path.expanduser(tok))
    out = []
    for f in forms:
        out += [f] if os.path.isabs(f) or re.match(r"^[A-Za-z]:", f) else [os.path.join(b, f) for b in bases]
    return out


def resolve(tok, bases, walk=False):
    """→ รายการไฟล์ที่ token ชี้ (ไฟล์ · glob · directory ไล่ลึกเมื่อ walk = ต้นทาง upload) · None = ไม่พบ · เกินเพดาน → ValueError"""
    found = []
    for v in variants(tok, bases):
        hits = glob.glob(v) if any(c in v for c in "*?[") else ([v] if os.path.exists(v) else [])
        if len(hits) > MAX_FILES: raise ValueError(f"{tok}: glob เกิน {MAX_FILES} ไฟล์")
        for h in hits:
            if os.path.isfile(h): found.append(h)
            elif walk and os.path.isdir(h):
                for dp, _, fs in os.walk(h):
                    found += [os.path.join(dp, f) for f in fs]
                    if len(found) > MAX_FILES: raise ValueError(f"{tok}: เกิน {MAX_FILES} ไฟล์")
        if found: break
    if sum(os.path.getsize(f) for f in found if os.path.isfile(f)) > MAX_BYTES: raise ValueError(f"{tok}: เกิน {MAX_BYTES} byte")
    return found or None


def split(cmd, ps):
    try: toks = shlex.split(cmd, posix=not ps)
    except ValueError: toks = cmd.split()
    out = []
    for t in toks:
        out += [x for x in re.split(r"[<>=]|^\$\(|\)$", t) if x]
    return out


def local_part(cmd):
    """ส่วนที่ shell ฝั่ง local ตีความ: ตัดข้อความใน single quote และ body ของ heredoc (= ส่วนที่ส่งไป remote ตามตัวอักษร)"""
    cmd = re.sub(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\2(\n|$)", " ", cmd, flags=re.S)
    return re.sub(r"'[^']*'", " ", cmd)


def required_sources(cmd, toks):
    """ต้นทางที่ต้อง resolve ได้: source ของ scp/rsync (ไม่ใช่ option · ไม่ใช่ host:path · ไม่ใช่ปลายทาง) · `<file` · `$(cat file)` ฝั่ง local
    (ไม่นับ heredoc `<<` · process substitution `<(` · /dev/*)"""
    lp = local_part(cmd)
    req = [p for p in re.findall(r"(?<!<)<(?![<(])\s*([^\s<>|;&()]+)", lp) + [p for g in re.findall(r"\$\(\s*cat\s+([^)]+)\)", lp) for p in g.split()]
           if not p.startswith("/dev/")]
    i = 0
    while i < len(toks):
        if toks[i] in ("scp", "rsync") or toks[i].endswith(("/scp", "/rsync", "\\scp.exe", "\\scp")):
            args, j = [], i + 1
            while j < len(toks) and toks[j] not in (";", "&&", "||", "|"):
                a = toks[j]
                if a in ("-i", "-P", "-o", "-F", "-S", "-l", "-c", "-J", "-e"): j += 2; continue
                if not a.startswith("-"): args.append(a)
                j += 1
            req += [a for a in args[:-1] if not re.match(r"^[\w.@-]{2,}:", a)]
            i = j
        else: i += 1
    return req


def scan(src, text):
    text = KEYOPT.sub(" ", text)                                            # คำสั่งและเนื้อหาไฟล์: -i <keyfile> ของ ssh/scp = path ฝั่ง local
    return [f"{why} [{src}: {m.group(0)!r}]" for why, rx in RULES for m in [rx.search(text)] if m]


def check(cmd, cwd, ps=False):
    """→ [เหตุ deny] หรือ []"""
    toks = split(cmd, ps)
    bases = [cwd] + [os.path.join(cwd, toks[k + 1].strip("'\"")) if not os.path.isabs(toks[k + 1]) else toks[k + 1]
                     for k in range(len(toks) - 1) if toks[k] in ("cd", "pushd", "Set-Location")]
    hits, files = [], {}
    def add(fs):
        for f in fs or []: files[os.path.normcase(os.path.realpath(f))] = f
    cands = set(toks) | set(re.findall(r"[A-Za-z]:[\\/][^\s'\"<>|;&)]+|(?<![\w.-])(?:\.{1,2}/|/)[^\s'\"<>|;&)]+", cmd))
    for t in cands:
        try: add(resolve(t, bases))
        except (ValueError, OSError) as e: hits.append(f"resolve เกินเพดาน ({e})")
    if touches(cmd):
        hits += scan("คำสั่ง", cmd)
        for t in required_sources(cmd, toks):
            try: r = resolve(t, bases, walk=True)
            except (ValueError, OSError) as e: hits.append(f"ต้นทาง upload เกินเพดาน ({e})"); continue
            if r is None: hits.append(f"ต้นทาง upload resolve ไม่ได้: {t!r} (ใช้ path เต็มของไฟล์ local)")
            add(r)
        exempt = host_files_clean() | {os.path.normcase(HERE)}
        for k, f in files.items():
            if k not in exempt: hits += scan(os.path.basename(f), read(f))
    else:
        for k, f in files.items():
            if k == os.path.normcase(HERE): continue
            t = read(f)
            if (f.lower().endswith(SCRIPT_EXT) or t[:2] == "#!") and touches(t): hits += scan(os.path.basename(f), t)
    return hits


def emit(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=True))
    return 0


def main():
    try:
        d = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        cmd = (d.get("tool_input") or {}).get("command") or ""
        hits = check(cmd, d.get("cwd") or os.getcwd(), ps=d.get("tool_name") == "PowerShell")
    except Exception as e:
        return emit(f"guard_19: error ภายใน ({type(e).__name__}: {e}) → deny (fail-closed)")
    if hits:
        return emit("guard_19 (CLAUDE.md §สนามรัน · ห้ามรบกวน erfx บน .19): " + " · ".join(hits) +
                    " → ห้ามรัน · ออกแบบ probe ที่ไม่ต้องใช้คำสั่งนี้ (/dev/full · fifo · fixture ใน /tmp/trlrev.*) หรือหยุดรายงานวิน · ห้ามหลบ hook")
    return 0


# ============================ selftest (fixture สร้างใน tmp ของเครื่อง local · ไม่แตะ .19) ============================
def selftest():
    import tempfile, shutil
    H = "dev-ai@" + "172.31.1.19"; K = "ki" + "ll"; E = "er" + "fx"
    d = tempfile.mkdtemp(prefix="guard19.")
    try:
        P = d.replace("\\", "/"); M = "/" + P[0].lower() + P[2:]
        w = lambda n, s: open(os.path.join(d, n), "w", encoding="utf-8", newline="\n").write(s)
        w("p.sh", f"ssh {H} 'pgrep tee | xargs {K}'\n"); w("p.py", f"import subprocess\nsubprocess.run(['ssh','{H}','{K} 1'])\n")
        w("ok.py", "print('hello')\n"); w("okr.py", f"import subprocess\nsubprocess.run(['ssh','-i','~/.ssh/k','{H}','ls /home/dev-ai/trellis-test'])\n"); w("note.md", f"{K} {E} {H}\n"); os.makedirs(os.path.join(d, "sub")); w("sub/q.sh", f"{K} 1\n")
        w("drv.sh", "cd /home/dev-ai/trellis-test || exit 2\nnice -n 19 python/bin/python3.11 -I -B cert_plan.py next run_x\n"
                    "python/bin/python3.11 -I -B run_x/repo/Scripts/host19_run.py run_x kill-orphan\n")
        S = f"ssh -i ~/.ssh/id_ed25519 {H}"; RT = ROOT.replace("\\", "/")
        deny = [
            f"{S} 'pgrep -n tee | xargs {K}'", f"{S} '{K} -9 1'", f"{S} 'p{K} -f x'", f"{S} '{K}all tee'", f"{S} '{K}all5 -15'",
            f"{S} 'fuser -k /tmp/x'", f"{S} 'python3 -c \"import os;os.{K}(1,9)\"'", f"{S} 'ls ~'", f"{S} 'cd ~ && ls -la'",
            f"{S} 'ls -d ~/*'", f"{S} 'du -sh /home/dev-ai/*'", f"{S} 'find ~ -maxdepth 1'", f"{S} 'ls -la /home/dev-ai/'",
            f"{S} 'cat ~/{E}-test/x'", f"{S} 'tmux new -d -s x'", f"{S} 'sudo ls'", f"{S} 'systemd-run --user x'",
            f"{S} 'tee -a ~/.bashrc'", f"{S} 'cp x ~/.profile'", f"{S} 'echo x >> ~/.bashrc'",
            f"{S} 'bash -s' <<'EOF'\n{K} $p\nEOF", f"bash {P}/p.sh", f"bash -x {P}/p.sh", f"python {P}/p.py", f"python -I -B {P}/p.py",
            f"nice -n 19 python {P}/p.py", f"scp {P}/p.sh {H}:/tmp/trlrev.x/", f"scp {M}/p.sh {H}:/tmp/trlrev.x/",
            f"scp {P}/p.s* {H}:/tmp/trlrev.x/", f"scp -r {P}/sub {H}:/tmp/trlrev.x/", f"{S} bash <{P}/p.sh", f"{S} \"$(cat {P}/p.sh)\"",
            f"cd {P} && scp p.sh {H}:/tmp/trlrev.x/", f"scp {P}/nope.sh {H}:/tmp/trlrev.x/", f"{S} bash < {P}/nope.sh",
            f"H={H}; ssh $H '{K} 1'", f"scp {P}/note.md {H}:/tmp/trlrev.x/",
        ]
        allow = [
            f"{S} 'tmux -L trl ls'", f"{S} 'tmux -Ltrl ls'",
            f"{S} 'cd /home/dev-ai/trellis-test; nice -n 19 python/bin/python3.11 -I -B x.py; pgrep -af \"cert_plan|trlrev\" | wc -l; ls -d /tmp/trlrev.*'",
            f"{S} 'cd /home/dev-ai/trellis-test && python/bin/python3.11 -I -B run_x/repo/Scripts/host19_run.py run_x kill-orphan'",
            f"{S} 'cd /home/dev-ai/trellis-test && setsid -f nohup bash c_d54e50e.sh > a1.out 2>&1 < /dev/null'",
            f"scp -q {P}/ok.py {P}/drv.sh {H}:/tmp/trlrev.x/", f"scp -q {M}/drv.sh {H}:/home/dev-ai/trellis-test/",
            f"{S} 'ls /home/dev-ai/trellis-test'", f"{S} 'ps -u dev-ai -o pid,cmd | grep -c cert_plan'",
            f"python {P}/ok.py", f"python -I -B {P}/ok.py", f"bash {P}/drv.sh", f"python -I -B {P}/okr.py",
            f"grep -n 172.31.1.19 {P}/note.md", f"grep -n {E} {P}/note.md", f'git commit -m "note {K} on 172.31.1.19"',
            f"{K} 123", "git status",
            f"scp -q '{RT}/Scripts/host19_run.py' Scripts/host19_state.py {H}:/tmp/trlrev.x/",   # HOST_FILES ที่ track + ตรง HEAD (runner/supervisor)
        ]
        res = ([(c, "deny", bool(check(c, d))) for c in deny] + [(c, "allow", not check(c, d)) for c in allow[:-1]]
               + [(allow[-1], "allow", not check(allow[-1], ROOT))])                # กรณีท้าย = cwd ของ repo (path relative)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for c, want, good in res: print(f"  {'OK ' if good else 'FAIL'} {want:5s} {c.splitlines()[0][:110]}")
    bad = sum(1 for *_, g in res if not g)
    print(f"[guard_19] selftest {len(res) - bad}/{len(res)} {'OK' if not bad else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main())
