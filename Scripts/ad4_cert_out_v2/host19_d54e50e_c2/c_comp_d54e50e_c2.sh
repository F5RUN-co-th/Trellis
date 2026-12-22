#!/bin/bash
# certify v2 comparators (c1restr · blk7 · 950 draws ต่อ variant) ใน run_d54e50e_c2 = fallback ของ gate 77 (freeze-commit plan §1) · จาก c_comp_d54e50e.sh เปลี่ยน run dir + ตรวจ env (chk_env_c2.py) + เก็บ sha ราย variant · check c1full อ่าน run_d54e50e (A-1) เหมือนเดิม
# usage: c_comp_d54e50e_c2.sh phase1 <variant> | all <variant> [--retry <key>] | final · variant บังคับระบุ (c1restr|blk7)
#   phase1 = chunk แรก (k 0..1) ของทุก series แล้วหยุด → ประกาศ cost ก่อนลงทุนที่เหลือ (แผน C5) · all = จนครบ + check ของ variant และ c1full · final = check ครบ 3 variant
# หยุดเมื่อ next ไม่ได้ key · runner rc ≠ 0 · label ≠ OK · ไม่ retry อัตโนมัติ (D-6) · output ไม่มี p/obs
# exit: 0 = งานของโหมดนั้นครบ · 2 = driver/argument/tool · 3 = libc6 security ค้าง · 4 = label ≠ OK · 5 = tee ล้ม · 6 = env ≠ env ของ Rec-4b (chk_env_c2.py) · อื่น = exit ของ next/runner/sweep/check → บรรทัด "=== STOP:" คือตัวแยกเหตุ
D=$(realpath "$0") || { echo "=== STOP: realpath ของ driver ไม่ได้"; exit 2; }
MODE=${1:-}; V=${2:-}; RETRY=()
case "$MODE" in
  phase1|all) case "$V" in c1restr|blk7) ;; *) echo "=== STOP: variant ต้องเป็น c1restr|blk7"; exit 2;; esac
     if [ $# -gt 2 ]; then { [ $# -eq 4 ] && [ "$3" = "--retry" ] && [ -n "$4" ]; } || { echo "=== STOP: argument เกินหรือผิด"; exit 2; }; RETRY=(--retry "$4"); fi;;
  final) [ $# -eq 1 ] || { echo "=== STOP: final ไม่รับ argument อื่น"; exit 2; };;
  *) echo "=== STOP: โหมดต้องเป็น phase1|all|final"; exit 2;;
