"""openrows — พิมพ์ทุกแถวของ CURRENT FRONTIER, not-yet-supported ของทุก CLAIM และทุกแถวใน §ข ของ tracker · ไม่กรองด้วยคำ เพราะคำว่า "จบ" หรือ "ปิด" ในแถวเคยซ่อนส่วนที่ยังไม่ทดสอบ · รันก่อนบอกว่าไม่มีงานเดินต่อได้ แล้วแนบผล"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Plan", "")
read = lambda f: open(R + f, encoding="utf-8").read().replace("\r\n", "\n")


def section(t, head):
    """→ [(เลขบรรทัด, ข้อความ)] ของหัวข้อเดียว"""
    a = t.index("\n" + head) + 1; b = t.find("\n## ", a); b = len(t) if b < 0 else b
    return list(enumerate(t[a:b].split("\n"), t[:a].count("\n") + 1))


def main():
    L = read("TRELLIS-010_LEDGER.md"); n = 0
    print("== FRONTIER ทุกแถว (ช่องแรก ... ช่องสถานะ)")
    for i, l in section(L, "## CURRENT FRONTIER"):
        c = [x.strip() for x in l.strip().strip("|").split(" | ")]          # ช่องสถานะมี " | " ในตัวได้ ช่องที่เกินสามจึงรวมเข้าช่องสถานะ
        if l.startswith("|") and len(c) >= 3 and not l.startswith("|---"): n += 1; print(i, c[0], "...", " | ".join(c[2:]))
    k = 0; name = ""
    print("== not-yet-supported ทุก CLAIM")
    for l in L.split("\n"):
        if l.startswith("### CLAIM-"): name = l[4:14]
        if l.startswith("- **not-yet-supported:**"): k += 1; print(name, l[24:])
    m = 0
    print("== §ข ทุกแถว")
    for i, l in section(read("TRELLIS-010_continuous_tracker.md"), "## ข. "):
        if l.startswith("|") and not l.startswith("|---"): m += 1; print(i, l)
    print(f"[openrows] FRONTIER {n} แถว · not-yet-supported {k} ใบ · §ข {m} แถว (นับหัวตารางด้วย)")
    return 0 if n and k and m else 1


if __name__ == "__main__": sys.exit(main())
