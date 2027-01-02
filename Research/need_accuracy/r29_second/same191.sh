# plan 8.26: do the gate sets that read no currency or silver keep every number with the corrected loader? one world each, two at a time. out: same191
. /home/dev-ai/trellis-test/probe_in4/env.sh
P=$B/probe_r29; O=$P/same191; mkdir $O || exit 1; cd $P/git191/Research/need_accuracy/r29 || exit 1
D="$P/pack24/M1 $P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"
sed 's/a034b0e6ebd628b9/a21f17b8a6bbffd1/g; s/28c03d6d581f147f/a21f17b8a6bbffd1/g' $P/size_a034.json > $O/size.json
( s=$(date +%s); $PY -X utf8 -W ignore false_find.py null I 45 46 $O/null_I.jsonl $D > $O/I.out 2>&1 < /dev/null; echo "I exit $? $(($(date +%s) - s))s" >> $O/exit.log ) &
for k in plain target limit trail flip; do s=$(date +%s); $PY -X utf8 -W ignore false_find.py plant $k 17 18 $P/plant_a034.json $O/size.json $O/plant_$k.jsonl $D > $O/$k.out 2>&1 < /dev/null; echo "$k exit $? $(($(date +%s) - s))s" >> $O/exit.log; done
wait; echo done >> $O/exit.log
