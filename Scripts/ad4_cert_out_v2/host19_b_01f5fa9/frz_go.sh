# B series of run_01f5fa9: preflight, regress, rg14, accept. Any exit other than 0 stops the chain. Does not start main.
R=/home/dev-ai/trellis-test; D=$R/run_01f5fa9; P="$R/python/bin/python3.11 -I -B"; cd $R/probe_frz
nice -n 19 $P mk_frz.py || { echo "STOP build"; exit 1; }
for m in preflight regress; do nice -n 19 $P $D/repo/Scripts/host19_run.py $D $m; rc=$?; echo "$(date -u +%T) $m rc=$rc"; [ $rc = 0 ] || { echo "STOP $m"; exit 1; }; done
while [ "$(cut -d. -f1 /proc/loadavg)" -ge 4 ]; do sleep 15; done
nice -n 19 $P $D/repo/Scripts/host19_run.py $D rg14; rc=$?; echo "$(date -u +%T) rg14 rc=$rc"; [ $rc = 0 ] || { echo "STOP rg14"; exit 1; }
nice -n 19 $P $D/repo/Scripts/host19_accept.py $D; echo "$(date -u +%T) accept rc=$?"; echo end
