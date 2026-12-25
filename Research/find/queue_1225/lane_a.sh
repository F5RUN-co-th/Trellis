# after the 2003-2010 price and clock checks: raw-tick check of wide-spread days, one core; no returns, no direction
T=/home/dev-ai/trellis-test; D=$T/probe_de2; P=$T/python/bin/python3.11; O=$D/gate_0310
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
while ! grep -q -E "^(end|stop)" "$O/done.txt" 2>/dev/null; do sleep 20; done
grep -q "^end" "$O/done.txt" || { echo "stop: checks not complete" >> "$O/askday.done"; exit 1; }
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 7 ]; }
cd "$D/repo_m" || exit 2
for y in 2003 2004 2005; do
  while ! low; do sleep 20; done
  F="../m1_n/m1_2003.csv ../m1_n/m1_2004.csv ../m1_n/m1_2005.csv"
  nice -n 19 "$P" -B ../m1_e/de2_askday.py Scripts ../raw $y $F > "$O/askday_$y.out" 2>&1; echo "askday $y exit=$? $(date -u +%T)" >> "$O/askday.done"
done
echo "end $(date -u +%T)" >> "$O/askday.done"
