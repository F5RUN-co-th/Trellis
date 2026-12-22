#!/bin/bash
# ทดสอบ c_comp_d54e50e_c2.sh ด้วยตัวแทนใน /tmp/trlrev.comp.XXXXXX · driver จริง เปลี่ยนเฉพาะ path ของ cd · ไม่แตะ run dir จริง · ไม่ส่ง signal
S=$(realpath "$(dirname "$0")"); T=$(mktemp -d /tmp/trlrev.comp.XXXXXX) || exit 2; trap 'rm -rf "$T"' EXIT; bad=0; n=0
mkdir -p "$T/python/bin" "$T/run_d54e50e_c2/run" "$T/run_d54e50e_c2/repo/Scripts" "$T/bin"; echo x > "$T/cert_plan.py"; for v in c1restr blk7; do mkdir -p "$T/run_d54e50e_c2/repo/Scripts/ad4_cert_out_v2/$v"; echo x > "$T/run_d54e50e_c2/repo/Scripts/ad4_cert_out_v2/$v/a.csv"; done
sed "s#/home/dev-ai/trellis-test#$T#g" "$S/c_comp_d54e50e_c2.sh" > "$T/c.sh"
cat > "$T/bin/apt-cache" <<'X'
#!/bin/bash
printf 'libc6:\n  Installed: 1\n  Candidate: 1\n'
X
cat > "$T/python/bin/python3.11" <<'X'
#!/bin/bash
echo "$*" >> calls; a="$*"; n=$(cat n)
h() { grep -Eq -- "$1" <<<"$a"; }
if h "chk_env_c2.py"; then exit ${ENVRC:-0}
elif h "cert_plan.py next"; then
   [ -n "$NEXT" ] && { echo "[cert_plan] next X"; exit $NEXT; }
   v=$(sed -n 's/.*--variant \([a-z0-9]*\).*/\1/p' <<<"$a"); [ -n "$WRONG" ] && v=c1full
   if [ $n -lt 10 ]; then k=$v/s$n/-/0/1; elif [ $n -lt 13 ]; then k=$v/s$n/-/1/26; else echo "[cert_plan] next DONE"; exit 3; fi
   echo "KEY $k"; [ -n "$NOARGS" ] || echo "ARGS a b"; exit 0
elif h "cert_plan.py check"; then [ -n "$FAILCK" ] && h "--variant $FAILCK\$" && exit 1; exit 0
elif h "kill-orphan"; then exit ${SWEEP:-0}
elif h " cert_v2 "; then echo $((n+1)) > n; echo "[run] label verdict=${LABEL:-OK} x"; exit ${RUNRC:-0}; fi
exit 9
X
chmod +x "$T/bin/apt-cache" "$T/python/bin/python3.11"
t() { # ชื่อ · rc ที่ต้องได้ · จำนวน cert_v2 ที่ต้องรัน · ข้อความที่ต้องมี · env · args
  local name=$1 rc=$2 runs=$3 txt=$4 envs=$5; shift 5; n=$((n+1)); echo 0 > "$T/n"; : > "$T/calls"; [ -n "$KEEP" ] || rm -f "$T"/comp_c2_*.sha256
  out=$(env PATH="$T/bin:$PATH" "$envs" bash "$T/c.sh" "$@" 2>&1); g=$?; r=$(grep -c ' cert_v2 ' "$T/calls")
  if [ $g -eq $rc ] && [ $r -eq $runs ] && grep -qF -- "$txt" <<<"$out"; then echo "  OK  $name"; else bad=$((bad+1)); echo "  BAD $name rc=$g runs=$r"; tail -n 6 <<<"$out"; fi; }
t phase1 0 10 "phase1 ครบ c1restr" A=1 phase1 c1restr
t all 0 13 "check blk7 exit=0" A=1 all blk7
t final 0 0 "check blk7 exit=0" A=1 final
t retry 0 13 "comp end" A=1 all c1restr --retry k
[ "$(grep -c -- '--retry k' "$T/calls")" = 1 ] || { bad=$((bad+1)); echo "  BAD --retry ต้องส่งครั้งเดียว"; }
[ "$(grep -c 'next run_d54e50e_c2 --variant c1restr' "$T/calls")" = 14 ] || { bad=$((bad+1)); echo "  BAD next ทุกครั้งต้องมี --variant"; }
[ "$(grep -c 'check run_d54e50e --variant c1full$' "$T/calls")" = 1 ] || { bad=$((bad+1)); echo "  BAD check c1full ต้องอ่าน run dir ของ A-1"; }
[ "$(grep -c 'check run_d54e50e_c2 --variant c1restr$' "$T/calls")" = 1 ] || { bad=$((bad+1)); echo "  BAD check variant ต้องอ่าน run dir ใหม่"; }
KEEP=1 t all-twice 2 0 "ครบแล้ว" A=1 all c1restr
t sha 0 13 "sha256 comp_c2_blk7.sha256: 1 chunk exit=0" A=1 all blk7
t env-diff 6 0 "STOP: chk_env exit=1" ENVRC=1 phase1 c1restr
t env-tool 6 0 "STOP: chk_env exit=2" ENVRC=2 all blk7
t no-variant 2 0 "variant ต้องเป็น" A=1 all
t c1full 2 0 "variant ต้องเป็น" A=1 all c1full
t no-mode 2 0 "โหมดต้องเป็น" A=1
t extra 2 0 "argument เกิน" A=1 all blk7 x
t extra-retry 2 0 "argument เกิน" A=1 all blk7 --retry
t final-extra 2 0 "final ไม่รับ" A=1 final blk7
t next-win 13 0 "STOP: next exit=13" NEXT=13 all blk7
t next-retry 12 0 "STOP: next exit=12" NEXT=12 all blk7
t runner-76 76 1 "STOP: cert_v2 rc=76" RUNRC=76 all blk7
t label 4 1 "label ≠ OK" LABEL=INVALID all blk7
t wrong-key 2 0 "ไม่ใช่ของ blk7" WRONG=1 all blk7
t no-args 2 0 "ไม่มี ARGS" NOARGS=1 all blk7
t sweep 11 13 "sweep exit=11" SWEEP=11 all blk7
t check-c1full 1 13 "STOP: check c1full" FAILCK=c1full all blk7
t check-final 1 0 "STOP: check blk7" FAILCK=blk7 final
echo "[comp-test] ตก $bad จาก $n กรณี $([ $bad -eq 0 ] && echo OK || echo FAIL)"; [ $bad -eq 0 ]
