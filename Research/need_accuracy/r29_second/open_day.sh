#!/bin/sh
# open_day.sh: the only place that holds the commands of the day card GA-1 is opened (plan 8.24, T1). Tested by test_open_day.py.
#   open_day.sh power            smallest profit each row can show, for Win to see          then write ga1_told_power.txt
#   open_day.sh freeze           writes freeze.json                                         then commit, engineer, GA-1.json, and ga1_told_open.txt
#   open_day.sh open             every condition, then the gold result, once
#   open_day.sh after [step]     no step = what is there and what comes next · steps: redo [<price> <part,part>] cmp second counts versus row33 rows thin <1-5> [processes 1-4] chance list (chance and list take the true cost of the machine, dollars per month, once Win has given it)
# Long steps are started with:  setsid -f sh open_day.sh <command> < /dev/null > <a new log file> 2>&1
# It never repeats a step by itself and never ends a program. ga1_told_*.txt: first line "sha <sha256 of ga1_power.md or freeze.json>", then the time and the text sent to Win.
T=/home/dev-ai/trellis-test; FLOOR=22000; CMPRAM=8000; SECRAM=22000; TICK=60; NAP=1; MEM=/proc/meminfo; MODEL=5b055960; ROOM=20000; GOLDROOM=40000
# FLOOR = free memory before a step that walks the systems; CMPRAM = before cmp, which reads one price at a time; SECRAM = before the second program; GOLDROOM = free disk before the only opening
[ "$OPEN_DAY" = 1 ] || exec env -i OPEN_DAY=1 HOME="$HOME" PATH="$PATH" sh "$0" "$@"          # nothing set by hand in the shell reaches the programs
C=$(cd "$(dirname "$0")/../../.." && pwd) || exit 1
. "$T/probe_in4/env.sh" || exit 1
export GA1_WALKS=4 WALKS=4; cd "$C" || exit 1
P=$T/probe_r29; O=$P/ga1_gold; A=$P/ga1_after; S=Research/need_accuracy/r29_second; F=Research/need_accuracy/r29/freeze.json; Y="nice -n 19 $T/python/bin/python3.11 -B"; REH=$P/st193/full/start.json; ONCE=$T/test_once/trellis-010_card_ga1_all_open_rows
CMD=$1; STEP=$2; ROUND=$3; PART=$4; DONE=$P/ga1_ram.$$.done
set -- "$M1" "$P/dataC" "$FX" "$T/probe_sv1/real/ag.npz" "$T/probe_ct1/data/cot_gold.csv"
say() { echo "$(date '+%F %T') $*"; }
stop() { say "STOP $*"; [ -d "$P" ] && echo "$(date '+%F %T') $CMD $STEP $ROUND STOP $*" >> "$P/ga1_steps.log"; exit 1; }
note() { say "$*"; echo "$(date '+%F %T') $CMD $STEP $ROUND $*" >> "$P/ga1_steps.log"; }
sum() { sha256sum "$1" | cut -d' ' -f1; }
told() { [ -s "$1" ] && [ -s "$2" ] && [ "$(head -1 "$1" | tr -d '\r')" = "sha $(sum "$2")" ]; }
ram() { awk '/^MemAvailable/ {print int($2/1024)}' "$MEM" 2>/dev/null; }
swap() { awk '/^SwapFree/ {print int($2/1024)}' "$MEM" 2>/dev/null; }
others() {                                                                      # our own programs besides this one and its parents · called without $( ), whose own process would be listed
  mine=" "; p=$$; while [ "${p:-0}" -gt 1 ]; do mine="$mine$p "; p=$(awk '/^PPid/ {print $2}' "/proc/$p/status"); done
  for d in /proc/[0-9]*; do
    w=$(readlink "$d/cwd" 2>/dev/null) || continue
    case "$w" in "$T"|"$T"/*) case "$mine" in *" ${d#/proc/} "*) ;; *) echo "${d#/proc/} $w";; esac;; esac
  done
}
ready() {
  [ "$OMP_NUM_THREADS$OPENBLAS_NUM_THREADS$IN2_THREADS" = 111 ] || stop "number of threads is not 1"                                            #g:threads
  for f in "$@"; do [ -r "$f" ] || stop "data not there: $f"; done                                                                             #g:data
  [ ! -e "$C/stop" ] && [ ! -e "$C/Research/need_accuracy/r29/stop" ] || stop "a stop file is in the clone"                                     #g:stopfile
  { echo x > "$P/ga1_disk.tmp"; } 2>/dev/null && [ "$(df -Pm "$P" | awk 'NR==2 {print $4}')" -ge "${DISK:-5000}" ] || stop "disk cannot be written or has under ${DISK:-5000} MB"      #g:disk
  others > "$P/ga1_others.txt"; [ ! -s "$P/ga1_others.txt" ] || stop "other work of ours is running: $(cat "$P/ga1_others.txt")"                                                                          #g:others
  m=$(ram); [ "${m:-0}" -ge "$FLOOR" ] || stop "free memory ${m:-unknown} MB, needs $FLOOR"                                                     #g:ram
}
watched() {                                                                     # runs a program and writes free memory every minute beside it
  ( n=$TICK; while [ ! -e "$DONE" ] && [ -d "/proc/$$" ]; do [ "$n" -lt "$TICK" ] || { echo "$(date '+%F %T') $CMD $STEP $(ram) swap $(swap)" >> "$P/ga1_ram.txt"; n=0; }; sleep "$NAP"; n=$((n + 1)); done ) & w=$!
  "$@"; r=$?; : > "$DONE"; wait "$w"; rm -f "$DONE"; return $r                  # the writer has ended, so the next step does not take it for other work
}
ask() { $Y -c "import sys; sys.path.insert(0, 'Scripts'); import ga1_open as G; $1" "$O"; }
lost() { ask "[print(n, x) for n, x in G.missing(sys.argv[1])]"; }
state() {
  [ -d "$O" ] || { [ -e "$ONCE.log" ] && { say "the single permission was used but there is no result folder: find the cause in $ONCE.out, do not start again"; return 2; }; say "not opened yet"; return 2; }
  [ -s "$O/start.json" ] || { say "the result folder has no start.json: it ended before any price was read, find the cause in $ONCE.out"; return 2; }
  L=$(lost) || { say "what is missing cannot be read: nothing may go on"; return 2; }
  [ -n "$L" ] && { say "missing:"; echo "$L"; say "next: open_day.sh after redo (the same part failing again = that part has no answer yet; the others can be named: after redo <price> <part,part>)"; echo "$L" | grep -q "ตารางหลัก" || say "every main table is there, so cmp and second may run now"; return 3; }
  if [ -z "$(ls "$O"/report.md "$O"/redo_*/report.md 2>/dev/null)" ]; then say "every result is there but no report.md: write it from the files with ga1_open.report(<folder>, to=<new file>)"; fi
  for s in cmp second counts; do [ -e "$A/$s.ok" ] || { say "next: open_day.sh after $s"; return 0; }; done
  say "both independent calculations agree: versus row33 rows thin chance list may run"
}
tables() { L=$(lost) || stop "what is missing cannot be read"; ! echo "$L" | grep -q "ตารางหลัก" || stop "a main table is missing: after redo first"; }
need() { [ -e "$A/$1.ok" ] || stop "$1 has not agreed yet"; }

