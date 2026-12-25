# time the DE-2 power and MS-2 gate steps on 2011-2020 (already opened data), one core, only while the load is below 7
T=/home/dev-ai/trellis-test; D=$T/probe_de2; P=$T/python/bin/python3.11
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
cd "$D/repo_m" || exit 2
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 7 ]; }
for w in de2 ms2; do
  while ! low; do sleep 20; done
  nice -n 19 "$P" -B ../reh/reh_time2.py $w > ../reh/${w}_c.out 2>&1; echo "$w exit=$? $(date -u +%T)" >> ../reh/done.txt
done
echo "end $(date -u +%T)" >> ../reh/done.txt
