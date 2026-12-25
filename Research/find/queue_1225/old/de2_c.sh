#!/bin/sh
# DE-2: พิสูจน์ปฏิทินที่เลื่อนบน SEARCH ต้องเท่า npz ของ DE-1 · 4 shard · เริ่มเมื่อ EV-2 สอบเทียบจบ
cd /home/dev-ai/trellis-test/probe_de2/repo_r || exit 1
while [ ! -s ../../probe_ev2/w.done ]; do sleep 20; done
P="nice -n 19 ../../python/bin/python3.11 -I -B Scripts/de2_run.py"
for i in 0 1 2 3; do $P build ../b/s$i.npz $i 4 ../m1/XAUUSD_M1_20*.csv > ../b/s$i.log 2>&1 & done
wait
Z=../../probe_de1/step0_e6af5d1
$P check $Z/s0.npz $Z/s1.npz $Z/s2.npz -- ../b/s0.npz ../b/s1.npz ../b/s2.npz ../b/s3.npz > ../b/check.out 2>&1
echo "exit $?" > ../b/check.done
