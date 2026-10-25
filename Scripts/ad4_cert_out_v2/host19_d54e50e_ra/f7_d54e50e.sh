#!/bin/bash
# F-7 (spec §13 · ลงทะเบียนก่อนรัน ใน d54e50e): pilot chunk ของ run dir เดิม vs ใหม่ · ไม่แสดงเนื้อหา chunk (RI-5 card :145)
# พิมพ์เฉพาะ sha / จำนวนบรรทัด / ชื่อ key / ผลเทียบ True-False · fp = S.fp ของ host19_state.py (ฟังก์ชันเดียวกับ judge · ไม่นิยามซ้ำ)
# usage (บน .19 ใต้ /home/dev-ai/trellis-test · นอก run dir): bash f7_d54e50e.sh run_c81b4cf run_d54e50e > f7_d54e50e.out
set -euo pipefail
A=$1; B=$2; PY=python/bin/python3.11; C=repo/Scripts/ad4_cert_out_v2/c1full/h0pilot_0_30.csv
echo "=== F-7 $(TZ=UTC date '+%F %T') UTC · A=$A · B=$B"
for R in "$A" "$B"; do   # คำสั่งตามตัวอักษรของ spec: tail -n +3 <chunk> | sha256sum
  echo "$R rows $(tail -n +3 "$R/$C" | sha256sum | cut -c1-64) · lines $(tail -n +3 "$R/$C" | wc -l) · file $(sha256sum < "$R/$C" | cut -c1-64)"
done
nice -n 19 "$PY" -I -B - "$A" "$B" "$C" <<'EOF'
import sys, json, glob
A, B, C = sys.argv[1:4]
sys.path.insert(0, B + "/repo/Scripts"); import host19_state as S
hdr = {R: json.loads(open(R + "/" + C, "rb").readline()[2:]) for R in (A, B)}
print("header keys only-A", sorted(set(hdr[A]) - set(hdr[B])), "only-B", sorted(set(hdr[B]) - set(hdr[A])),
      "value-diff", sorted(k for k in set(hdr[A]) & set(hdr[B]) if hdr[A][k] != hdr[B][k]))
for R in (A, B): print(R, "header git_head=='n/a'", hdr[R].get("git_head") == "n/a", "· dirty==-1", hdr[R].get("dirty") == -1)
V = {R: sorted(glob.glob(R + "/run/venue.*.json")) for R in (A, B)}
fp = {R: [S.fp({"venue": json.load(open(p))}) for p in V[R]] for R in (A, B)}
print("FP_KEYS", list(S.FP_KEYS))
for R in (A, B): print(R, "venue", len(V[R]), "· fp intra-equal", all(f == fp[R][0] for f in fp[R]))
d = sorted({k for a in fp[A] for b in fp[B] for k in S.FP_KEYS if a.get(k) != b.get(k)})
print("fp keys differing across runs (ทุกคู่", len(fp[A]), "x", len(fp[B]), ")", d)
EOF
echo "=== F-7 end exit=0"
