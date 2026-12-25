# remaining M1 years, one core; starts after the second-day pass has ended, the lane_k m1 job has ended, and the 1-minute load is below 7
# a year is built only when its line in round 2 says exit=0 once=0
T=${T:-/home/dev-ai/trellis-test}; D=$T/probe_de2; K=$T/probe_askstop/p2/done_k.txt; P=${P:-$T/python/bin/python3.11}
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
O=$D/m1_n; mkdir -p "$O"
while ! grep -q "^round 2 end" "$D/again.done"; do sleep 20; done
while ! grep -q -E "^(m1_2006 exit=|m1 setup failed)" "$K" 2>/dev/null; do sleep 20; done
low() { read -r a b < ${LOAD:-/proc/loadavg}; [ "${a%.*}" -lt 7 ]; }
cd "$D/repo_m" || exit 2
for y in 2010 2009 2005 2004 2003; do
  r=$(sed -n '/^--- round 2/,$p' "$D/again.done" | grep "^$y exit=" | tail -n 1)
  case "$r" in "$y exit=0 once=0 "*) ;; *) echo "$y skipped: ${r:-no round 2 line} $(date -u +%T)" >> "$O/done.txt"; continue;; esac
  while ! low; do sleep 20; done
  a=$y-01-01; [ $y = 2003 ] && a=2003-05-05
  nice -n 19 "$P" -B Scripts/de2_data.py m1 ../raw ../m1_n/m1_$y.csv $a $y-12-31 > ../m1_n/m1_$y.out 2>&1; echo "$y exit=$? $(date -u +%T)" >> "$O/done.txt"
done
echo "end $(date -u +%T)" >> "$O/done.txt"
