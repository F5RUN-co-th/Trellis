# audit 2 part 4 round 3 (2026-12-24) · written by the Engineer reviewer, rerun by Claude on .19 · usage: fl1_order_states.py <folder holding pre2011_seq.py of branch ev2n>
# enumerate every reachable state of the real pre2011_seq rules (4 cards, one base change allowed), then compare three ways the FL-1 runner could decide
import sys, itertools
sys.path.insert(0, sys.argv[1]); import pre2011_seq as Q
B = {1: "1" * 64, 2: "2" * 64}; H = "0" * 64
def tok(k, v): return f"{Q.NAMES[k]}-FREEZE sha256 {str(v) * 64}"
def low(k, v): return f"{Q.NAMES[k]}-STOP power 0.500 base {B[v]} sha256 {H}"
def cut(k): return f"{Q.NAMES[k]}-STOP other"
def mk(L, R, shot, k=None, v=None):
    return [dict(lines=(L[j],) if L[j] else (), now=tok(j, v) if j == k else None, base=B[v] if j == k else None,
                 res=None if R[j] is None else "เสีย" if R[j] == "bad" else dict(ok=R[j][0], base=B[R[j][1]], freeze="", later={i: (shot[i],) for i in range(j + 1, 4)})) for j in range(4)]
start = ((None,) * 4, (None,) * 4, None); seen = {start}; todo = [start]
while todo:
    L, R, shot = todo.pop(); nxt = []
    for k in range(4):
        for x in (tok(k, 1), tok(k, 2), low(k, 1), low(k, 2), cut(k)): nxt.append((L[:k] + (x,) + L[k + 1:], R, shot))
        if isinstance(R[k], tuple): nxt.append((L, R[:k] + ("bad",) + R[k + 1:], shot))
        for v in (1, 2):
            if not Q.decide(k, mk(L, R, shot, k, v)):
                for ok in (True, False): nxt.append((L, R[:k] + ((ok, v),) + R[k + 1:], L if shot is None else shot))
    for x in nxt:
        if x not in seen: seen.add(x); todo.append(x)
def good(r, b): return Q.got(r, "ok") is True and Q.got(r, "base") == b
def full(S, b):      # proposed predicate
    wd = lambda j: S[j]["res"] is None and Q.weak(Q.snap(S, j)) == b
    return good(S[0]["res"], b) and all(good(S[j]["res"], b) or wd(j) for j in (1, 2, 3))
def ms2only(S, b): return good(S[3]["res"], b)
def absent(S, b): return good(S[3]["res"], b) or S[3]["res"] is None and good(S[0]["res"], b)          # no MS2 file read as "withdrawn"
def cardnow(S, b): return good(S[3]["res"], b) or S[3]["res"] is None and good(S[0]["res"], b) and len(S[3]["lines"]) == 1 and Q.weak(S[3]["lines"]) == b   # current MS2 card line only
def truth(L, R, shot, v):
    if R[0] != (True, v) or shot is None: return False
    return all(R[j] == (True, v) or (R[j] is None and shot[j] == low(j, v)) for j in (1, 2, 3))
print("states", len(seen))
for n, f in (("MS2 file only", ms2only), ("missing MS2 file = withdrawn", absent), ("MS2 STOP line in card now", cardnow), ("full predicate", full)):
    over = under = same = 0; ex = None
    for L, R, shot in seen:
        for v in (1, 2):
            a, t = bool(f(mk(L, R, shot), B[v])), truth(L, R, shot, v)
            if a and not t: over += 1; ex = ex or (R, shot)
            elif t and not a: under += 1
            else: same += a
    print(f"{n}: opens wrongly {over} · blocks a legal case {under} · opens correctly {same}", ex if ex else "")