case "$CMD" in
power)
  [ ! -e "$P/ga1_power.md" ] || stop "ga1_power.md is there already"
  ready "$@"
  watched $Y Scripts/ga1_open.py power "$@" "$P/ga1_power.md"; r=$?; note "exit $r"; exit $r;;
freeze)
  told "$P/ga1_told_power.txt" "$P/ga1_power.md" || stop "Win has not seen this ga1_power.md"                                                  #g:toldpower
  [ ! -e "$F" ] || stop "freeze.json is there already"
  $Y Scripts/ga1_open.py freeze "$@" "$F"; r=$?; note "exit $r"; exit $r;;
open)
  told "$P/ga1_told_open.txt" "$F" || stop "Win has not been told about this freeze.json"                                                      #g:toldopen
  [ ! -e "$O" ] || stop "the result folder is there already"                                                                                   #g:folder
  [ -d "$T/test_once" ] && [ -w "$T/test_once" ] || stop "no folder for the single permission"                                                 #g:once
  [ ! -e "$ONCE.log" ] && [ ! -e "$ONCE.out" ] || stop "the single permission was used"                                                        #g:used
  $Y Scripts/review_gate.py check Plan/reviews/GA-1.json Scripts/ga1_open.py || stop "review_gate check"                                       #g:check
  N=$P/ga1_now.$$.json
  $Y Scripts/ga1_open.py freeze "$@" "$N" && cmp "$N" "$F" || stop "code, data or libraries differ from freeze.json"                            #g:freeze
  $Y $S/rehearsal_check.py data "$REH" "$F" || stop "the data are not the files of the rehearsal"                                                #g:rehearsed
  DISK=$GOLDROOM; ready "$@"                                                                                                                    #g:goldroom
  note "opening gold, free memory $(ram) MB"
  watched $Y Scripts/review_gate.py run Plan/reviews/GA-1.json Scripts/ga1_open.py test "$@" "$O"; note "exit $?"
  state; exit $?;;
