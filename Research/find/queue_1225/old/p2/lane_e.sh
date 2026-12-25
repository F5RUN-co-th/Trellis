# ใบ 0010 แบบ 1 core (LOKY_MAX_CPU_COUNT จำกัด num_threads ของ lightgbm) · เริ่มเมื่อ lane D จบและ load ต่ำกว่า 7
T=/home/dev-ai/trellis-test; O=../p2; export PYTHONPATH=$T/probe_askstop/pylib_sk1 LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 PYTHONWARNINGS=ignore
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 7 ]; }
while ! grep -q "lane D end" $O/done.txt; do sleep 5; done; while ! low; do sleep 15; done
for m in old new; do nice -n 19 $T/python/bin/python3.11 -B Research/find/askstop_old.py . 0010 $m > $O/0010one_$m.out 2>&1; echo "0010one_$m exit=$? $(date -u +%T)" >> $O/done.txt; done
echo "lane E end $(date -u +%T)" >> $O/done.txt
