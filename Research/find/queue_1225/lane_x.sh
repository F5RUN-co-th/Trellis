# same seeds at spread 30, after both 220-point workers finished
T=/home/dev-ai/trellis-test; D=$T/probe_de2; P=$T/python/bin/python3.11; w=$1
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib; cd "$D/repo_m" || exit 2
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 7 ]; }
for k in 1 2; do while ! grep -q "^end" ../wsw/done_$k.txt 2>/dev/null; do sleep 20; done; done
for i in 1 2 3 4 5 6; do
  while ! low; do sleep 20; done
  s=$((20271310 + (w - 1) * 6 + i)); t=$(date +%s)
  nice -n 19 "$P" -B ../m1_e/wide_spread_worlds.py Scripts 30 $s 50 ../wsw/w30_$s.npz > ../wsw/w30_$s.out 2>&1; echo "$s exit=$? $(( $(date +%s) - t ))s $(date -u +%T)" >> ../wsw/done30_$w.txt
done
echo "end $(date -u +%T)" >> ../wsw/done30_$w.txt
