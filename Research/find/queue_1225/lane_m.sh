# one m1 pass over 2003-05-05..2010-12-31 (the file used by build), then compare with the yearly files and rerun the data checks on it
# one core; starts after lane_a has ended; no returns, no direction, never calls build or test
T=${T:-/home/dev-ai/trellis-test}; D=$T/probe_de2; P=${P:-$T/python/bin/python3.11}; O=$D/gate_all
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
mkdir "$O" || { echo "stop: gate_all exists $(date -u +%T)" >> "$D/lane_m.stop"; exit 1; }
say() { echo "$1 $(date -u +%T)" >> "$O/done.txt"; }
while ! grep -q -E "^(end|stop)" "$D/gate_0310/askday.done" 2>/dev/null; do sleep 20; done
grep -q "^end" "$D/gate_0310/askday.done" || { say "stop: yearly checks not complete"; exit 1; }
low() { read -r a b < ${LOAD:-/proc/loadavg}; [ "${a%.*}" -lt 7 ]; }
while ! low; do sleep 20; done
cd "$D/repo_m" || { say "stop: no repo_m"; exit 2; }
nice -n 19 "$P" -B Scripts/de2_data.py m1 ../raw "$O/m1_all.csv" 2003-05-05 2010-12-31 > "$O/m1_all.out" 2>&1; r=$?; say "m1 exit=$r"; [ $r = 0 ] || { say "stop: m1"; exit 1; }
F=""; for y in 2003 2004 2005 2006 2007 2008 2009 2010; do case $y in 2006|2007|2008) F="$F ../m1_k/m1_$y.csv";; *) F="$F ../m1_n/m1_$y.csv";; esac; done; cat $F > "$O/m1_years.csv" || { say "stop: yearly file missing"; exit 1; }
cmp "$O/m1_years.csv" "$O/m1_all.csv" > "$O/cmp.out" 2>&1; say "cmp exit=$?"
diff "$O/m1_years.csv" "$O/m1_all.csv" > "$O/diff.out"; say "diff lines $(wc -l < "$O/diff.out")"
nice -n 19 "$P" -B Scripts/de2_data.py wild "$O/m1_all.csv" > "$O/wild.out" 2>&1; say "wild exit=$?"
nice -n 19 "$P" -B Research/find/de2_first14.py Scripts "$O/m1_all.csv" > "$O/first14.out" 2>&1; say "first14 exit=$?"
nice -n 19 "$P" -B Scripts/de2_clock.py ../boe_fix.csv 1022 2003 2010 "$O/m1_all.csv" > "$O/clock.out" 2>&1; say "clock exit=$?"
sha256sum ../boe_fix.csv "$O/m1_all.csv" > "$O/sha.txt"; say "end"
