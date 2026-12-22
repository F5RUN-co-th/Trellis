#!/bin/sh
# final code of the parallel rg14: fixture beside preflight+regress of a full-size run dir, then rg14 (runner), then compare the 50 worlds with the archived one-at-a-time result. Stops at the first failure (no retry).
B=/home/dev-ai/trellis-test; O=$B/probe_rg2; D=$B/shard_91/run_rg14; P="nice -n 19 $B/python/bin/python3.11 -u -I -B"; cd $O
$P clone/Scripts/ad4_rg14_fixture.py > fixture.out 2>&1 & f=$!
$P clone/Scripts/host19_accept.py --selftest > acc.out 2>&1; echo "accept rc=$?"; $P clone/Scripts/host19_accept.py --mutation > mut.out 2>&1; echo "mutation rc=$?"
one() { nice -n 19 $B/python/bin/python3.11 -I -B $D/repo/Scripts/host19_run.py $D $1; r=$?; echo "$(date -u '+%F %T') $1 exit=$r"; [ $r -eq 0 ] || exit $r; }
one preflight; one regress
wait $f; r=$?; echo "fixture rc=$r"; [ $r -eq 0 ] || exit 1
one rg14
$P - "$D/repo/Scripts/ad4_cert_out_v2/rg14/checkpoint_v6.json" "clone/Scripts/ad4_cert_out_v2/rg14/checkpoint_v6_r5_2c58d3b8_complete.json" <<'PY'
import json, sys
a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:]); g = lambda x: {k: {f: v for f, v in e.items() if f != "closure_sha"} for k, e in x.items()}
print("compare worlds", len(a), len(b), "all values equal", g(a) == g(b), "differ", [k for k in a if g(a)[k] != g(b).get(k)]); sys.exit(g(a) != g(b))
PY
echo "compare rc=$?"
