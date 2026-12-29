"""r29 แถว 308: วันหยุดราชการและวันปิดหน่วยงานสหรัฐ 2012–2020 → us_federal_closed_2012_2020.csv · usage: us_closed.py [--write]
วันหยุดราชการ = กฎ 5 U.S.C. 6103(b) (เสาร์ → ศุกร์ · อาทิตย์ → จันทร์) ตามหน้า OPM federal holidays · วันปิด = หน้า OPM status archives (อ่าน 29 ธ.ค. 2026) · 5 ธ.ค. 2018 และ 24 ธ.ค. 2020 = หน้าประกาศพิเศษ CFTC
วันหยุดตามคำสั่งประธานาธิบดีติดคริสต์มาส (24 ธ.ค. 2012 2018 2019 · 26 ธ.ค. 2014) ไม่ต้องใส่: สัปดาห์นั้นมี 25 ธ.ค. อยู่แล้ว จึงถูกตัดเหมือนกัน"""
import datetime as D, hashlib, os, sys
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "us_federal_closed_2012_2020.csv")
SHUT = "2012-10-29 2012-10-30 2013-03-06 2013-12-10 2014-01-21 2014-02-13 2014-03-03 2014-03-17 2015-02-17 2015-03-05 2016-01-22 2016-01-25 2016-01-26 2018-03-02 2018-03-21 2019-01-14 2019-02-20".split()


def table():
    nth = lambda y, m, w, n: D.date(y, m, 1) + D.timedelta((w - D.date(y, m, 1).weekday()) % 7 + 7 * (n - 1)); fix = lambda d: d - D.timedelta(1) if d.weekday() == 5 else d + D.timedelta(1) if d.weekday() == 6 else d; out = {}
    for y in range(2012, 2022):
        last = D.date(y, 5, 31); days = {"New Year": fix(D.date(y, 1, 1)), "MLK": nth(y, 1, 0, 3), "Washington": nth(y, 2, 0, 3), "Memorial": last - D.timedelta(last.weekday()), "Independence": fix(D.date(y, 7, 4)), "Labor": nth(y, 9, 0, 1), "Columbus": nth(y, 10, 0, 2), "Veterans": fix(D.date(y, 11, 11)), "Thanksgiving": nth(y, 11, 3, 4), "Christmas": fix(D.date(y, 12, 25))}
        for n, d in days.items():
            if 2012 <= d.year <= 2020: out[d] = n + ",OPM holidays"
    out.update({D.date.fromisoformat(d): "offices closed,OPM archive" for d in SHUT}); out[D.date(2017, 1, 20)] = "Inauguration (DC),OPM holidays"; out[D.date(2018, 12, 5)] = "day of mourning,CFTC notice"; out[D.date(2020, 12, 24)] = "extra holiday,CFTC notice"; return "date,what,source\n" + "".join(f"{d},{x}\n" for d, x in sorted(out.items()))


def read(): return {D.date.fromisoformat(r.split(",")[0]) for r in open(PATH, encoding="ascii").read().split("\n")[1:] if r}


if __name__ == "__main__":
    s = table()
    if "--write" in sys.argv: open(PATH, "w", encoding="ascii", newline="\n").write(s)
    have = open(PATH, encoding="ascii").read(); assert have == s; d = read(); known = {D.date(2012, 1, 2), D.date(2012, 11, 12), D.date(2015, 7, 3), D.date(2016, 12, 26), D.date(2017, 1, 2), D.date(2017, 11, 10), D.date(2018, 11, 12), D.date(2020, 7, 3)}
    assert known <= d and all(x.weekday() < 5 for x in d), "ไม่ตรงหน้า OPM"; print("PASS", len(d), "วัน sha", hashlib.sha256(have.encode()).hexdigest()[:16])