after)
  [ -n "$STEP" ] || { state; exit $?; }
  [ -d "$O" ] || stop "not opened"
  mkdir -p "$A" || stop "no folder for the steps"
  $Y Scripts/review_gate.py check Plan/reviews/GA-1.json Scripts/ga1_open.py > /dev/null || stop "a file used after the opening differs from the reviewed one"      #g:aftercheck
  W=$A/${STEP}_$(date +%m%d_%H%M%S)_$$
  case "$STEP" in
  redo)
    L=$(lost) || stop "what is missing cannot be read"; [ -n "$L" ] || stop "nothing is missing"
    missed() { echo "$L" | awk -v n="$1" -v k="$2" '$1 == n && (k == "parts" ? $2 != "ตารางหลัก" : $2 == k) {print $2}'; }
    if [ -n "$ROUND$PART" ]; then                                                # named parts, each only when it is missing and the main table is there
      n=$ROUND; X=; set -f
      for k in $(echo "$PART" | tr , ' '); do
        [ "$k" != parts ] && [ -n "$(missed "$n" "$k")" ] || stop "not a missing part: $n $k"
        [ "$k" = "$PART" ] || [ "$k" != ตารางหลัก ] || stop "the main table of $n is done alone"
        [ "$k" = ตารางหลัก ] || [ -z "$(missed "$n" ตารางหลัก)" ] || stop "the main table of $n comes first"
        case ",$X," in *",$k,"*) stop "$k is named twice";; esac; X=$X${X:+,}$k
      done; set +f; [ -n "$X" ] || stop "no part was named for $n"
    else                                                                         # every main table before any part, because the other steps wait for the tables · base price first
      for k in ตารางหลัก parts; do for n in ฐาน ต่ำ25 สูง25; do X=$(missed "$n" "$k"); [ -z "$X" ] || break 2; done; done
      [ -n "$X" ] || stop "what is missing has an unknown price: $L"; X=$(echo "$X" | paste -sd, -)
    fi
    ready "$@"; note "redo $n $X"
    watched $Y Scripts/ga1_open.py redo "$@" "$O" "$n" "$X"; note "exit $?"; state; exit $?;;
  cmp)
    [ ! -e "$A/cmp.ok" ] || stop "has agreed already"
    tables; FLOOR=$CMPRAM; ready "$@"                                                                                                           #g:cmpram
    for n in ฐาน:4132.477 ต่ำ25:3099.35775 สูง25:5165.59625; do
      (cd Research/need_accuracy/r29 && export R29_PRICE=${n#*:} && watched $Y ../r29_second/verdict_cmp.py runs "$O" "${n%%:*}" "" slip.csv "$@") > "$W.${n%%:*}" 2>&1; r=$?
      [ $r = 0 ] && grep -q "^COMPARE SAME" "$W.${n%%:*}" || stop "verdicts differ at ${n%%:*}, exit $r, see $W.${n%%:*}"                       #g:cmp
    done
    ls "$W".* > "$A/cmp.ok"; note "three prices agree";;
  second)
    [ ! -e "$A/second.ok" ] || stop "has agreed already"
    need cmp; FLOOR=$SECRAM; ready "$@"                                                                                                        #g:secram
    for n in ฐาน:4132.477 ต่ำ25:3099.35775 สูง25:5165.59625; do
      [ ! -e "$A/second.${n%%:*}.done" ] || continue                             # this price has agreed before; a stop at a later price does not repeat it
      [ "$(df -Pm "$P" | awk 'NR==2 {print $4}')" -ge "$ROOM" ] || stop "this step writes large files and needs $ROOM MB of disk before ${n%%:*}"
      (cd Research/need_accuracy/r29 && export R29_PRICE=${n#*:} && watched $Y ../r29_second/real_in.py all "$@" "$O" "${n%%:*}" "$W.${n%%:*}.d") > "$W.${n%%:*}" 2>&1; r=$?
      [ $r = 0 ] && grep -q "^SECOND SAME" "$W.${n%%:*}" || stop "trades differ at ${n%%:*}, exit $r, see $W.${n%%:*}"                         #g:second
      echo "$W.${n%%:*}" > "$A/second.${n%%:*}.done"
    done
    cat "$A"/second.*.done > "$A/second.ok"; note "three prices agree";;
  versus)
    need cmp; need second
    H=$(ask "print(G.home(sys.argv[1], 'ฐาน'))") && M=$(ask "import os; print(next((d for d in G.folders(sys.argv[1], 'ฐาน') if os.path.exists(os.path.join(d, 'maths.txt')) and 'ช่องที่ปีเดียวจับกำไร' in open(os.path.join(d, 'maths.txt'), encoding='utf-8').read()), ''))") || stop "the folder of the base price cannot be found"
    Q=$(ls "$A"/second_*.ฐาน.d/pairs.csv 2>/dev/null | tail -1); [ -n "$Q" ] || stop "pairs.csv of the base price is missing"
    $Y $S/versus_row.py "$H" "$Q" ${M:+"$M"} > "$W"; r=$?; cat "$W"; note "exit $r"; exit $r;;
  row33)
    need cmp; need second
    H=$(ask "print(G.home(sys.argv[1], 'ฐาน'))") || stop "the folder of the base price cannot be found"
    (cd Research/need_accuracy/r29 && R29_PRICE=4132.477 $Y ../r29_second/row33_note.py "$H" "$@") > "$W"; r=$?; cat "$W"; note "exit $r"; exit $r;;
  counts)
    need cmp; need second
    for n in ฐาน ต่ำ25 สูง25; do D=$(ls -d "$A"/second_*."$n".d | tail -1); $Y $S/real_in.py counts "$D" "$O" "$n" >> "$W" || stop "counts at $n, see $W"; done
    $Y $S/s_minus_b.py "$O" >> "$W"; r=$?; cat "$W"; [ $r = 0 ] || stop "S against B differs from the separate program, or a table is missing"     #g:sb
    echo "$W" > "$A/counts.ok"; note "counted";;
  rows)
    need cmp; need second; need counts                                                                                                         #g:rows
    Q=$(ls "$A"/second_*.ฐาน.d/pairs.csv 2>/dev/null | tail -1); [ -n "$Q" ] || stop "pairs.csv of the base price is missing"
    $Y $S/row_answers.py draft "$O" "$Q" "$W.md" > "$W" 2>&1; r=$?; cat "$W"; note "exit $r, the draft of every register row is $W.md"; exit $r;;
  thin)
    case "$ROUND" in [1-5]) ;; *) stop "thin needs a round 1 to 5";; esac
    case "$PART" in "") ;; [1-4]) export GA1_WALKS=$PART WALKS=$PART;; *) stop "thin takes 1 to 4 processes";; esac                               # fewer when the machine is shared again; the answers do not depend on it
    need cmp
    B8=$T/probe_de2/gate_aug03/m1_aug03.csv; case "$(sum "$B8")" in "$MODEL"*) ;; *) stop "model bars are not the reviewed file";; esac         #g:model
    ready "$@"
    watched $Y $S/pick_note.py thin "$@" "$O" "$ROUND" "$B8"; r=$?; note "exit $r"; [ $r != 1 ] || say "exit 1 = no formula or system to choose from (an answer), or STOP above"; exit $r;;
  chance)
    need cmp; need second; need counts
    $Y $S/pick_note.py chance "$O" "$M1" ${ROUND:+"$ROUND"} > "$W"; r=$?; cat "$W"; note "exit $r"; exit $r;;
  list)
    need cmp; need second; need counts                                                                                                         #g:list
    $Y $S/pick_note.py list "$O" "$M1" ${ROUND:+"$ROUND"} > "$W"; r=$?; cat "$W"; say "this list comes from pick_note.py, not from report.md"; note "exit $r"; exit $r;;
  *) stop "unknown step";;
  esac;;
*) stop "unknown command";;
esac
