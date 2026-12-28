"""mut.py: ใส่ข้อผิดเดิมคืนในสำเนาของ run29.py แล้วการทดสอบต้องไม่ผ่าน"""
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read(); i = s.index("            past = z[:a] + now - z[a]"); j = s.index("\n", i)
s = s[:i] + "            past = z[z + h < now][-12:] + now - z[a]" + s[j:]; a = " & (w.t[j] <= now), w.lp[j]"; assert s.count(a) == 1; open(p, "w", encoding="utf-8").write(s.replace(a, ", w.lp[j]"))
