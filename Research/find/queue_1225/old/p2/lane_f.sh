# 0004a (GBM) one core, starts when the first MS-2 world shard has ended
T=/home/dev-ai/trellis-test; O=../p2; export PYTHONPATH=$T/probe_askstop/pylib_sk1 LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 PYTHONWARNINGS=ignore
while ! grep -q "exit=" $T/probe_ms2/w1225c/done.txt; do sleep 10; done
for m in old new; do nice -n 19 $T/python/bin/python3.11 -B Research/find/askstop_old.py . 0004a $m > $O/0004aone_$m.out 2>&1; echo "0004aone_$m exit=$? $(date -u +%T)" >> $O/done.txt; done
echo "lane F end $(date -u +%T)" >> $O/done.txt
