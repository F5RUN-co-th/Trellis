# วัดความไวของ 0023 ใหม่ด้วย stop ฝั่ง SHORT ที่แก้แล้ว · 1 core ต่อสาย · รันจาก repo_c23 · usage: lane_c23.sh <1|2|3>
# สาย 1 เริ่มเมื่อสาย A, B, C จบแล้วสองสาย · สาย 2 เมื่อจบครบสามสาย · สาย 3 เมื่อสาย D จบด้วย → รวมทุกคิวไม่เกิน 3 core
# สาย 1 รัน old 60 โลกและต้องเท่า csv เดิมก่อน จึงเปิดให้รัน new · ส่วนใดไม่จบปกติ = หยุดทุกสาย ไม่รันซ้ำเอง · มีไฟล์ hold = พักก่อนส่วนถัดไป
T=${T:-/home/dev-ai/trellis-test}; A=$T/probe_askstop; O=$A/c23; K=$1; NS=24; P=${P:-$T/python/bin/python3.11}; Z=${Z:-20}
export PYTHONPATH=$A/pylib_sk1 LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 PYTHONWARNINGS=ignore
cd $A/repo_c23 && mkdir -p $O && mkdir $O/lane$K || exit 2
REF=Research/find/ce1_85bc03b; X=Research/find/askstop_old.py; C=Research/find/queue_1225/check_ce1.py
low() { read -r a b < ${LOAD:-/proc/loadavg}; [ "${a%.*}" -lt 11 ]; }
say() { echo "$* $(date -u +%T)" >> $O/done.txt; }
halt() { say "STOP lane $K: $*"; : > $O/stop; exit 1; }
r() { n=$1; shift; while ! low || [ -e $O/hold ]; do sleep $Z; done; s=$(date +%s); nice -n 19 $P -u -B "$@" > $O/$n.out 2>&1; c=$?; say "$n exit=$c $(( $(date +%s) - s ))s"; return $c; }
abc() { grep -cE "^lane [ABC] end" $A/n15/done.txt 2>/dev/null; }
say "lane $K start"
case $K in 1) while [ "$(abc)" -lt 2 ]; do sleep $Z; done;; 2) while [ "$(abc)" -lt 3 ]; do sleep $Z; done;; 3) while [ "$(abc)" -lt 3 ] || ! grep -q "^lane D end" $A/d15/done.txt; do sleep $Z; done;; *) halt "ชื่อสาย";; esac
if [ $K = 1 ]; then
  r old $X . 0023_0_300 old || halt old; r old_check $C old ../ce1_0023_0_300_old.csv -- $REF/s?.csv || halt "old ไม่ตรง csv เดิม"
  r desc_old $X . 0023_describe old || halt desc_old; r desc_new $X . 0023_describe new || halt desc_new; : > $O/go
fi
while [ ! -e $O/go ]; do [ -e $O/stop ] && exit 1; sleep $Z; done
i=0; while [ $i -lt $NS ]; do
  [ -e $O/stop ] && exit 1
  if mkdir $O/part$i 2>/dev/null; then r new_$i $X . 0023_${i}_$NS new || halt "ส่วน $i"; : > $O/part$i/ok; fi; i=$((i+1))
done
if [ "$(ls $O/part*/ok | wc -l)" = $NS ] && mkdir $O/report 2>/dev/null; then
  r new_check $C new ../ce1_0023_*_${NS}_new.csv -- $REF/s?.csv || halt "ตรวจ new ไม่ผ่าน"
  r report Scripts/ce1_power_map.py --report 0.329 ../ce1_0023_*_${NS}_new.csv; sha256sum ../ce1_0023_*.csv > $O/sha.txt; say "all end"
fi
say "lane $K end"
