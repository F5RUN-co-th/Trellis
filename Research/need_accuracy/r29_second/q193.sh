# plan 8.26: rehearsal of the base price with the code of the unit fix (clone git192), then the main tables at -25% and +25% for as long as time allows. logs: st193, results: st193/full · replaces q192.sh, which did not look at free memory (X2-14)
# starts when nothing else of ours that takes much memory is running: raw192 and plant9 over, and the thin bars of st165 over, or walking for ten minutes with 17 GB still free.
#   two prices walking at once left 6.5 to 8 GB free in st165 (mem.log, 1 Jan 20:00-23:00 UTC); st168 and again193 wait for this rehearsal
# stop before the start, or before the next price: file st193/stop · in the middle of a price: file git192/stop (the folder the programs run in), and take it away before the clone is used again
. /home/dev-ai/trellis-test/probe_in4/env.sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONUTF8=1 GA1_WALKS=4; P=$B/probe_r29; S=$P/st193; mkdir $S || exit 1
free() { awk "/^MemAvailable/ {print int(\$2/1024)}" /proc/meminfo; }
nap() { n=0; while [ $n -lt $1 ]; do [ -e $S/stop ] && exit 0; sleep 20; n=$((n + 1)); done; }
until grep -q DONE $P/raw192/exit.log 2>/dev/null && grep -q DONE $P/plant9/exit.log 2>/dev/null; do nap 1; done
until [ -e $P/st165/exit.log ] || ls $P/st159/full/thin_1_0*/walks.txt > /dev/null 2>&1; do nap 1; done
nap 30; until [ "$(free)" -ge 17000 ]; do nap 3; done
cd $P/git192 || exit 1; git log -1 --format=%H > $S/code.txt; git status --short > $S/status.txt; echo "$(date -u) free $(free)" > $S/begin.txt
D="$P/dataC $FX $B/probe_sv1/real/ag.npz $B/probe_ct1/data/cot_gold.csv"; Y="nice -n 19 $B/python/bin/python3.11 -B"
note() { echo "$1 exit $2 $(($(date +%s) - $3))s" >> $S/steps.log; }
( while [ ! -e $S/exit.log ]; do
    for p in /proc/[0-9]*; do
      case "$(readlink $p/cwd 2>/dev/null)" in $P/git192|$P/git192/*) ;; *) continue;; esac
      grep -q "^Name:.python" $p/status 2>/dev/null || continue
      echo "$(date -u +%d_%T) ${p#/proc/} $(awk "/^Vm(Peak|HWM|RSS)/ {printf \"%s%d \", \$1, \$2/1024}" $p/status)" >> $S/mem.log
    done
    echo "$(date -u +%d_%T) available $(free)" >> $S/mem.log; sleep 60
  done ) &
s=$(date +%s); $Y $P/base123.py run "$M1" $D $S/full 3 0.05 > $S/full.out 2>&1; e=$?; note ฐาน $e $s; cp $S/steps.log $S/base.log
if [ $e = 0 ]; then for n in ต่ำ25 สูง25; do [ -e $S/stop ] && break; s=$(date +%s); $Y Scripts/ga1_open.py redo "$M1" $D $S/full $n ตารางหลัก > $S/redo_$n.out 2>&1; note $n $? $s; done; fi
cp $S/steps.log $S/exit.log
