"""FL-2: ดาวน์โหลดค่าเงิน 1 นาทีของ HistData (ฟรี ไม่ต้องมีบัญชี) ปี 2003–2010 และ 2012–2020 เท่านั้น · usage: python fl2_histdata.py <โฟลเดอร์> | --selftest
ทางเดียวกับที่หน้าเว็บทำ: อ่านหน้าของคู่และปี → ส่งแบบฟอร์มในหน้านั้น → ได้ zip · ห่างกัน GAP วินาที · ไฟล์ที่มีแล้วไม่ขอซ้ำ · เว็บปฏิเสธหรือตอบสิ่งที่ไม่ใช่ข้อมูลที่ขอ = หยุดทันที ไม่ลองเลี่ยง
โฟลเดอร์ผล: DAT_ASCII_<คู่>_M1_<ปี>.csv และ manifest.txt (ชื่อ จำนวนแถว แถวแรก แถวสุดท้าย sha256) · ข้อมูลใช้ส่วนตัว ห้ามขึ้น repo · ไม่พิมพ์ราคา"""
import sys, os, io, re, time, hashlib, zipfile, urllib.request, urllib.parse
PAIR, YEAR, GAP, HOST = {"EURUSD": (.5, 2), "USDJPY": (50, 200)}, [*range(2003, 2011), *range(2012, 2021)], 8, "https://www.histdata.com"


def form(page, pair, year):
    """ค่าที่ซ่อนในแบบฟอร์ม file_down ของหน้า · ต้องเป็นคู่ ปี และชนิดที่ขอ"""
    m = re.search(r'<form[^>]*id="file_down"[^>]*>(.*?)</form>', page, re.S); assert m, "ไม่พบแบบฟอร์มในหน้า"
    v = {}
    for x in re.findall(r"<input[^>]*>", m[1]): a = dict(re.findall(r'(\w+)="([^"]*)"', x)); v.update({a["name"]: a.get("value", "")} if a.get("name") else {})
    assert (v.get("date"), v.get("fxpair"), v.get("platform"), v.get("timeframe")) == (str(year), pair, "ASCII", "M1") and v.get("tk"), f"แบบฟอร์มไม่ตรงกับที่ขอ {sorted(k for k in v)}"; return v


def unzip(blob, name):
    z = zipfile.ZipFile(io.BytesIO(blob)); assert name in z.namelist(), f"ใน zip ไม่มี {name}"; return z.read(name)


def rows(b, pair, year):
    """ตรวจเนื้อ csv: หกช่อง (ราคาอาจมีช่องว่างต่อท้าย พบจริงใน EURUSD มี.ค. 2004) ทุกแถวเป็นปีที่ขอ มีครบ 12 เดือน ราคาอยู่ในช่วงของคู่ · นับเวลาที่ย้อน (`prep` เรียงเอง) → บรรทัดของ manifest"""
    name = f"DAT_ASCII_{pair}_M1_{year}.csv"; L = b.decode("ascii").replace("\r", "").strip().split("\n"); t = [x[:15] for x in L]
    assert len(L) > 1000 and all(re.fullmatch(r"\d{8} \d{6}(;[0-9.]+ *){5}", x) for x in L), "รูปแบบแถวไม่ตรง"
    assert all(x[:4] == str(year) for x in t), "มีแถวนอกปีที่ขอ"; assert len({x[4:6] for x in t}) == 12, "ไม่ครบ 12 เดือน"
    lo, hi = PAIR[pair]; assert all(lo < float(p) < hi for x in L for p in x.split(";")[1:5]), "ราคานอกช่วงของคู่"; back = sum(a > c for a, c in zip(t, t[1:])); return f"{name} แถว {len(L)} · {t[0]} ถึง {t[-1]} · เวลาย้อน {back} · sha256 {hashlib.sha256(b).hexdigest()}"


def web(url, data=None, ref=None):
    q = urllib.request.Request(url, urllib.parse.urlencode(data).encode() if data else None, {"Referer": ref} if ref else {})
    with urllib.request.urlopen(q, timeout=120) as r: return r.read()


