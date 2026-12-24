# FL-2: every reachable state of the four pre-2011 cards (fl1_order_states.py) against fl2_confirm.opened · usage: fl2_order_states.py <Scripts folder>
import os, sys
sys.path[:0] = [sys.argv[1], os.path.dirname(os.path.abspath(__file__))]
import fl1_order_states as E, fl2_confirm as F
n = [0, 0, 0]
for L, R, shot in E.seen:
    for v in (1, 2): a, t = F.opened(E.mk(L, R, shot), E.B[v]), E.truth(L, R, shot, v); n[0] += a and not t; n[1] += t and not a; n[2] += a and t
print(f"fl2_confirm.opened: opens wrongly {n[0]} · blocks a legal case {n[1]} · opens correctly {n[2]}"); sys.exit(1 if n[0] or n[1] or not n[2] else 0)
