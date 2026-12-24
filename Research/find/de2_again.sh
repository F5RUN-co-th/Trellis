# de2_again.sh — ถามชั่วโมงที่ไม่มีข้อมูลหรือดึงไม่สำเร็จซ้ำ ปี 2010 ถึง 2003 (หลังคิว back.sh จบเท่านั้น · ต้นทางเดียว คิวเดียว)
# วาง de2_again.py ไว้ข้างกัน · usage บน .19: setsid -f sh …/probe_de2/again.sh >> …/again.log 2>&1 < /dev/null · รันได้หลายวัน · หยุดระหว่างปี: สร้างไฟล์ again.hold
# again.done: exit = ผลดึง (0 = ไม่มีชั่วโมงล้มเหลว · 4 = ต้นทางล่ม หยุดทั้งคิว) · once = ชั่วโมงที่ตอบว่าไม่มีเพียงวันเดียว ต้อง 0 ก่อน m1
cd "$(dirname "$0")/repo_k" || exit 2
grep -q "^2003 exit=" ../back.done || { echo "คิว back.sh ยังไม่จบ"; exit 2; }
mkdir ../again.lock || { echo "มีคิวนี้รันอยู่ หรือครั้งก่อนตายกลางทาง"; exit 2; }
rc=0
for y in 2010 2009 2008 2007 2006 2005 2004 2003; do
  [ -e ../again.hold ] && { echo "hold $y" >> ../again.done; rc=3; break; }
  a=$y-01-01; [ $y = 2003 ] && a=2003-05-05
  o=../again_${y}_$(date -u +%m%d_%H%M%S).out
  nice -n 19 ../../python/bin/python3.11 -u -I -B ../de2_again.py Scripts ../raw $a $y-12-31 > $o 2>&1; e=$?
  once=$(find ../raw/$y -name '*.none' -exec awk 'NF < 3' {} + | wc -l)
  echo "$y exit=$e once=$once $(date -u +%FT%TZ)" >> ../again.done
  [ $e = 0 ] && [ $once = 0 ] || rc=1
  [ $e = 4 ] && break
done
rmdir ../again.lock
exit $rc
