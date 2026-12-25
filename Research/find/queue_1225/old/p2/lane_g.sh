# CLAIM-0001, one core, starts when two MS-2 world shards have ended
T=/home/dev-ai/trellis-test; O=../p2; export PYTHONPATH=$T/probe_ce1/pylib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
while [ "$(grep -c "exit=" $T/probe_ms2/w1225c/done.txt)" -lt 2 ]; do sleep 10; done
nice -n 19 $T/python/bin/python3.11 -B Research/find/askstop_ruin.py . $O/facts_0001_new.csv > $O/0001_new.out 2>&1; echo "0001_new exit=$? $(date -u +%T)" >> $O/done.txt
