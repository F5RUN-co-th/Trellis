#!/bin/bash
# R-A ของ run dir ใหม่ run_d54e50e_c2 = fallback ของ gate 77 จาก libc6 (แผน freeze-commit §1) · package เดียวกับ run_d54e50e (manifest เดียวกัน) · preflight → regress → rg14 → pilot · หยุดเมื่อ exit ≠ 0 (ไม่ retry อัตโนมัติ)
# ก่อนเริ่ม: เช็ค libc6 ค้างอัปเกรดแบบอ่านอย่างเดียว (spec §13 S-13/#6 · ไม่แตะระบบ) · candidate ≠ installed ∧ มี source -security (รวม ESM) → ไม่เริ่ม exit 3
# exit ของ driver = rc ของขั้นที่ล้ม (0 = ครบทุกขั้น) · 3 = libc6 security ค้าง (operator สั่งใหม่หลังรอบ timer)
cd /home/dev-ai/trellis-test || exit 2
PY=python/bin/python3.11; R=run_d54e50e_c2; H=$R/repo/Scripts/host19_run.py
run() { "$PY" -I -B "$H" "$R" "$@"; }
echo "=== R-A start $(TZ=UTC date '+%F %T') UTC"
pol=$(LC_ALL=C apt-cache policy libc6) || { echo "=== STOP: apt-cache policy อ่านไม่ได้"; exit 2; }
inst=$(awk '/^  Installed:/{print $2}' <<<"$pol"); cand=$(awk '/^  Candidate:/{print $2}' <<<"$pol")
echo "libc6 installed=$inst candidate=$cand"
if [ "$inst" != "$cand" ]; then
  # source ทุกบรรทัดใต้ version ของ candidate ใน Version table (ไม่ใช่แค่บรรทัดแรก · -updates แสดงก่อน -security)
  srcs=$(awk -v c="$cand" '/^  Version table:/{t=1;next} t&&(/^ \*\*\* /||/^     [^ ]/){v=($1=="***")?$2:$1; next} t&&v==c&&/^        [0-9]/{print $3}' <<<"$pol")   # dry-test .19 10-23: sec→yes · upd-only→no
  echo "candidate sources: $(tr '\n' ' ' <<<"$srcs")"
  if grep -Eq -- '-security(/|$)' <<<"$srcs"; then echo "=== STOP: libc6 $cand (security) ค้างติดตั้ง → unattended จะติดตั้งรอบ timer ถัดไป · ไม่เริ่ม"; exit 3; fi
  echo "=== WARN: libc6 $cand มีเฉพาะ -updates (unattended ไม่ติดตั้ง) · เริ่มต่อ"
fi
final=0
for m in preflight regress rg14 pilot; do
  echo "=== $m $(TZ=UTC date '+%F %T')"; run $m; rc=$?; echo "$m exit=$rc"
  if [ $rc -ne 0 ]; then echo "=== STOP: $m exit=$rc"; final=$rc; break; fi
done
echo "=== kill-orphan sweep"; run kill-orphan; echo "sweep exit=$?"
echo "=== end lines"; for f in $R/run/*.log; do echo "$(basename $f): $(tail -n1 $f)"; done
echo "=== gates"; ls $R/run/gate.*.rec 2>/dev/null || echo none
echo "=== R-A end $(TZ=UTC date '+%F %T') UTC · driver exit=$final"
exit $final
