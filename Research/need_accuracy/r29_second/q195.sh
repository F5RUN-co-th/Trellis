# open_items 9 and 8: as soon as the rehearsal of the base price (st193) has ended well, the steps after the opening are tried on a copy of open_day.sh: cmp, then the whole second program, then counts
# clone git195 holds the same r29/ and Scripts/ga1_open.py as the rehearsal clone git192 (compared file by file, 2 Jan 2027 16:18 UTC). made-up prices only: try_day.py refuses a folder of real gold
# a step that fails ends the queue, nothing is repeated. counts is expected to stop at S against B, because two prices are missing. stop before the next step: file st195/stop
. /home/dev-ai/trellis-test/probe_in4/env.sh
P=$B/probe_r29; O=$P/st195; mkdir $O || exit 1; S=$P/git195/Research/need_accuracy/r29_second
until [ -e $P/st193/exit.log ]; do [ -e $O/stop ] && exit 0; sleep 20; done
echo "rehearsal ended $(date -u)" >> $O/exit.log
grep -q "^ฐาน exit 0" $P/st193/steps.log && ! grep -q Traceback $P/st193/full.out && grep -q "== จบ first" $P/st193/full/ฐาน/maths.txt || { echo "STOP the rehearsal did not end well" >> $O/exit.log; exit 1; }
sleep 130
cd $P/git195 || exit 1
nice -n 19 $B/python/bin/python3.11 -B $S/try_day.py one st193 > $O/make.out 2>&1; e=$?; echo "make exit $e" >> $O/exit.log; [ $e = 0 ] || exit 1
for s in cmp second counts; do
  [ -e $O/stop ] && exit 0
  b=$(date +%s); sh $S/try_day_st193.sh after $s > $O/$s.out 2>&1 < /dev/null; e=$?; echo "$s exit $e $(($(date +%s) - b))s $(date -u +%T)" >> $O/exit.log; [ $e = 0 ] || break
done
echo DONE >> $O/exit.log
