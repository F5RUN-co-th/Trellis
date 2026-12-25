# รัน 0015-0019 ด้วย stop ฝั่ง SHORT ที่แก้แล้ว (ค่าประมาณจาก spread) · 1 core ต่อสาย · รันจาก repo_n · usage: lane_new.sh <ชื่อสาย> <จำนวนส่วนของ wsw ที่ต้องจบก่อนเริ่ม> <ใบ...>
# ใบเริ่มได้เมื่อผล exit เดิมจบ exit=0 และตรงเลขเทียบใน tracker ฑ6.21 ทุกค่า · ไม่ตรง = ข้ามใบนั้นและจด MISMATCH · ไม่มีการรันซ้ำอัตโนมัติ
T=/home/dev-ai/trellis-test; Q=../q15; O=../n15; W=$T/probe_de2/wsw; L=$1; N=$2; shift 2
export PYTHONPATH=$T/probe_askstop/pylib_sk1 LD_LIBRARY_PATH=$T/probe_ce1/lib PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 PYTHONWARNINGS=ignore
cd $T/probe_askstop/repo_n && mkdir -p $O || exit 2
low() { read -r a b < /proc/loadavg; [ "${a%.*}" -lt 11 ]; }
say() { echo "$* $(date -u +%T)" >> $O/done.txt; }
say "lane $L start"
run() { [ -e $O/$1_$2.out ] && { say "$1 $2 มีผลอยู่แล้ว = ไม่รัน"; return 1; }; while ! low; do sleep 15; done; s=$(date +%s); nice -n 19 $T/python/bin/python3.11 -u -B Research/find/askstop_old.py . $1 $2 > $O/$1_$2.out 2>&1; r=$?; say "$1 $2 exit=$r $(( $(date +%s) - s ))s"; return $r; }
has() { f=$1; shift; for p in "$@"; do grep -qF -- "$p" $f || { say "MISMATCH $f: $p"; return 1; }; done; }
same() { case $1 in
0016) has $Q/0016_quick.out 'S1 GBM-median9 = +0.1215 ' 'S2 forced-median9 = -0.0742 ';;
0017) has $Q/0017_quick.out 'S1 linear-forced-median9 = -0.1427 ' 'S2 GBM-nested-median9 = -0.1269 ';;
0018) has $Q/0018_quick.out 'S1 linear-forced-median9 = -0.3888 ' 'S2 GBM-nested-median9 = +0.0002 ' 'Jaccard=1.0000 ' ' = -0.2817 ';;
0015) has $Q/0015_quick.out '[LINEAR GATED] agg min -0.7303 max +0.0821 ' 'CI-lower min -1.2278 max -0.1358 ' '[LINEAR FORCED-IN] agg min -0.5480 max +0.4190 ' 'max +0.0280 ' 'seeds CI-lower>0 = 1/9' 'agg min +0.0069 max +0.1916 ' 'observed agg = -0.2352 ' && { grep 'GBM nested' $Q/0015_quick.out | grep -q '= 0/9' || { say 'MISMATCH 0015 GBM 0/9'; false; }; };;
0019) has $O/0019_old.out '=+0.0717 slope(lag1-5)=+0.0416 ' 'NO-DETECT' '= 0.1874 vs';;
esac; }
while [ "$(cat $W/done*.txt 2>/dev/null | grep -c 'exit=')" -lt "$N" ]; do sleep 20; done
while ! grep -q "^0018 exit=" $Q/done.txt 2>/dev/null; do sleep 20; done                # คิว quick ครบทุกใบก่อน (รวมไม่เกิน 3 core)
for c in "$@"; do
  if [ $c = 0019 ]; then run 0019 old || continue
  else while ! grep -q "^$c exit=" $Q/done.txt 2>/dev/null; do sleep 20; done; grep -q "^$c exit=0 " $Q/done.txt || { say "$c quick ไม่จบปกติ = ข้าม"; continue; }; fi
  same $c && run $c new
done
say "lane $L end"
