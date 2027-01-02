#!/bin/sh
# gate_join.sh: every copy the 400-world gate needs, in one place (YD-03). Copies only, prints names and counts, never a result; it does not call judge.
#   on .19:  sh gate_join.sh 19 <new name>      -> probe_r29/<new name>.tgz     on .25:  sh gate_join.sh 25 <new name>      -> <new name>.tgz in trellis-test
#   on .24:  sh gate_join.sh 24 <new name> <tgz of .19> <tgz of .25> <clone>     -> folder <new name> with all/, rep/, read.sha, then join, same, check
# The trial of 2 Jan 2027 gave SAME 8 of 8 and only the worlds still running were missing. rep/ takes the repeats of again193 when they are there.
N=$2; [ -n "$N" ] || { echo "STOP give a new name"; exit 1; }; [ ! -e "$N" ] || { echo "STOP $N is there already"; exit 1; }; set -e
case "$1" in
19) cd /home/dev-ai/trellis-test/probe_r29; [ ! -e "$N" ] || { echo "STOP $N is there already"; exit 1; }; mkdir "$N" "$N/m19_gate" "$N/m19_st151" "$N/rep" "$N/same191"
  cp -p gate/plant_trail_*.jsonl gate/plant_flip_*.jsonl gate/null_I_*.jsonl "$N/m19_gate/"; cp -p st151/gate/null_I_*.jsonl "$N/m19_st151/"
  for s in 237 377; do cp -p st137/git89_$s.jsonl "$N/rep/null_I_git89_$s.jsonl"; done; cp -p again26/flip.jsonl "$N/rep/plant_flip_again26.jsonl"; cp -p again27/trail.jsonl "$N/rep/plant_trail_again27.jsonl"; cp -p plant9/plant_*.jsonl "$N/rep/"
  for f in null_O early jump; do [ ! -s again193/$f.jsonl ] || cp -p again193/$f.jsonl "$N/rep/"; done
  cp -p same191/*.jsonl "$N/same191/"; cp -p st137/exit.log "$N/st137.log"; cp -p raw192/exit.log "$N/raw192.log"; tar czf "$N.tgz" "$N"; sha256sum "$N.tgz";;
25) cd "$HOME/trellis-test"; [ ! -e "$N" ] || { echo "STOP $N is there already"; exit 1; }; mkdir "$N" "$N/m25_queue3" "$N/m25_after3" "$N/m25_after5" "$N/m25_unit"
  cp -p queue3/gate/plant_*.jsonl queue3/gate/size.json "$N/m25_queue3/"; for d in after3 after5 unit; do cp -p $d/gate/*.jsonl "$N/m25_$d/"; done; tar czf "$N.tgz" "$N"; sha256sum "$N.tgz";;
24) T19=$(realpath "$3"); T25=$(realpath "$4"); G=$(realpath "$5")/Research/need_accuracy/r29_second/gate_sets.py; [ -r "$G" ]; . "$HOME/trellis-test/env24.sh"; cd "$HOME/trellis-test"; [ ! -e "$N" ] || { echo "STOP $N is there already"; exit 1; }; mkdir "$N" "$N/src" "$N/a" "$N/b"; cd "$N"
  tar xzf "$T19" -C a --strip-components=1; tar xzf "$T25" -C b --strip-components=1; mv a/m19_* b/m25_* src/; mv a/rep rep; for d in after4 after5 unit; do mkdir src/m24_$d; cp -p ../$d/gate/*.jsonl src/m24_$d/; done
  (cd ../join2 && sha256sum plant_*.jsonl size.json) > read.sha; $PY "$G" join src all > join.out; tail -n 1 join.out
  set +e; $PY "$G" same all a/same191 a/st137.log a/raw192.log rep > same.out 2>&1; q=$?; cat same.out; echo "same exit $q"; $PY "$G" check all rep read.sha > check.out 2>&1; r=$?; cat check.out; echo "check exit $r"; exit $r;;
*) echo "STOP first word is 19, 24 or 25"; exit 1;;
esac
