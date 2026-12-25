# รัน 0034 แล้ว 0020: old → ตรวจ → new → ตรวจ (check_d.py) · 1 core · รันจาก repo_d · usage: lane_d.sh
# เริ่มเมื่อสาย A, B หรือ C ใน n15 จบแล้วอย่างน้อยหนึ่งสาย (รวมไม่เกิน 3 core) · old ไม่ตรง = ไม่รัน new ของใบนั้น · ไม่มีการรันซ้ำอัตโนมัติ
T=/home/dev-ai/trellis-test; N=../n15; O=../d15; PY="nice -n 19 $T/python/bin/python3.11 -u -B"
export PYTHONPATH=$T/probe_askstop/pylib_sk1 LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 PYTHONWARNINGS=ignore
cd $T/probe_askstop/repo_d && mkdir -p $O || exit 2
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 11 ]; }
say() { echo "$* $(date -u +%T)" >> $O/done.txt; }
step() { f=$O/$1_$2.out; [ -e $f ] && { say "$1 $2 มีผลอยู่แล้ว = ไม่รัน"; return 1; }; while ! low; do sleep 15; done; s=$(date +%s)
  $PY Research/find/askstop_old.py . $1 $2 > $f 2>&1; r=$?; say "$1 $2 exit=$r $(( $(date +%s) - s ))s"; [ $r = 0 ] || return 1
  $PY Research/find/queue_1225/check_d.py $1 $2 $f $3 > $O/$1_$2.check 2>&1; r=$?; say "$1 $2 check=$r"; return $r; }
say "lane D start"
while ! grep -qE "^lane [ABC] end" $N/done.txt 2>/dev/null; do sleep 20; done
step 0034 old Scripts/ad4_cert_out_v2/host19_main_01f5fa9/recompute.out && step 0034 new Scripts/ad4_cert_out_v2/host19_main_01f5fa9/recompute.out
step 0020 old Scripts/ad2_card.py && step 0020 new $O/0020_old.out
say "lane D end"
