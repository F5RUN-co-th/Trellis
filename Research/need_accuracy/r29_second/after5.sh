# after5.sh <name of the list before> <24|25> <first> <end> : indicator worlds taken over from .19 (old code, same runner and pieces as after3/after4), one group of 5 at a time · stop file after5/stop
B=$HOME/trellis-test; O=$B/after5; mkdir $O || exit 1; P=$B/pack; D="$P/M1 $P/dataC $P/fx.npz $P/ag.npz $P/cot_gold.csv"
export PYTHONPATH=$P/pylib_ta:$P/pylib:$P/pylib_sk1 LD_LIBRARY_PATH=$P/lib LOKY_MAX_CPU_COUNT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUTF8=1 PYTHONUNBUFFERED=1 IN2_THREADS=1
until grep -q "^all done" $B/$1/exit.log; do [ -e $O/stop ] && exit 0; sleep 30; done
free() { while [ "$(awk '/^MemAvailable/ {print int($2/1024)}' /proc/meminfo)" -lt 5300 ]; do [ -e $O/stop ] && exit 0; sleep 30; done; [ -e $O/stop ] && exit 0; }
mkdir $O/gate; a=$3; cd $B/repo/Research/need_accuracy/r29 || exit 1
while [ $a -lt $4 ]; do z=$((a + 5)); [ $z -gt $4 ] && z=$4; free; s=$(date +%s); nice -n 19 $P/python/bin/python3.11 -B -X utf8 -W ignore $B/splitI.py run $a $z $O/gate/null_I_m$2_$a.jsonl 8 $D > $O/I_$a.out 2>&1; e=$?; echo "I_$a exit $e $(($(date +%s) - s))s" >> $O/exit.log; [ $e = 0 ] || exit 1; a=$z; done
echo "all done" >> $O/exit.log