esac
cd /home/dev-ai/trellis-test || { echo "=== STOP: cd /home/dev-ai/trellis-test ไม่ได้"; exit 2; }
PY=python/bin/python3.11; R=run_d54e50e_c2; R1=run_d54e50e; H=$R/repo/Scripts/host19_run.py; CP=cert_plan.py
sc=$(sha256sum < "$CP" | cut -c1-64); sd=$(sha256sum < "$D" | cut -c1-64)
[ ${#sc} -eq 64 ] && [ ${#sd} -eq 64 ] || { echo "=== STOP: sha256 ของ $CP หรือ driver ($D) ว่าง"; exit 2; }
echo "=== comp start $MODE $V $(TZ=UTC date '+%F %T') UTC · sha256 $CP $sc · driver $sd"
pol=$(LC_ALL=C apt-cache policy libc6) || { echo "=== STOP: apt-cache policy อ่านไม่ได้"; exit 2; }
inst=$(awk '/^  Installed:/{print $2}' <<<"$pol"); cand=$(awk '/^  Candidate:/{print $2}' <<<"$pol")
echo "libc6 installed=$inst candidate=$cand"
if [ "$inst" != "$cand" ]; then
  srcs=$(awk -v c="$cand" '/^  Version table:/{t=1;next} t&&(/^ \*\*\* /||/^     [^ ]/){v=($1=="***")?$2:$1; next} t&&v==c&&/^        [0-9]/{print $3}' <<<"$pol")
  echo "candidate sources: $(tr '\n' ' ' <<<"$srcs")"
  if grep -Eq -- '-security(/|$)' <<<"$srcs"; then echo "=== STOP: libc6 $cand (security) ค้างติดตั้ง → unattended จะติดตั้งรอบ timer ถัดไป · ไม่เริ่ม"; exit 3; fi
  echo "=== WARN: libc6 $cand มีเฉพาะ -updates (unattended ไม่ติดตั้ง) · เริ่มต่อ"
fi
ft=$(mktemp /home/dev-ai/trellis-test/compfront.XXXXXX) || { echo "=== STOP: mktemp ไฟล์ front ไม่ได้"; exit 2; }   # นอก run dir · ไม่ชน glob ของ runner (host19_run.py:297)
trap 'rm -f "$ft"' EXIT
final=0; HF=comp_c2_$V.sha256                                              # sha ของ chunk ราย variant นอก run dir (แผน §1)
if [ "$MODE" != final ]; then
  "$PY" -I -B chk_env_c2.py; erc=$?; [ $erc -eq 0 ] || { echo "=== STOP: chk_env exit=$erc"; exit 6; }   # env ≠ Rec-4b → ต้องรัน 3 draw ใหม่ก่อน
  if [ "$MODE" = all ] && [ -e "$HF" ]; then echo "=== STOP: $HF มีแล้ว ($V ครบแล้ว)"; exit 2; fi
fi
while [ "$MODE" != final ]; do
  out=$(nice -n 19 "$PY" -I -B "$CP" next "$R" --variant "$V" "${RETRY[@]}"); nrc=$?; RETRY=()
  grep -E '^(KEY|\[cert_plan\])' <<<"$out"
  if [ $nrc -eq 3 ]; then break; fi
  if [ $nrc -ne 0 ]; then final=$nrc; echo "=== STOP: next exit=$nrc"; break; fi
  key=$(sed -n 's/^KEY //p' <<<"$out")
  if ! grep -Eq "^$V/[a-z0-9]+/(-|[0-6])/[0-9]+/[0-9]+\$" <<<"$key"; then final=2; echo "=== STOP: key '$key' ไม่ใช่ของ $V"; break; fi
  if [ "$MODE" = phase1 ] && ! grep -Eq '/0/1$' <<<"$key"; then echo "=== phase1 ครบ $V · key ถัดไป $key (ยังไม่รัน)"; break; fi
  args=$(sed -n 's/^ARGS //p' <<<"$out")
  [ -n "$args" ] || { final=2; echo "=== STOP: ไม่มี ARGS ของ $key"; break; }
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
  echo "=== kill-orphan sweep"; "$PY" -I -B "$H" "$R" kill-orphan; final=$?; echo "sweep exit=$final"; [ $final -eq 0 ] || echo "=== STOP: kill-orphan sweep exit=$final"
  case "$MODE" in phase1) CK=(c1full);; all) CK=(c1full "$V");; final) CK=(c1full c1restr blk7);; esac
  for v in "${CK[@]}"; do
    rd=$R; [ "$v" = c1full ] && rd=$R1                                   # c1full อยู่ใน run dir ของ A-1 เท่านั้น
    nice -n 19 "$PY" -I -B "$CP" check "$rd" --variant "$v"; crc=$?; echo "check $v exit=$crc"
    if [ $crc -ne 0 ]; then echo "=== STOP: check $v exit=$crc"; [ $final -eq 0 ] && final=$crc; fi
  done
fi
if [ $final -eq 0 ] && [ "$MODE" = all ]; then
  sha256sum "$R/repo/Scripts/ad4_cert_out_v2/$V"/*.csv > "$HF.tmp" && mv "$HF.tmp" "$HF"; src=$?; echo "sha256 $HF: $(cat "$HF" 2>/dev/null | wc -l) chunk exit=$src"
  [ $src -eq 0 ] || { echo "=== STOP: sha256 ของ chunk ไม่ได้"; final=2; }
fi
echo "=== end lines"; for f in $R/run/*.log; do e=$(grep -h '^\[run\] end ' "$f" | tail -n1); echo "$(basename $f): ${e:-no end line}"; done
echo "=== gates"; ls $R/run/gate.*.rec 2>/dev/null || echo none
echo "=== comp end $MODE $V $(TZ=UTC date '+%F %T') UTC · driver exit=$final"
exit $final
