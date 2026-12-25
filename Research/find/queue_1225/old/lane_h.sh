# M1 of the finished years, one core, starts when the three MS-2 world shards have ended
cd "$(dirname "$0")/repo_m" || exit 2
while [ "$(grep -c "exit=" ../../probe_ms2/w1225c/done.txt)" -lt 3 ]; do sleep 10; done
for y in 2008 2007 2006; do nice -n 19 ../../python/bin/python3.11 -B Scripts/de2_data.py m1 ../raw ../m1_out/m1_$y.csv $y-01-01 $y-12-31 > ../m1_out/m1_$y.out 2>&1; echo "$y exit=$? $(date -u +%T)" >> ../m1_out/done.txt; done
