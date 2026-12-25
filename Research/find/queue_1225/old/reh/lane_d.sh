# today's three years: M1 for 2010, 2009, 2005 once the retry of failed hours is over; then price and clock checks on 2005-2010
T=/home/dev-ai/trellis-test; D=$T/probe_de2; P=$T/python/bin/python3.11; O=$D/m1_d
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
mkdir -p "$O"; cd "$D/repo_m" || exit 2
while [ -e ../again.lock ]; do sleep 10; done
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 7 ]; }
bad=0
for y in 2010 2009 2005; do
  while ! low; do sleep 20; done
  nice -n 19 "$P" -B Scripts/de2_data.py m1 ../raw ../m1_d/m1_$y.csv $y-01-01 $y-12-31 > ../m1_d/m1_$y.out 2>&1; e=$?; [ $e = 0 ] || bad=1
  echo "$y exit=$e $(date -u +%T)" >> "$O/done.txt"
done
if [ $bad = 0 ]; then
  F="../m1_d/m1_2005.csv ../m1_k/m1_2006.csv ../m1_k/m1_2007.csv ../m1_k/m1_2008.csv ../m1_d/m1_2009.csv ../m1_d/m1_2010.csv"
  nice -n 19 "$P" -B Scripts/de2_data.py wild $F > ../m1_d/wild.out 2>&1; echo "wild exit=$? $(date -u +%T)" >> "$O/done.txt"
  nice -n 19 "$P" -B Research/find/de2_first14.py Scripts $F > ../m1_d/first14.out 2>&1; echo "first14 exit=$? $(date -u +%T)" >> "$O/done.txt"
  nice -n 19 "$P" -B Scripts/de2_clock.py ../boe_fix.csv 1022 2005 2010 $F > ../m1_d/clock.out 2>&1; echo "clock exit=$? $(date -u +%T)" >> "$O/done.txt"
fi
echo "end $(date -u +%T)" >> "$O/done.txt"
