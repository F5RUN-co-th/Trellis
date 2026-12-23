# first main of run_01f5fa9: waits for the gate chain, then accept && main (freeze plan section 5). One attempt, no retry of any kind.
R=/home/dev-ai/trellis-test; D=$R/run_01f5fa9; P="nice -n 19 $R/python/bin/python3.11 -I -B"; cd $R/probe_frz
until grep -q "^end$\|^STOP" go.out; do sleep 10; done
grep -q "^STOP" go.out && { echo "STOP gate chain did not pass"; exit 1; }
[ -e hold_main ] && { echo "STOP hold_main"; exit 1; }
$P $D/repo/Scripts/host19_accept.py $D > accept_first.out 2>&1 && grep -q "STATE = PASS" accept_first.out || { echo "$(date -u +%T) STOP accept"; exit 1; }
echo "$(date -u +%T) accept PASS, main starts"; $P $D/repo/Scripts/host19_run.py $D main; echo "$(date -u +%T) main rc=$?"