def fetch(folder, get=web, gap=GAP):
    os.makedirs(folder, exist_ok=True); book = os.path.join(folder, "manifest.txt"); n = 0
    for pair in PAIR:
        for year in YEAR:
            f = os.path.join(folder, f"DAT_ASCII_{pair}_M1_{year}.csv")
            if os.path.exists(f): continue
            u = f"{HOST}/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair.lower()}/{year}"
            try: v = form(get(u).decode("utf-8", "replace"), pair, year); time.sleep(gap); b = unzip(get(HOST + "/get.php", v, u), os.path.basename(f)); line = rows(b, pair, year)
            except Exception as e: print(f"[histdata] STOP {pair} {year}: {type(e).__name__} {e}"); return 1
            with open(f + ".part", "wb") as h: h.write(b)
            with open(book, "a", encoding="utf-8") as h: h.write(line + "\n")
            os.replace(f + ".part", f); n += 1; print(line, flush=True); time.sleep(gap)
    L = open(book, encoding="utf-8").read().split("\n") if os.path.exists(book) else []
    for pair in PAIR:          # อ่านทุกไฟล์จากดิสก์ใหม่ รวมไฟล์ที่มีอยู่ก่อน
        for year in YEAR:
            try: assert rows(open(os.path.join(folder, f"DAT_ASCII_{pair}_M1_{year}.csv"), "rb").read(), pair, year) in L, "ไม่ตรงกับ manifest"
            except Exception as e: print(f"[histdata] STOP ตรวจซ้ำ {pair} {year}: {type(e).__name__} {e}"); return 1
    print(f"[histdata] ครบ {len(PAIR) * len(YEAR)} ไฟล์ · โหลดรอบนี้ {n}"); return 0


def selftest():
    import tempfile; bad = 0; seen = []
    def ok(n, x): nonlocal bad; bad += not x; print(("  OK  " if x else "  BAD ") + n)
    def site(wrong=None, year=0, page="", days=12, price=None):
        def get(u, data=None, ref=None):
            seen.append(u)
            if not data: p, y = u.split("/")[-2:]; return (page or f'<form id="file_down" method="POST"><input type="hidden" name="tk" value="k1" /><input type="hidden" name="date" value="{y}" /><input type="submit" value="x" /><input name="datemonth" value="{y}" /><input name="platform" value="ASCII" /><input name="timeframe" value="M1" /><input name="fxpair" value="{p.upper()}" /></form>').encode()
            if wrong == data["date"]: return b"<html>limit</html>"
            assert None not in data; p = price or {"EURUSD": 1.1, "USDJPY": 110}[data["fxpair"]]; y = int(data["date"]) + year; q = io.BytesIO()
            with zipfile.ZipFile(q, "w") as z: z.writestr(f"DAT_ASCII_{data['fxpair']}_M1_{data['date']}.csv", "".join(f"{y}{m:02d}05 {i // 60:02d}{i % 60:02d}00;{p}{'  ' * (m == 3)};{p};{p};{p};0\n" for m in range(1, days + 1) for i in range(1200 // days)))
            return q.getvalue()
        return get
    with tempfile.TemporaryDirectory() as w:
        a = os.path.join(w, "a"); ok("ครบ 34 ไฟล์ · หน้าและแบบฟอร์มอย่างละครั้งต่อไฟล์", fetch(a, site(), 0) == 0 and len(os.listdir(a)) == 35 and len(seen) == 68); ok("ไม่ขอปี 2011 และหลัง 2020", not any(x.endswith(("/2011", "/2021", "/2022")) for x in seen)); seen.clear(); ok("รันซ้ำไม่ขอซ้ำ", fetch(a, site(), 0) == 0 and not seen)
        b = os.path.join(w, "b"); ok("เว็บปฏิเสธ = หยุดทันที ไม่เก็บไฟล์เสีย", fetch(b, site("2005"), 0) == 1 and len(seen) == 6 and sorted(x for x in os.listdir(b) if x[:3] == "DAT") == ["DAT_ASCII_EURUSD_M1_2003.csv", "DAT_ASCII_EURUSD_M1_2004.csv"]); ok("รันต่อจากที่หยุด", fetch(b, site(), 0) == 0 and len(os.listdir(b)) == 35)
        ok("แถวผิดปี = หยุด", fetch(os.path.join(w, "c"), site(year=1), 0) == 1); ok("หน้าไม่มีแบบฟอร์ม = หยุด", fetch(os.path.join(w, "d"), site(page="<html></html>"), 0) == 1)
        ok("มีวันเดียวทั้งปี = หยุด", fetch(os.path.join(w, "e"), site(days=1), 0) == 1); e = os.path.join(w, "f"); ok("ราคาผิดคู่ = หยุดที่ไฟล์แรกของคู่ที่สอง", fetch(e, site(price=1.1), 0) == 1 and len(os.listdir(e)) == 18)
        x = os.path.join(b, "DAT_ASCII_USDJPY_M1_2006.csv"); q = open(x, "rb").read(); open(x, "wb").write(q[:q.rstrip().rfind(b"\n") + 1]); seen.clear(); ok("ไฟล์ถูกแก้หลังบันทึก = หยุด ไม่ขอเว็บ", fetch(b, site(), 0) == 1 and not seen); open(x, "wb").write(q); ok("คืนไฟล์เดิม = ผ่าน", fetch(b, site(), 0) == 0)
    print(f"[histdata] selftest {'FAIL' if bad else 'ALL PASS'}"); return 1 if bad else 0


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else fetch(sys.argv[1]) if len(sys.argv) == 2 else 2)
