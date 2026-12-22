#!/bin/bash
# certify v2 ขั้น A-1 (PRIMARY c1full · 1,150 draws) ใน run_d54e50e (spec host19_supervisor §14 A1-3′) · วน cert_plan.py next → host19_run.py cert_v2 → ทำซ้ำ
# หยุดเมื่อ next ไม่ได้ key (exit ≠ 0 · 3 = ครบ) หรือ runner rc ≠ 0 หรือ label ≠ OK · ไม่ retry อัตโนมัติ (D-6) · output ไม่มี p/obs (stdout ของ runner front · [cert_v2] ของ LOG · [cert_plan])
# exit (ทุกทางพิมพ์บรรทัด "=== STOP: <เหตุ>" ของตัวเอง · เลข exit ซ้อนกันได้ → บรรทัด STOP คือตัวแยกเหตุ ไม่ใช่เลข):
#   0  = A-1 ครบ (next 3) + kill-orphan sweep 0 + check PASS
#   2  = driver: realpath/cd/mktemp ไม่ได้ · sha256 ว่าง · apt-cache อ่านไม่ได้ · --retry ไม่มี key   |   3 = libc6 security ค้างติดตั้ง (ไม่เริ่ม)
#   next ≠ 0/3 → exit ของ next (2 tool · 10 รอ · 11 kill-orphan · 12 RETRY · 13 รายงานวิน)
#   runner rc ≠ 0 → rc ของ runner: 75 lock ไม่ว่าง / 76 ทรัพยากร (gate · ยังไม่ spawn · เรียก driver ใหม่ได้ next เสนอ key เดิม) ·
#     77 (gate อื่น/record/tool · ดู record) · 130 front ถูก interrupt (supervisor รันต่อ) · rc อื่น = rc ของ child ที่ส่งผ่าน (host19_state.py:540)
#   5  = tee ของ front ล้ม (ตรวจก่อน rc/label · output ไม่ครบ) · กรณีและผลของการเรียก driver ใหม่ → Plan/TRELLIS-010_host19_supervisor.md (driver c_d54e50e.sh · exit 5)
#   4  = runner rc 0 แต่ label ≠ OK   |   sweep ≠ 0 → exit ของ kill-orphan   |   check ≠ 0 → exit ของ check (1 violation · 2 tool)
# รันซ้ำหลังหยุด = เรียก driver ใหม่ (next อ่านสถานะจาก record) · RETRY = บันทึก Progress Log แล้ว `bash c_d54e50e.sh --retry <key>`
D=$(realpath "$0") || { echo "=== STOP: realpath ของ driver ไม่ได้"; exit 2; }   # ก่อน cd: $0 แบบ relative ใช้ไม่ได้หลัง cd
cd /home/dev-ai/trellis-test || { echo "=== STOP: cd /home/dev-ai/trellis-test ไม่ได้"; exit 2; }
PY=python/bin/python3.11; R=run_d54e50e; H=$R/repo/Scripts/host19_run.py; CP=cert_plan.py
RETRY=()
if [ "${1:-}" = "--retry" ]; then [ -n "${2:-}" ] || { echo "=== STOP: --retry ต้องมี key"; exit 2; }; RETRY=(--retry "$2"); fi
sc=$(sha256sum < "$CP" | cut -c1-64); sd=$(sha256sum < "$D" | cut -c1-64)
[ ${#sc} -eq 64 ] && [ ${#sd} -eq 64 ] || { echo "=== STOP: sha256 ของ $CP หรือ driver ($D) ว่าง"; exit 2; }
echo "=== A-1 start $(TZ=UTC date '+%F %T') UTC · sha256 $CP $sc · driver $sd"
# libc6 อ่านอย่างเดียว (= r_d54e50e.sh บรรทัด 9-18 · archive host19_d54e50e_ra · ไม่แก้ไฟล์นั้น)
pol=$(LC_ALL=C apt-cache policy libc6) || { echo "=== STOP: apt-cache policy อ่านไม่ได้"; exit 2; }
inst=$(awk '/^  Installed:/{print $2}' <<<"$pol"); cand=$(awk '/^  Candidate:/{print $2}' <<<"$pol")
echo "libc6 installed=$inst candidate=$cand"
if [ "$inst" != "$cand" ]; then
  srcs=$(awk -v c="$cand" '/^  Version table:/{t=1;next} t&&(/^ \*\*\* /||/^     [^ ]/){v=($1=="***")?$2:$1; next} t&&v==c&&/^        [0-9]/{print $3}' <<<"$pol")
  echo "candidate sources: $(tr '\n' ' ' <<<"$srcs")"
  if grep -Eq -- '-security(/|$)' <<<"$srcs"; then echo "=== STOP: libc6 $cand (security) ค้างติดตั้ง → unattended จะติดตั้งรอบ timer ถัดไป · ไม่เริ่ม"; exit 3; fi
  echo "=== WARN: libc6 $cand มีเฉพาะ -updates (unattended ไม่ติดตั้ง) · เริ่มต่อ"
fi
ft=$(mktemp /home/dev-ai/trellis-test/a1front.XXXXXX) || { echo "=== STOP: mktemp ไฟล์ front ไม่ได้"; exit 2; }   # นอก run dir · ไม่ชน glob ของ runner (host19_run.py:297)
trap 'rm -f "$ft"' EXIT
final=0
while :; do
  out=$(nice -n 19 "$PY" -I -B "$CP" next "$R" "${RETRY[@]}"); nrc=$?; RETRY=()
  grep -E '^(KEY|\[cert_plan\])' <<<"$out"
  if [ $nrc -eq 3 ]; then break; fi
  if [ $nrc -ne 0 ]; then final=$nrc; echo "=== STOP: next exit=$nrc"; break; fi
  args=$(sed -n 's/^ARGS //p' <<<"$out")
  echo "=== cert_v2 $args $(TZ=UTC date '+%F %T')"
  "$PY" -u -I -B "$H" "$R" cert_v2 $args | tee "$ft"; ps=("${PIPESTATUS[@]}"); rc=${ps[0]}   # -u = front ไม่ buffer → tee สตรีมระหว่างรอ · stdout ของ front = [run]/[abort] เท่านั้น (supervisor stdout=DEVNULL host19_run.py:524)
  if [ "${ps[1]}" -ne 0 ]; then final=5; echo "=== STOP: tee exit=${ps[1]} (runner rc=${ps[0]})"; break; fi   # ก่อน rc/label: output ไม่ครบ = ตัดสินจาก res ไม่ได้
  res=$(cat "$ft")
  log=$(sed -n 's/^\[run\] end .* log=\(\S*\)$/\1/p' <<<"$res")
  [ -n "$log" ] && grep -h '^\[cert_v2\] ' "$R/run/$log"
  if [ $rc -ne 0 ]; then final=$rc; echo "=== STOP: cert_v2 rc=$rc"; break; fi
  if ! grep -q '^\[run\] label verdict=OK ' <<<"$res"; then final=4; echo "=== STOP: label ≠ OK"; break; fi
done
if [ $final -eq 0 ]; then
  echo "=== kill-orphan sweep"; "$PY" -I -B "$H" "$R" kill-orphan; src=$?; echo "sweep exit=$src"; [ $src -eq 0 ] || echo "=== STOP: kill-orphan sweep exit=$src"
  nice -n 19 "$PY" -I -B "$CP" check "$R"; crc=$?; echo "check exit=$crc"; [ $crc -eq 0 ] || echo "=== STOP: check exit=$crc"
  final=$src; [ $final -eq 0 ] && final=$crc                    # ค่าแรกที่ไม่ใช่ 0 ใน {sweep, check}
fi
echo "=== end lines"; for f in $R/run/*.log; do e=$(grep -h '^\[run\] end ' "$f" | tail -n1); echo "$(basename $f): ${e:-no end line}"; done
echo "=== gates"; ls $R/run/gate.*.rec 2>/dev/null || echo none
echo "=== A-1 end $(TZ=UTC date '+%F %T') UTC · driver exit=$final"
exit $final
