# ใบก่อนปี 2011: build -> cover -> power/gate ต่อกันครั้งเดียว · ไม่เรียก test ไม่แก้ card · ใช้ไม่เกิน 2 core
# เริ่มได้เมื่อ sha ของ M1 ทั้งช่วงและไฟล์ fixing อยู่ใน card DE-2 ของ repo_f แล้ว (card บังคับให้จดคำตัดสินข้อมูลก่อน build)
# DE-2 ไม่ได้บรรทัด FREEZE = หยุดทั้งชุดตาม card · ใบอื่นไม่ผ่านด่านของตัวเอง = จดแล้วไปต่อ
T=${T:-/home/dev-ai/trellis-test}; D=$T/probe_de2; P=${P:-$T/python/bin/python3.11}; O=$D/run_f; M=$D/gate_all/m1_all.csv
export PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=$T/probe_ce1/pylib
mkdir "$O" || { echo "stop: run_f exists $(date -u +%T)" >> "$D/lane_f.stop"; exit 1; }
say() { echo "$1 $(date -u +%T)" >> "$O/done.txt"; }
stop() { say "stop: $1"; exit 1; }
cd "$D/repo_f" || stop "no repo_f"
C=Plan/TRELLIS-010_card_DE2_run.md
for f in "$M" "$D/boe_fix.csv"; do h=$(sha256sum "$f" | cut -c1-64); [ ${#h} = 64 ] && grep -q "$h" "$C" || stop "sha of $(basename "$f") is not in the DE-2 card"; done
low() { read -r a b < ${LOAD:-/proc/loadavg}; [ "${a%.*}" -lt 7 ]; }
r() { n=$1; shift; while ! low; do sleep 20; done; nice -n 19 "$P" -B "$@" > "$O/$n.out" 2>&1; c=$?; say "$n exit=$c"; return $c; }
gate() { v=$(awk -v s="$2" 'index($0,s)==1{print;exit}' "$O/$1.out"); [ -n "$v" ] || v=$(grep -h "^\[[a-z0-9_]*\] STOP: " "$O/$1.out" | tail -1); say "$1 result: ${v:-NONE = no verdict and no STOP line, crashed, read $1.out}"; }                    # บรรทัดคำตัดสิน ไม่มีก็บรรทัด STOP ของตัวรัน ไม่มีทั้งคู่ = ล้ม · ยึดต้นบรรทัด เพราะ traceback พิมพ์ code ที่มีข้อความเดียวกัน
two() { wait "$1"; a=$?; wait "$2"; b=$?; [ $a = 0 ] && [ $b = 0 ]; }
X=Scripts
{ git rev-parse HEAD; git status --porcelain; } > "$O/repo.txt" 2>&1
r dc2_delay $X/dc2_delay.py search Research/find/ev1_d2_delay.out ../m1/XAUUSD_M1_201[1-9].csv ../m1/XAUUSD_M1_2020.csv; gate dc2_delay "[dc2_delay]"                              # card DC-2 §3 ข้อ 5 · ผล 2012-2020 ที่เผยแพร่แล้ว ต้องตรงทุกบรรทัด
r de2_b0 $X/de2_run.py build "$O/d0.npz" 0 2 "$M" & a1=$!; r de2_b1 $X/de2_run.py build "$O/d1.npz" 1 2 "$M" & a2=$!; two $a1 $a2 || stop "build DE-2"
r ms2_b0 $X/ms2_run.py build "$O/m0.npz" 0 2 "$M" & a1=$!; r ms2_b1 $X/ms2_run.py build "$O/m1.npz" 1 2 "$M" & a2=$!; two $a1 $a2 || stop "build MS-2"
r dc2_b $X/dc2_run.py build "$O/dc2.npz" ../raw "$M" & a1=$!; r ev2_b $X/ev2_run.py build "$O/ev2.npz" ../raw "$M" & a2=$!; two $a1 $a2 || stop "build DC-2 or EV-2"
Z="$O/d0.npz $O/d1.npz"
r de2_cover $X/de2_run.py cover $Z || stop "cover DE-2"
r dc2_cover $X/dc2_run.py cover "$O/dc2.npz" $Z; r ev2_cover $X/ev2_run.py cover "$O/ev2.npz" $Z; r ms2_cover $X/ms2_run.py cover "$O/m0.npz" "$O/m1.npz"
r de2_power $X/de2_run.py power $Z; gate de2_power "เงื่อนไข ≥ 0.80"; [ "$(grep -c "^DE2-FREEZE sha256 " "$O/de2_power.out")" = 1 ] || stop "DE-2 power has no freeze line: the whole set stops"
r dc2_power $X/dc2_run.py power "$O/dc2.npz" $Z & a1=$!; r ev2_power $X/ev2_run.py power "$O/ev2.npz" $Z & a2=$!; wait $a1; wait $a2; gate dc2_power "ระดับ 0.05: "; gate ev2_power "ระดับ 0.05: "
r ms2_gate $X/ms2_run.py gate "$O/m0.npz" "$O/m1.npz"; gate ms2_gate "[ms2 gate]"
grep -h -E "^[A-Z0-9]+-(FREEZE|STOP) " "$O"/*_power.out "$O"/ms2_gate.out > "$O/lines.txt"; sha256sum "$O"/*.npz "$M" > "$O/sha.txt"
say "end lines $(wc -l < "$O/lines.txt")"
