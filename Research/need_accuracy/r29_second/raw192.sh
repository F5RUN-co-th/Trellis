# plan 8.26, MA-287: raw numbers of indicator worlds 45, 237, 377 with the corrected loader, to compare with st137/exit.log. one at a time. out: raw192
. /home/dev-ai/trellis-test/probe_in4/env.sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUTF8=1 PYTHONUNBUFFERED=1; P=$B/probe_r29; O=$P/raw192; mkdir $O || exit 1; D="$M1 $P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"
cd $P/git191/Research/need_accuracy/r29 || exit 1
for w in 45 237 377; do
  while [ "$(awk "/^MemAvailable/ {print int(\$2/1024)}" /proc/meminfo)" -lt 15000 ]; do [ -e $O/stop ] && exit 0; sleep 20; done; [ -e $O/stop ] && exit 0
  s=$(date +%s); nice -n 19 $PY -B -X utf8 -W ignore $P/st137/whole45.py raw $w $((w + 1)) $O/$w.jsonl 1 $D > $O/$w.out 2>&1 < /dev/null; e=$?; echo "$w exit $e $(($(date +%s) - s))s $(grep "^raw " $O/$w.out)" >> $O/exit.log; [ $e = 0 ] || exit 1
done; echo DONE >> $O/exit.log
