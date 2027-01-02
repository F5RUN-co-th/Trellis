# the nine planted worlds of again31.sh lane 3 that gate_sets.py asks for (X2-15): worlds made on .25 with code a034b0e6ebd628b9, made again on .19 with the same code (git120). out: plant9
. /home/dev-ai/trellis-test/probe_in4/env.sh
P=$B/probe_r29; O=$P/plant9; mkdir $O || exit 1; cd $P/git120/Research/need_accuracy/r29 || exit 1
D="$P/pack24/M1 $P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"
for k in plain target limit; do for s in 17 77 137; do
  while [ "$(awk "/^MemAvailable/ {print int(\$2/1024)}" /proc/meminfo)" -lt 9000 ]; do [ -e $O/stop ] && exit 0; sleep 20; done; [ -e $O/stop ] && exit 0
  b=$(date +%s); nice -n 19 $PY -B -X utf8 -W ignore false_find.py plant $k $s $((s + 1)) $P/plant_a034.json $P/size_a034.json $O/plant_$k.jsonl $D > $O/$k$s.out 2>&1 < /dev/null; e=$?; echo "$k$s exit $e $(($(date +%s) - b))s" >> $O/exit.log; [ $e = 0 ] || exit 1
done; done; echo DONE >> $O/exit.log
