T=/home/dev-ai/trellis-test; O=../p2; export PYTHONPATH=$T/probe_askstop/pylib_sk LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
while ! grep -q "lane C end" $O/done.txt; do sleep 5; done
for m in old new; do nice -n 19 $T/python/bin/python3.11 -B Research/find/askstop_old.py . 0010 $m > $O/0010sk_$m.out 2>&1; echo "0010sk_$m exit=$? $(date -u +%T)" >> $O/done.txt; done
echo "lane D end $(date -u +%T)" >> $O/done.txt
