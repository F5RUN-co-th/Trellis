# plan 8.26: rehearsal of the base price with the code of the unit fix (git192), then the main tables at -25% and +25% for as long as time allows. logs: st192, results: st192/full
# starts when the thin bars of st165 have been walking for ten minutes and raw192 is over, so that the two do not walk at the same time. stop before the start: file st192/stop · after it: file Research/need_accuracy/r29/stop in git192
. /home/dev-ai/trellis-test/probe_in4/env.sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUTF8=1 GA1_WALKS=4; P=$B/probe_r29; S=$P/st192; mkdir $S || exit 1
until { ls $P/st159/full/thin_1_0*/walks.txt > /dev/null 2>&1 || [ -e $P/st165/exit.log ]; } && [ -e $P/raw192/exit.log ] && grep -q DONE $P/raw192/exit.log; do [ -e $S/stop ] && exit 0; sleep 20; done
n=0; while [ $n -lt 30 ]; do [ -e $S/stop ] && exit 0; sleep 20; n=$((n + 1)); done
cd $P/git192 || exit 1; git log -1 --format=%H > $S/code.txt; git status --short > $S/status.txt; date -u > $S/begin.txt
D="$P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"; Y="nice -n 19 $B/python/bin/python3.11 -B"
note() { echo "$1 exit $2 $(($(date +%s) - $3))s" >> $S/steps.log; }
( while [ ! -e $S/exit.log ]; do
    for p in /proc/[0-9]*; do
      case "$(readlink $p/cwd 2>/dev/null)" in $P/git192|$P/git192/*) ;; *) continue;; esac
      grep -q "^Name:.python" $p/status 2>/dev/null || continue
      echo "$(date -u +%d_%T) ${p#/proc/} $(awk "/^Vm(Peak|HWM|RSS)/ {printf \"%s%d \", \$1, \$2/1024}" $p/status)" >> $S/mem.log
    done
    echo "$(date -u +%d_%T) $(free -m | awk "/^Mem/ {print \"available \" \$7}")" >> $S/mem.log; sleep 60
  done ) &
s=$(date +%s); $Y $P/base123.py run "$M1" $D $S/full 3 0.05 > $S/full.out 2>&1; e=$?; note ฐาน $e $s; cp $S/steps.log $S/base.log
if [ $e = 0 ]; then for n in ต่ำ25 สูง25; do [ -e $S/stop ] && break; s=$(date +%s); $Y Scripts/ga1_open.py redo "$M1" $D $S/full $n ตารางหลัก > $S/redo_$n.out 2>&1; note $n $? $s; done; fi
cp $S/steps.log $S/exit.log
