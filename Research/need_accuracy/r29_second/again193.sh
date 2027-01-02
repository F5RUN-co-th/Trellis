# after the walks of the new base-price rehearsal (st193): (1) worlds of null_O, early and jump that .24 and .25 make with code a21f17b8a6bbffd1, made again on .19 (plan 8.26, MA-296) · (2) the system comparison of st168 at -25% and +25%, which was held back so that it does not meet the rehearsal (X2-14)
# one job at a time, each needs 12 GB free before it starts. stop: file again193/stop
. /home/dev-ai/trellis-test/probe_in4/env.sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUTF8=1 PYTHONUNBUFFERED=1; P=$B/probe_r29; O=$P/again193; mkdir $O || exit 1
D="$P/pack24/M1 $P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"
until [ -e $P/st193/full/ฐาน/systems.json ]; do [ -e $O/stop ] && exit 0; [ -e $P/st193/exit.log ] && { echo "no base table, nothing started" >> $O/exit.log; exit 1; }; sleep 30; done
ok() { while [ "$(awk "/^MemAvailable/ {print int(\$2/1024)}" /proc/meminfo)" -lt 12000 ]; do [ -e $O/stop ] && exit 0; sleep 20; done; [ -e $O/stop ] && exit 0; }
cd $P/git192/Research/need_accuracy/r29 || exit 1
one() { f=$1; shift; ok; b=$(date +%s); nice -n 19 $PY -B -X utf8 -W ignore false_find.py "$@" $O/$f.jsonl $D > $O/$f.out 2>&1 < /dev/null; e=$?; echo "$* exit $e $(($(date +%s) - b))s" >> $O/exit.log; [ $e = 0 ] || exit 1; }
for s in 5 25; do one early early $s $((s + 1)); done
for s in 5 25 45; do one jump jump $s $((s + 1)); done
s=15; while [ $s -lt 400 ]; do one null_O null O $s $((s + 1)); s=$((s + 20)); done
echo "repeats done" >> $O/exit.log
R=$P/git167/Research/need_accuracy; cd $R/r29 || exit 1
run() { ok; x=$(ls -d $P/st159/full/redo_*_$1 | while read y; do [ -s "$y/systems.json" ] && echo "$y"; done | head -n 1); b=$(date +%s); R29_PRICE=$2 nice -n 19 $PY -B -W ignore ../r29_second/verdict_cmp.py runs $x $3 $R/r29/slip.csv "$M1" $P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv > $O/runs_$1.out 2>&1 < /dev/null; echo "runs_$1 exit $? $(($(date +%s) - b))s" >> $O/exit.log; }
run ต่ำ25 3099.35775 B,A; run สูง25 5165.59625 S0,B0; echo DONE >> $O/exit.log
