# ช่วงที่ 2: วัด CLAIM เก่าด้วย exit ใหม่ (approx) คู่กับสูตรเดิม · cwd = repo_p2
T=/home/dev-ai/trellis-test; O=../p2; Z=$T/probe_de1/step0_e6af5d1; export PYTHONPATH=$T/probe_ce1/pylib LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
P="nice -n 19 $T/python/bin/python3.11 -B"; C=Research/find/askstop_cards.py; K=Research/find/askstop_old.py
r() { n=$1; shift; "$@" > $O/$n.out 2>&1; echo "$n exit=$? $(date -u +%T)" >> $O/done.txt; }
case $1 in
A) r make $P $C make . $O/npz approx $Z/s0.npz $Z/s1.npz $Z/s2.npz
   for c in DE1 NL1 AL1 NL2 MS1 JT1 GT1; do r ${c}_old $P $C run . $c $Z; r ${c}_new $P $C run . $c $O/npz; done
   r XA1_old $P $C run . XA1 $Z $T/probe_xa1/fx.npz; r XA1_new $P $C run . XA1 $O/npz $T/probe_xa1/fx.npz;;
B) for c in v4 0002 0002s 0004a 0004b; do r ${c}_old $P $K . $c old; r ${c}_new $P $K . $c new; done;;
C) r EV1_new $P $C events . EV1 approx $T/probe_ev1/ev1_a92.npz $O/ev1_new.npz; r EV2_new $P $C events . EV2 approx $T/probe_ev2/real.npz $O/ev2_new.npz
   for c in 0009 0010 0014; do r ${c}_old $P $K . $c old; r ${c}_new $P $K . $c new; done;;
esac
echo "lane $1 end $(date -u +%T)" >> $O/done.txt
