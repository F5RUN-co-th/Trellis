# data checks for gold 2003-2010 after every M1 year exists; one core; no returns and no direction are computed
# stops before build: raw-tick verdict and file hashes go into the card first
T=${T:-/home/dev-ai/trellis-test}; D=$T/probe_de2; P=${P:-$T/python/bin/python3.11}; O=$D/gate_0310
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
mkdir -p "$O"; say() { echo "$1 $(date -u +%T)" >> "$O/done.txt"; }
while ! grep -q "^end" "$D/m1_n/done.txt" 2>/dev/null; do sleep 20; done
F=""
for y in 2003 2004 2005 2009 2010; do grep -q "^$y exit=0 " "$D/m1_n/done.txt" || { say "stop: $y not built"; exit 1; }; done
for y in 2003 2004 2005 2006 2007 2008 2009 2010; do case $y in 2006|2007|2008) f=../m1_k/m1_$y.csv;; *) f=../m1_n/m1_$y.csv;; esac; F="$F $f"; done
low() { read -r a b < ${LOAD:-/proc/loadavg}; [ "${a%.*}" -lt 7 ]; }
while ! low; do sleep 20; done
cd "$D/repo_m" || exit 2
nice -n 19 "$P" -B Scripts/de2_data.py wild $F > "$O/wild.out" 2>&1; say "wild exit=$?"
nice -n 19 "$P" -B Research/find/de2_first14.py Scripts $F > "$O/first14.out" 2>&1; say "first14 exit=$?"
nice -n 19 "$P" -B Scripts/de2_clock.py ../boe_fix.csv 1022 2003 2010 $F > "$O/clock.out" 2>&1; say "clock exit=$?"
sha256sum ../boe_fix.csv $F > "$O/sha.txt"; say "end"
