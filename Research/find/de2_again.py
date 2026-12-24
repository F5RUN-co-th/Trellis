# -*- coding: utf-8 -*-
"""de2_again — de2_data `again` ที่หยุดเมื่อคำขอล้มเหลวติดกัน 30 ครั้ง (5 ชั่วโมง × 6 ครั้ง) โดยนับเฉพาะคำขอที่ถามต้นทางจริง · ไม่แก้ de2_data
เหตุ: ตัวนับ "ติดกัน 5" ใน fetch() ถูกรีเซ็ตโดยชั่วโมงที่มีไฟล์แล้ว จึงไม่หยุดเมื่อถามซ้ำชั่วโมงที่กระจายทั้งปี
usage: de2_again.py <โฟลเดอร์ Scripts> <raw> <วันแรก> <วันสุดท้าย> · exit 0 = ไม่มีล้มเหลว · 1 = มีล้มเหลว · 4 = ต้นทางล่ม หยุดก่อนครบ"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import de2_data as D
LIMIT = 5 * D.TRIES


def watch(site):
    bad = [0]
    def get(url):
        try: r = site(url); D.decode(r[1])
        except Exception as e:
            bad[0] += 1
            if bad[0] >= LIMIT: print(f"[de2_again] FAIL: คำขอล้มเหลวติดกัน {LIMIT} ครั้ง หยุดที่ {url} · {type(e).__name__}", flush=True); raise SystemExit(4)          # one() จับเฉพาะ Exception จึงออกทันที
            raise
        bad[0] = 0; return r
    return get


if __name__ == "__main__": sys.exit(D.fetch(*sys.argv[2:5], 1., watch(D.Site(1.)), 5., True))
