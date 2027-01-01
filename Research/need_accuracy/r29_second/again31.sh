# repeats on .19 chosen worlds of the gate sets made on the other two machines with code a034b0e6ebd628b9 (plan 8.24 T8, MA-266); seeds follow the pattern of again24/26, chosen after the results of these sets had been read, before any repeat existed
# starts after the rehearsal st165 has ended well; each lane needs 14 GB free before its first world and 10 GB before every later one; a file named stop in again31/ = no new world · replaces again30.sh: it starts 15 minutes after the rehearsal, when st168 has taken its memory, and takes memory through room.sh like the indicator worlds (MA-280); a rehearsal that ended with no formula to hand over is a normal end (MA-278), one without the thin step is not (MA-282); a lane already waiting for memory sees stop only after it gets the memory, and starts no world (MA-283)
. /home/dev-ai/trellis-test/probe_in4/env.sh
P=$B/probe_r29; O=$P/again31; . $P/room.sh; mkdir $O || exit 1; cd $P/git120/Research/need_accuracy/r29 || exit 1
D="$P/pack24/M1 $P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"
until [ -e $P/st165/exit.log ]; do [ -e $O/stop ] && exit 0; sleep 30; done
bad=$(grep "exit [1-9]" $P/st165/exit.log); grep -q "^thin exit" $P/st165/exit.log || bad="no thin step"; case "$bad" in "") ;; "thin exit 1 "*) grep -aq "ไม่มีตัวที่ส่งให้วินได้" $P/st165/thin.out || { echo "thin bars failed, nothing started" >> $O/exit.log; exit 1; } ;; *) echo "the rehearsal did not end well, nothing started" >> $O/exit.log; exit 1 ;; esac
n=0; while [ $n -lt 30 ]; do [ -e $O/stop ] && exit 0; sleep 30; n=$((n + 1)); done
in=; one() { n=$1; f=$2; shift 2
  if [ -z "$in" ]; then room 14000; in=1; fi
  while [ "$(awk '/^MemAvailable/ {print int($2/1024)}' /proc/meminfo)" -lt 10000 ]; do [ -e $O/stop ] && exit 0; sleep 20; done
  [ -e $O/stop ] && exit 0; s=$(date +%s); $PY -X utf8 -W ignore false_find.py "$@" $O/$f.jsonl $D > $O/$n.out 2>&1 < /dev/null; echo "$n exit $? $(($(date +%s) - s))s" >> $O/exit.log; }
( for s in 15 35 55 75 95 115 135 155 175 195; do one O$s null_O_1 null O $s $((s+1)); done; echo "lane 1 done" >> $O/exit.log ) &
sleep 90
( for s in 215 235 255 275 295 315 335 355 375 395; do one O$s null_O_2 null O $s $((s+1)); done; echo "lane 2 done" >> $O/exit.log ) &
sleep 90
for s in 5 25; do one early$s early early $s $((s+1)); done
for s in 5 25 45; do one jump$s jump jump $s $((s+1)); done
for k in plain target limit; do for s in 17 77 137; do one $k$s plant_$k plant $k $s $((s+1)) $P/plant_a034.json $P/size_a034.json; done; done
echo "lane 3 done" >> $O/exit.log; wait; echo done >> $O/exit.log
