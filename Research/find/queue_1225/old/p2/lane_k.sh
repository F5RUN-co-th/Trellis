# usage: lane_k.sh ruin|m1|re   one core each; starts after the three MS-2 shards and the held lanes have ended, and when the 1-minute load is below 7
T=/home/dev-ai/trellis-test; A=$T/probe_askstop; D=$T/probe_de2; P=$T/python/bin/python3.11
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
say() { echo "$1 $(date -u +%T)" >> $A/p2/done_k.txt; }
while [ "$(grep -c "exit=" $T/probe_ms2/w1225c/done.txt)" -lt 3 ]; do sleep 10; done
case $1 in ruin) while ! grep -q "0001_new exit=" $A/p2/done.txt; do sleep 5; done;; m1) while ! grep -q "2006 exit=" $D/m1_out/done.txt; do sleep 5; done;; re) sleep 60;; esac
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 7 ]; }
while ! low; do sleep 20; done
say "$1 start"
case $1 in
ruin) cd $A/repo_g && mv Research/find/askstop_ruin.held Research/find/askstop_ruin.py && nice -n 19 $P -B Research/find/askstop_ruin.py . ../p2/facts_0001_k.csv > ../p2/0001_k.out 2>&1; say "ruin exit=$?";;
m1) mkdir -p $D/m1_k && cd $D/repo_m && mv Scripts/de2_data.held Scripts/de2_data.py || { say "m1 setup failed"; exit 1; }
    for y in 2008 2007 2006; do nice -n 19 $P -B Scripts/de2_data.py m1 ../raw ../m1_k/m1_$y.csv $y-01-01 $y-12-31 > ../m1_k/m1_$y.out 2>&1; say "m1_$y exit=$?"; done;;
re) export PYTHONPATH=$A/pylib_sk1 LD_LIBRARY_PATH=$T/probe_ce1/lib LOKY_MAX_CPU_COUNT=1 PYTHONWARNINGS=ignore; cd $A/se
    nice -n 19 $P -B re0010.py --selftest > $A/p2/re0010_self.out 2>&1; r=$?; say "re_self exit=$r"; [ $r = 0 ] || exit 1
    nice -n 19 $P -B re0010.py run $A/se/repo6 "$A/se/repo6/D:/workspace/Doc/T.me/R&D/Gloo/Data" both all > $A/p2/re0010.out 2>&1; say "re_run exit=$?";;
esac
