#!/bin/sh
# after rg2.sh has ended with gate 76 on rg14 (machine busy: no attempt was made): wait for room, start rg14 again, then compare the 50 worlds. Any other exit stops.
B=/home/dev-ai/trellis-test; O=$B/probe_rg2; D=$B/shard_91/run_rg14; P="nice -n 19 $B/python/bin/python3.11 -u -I -B"; cd $O
until grep -qE "regress exit=0" rg2.out && grep -qE "rg14 exit=" rg2.out; do sleep 10; done
grep -q "rg14 exit=76" rg2.out || { echo "nothing to do"; exit 0; }
while :; do
  $P $D/repo/Scripts/host19_run.py $D rg14; r=$?; echo "$(date -u '+%F %T') rg14 exit=$r"
  [ $r -eq 76 ] || break; sleep 60
done
[ $r -eq 0 ] || exit $r
$P - "$D/repo/Scripts/ad4_cert_out_v2/rg14/checkpoint_v6.json" "clone/Scripts/ad4_cert_out_v2/rg14/checkpoint_v6_r5_2c58d3b8_complete.json" <<'PY'
import json, sys
a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:]); g = lambda x: {k: {f: v for f, v in e.items() if f != "closure_sha"} for k, e in x.items()}
print("compare worlds", len(a), len(b), "all values equal", g(a) == g(b), "differ", [k for k in a if g(a)[k] != g(b).get(k)]); sys.exit(g(a) != g(b))
PY
echo "compare rc=$?"
