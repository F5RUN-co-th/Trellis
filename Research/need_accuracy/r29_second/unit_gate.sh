# unit_gate.sh 24|25 : plan 8.26, the gate sets that read currency or silver, again with code a21f17b8a6bbffd1 and the same seeds. starts when the indicator worlds of this machine are done (after5). one job at a time. stop: file unit/stop
B=$HOME/trellis-test; O=$B/unit; mkdir $O $O/gate || exit 1; P=$B/pack; D="$P/M1 $P/dataC $P/fx.npz $P/ag.npz $P/cot_gold.csv"
export PYTHONPATH=$P/pylib_ta:$P/pylib:$P/pylib_sk1 LD_LIBRARY_PATH=$P/lib LOKY_MAX_CPU_COUNT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUTF8=1 PYTHONUNBUFFERED=1 IN2_THREADS=1
until grep -q "^all done" $B/after5/exit.log; do [ -e $O/stop ] && exit 0; sleep 30; done
cd $B/repo_unit/Research/need_accuracy/r29 || exit 1
one() { while [ "$(awk '/^MemAvailable/ {print int($2/1024)}' /proc/meminfo)" -lt 4600 ]; do [ -e $O/stop ] && exit 0; sleep 20; done; [ -e $O/stop ] && exit 0
  s=$(date +%s); nice -n 19 $P/python/bin/python3.11 -B -X utf8 -W ignore false_find.py "$@" $D > $O/$1_$2_$3.out 2>&1 < /dev/null; e=$?; echo "$1 $2 $3 exit $e $(($(date +%s) - s))s" >> $O/exit.log; [ $e = 0 ] || exit 1; }
if [ $1 = 25 ]; then for a in 0 20; do one early $a $((a + 20)) $O/gate/early_$a.jsonl; done; for a in 0 20 40; do one jump $a $((a + 20)) $O/gate/jump_$a.jsonl; done; a=240; b=400; else a=0; b=240; fi
while [ $a -lt $b ]; do one null O $a $((a + 10)) $O/gate/null_O_$a.jsonl; a=$((a + 10)); done
echo "all done" >> $O/exit.log
