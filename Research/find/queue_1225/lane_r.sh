# one more retry of the two failed hours of 2009-09-18 at 12:15 UTC (one queue per source, shared lock)
D=/home/dev-ai/trellis-test/probe_de2; cd "$D/repo_k" || exit 2
while [ "$(date -u +%Y%m%d%H%M)" -lt 202612251215 ]; do sleep 30; done
mkdir ../again.lock || { echo "lock busy $(date -u +%T)" >> ../lane_r.done; exit 1; }
nice -n 19 ../../python/bin/python3.11 -u -I -B ../de2_again.py Scripts ../raw 2009-09-18 2009-09-18 > ../again_day3_2009-09-18.out 2>&1
echo "2009-09-18 exit=$? $(date -u +%T)" >> ../lane_r.done; rmdir ../again.lock
