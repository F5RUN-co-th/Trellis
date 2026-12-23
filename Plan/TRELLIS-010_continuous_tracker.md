# TRELLIS-010 continuous tracker — หา edge ด้านทิศทางของ XAUUSD ให้ครบทุกทาง

- **เปิดโหมด:** วินสั่ง 2026-12-22 · **master plan:** `Plan/TRELLIS-010_brain_research_workflow.md` + LEDGER `CURRENT FRONTIER` · **profile เริ่มต้น:** `research-19`
- **คำสั่งวินล่วงหน้า (2026-12-22 · ตอบคำถามก่อนเริ่ม 4 ข้อ · ถ้อยคำ = ตัวเลือกที่วินเลือก):**
  1. AD-4: "สั่งครบทั้ง 4 ขั้น" = readout ครั้งที่ 2 · freeze-commit (+1 ตามลำดับใน LEDGER) · main บน real 2016–2020 · CLAIM · แต่ละขั้นต้องผ่าน SE + Claude Verify ก่อน ไม่ผ่าน = ไม่ทำขั้นนั้น
  2. งบทดสอบ: "รันได้จนครบทุกทาง" = freeze + รัน card ใน §ข ได้ · ไม่เกิน 40 ใบ · pre-register ก่อนรัน · ผ่าน SE + Claude Verify · รายงานทุกใบ
  3. ข้อมูลใหม่: "เฉพาะข้อมูลฟรี" = หลังทดสอบข้อมูลในมือครบ · ไม่สมัครบัญชี ไม่จ่ายเงิน
  4. Git: "commit และ push" = ทุกขั้นที่ผ่านการตรวจ → origin/main · รวม CLAUDE.md · skill 2 ไฟล์ · agent ที่แก้ค้าง
  - ไม่อยู่ในคำสั่ง (ยังห้าม): lockbox 2024–26 · guard 2021–23 · demo/live · runner STOP (D-6)
- **ผลวิจัย** อยู่ที่ LEDGER เท่านั้น
- **ป้าย "รอวินสั่ง"** = hard-stop ใน `.claude/skills/trellis-continuous/SKILL.md` §6/§7

## ก. AD-4 (fine-cadence)
| ขั้น | งาน | profile | สถานะ | หลักฐาน / gate |
|---|---|---|---|---|
| A-1 | กติกาสถานะของ main เป็น predicate + enumerator (ปิด Q1–Q3) | research-19 | **PASS** (SE รอบ 3 + Claude Verify + test) · เข้า `Scripts/` แล้ว · ต่อสาย = A-4 | §ค |
| A-2 | ขยาย `cert_plan.py` ให้รับ variant comparators (แผน §1 C1) | research-19 | **PASS** (SE รอบ 3 + Claude Verify + test) · เข้า `Scripts/` แล้ว | §ง |
| A-3 | รัน comparators c1restr · blk7 (1,900 draws · ~91.8–98.2 ชม. serial ถ้าอัตราเท่า c1full) | research-19 | gate 77 ก่อน draw แรก (ใน `run_d54e50e`) → **ใช้ fallback ของแผน §1: run dir ใหม่** · วินสั่งรันขนาน → 8 ชุด (`cert_shards.py` · branch `a3-shards`) | §จ |
| A-4 | commit A: SPEC lineage · chunk 39 ไฟล์ · `mode_main` · runner · test (แผน §3) | research-19 | **PASS · รวมเข้า main แล้ว (`5d9dceb`)** · A5 ไม่มีชุดล้ม · rg14 เต็ม STATE = PASS และเท่าชุดเดิม 50/50 | §ฉ |
| A-5 | `cert_report_v2` ครั้งที่ 2 | research-19 | วินสั่งแล้ว (1) | รอ A-3 · ตัวรัน `report2.py` พร้อม (Engineer 2 รอบ → PASS · Claude Verify PASS · เกณฑ์ลงทะเบียนในแผน freeze §1) |
| A-6 | commit B = freeze-commit (budget +1 ตามลำดับใน LEDGER) | research-19 | วินสั่งแล้ว (1) | รอ A-4 · A-5 · `ad4_freeze.py` แก้แล้ว: เลข budget จาก LEDGER · หยุดเมื่อ chunk ไม่ตรง `report_inputs.txt` · ถ้ามี variant ไม่ครบต้องแก้ code ก่อน (Engineer J4) · ส่วนเครื่องของ commit B = `host19_a5/commit_b.py` (Engineer PASS ที่ `560721f` · Claude Verify PASS §ฉ2 · ซ้อมบน clone ชั่วคราวด้วย chunk ปลอมผ่าน) · เหลือวันจริง: archive ของ report ครั้งที่ 2 → `commit_b.py` → แถว budget + LEDGER + STATUS → `ledger_check` → `preflight_ref` ใหม่ → commit · ซ้อมเพิ่ม 23 ธ.ค. 10:26 ไทย: emit rc 0 (13 วิ · เปลี่ยนเฉพาะ SPEC_SHA, card_sha_runtime, closure_sha) · manifest + tar rc 0 (74 ไฟล์ · frozen 39 · M1 10) · ยังไม่เคยซ้อม: `check` ของชุดใหม่บน .19 และ chunk จริงของ comparators |
| A-7 | main → CLAIM | research-19 | วินสั่งแล้ว (1) | รอ A-6 |

## ฑ3. การตรวจสอบการทำงานทั้งหมด (วินสั่ง 23 ธ.ค. ~13:15 ไทย)
- **คำสั่งวิน:** "ขอ ให้ engineer ตรวจสอบการทำงานทั้งหมด เพราะ claude อาจจะไม่มีความน่าเชื่อถือ"
- **ผู้ตรวจ:** Engineer ใหม่ 4 ตัวที่ไม่เคย review งานนี้

| ส่วน | ขอบเขต | สถานะ |
|---|---|---|
| 1 | การทำตาม CLAUDE.md และ skill ทุกรอบ · ลำดับ freeze/test · budget · รายงานถึงวิน · ความปลอดภัย | กำลังตรวจ |
| 2 | CE-1, DE-1, NL-1, NL-2, AL-1 | กำลังตรวจ |
| 3 | EV-1, EV-2, TD-1, FX-1, MX-1 · การปิด CT-1, CA-1 | กำลังตรวจ |
| 4 | AD-4, XA-1, SV-1, DE-2 | รายงานแล้ว 13:20 ไทย = PASS-with-changes [Required F1–F2] · ผลตรวจข้างล่าง |

- **หยุดไว้จนส่วนที่เกี่ยวข้องกลับมาและ claude-verify รายข้อเสร็จ:** AD-4 readout ครั้งที่ 2 / freeze / main · `test` ของ XA-1, SV-1, DE-2 · เดินต่อได้: งานคำนวณที่ไม่ใช้ budget และการดึงข้อมูล

### ฑ3.4 ผลตรวจของ Claude ต่อรายงานส่วนที่ 4 (เขียนก่อนแก้ · 23 ธ.ค. 13:27 ไทย)
| # | Tag · Material · Class | หลักฐานที่ Claude เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|
| F1 ด่านแหล่งข้อมูลเงินตก | ใหม่ · Y · A | `probe_sv1/proof.out` 1,411/1,379 · `chain.done` exit=1 05:38 UTC | จริง · **หาสาเหตุแล้ว:** 32 แท่งที่เกิน 31 แท่งอยู่ 17:00–17:59 นิวยอร์ก = ช่วงตลาดโลหะปิด · ไฟล์ทองเดิมมีแท่งชั่วโมงนั้น 0–512 แท่งต่อปีเทียบชั่วโมงข้างเคียง ~15,000 (`closed_hour.py`) · อีก 1 แท่ง 19:04 นิวยอร์ก ไฟล์ทองเดิมไม่มี |
| F2 ผลสอบเทียบ XA-1 ที่ตกไม่ถูกบันทึก | ผลจากการแก้ · Y · B | `sum2.out` 0.0833 / 0.1012 FAIL · hold2 04:56:31 → commit 04:56:48 → ไฟล์ผล 04:57:59 UTC · โอกาส 0.0047 คำนวณเอง | จริง · คำสั่งของ Claude ตอนนั้นพิมพ์เฉพาะบรรทัดวันที่ จึงไม่ได้เห็นตัวเลข แต่ควรเปิดเผยว่าคิวสรุปผลเองแล้ว |
| F3 ด่านการรั่วใส่ทองแค่สองตัว | ใหม่ · N · C | `xa1_leak_wide.py` 1,500 ครั้ง: เดิม 0.049 · ทองตั้งแต่ 01:00 0.058 · สองเท่า 0.068 · เครื่องหมาย 0.051 · กำลังสาม 0.052 (se 0.006) | จริงบางส่วน: รั่วเล็กน้อยผ่านผลตอบแทนทองตั้งแต่ 01:00 เท่านั้น |
| F4 DE-2 ปี 2010 ขาดหนึ่งชั่วโมง | ซ้ำของแผนเดิม (fetch ซ้ำที่ล้มเหลวก่อน `again`) · N · C | `back.done` · 6,367/6,368 | จริง |
| F5 เอกสาร supervisor ไม่มี pointer เรื่อง shard | ใหม่ · N · C | `TRELLIS-010_host19_supervisor.md:166` มี `cert_shards.py` และ pointer ไป Progress Log A-3 อยู่แล้ว | **ไม่จริงในส่วนที่ขอให้แก้** |

| ข้อเสนอ | a เป้าหมาย | b หลักฐาน | c มาตรฐาน | d คุณภาพ | e ต้นทุน | f ของเดิม | g ทางเลือก | ตัดสิน |
|---|---|---|---|---|---|---|---|---|
| F1 หาสาเหตุแล้วเขียนกติกา | ข้อมูลเงินต้องเวลาและราคาถูก | สาเหตุวัดแล้ว | กติกาจากเวลาซื้อขาย เขียนก่อนมีข้อมูลเงิน | เกณฑ์ 99% คงเดิม · เสี่ยงซ่อนข้อผิดในชั่วโมงนั้น แต่ใบใช้เฉพาะ 01:00–21:00 server | แก้ `sv1_fetch.py` + SE ตรวจ | ไม่แตะ `sv1_silver.py` จึงไม่ต้องสอบเทียบใหม่ | ลดเกณฑ์หรือเปลี่ยนวัน = เลือกหลังเห็นผล | รับ: ตัดแท่ง 17:00–17:59 นิวยอร์กทั้งใน `proof` และ `prep` |
| F2 บันทึกผลที่ตก | เปิดเผยทุกผล | จริง | รายงานทุกการรัน | ผู้อ่านเห็นข้อจำกัด | ข้อความ | ไม่มี | ไม่บันทึก = ผิดกฎ | รับ |
| F3 วัดรูปแบบอื่นด้วย script แยก | "พบ" ต้องไม่ใช่ทองเอง | วัดแล้ว | เปิดเผยขอบเขตก่อน freeze | คำอ้างแคบลง | ~1 นาที | hash เดิม | เพิ่มตัวแปรที่ 18: ต้องสอบเทียบใหม่ ~2 ชม. เพื่อ 0.008 | รับ: เขียนใน card ว่าช่อง "ตั้งแต่ 01:00" ที่พบ แยกจากทองตั้งแต่ 01:00 ไม่ขาด |
| F4 ดึงซ้ำเฉพาะปีที่ขาด | ข้อมูลครบ | จริง | – | ครบ | ไม่กี่คำขอ | ไม่มี | – | รับ (อยู่ในแผนแล้ว) |
| F5 เพิ่ม pointer | – | มีอยู่แล้ว | – | – | – | – | – | ไม่รับ · ส่งกลับ |

- **ข้อผิดของ Claude เพิ่ม:** 13:12 และ 13:18 ไทย บอกวินว่าการดึงข้อมูลยังเดินต่อ ทั้งที่การดึงเงินหยุดตั้งแต่ 12:38 ไทย · สาเหตุ: ไม่ได้เปิด `chain.done` หลัง 12:11
- **ยังไม่ได้ตรวจโดยผู้ตรวจ:** `host19_main_*.py` · คำสั่งก่อน 22 ธ.ค. 14:00 UTC · ส่งกลับให้ตรวจก่อน main

## ข. ทางที่ยัง open ใน LEDGER (จัดลำดับหลัง A · แต่ละทาง = card ใหม่ที่ pre-register)
| ทาง | ที่มาใน LEDGER | สถานะ |
|---|---|---|
| ceiling ของ direction ที่ real exit | CLAIM-0010 not-yet-supported | CE-1 (ความไวก่อน) SE PASS · frozen `85bc03b` · จบ · CLAIM-0023 · corr ตรงบนไม้ v4 พักไว้ (§ฌ) |
| adaptive ส่วนที่ยังไม่เทส (aperiodic · P<1 · P≥9 · ρ<0.10 · MONO · representation อื่น) | แถว adaptive | การกลับทิศที่ไม่เป็นคาบบนทุกชั่วโมง = AL-1 จบ CLAIM-0028 (ขอบเขตตาม `supported` เท่านั้น) · ที่เหลือรอผล AD-4 |
| representation: event-functional นอก in-hand · richer nonlinear | แถว nonlinear | richer nonlinear: NL-1 DRAFT 2 `b7d25cd` (branch `nl1` · ทุกคู่ของตัวแปร หักตัวแปรเดี่ยว) · จบ · CLAIM-0025 · ผลเฉพาะบางช่วงของวัน = NL-2 (§ฏ0) · event-functional: EV-1 จบ CLAIM-0026 · EV-2 จบ CLAIM-0027 · ข้อมูลใหม่ = Stage-F เฉพาะข้อมูลฟรี (คำสั่ง 3) |
| discovery ด้วย ex-ante trigger | CLAIM-0004 | DE-1 DRAFT 4 `e6af5d1` (branch `de1`) · **SE PASS** · สอบเทียบ PASS · FROZEN `2b6667c` · จบ · CLAIM-0024 · ต่อด้วย card DE-2 เมื่อมีข้อมูลใหม่ |
| magnitude แบบ session-open | แถว magnitude (prior บาง · priority ต่ำ) | ช่วงเปิดตลาดเฉพาะเรื่องทิศ ยุบเข้า DE-1 DRAFT 4 · ส่วน magnitude = MG-1 DRAFT 0 `a3d9f91` (branch `mg1`) = SE FAIL · พักไว้หลังงานทิศ (SO-1 `2bddb7d` FAIL · เลิกใช้) |
| v4 Dual-Asian demo/forward | CLAIM-0012 | เลื่อนไปหลังงานวิจัยทั้งหมด (วินตัดสิน 2026-10-28) |

## ข2. ลำดับงานคู่ขนาน (ปรับ 2026-12-22 22:18 เวลาไทย · เวลา = ประมาณการ ไม่ใช่เกณฑ์)
ฐานเวลา (วัดแล้ว): seed rg14 14/50 world ใน 5,187 วิ = 370 วิ/world · pilot 30 draws × ~195 วิ · comparators ชุดยาวสุด 250 draws ≈ 13.8 ชม. · regress ~18 นาที · rg14 แบบขนาน 44 นาที · main ≈ 1.95 วิ/การสลับ × 1,000 (ไม่ขยาย) ถึง 6,000 (ขยาย) = 0.5–3.3 ชม. (คำนวณจาก pilot · ยังไม่เคยวัด main · เพดาน runner 11.7 ชม.)

| เวลาไทย | .19 พิสูจน์ | .19 หา | เครื่องวิน (Claude/SE) |
|---|---|---|---|
| 22 ธ.ค. ถึง ~23:35 | seed A-3 (~23:31) | EV-1 โลกจำลอง (~22:45) · AL-1 สอบเทียบ (~23:35) | SE ตรวจ AL-1 · EV-1 อ่าน spread จาก tick |
| ~23:40–~14:00 (23 ธ.ค.) | comparators 8 ชุด | EV-1 ความไว → test (~00:30) · AL-1 ความไว → test (~03:00 ถ้า SE ผ่านโดยไม่แก้ code) · รวมไม่เกิน 4 core | SE + verify + CLAIM ของ EV-1, AL-1 · หาแหล่งข้อมูลฟรีก่อนปี 2011 สำหรับ DE-2 |
| 23 ธ.ค. ~14:00–~15:00 | check · accept · readout ครั้งที่ 2 | ว่าง | SE + verify → freeze-commit (+1) |
| ~15:00–~16:15 | preflight · regress · rg14 ของ closure ใหม่ | ใช้ core ที่เหลือ | เตรียม CLAIM |
| ~16:15–~19:30 | main | ใช้ core ที่เหลือ | SE + verify → CLAIM |

- **2026-12-22 · วินถามว่าลดเวลา test ดีที่สุดแล้วหรือยัง → ยัง:**
  - `rg14` รันทีละ world ทั้งที่ 50 world อิสระต่อ tag และมี checkpoint ราย world (`ad4_card.py:1051-1073`) → ทำให้ขนานใน commit A ก่อน freeze (closure เปลี่ยนที่ freeze อยู่แล้ว) · ต้องแก้คู่กับ gate checkpoint (`host19_run.py:334`) และบรรทัดสดใน judge (`host19_state.py:559-571`) · นำ `root_of`/`other_root` ของ `a3-shards` เข้ามาด้วย · SE + A5 ซ้ำ
  - A5: `fixture_probe` (23 นาที) ขวางชุด mutation ที่ไม่ขึ้นต่อกัน → รอบถัดไปรันพร้อมกัน
  - เวลาของ main ประมาณได้จาก s/draw ของ pilot (B0 = 99) ไม่ใช่ "ไม่มีข้อมูล"
  - ไม่แตะ: สูตร fit ของ AD-4 (closure · ผลต้องตรงทุก byte) · seed ที่กำลังรัน · จำนวนชุด 8
- **CE-1:** ดู §ช

## ค. ขั้น A-1
- **รอบ review ของ A3/A4:** 6 รอบด้วยร้อยแก้ว → เปลี่ยนวิธีเป็น predicate + enumerator (CLAUDE.md class-fix (จ))
- **ข้อค้างจาก Engineer (ฉบับแก้ 4 · PASS-with-changes · ยังไม่ Claude Verify · คัดจากข้อความส่งต่อ session ไม่ใช่ report เต็ม):**
  - Q1 (B สูง) may_spawn ไม่ห้าม MAIN หลัง INVALID แต่ judge ต้องการตัวก่อนหน้า ∈ {INFRA, CUT} → อาจไม่มี run dir ใด accept ได้
  - Q2 (B) นับ infra จาก marker ผิดหน่วย ต้องนับจากบันทึก attempt ของ phase-1
  - Q3 (ก B · ข C) attempt 5 ถูกตัดหรือได้ rc 70 → ต้องมีทางต่อ
  - Q4/Q5 (C) snapshot record ทุกครั้งที่ปิด run dir · ถ้อยคำเพดาน 5
- **การตัดสินทางเทคนิคในร่างแรก (ข้อ 3 และ 4 ถูกแทนด้วยผลของ SE รอบ 1 ข้างล่าง):**
  1. โมดูลแยก `Scripts/host19_main_state.py` (เพิ่มใน HOST_FILES · นอก CLOSURE_FILES: แก้กติกาสถานะต้องไม่เปลี่ยนตัวตนของ test ที่แตะ real แล้ว)
  2. marker `real_observed` = record ของ attempt ที่ n เอง (`start.<n>`) → หน่วยนับเดียว (Q2)
  3. (a) คำนวณจาก record ไม่มีไฟล์แยก → ไม่ต้องมี attempt ที่ 5 เป็นกรณีพิเศษ (Q3 · Q5)
  4. เรียกซ้ำหลังมี completion = สร้างรายงานใหม่จาก record แล้ว rc 0 (แผนแก้ 4 ให้ rc 70) ตาม card :144 phase-2
  5. may_spawn และ judge ใช้ `main_can_spawn` ตัวเดียว (Q1)
  6. **ต่างจากแผน:** stop rule เทียบกับทุก attempt ก่อนหน้า (แผน = ครั้งก่อนครั้งเดียว) · rc 70 รันซ้ำได้ (แผน :79 = INVALID) · ABORT รันซ้ำได้ (แผน :80 = INFRA/CUT เท่านั้น) · ไม่เทียบ class กับ record ราย attempt (แผน :84)
- **ผลรันบน .19 (2026-12-22 · `probe_main_state/` · module sha `4b7f4875…` · self-assessment ของ Claude):**
  - รอบ 1 (enum `ab9a0693…`): I1–I6 OK · mutation ไม่จบใน 540 s
  - รอบ 2 (enum `cc17f7c9…`): I1–I6 OK แต่ mutation หลุด 4/18 (X7 · X9 · X12 · X15) → invariant ไม่พอ
  - รอบ 3 (enum `5622f973…`): เพิ่ม I7–I9 + เหตุการณ์อ่าน record ล้ม → I1–I9 OK · 6,502 state · 3,280,480 เหตุการณ์ · mutation 18/18 · รวม 18.8 s
- **Claude ผิด:** ใช้ `timeout` บน .19 = ส่ง signal ไป process (ของตัวเอง) ขัดกฎห้ามส่ง signal → จำกัดเวลาใน script แทน
- **guard_19 deny 2 ครั้ง (upload):** ต้นทางอยู่ในตัวแปร shell · ค่าของ `-o BatchMode=yes` ถูกอ่านเป็นชื่อไฟล์ → ใช้ path เต็ม ไม่ใส่ `-o` · วินชี้ (2026-12-22) ว่าเรื่องเทคนิคแบบนี้ Claude แก้แล้วทำต่อ ไม่หยุดถาม
- **SE รอบ 1 (PASS-with-changes · #1–#10) → Claude Verify:** ข้อเท็จจริง #1–#8 และ #10 ตรง code · #9 ตรงบางส่วน (tracker ถูก update หลัง SE เริ่มอ่าน)
  - #1 ปรับ: ตัดการสร้างรายงานออกจาก main · #2 ปรับ: สถานะ `DISCLOSE` · #3 ปรับ: `void.json` ถาวร + sha ของกติกา (ต่าง = DISCLOSE) · #4 รับ + ปิดช่อง "(a) บันทึกไม่ได้ + runner INVALID → PASS ใน run dir ใหม่"
  - #5 #6 #7 รับ → ทำใน A-4 (Q1 ยังไม่ปิดจนถึงตอนนั้น) · #8 รับบางส่วน · #10 class C (residual)
- **SE รอบ 2 (PASS-with-changes · R2-1…R2-5):** รับ R2-1 (คำตัดสินต่อเหตุกำหนดก่อนแตะ real: (a) ที่หาย = VOID) · R2-2 (ชนิดของ exception ออก LOG ก่อนแตะ store) · R2-3 · R2-4/R2-5 เป็นข้อบังคับใน docstring · ไม่รับ `may_spawn` ข้าม run dir (ผลเป็น VOID แล้วทุกทาง · ดรอป = อาจคำนวณเปล่า 1 รอบ · SE เห็นด้วยรอบ 3)
- **SE รอบ 3 = PASS** · R3-1…R3-3 เป็น class C → ทำใน A-4
- **ผล test ที่ sha สุดท้าย (.19 · module `3a39fccd…` · enum `24dbf10d…`):** I1–I11 · Q · FS ผ่าน · 1,560,220 state · mutation 39/39 (38 ข้อผิด + ตัวควบคุม)
- **เงื่อนไขปิด A-4:** ตรวจจำนวน byte ใน `write_json_atomic` · โหลด real ใน `open_store` · enum ขับ `classify_attempt`/`may_spawn`/`judge` จริง · `origins`/`main_child` จาก LOG จริง · `rules` จาก run dir ที่ถูกตัดสิน · judge จับ `RecordError` · p/verdict/readout คำนวณใน `compute()` · script รายงานเปิดได้เฉพาะ PASS หรือ DISCLOSE ที่มีบันทึกของวิน · R3-1 (`_keep_void` เช็ค n) · R3-2 (ตัดหลัง A_LINE)
- **residual:** record หายทั้ง directory · snapshot ของ record (Q4) · record + LOG + rc หายพร้อมกันแยก (a) จาก infra ไม่ได้

## ง. ขั้น A-2
- **SE รอบ 1 (PASS-with-changes · F1–F7) → Claude Verify:** จริงตามที่อ้างทั้ง 7 ข้อ
  - F1 รับ (parser เข้มงวด) · F2 ปรับ (driver ใหม่ `c_comp_d54e50e.sh` แทนการขยาย watch) · F3 ปรับ (กติกาอยู่ในแผน freeze-commit §1) · F4 F5 F6 รับ · F7 หมายเหตุ: `check` ของ c1full เทียบ verdict/draws/series ไม่เทียบ sha ของ output
- **Claude ผิด:** ข้อมูลทดสอบอ่าน `PLANS` ตัวเดียวกับ code ที่ถูก mutate → M29 หลุดในรอบแรก
- **test ของ driver (ตัวแทน cert_plan/runner ใน `/tmp/trlrev.*` · .19):** 19/19 · driver sha `05d7f3df…`
- **SE รอบ 2 (PASS-with-changes · G1–G4):** รับทั้งหมด · G1 mutant M32 อยู่นอกส่วนที่ mutate ได้ → ย้าย `parse_opts` · G2 นิยาม "ครบ" และชุด chunk ขัดกันในแผน → แก้ §1
- **SE รอบ 3 = PASS** · H1 (class C · residual): driver ตรึง `run_d54e50e` → ถ้าต้องใช้ fallback run dir ใหม่ ต้องทำ driver ฉบับใหม่และตรวจตอนนั้น
- **ผล test ที่ sha สุดท้าย (.19 · `312f54dc…`):** selftest 90/90 · mutation 33/33 + M0 ทุก shard · `check` c1full PASS 1150 draws 11 series · `host19_watch` selftest 41/41

## จ. ขั้น A-3 (ลำดับงาน)
| ลำดับ | ทำอะไร | เกณฑ์ผ่าน | ไม่ผ่าน |
|---|---|---|---|
| 1 | commit + push แผน/code ก่อน draw แรก | `ledger_check` PASS | หยุดแก้ |
| 2 | `phase1 c1restr` → `phase1 blk7` (10 + 10 draws) | driver exit 0 · c1full ยัง PASS | หยุดรายงานวิน (D-6) |
| 3 | ประกาศ cost จาก s/draw ที่วัดได้ | – | – |
| 4 | `all c1restr` → sha256 ของ chunk → `all blk7` → sha256 → `final` | check ครบ 3 variant PASS | กติกาแผน §1 |
| 5 | accept + archive | accept PASS · `archive_check` PASS | หยุดรายงานวิน |
- **2026-12-22 08:22:37 UTC · `phase1 c1restr` = STOP rc 77 (seq 164):** `env fingerprint ต่างจาก attempt แรกของ RUNDIR: sha_libc.so.6,sha_libm.so.6` · libc6 ของ .19 = `2.39-0ubuntu8.13` (ตอน R-A/A-1 = `8.9`) · ไม่มี attempt ไม่มี chunk ของ comparator · blk7 ไม่ถูกเริ่ม · `check` c1full หลังเหตุ = PASS 1150 draws
- **ทางสำรองที่ลงทะเบียนแล้ว (แผน §1 fallback):** run dir ใหม่ที่ commit เดิม → R-A (≈ 7.4 ชม.) + pilot → 3 draw ของ c1full แบบ Rec-4 (ป้าย MATCH/MISMATCH) → comparators 1,900 draws · ต้องมี driver ฉบับ run dir ใหม่ (H1) + SE ก่อน · ความเสี่ยงที่เหลือ: libc6 เปลี่ยนอีกระหว่างรัน = หยุดแบบเดิม
- **Rec-4b (2026-12-22 · 3 draw ของ c1full ใต้ libc6 8.13) = MATCH 3/3** → ความเสี่ยงของ gate 3-draw ใน main จาก libc6 8.13 ปิดสำหรับ 3 draw นี้ · ~~A-3 ยังรอวินสั่ง~~ gate 77 ของ run dir เดิมไม่เปลี่ยน
- **2026-12-22 · Claude ตัดสิน: ใช้ fallback ไม่ข้าม comparators** · แผน §1 กำหนดไว้ก่อนแล้ว ("fp ต่าง = gate 77 ไม่มี attempt → ใช้ fallback" ไม่มีเงื่อนไขวินสั่ง) · ไม่ใช่ retry ของ D-6 (ไม่มี attempt เกิดขึ้น · run dir ใหม่) · trade-off: ~100-105 ชม. เครื่อง แลกกับรู้ว่าผลไวต่อการเลือก null แค่ไหน
- **Claude ผิด:** ถามวิน ก/ข ซ้ำหลายรอบทั้งที่เป็นเรื่องเทคนิคและแผนตอบไว้แล้ว (วินติง 2026-12-22) → A-3 ช้าโดยไม่จำเป็น
- **driver ของ fallback (`Scripts/ad4_cert_out_v2/host19_d54e50e_c2/`):** SE รอบ 1 PASS-with-changes (C2-1…C2-4 · รับทั้งหมด · C2-1 ปรับ: ไม่มี attempt = exit 2 เพราะ `fp_diff` คืน [] เมื่อไม่มี attempt) → รอบ 2 **PASS** · C2-5 (class C · ไฟล์ sha ไม่ครบค้าง) แก้ด้วย tmp + mv · ลำดับ: commit นี้ → `t_comp_c2.sh` ผ่าน → A5 ของ A-4 จบ (lock) → `mk_c2.py` → `chk_env_c2.py` ต้องได้ 2 → R-A + pilot → `chk_env_c2.py` ต้องได้ 0 → accept → phase1 → cost → all → final
- **2026-12-22 · ลำดับงาน:** ระหว่าง .19 รัน A-3 → ออกแบบ card ใหม่ใน §ข คู่กัน (งานเอกสาร ไม่ใช้ lock ของ .19)
- **2026-12-22 · วินสั่ง: "ทำแบบ erfx รันขนานบน .19 ไม่ลดคุณภาพ"** → A-3 แบบทีละงาน (X1 · supervisor D-1) ถูกแทน · ยังไม่เริ่ม R-A ใน `run_d54e50e_c2` · **RC:** X1 เป็นการเลือกของ Claude เพราะ supervisor เฝ้า leaf ตัวเดียว ไม่ใช่ข้อจำกัดของงานวิจัย (card :88 ออกแบบ 12 workers · draw อิสระต่อ seed)
- **แบบรันขนาน:** หลาย run dir พร้อมกัน แต่ละชุดมี ROOT/lock/seq/สำเนา repo ของตัวเอง (แบบ `ci/run-integration-shards.sh` ของ erfx) · แบ่งเป็น series เต็ม (ไม่ตัด k กลาง series → กติกา continuity/overlap เดิมใช้ได้) · จำนวน draw และ seed คงเดิม · จำนวนชุดเลือกจากผลวัด `probe_c2/bench2.out`
- **SE รอบ 1 = FAIL (SH-1…SH-8)** → รับ SH-1 (python อยู่ที่ BASE ไม่ใช่ ROOT) · SH-2 (แยก variant · seed แยก) · SH-3 (cgroup v2 เปิด cpu controller ยืนยันบน .19 → nice ไม่พอ · เลือก 8 ชุด chunk 5 draws) · SH-5 · SH-7 · SH-8 · ปรับ SH-4 (gate 76 = รอ ไม่จำกัดครั้ง) · SH-6 (รายงานอัตราแทนการหยุดประกาศ)
- **SE รอบ 2 = PASS-with-changes (SH-9 · SH-10)** → รับทั้งสอง: seed รอเมื่อ gate 76 · `replace` เป็น allow-list
- **SE รอบ 3 = PASS** (`f59b5f4`) · residual class C: SH-12 (`_ArrayMemoryError` ต้องใช้ `--win`) · SH-13 (RG12Collapse ใน h0cal/h0val ห้ามแม้มี `--win`) = เข้มกว่าแผน แก้เมื่อเกิดจริง
  - Claude Verify: SE ให้รอ A5 จบก่อน seed → จริงบางส่วน · งานของ A5 ที่ใช้ runner จบแล้ว (regress rc 0 · main gate 77 ตามคาด) · ที่เหลือไม่สแกน process ไม่ใช้ lock (grep `83caf0b`) ยกเว้น `ad4_main_fixture.py:76` ตั้ง `TRELLIS_RUN_ID` ปลอม → รอเฉพาะ fixture_probe จบ
  - ยังไม่เคยรันจริง: `fan` · `start` · `work` · `replace` → หลัง `start` ดู `status` จนทุกชุดมี chunk แรก OK · ถ้ามี `replace` ต้องเก็บ sha ของ chunk ในชุดที่ปลด (แผน §1 `chunks_all`)
  - หลักฐาน: `Scripts/ad4_cert_out_v2/host19_a3_prep/`
- **ผลบน .19:** `cert_shards --selftest` 48/48 (`f59b5f4`) · accept selftest 235/235 · mutation 19/19 (`c752934` · สองไฟล์นี้ไม่เปลี่ยนหลังจากนั้น) · smoke preflight สอง ROOT ทับเวลากัน rc 0 ทั้งคู่
- **Claude Verify ฉบับเต็มของ SE A-3 (2026-12-22 · อ่าน `cert_shards.py` ที่ `f59b5f4` ทั้งไฟล์ใหม่):** แทนการตรวจแบบย่อครั้งก่อน

| ข้อ | หลักฐานใน code | ผล | เกณฑ์ a–g ที่ตัดสิน |
|---|---|---|---|
| SH-1 python/ข้อมูลอยู่ที่ BASE | `PY = BASE/python` · `rd(i)` แยก ROOT ต่อชุด | ปิด · smoke สอง ROOT rc 0 | b d f |
| SH-2 แยก variant · seed แยก | `assign` แบ่งครึ่งต่อ variant · `sh` เริ่มที่ 1 | ปิด · variant หนึ่งล้มไม่หยุดอีกตัว | a d |
| SH-3 ไม่กินเครื่องร่วม | `CHUNK = 5` · `room` load < W+4 | ปิด · แลกกับ chunk มากขึ้น | d e g |
| SH-4 gate 76 | `outcome` WAIT เฉพาะ gate 76 ที่ไม่มี `[run] end` | รับแบบปรับ: รอไม่จำกัดครั้ง เพราะไม่มี attempt เกิดขึ้น | b f g |
| SH-5 plan ไม่คำนวณซ้ำ | `plan_load` อ่าน `plan.json` | ปิด | d |
| SH-6 เวลา/อัตรา | `status` แสดง s/draw และเวลาที่เหลือ | รับแบบปรับ: ไม่หยุดประกาศเวลา | e |
| SH-7 union = listed | `verify_union` + ชื่อ chunk ไม่ซ้ำข้ามชุด | ปิด | a d |
| SH-8 env เทียบ Rec-4b | `env_diff` ทุก attempt ยกเว้น `host_sha` | ปิด · seed จริง = เท่ากัน | d f |
| SH-9 seed รอ gate 76 | `seed` วน WAIT ที่ mode เดิม | ปิด · selftest ครบ 4 mode | b |
| SH-10 `replace` | `replaceable` เป็นรายการอนุญาต | ปิด · enumerate ทุกคู่ | d f |
| SH-11 comment ของ `room()` | comment ระบุ "คุม load รวมของเครื่อง … นับรวมงานของเราเอง" ตรงกับ `load1 < W + 4` | ปิด | d |
| SH-12 SH-13 | `replaceable` | residual class C (เข้มกว่าแผน) | e |

## ฉ. ขั้น A-4
- **SE รอบ 1 (PASS-with-changes · A4-1…A4-11) → Claude Verify:** ข้อเท็จจริงตรงกับไฟล์ทั้ง 11 ข้อ · ไม่พบข้อผิดในสูตรของ `main_compute`
  - รับ: A4-2 (`chunks_all` รวม h0pilot) · A4-4 (สร้าง `preflight_ref` ใหม่ใน commit A) · A4-5 (test ผ่าน `main_check` และ `mode_main` ทั้งเส้น) · A4-7 · A4-8 · A4-9 (เฉพาะ `GateError`) · A4-10
  - รับแบบปรับ: A4-1 ป้ายที่คาดคิดจากสิ่งที่ลงดิสก์ ไม่ใช่เหตุจริง (ตาม SE ตรงตัวจะผิดที่ `a_cut → ok`: record ไม่เห็น (a) จึงคำนวณต่อ แล้ว judge ให้ VOID) · A4-3 หาที่มาด้วย `run_id` ก่อนชื่อ · A4-6 คำนวณ d-ACF ใน `main_compute` ด้วยสูตร `ad1_card.mode_acf` · A4-11 ตรวจใน fixture แทนการเพิ่มใน `tag_universe` (tag เป็นค่าคงที่ · ไม่เปลี่ยน output ของ RG9)
- **SE รอบ 2 (PASS-with-changes · N2-1…N2-5):** รับทั้งหมด (อยู่ในชุด test ทั้งสิ้น) · ถอน mutant S11 (สมมูล: `FileStore._load` โยน error เดียวกัน) → เหลือ 17 · **SE รอบ 3 = PASS ของร่าง** (ไม่ใช่ผล test)
- **วิธีส่ง package ขึ้น .19 (2026-12-22):** guard_19 ปฏิเสธ tar (> 20 MB + มีคำต้องห้าม) · ไฟล์ที่ติดจริงมีไฟล์เดียวคือ `ad4_card.py` ฉบับใหม่ (ตัวแปรชื่อ `kill` · `~ t(df)`) · วินเปิด repo เป็น public → ใช้ทางของ spec supervisor :116: push branch → fresh clone บน .19 ไม่มี credential → ประกอบ run dir จาก clone + M1 ของ `run_d54e50e` · sha256 ตรง manifest 35/35
- **rg14 แบบขนาน (branch `a4-rg14`):** งานทีละ world เดิม แบ่งให้ 8 process ภายใต้ supervisor เดียว
  - SE รอบ 1 PASS-with-changes → F1 รับแบบปรับ (แม่ปิด stdin ลูกหยุดหลัง world ปัจจุบัน · ไม่แก้ supervisor · SE ถอน R1) · F2 F3 F6 F7 F8 รับ · F5 ไม่ทำ (class C)
  - SE รอบ 2 (`6d431f2`): ส่วน rg14 PASS-with-changes [F9 = SCRIPT INDEX ขาดสองไฟล์] → แก้ที่ `7fe74e6` · `ledger_check` PASS · code ไม่เปลี่ยน
  - residual class C: F10 (ออก 137 ทั้งที่มีข้อผิดอื่นร่วม) · F11 · F12 · ~~F13~~ (ปิด · `shard_92/run_m` gate 77)
  - fixture บน .19 ผ่านทั้งหมด (`probe_rg2/fixture.out`) · accept 236/236 · mutation 20/20 · rg14 เต็มเทียบ `checkpoint_v6_r5_2c58d3b8_complete.json` = 50/50 เท่ากัน
- **A5 ของ `83caf0b`:** ผ่านทุกข้อ · SE: ใช้รับรอง commit ที่จะรวมไม่ได้ (G3) → รับ · G1 (ไม่มีหลักฐานดิบของ main ก่อน rg14): หลักฐานมีอยู่ใน `run_83caf0b/run/gate.00000167.*.77.rec` แต่ไม่ได้ส่งให้ SE · G4 รับ
- **A5 ของ `7fe74e6` (`probe_a5_7fe74e6/a5.out`):** judge เก่า/ใหม่เท่ากัน 11 ชุด · `cert_report_v2` sha ตรง · accept 236/236 · mutation: accept 20/20, enum, real และ cert_plan ทุก shard rc 0 · preflight → regress rc 0 → main ก่อน rg14 = gate 77 (`run_7fe74e6`) · `fixture_probe` 60/60 · rg14 เต็ม PASS (`shard_91`)
- **SE ตรวจผล + tree ที่ `5d9dceb` = PASS** · claude-verify = PASS · **รวมเข้า origin/main แล้ว** (fast-forward `d12a85a` → `5d9dceb`)

| # | หลักฐานที่ Claude เปิดเอง | ผล | การจัดการ |
|---|---|---|---|
| H1 (C) | โฟลเดอร์หลักฐานไม่มี fixture.out | จริง | เพิ่ม `rg14_fixture.out` `rg14_rg2.out` |
| H2 (C) | `probe_rg2/clone` HEAD = `6d431f2` · script .py ทุกไฟล์ใน `shard_91` ตรงกับ clone (cmp) | จริงว่า archive ไม่ระบุ · commit ยืนยันแล้ว | เพิ่ม `rg14_manifest.json` + Progress Log |
| H3 (C) | `a5b.py:48,51` ตัดสองรายการแรกและไม่นับ runner | จริง | แก้ถ้อยคำ |
| H4 (C) | ข้อความเก่า 4 จุดใน tracker | จริง | แก้แล้ว |
| H5 (C) | card CE-1 ใน main ยังเป็น DRAFT 1 | จริง | ใส่บรรทัดชี้ `ce1` `85bc03b` |
| H6 (C) | `git merge-tree` ชนที่ LEDGER ทั้ง 3 branch | จริง | แก้ตอนรวม แล้วสร้าง index ใหม่ |
- **ข้อห้ามจน comparators จบ (SE §5):** ห้ามรัน `ad4_main_fixture.py --probe` บน .19 (ตั้ง run id ปลอม ทำให้ chunk ถัดไปถูกปฏิเสธ) · ห้ามคัดลอก code ใหม่ทับ `shard_*/run_a3` · **จนถึง commit B:** ห้ามรวม branch ที่แก้ `CLOSURE_FILES`/`HOST_FILES`

- **rg14 เต็มบน .19:** run dir ของ code เก่า (`shard_90`) ได้ gate 76 (load 8.68 ≥ 7) = ไม่มี attempt · ไม่ใช้ต่อเพราะ code ถูกแทนแล้ว · run dir ของ `6d431f2` (`shard_91`) มีตัวรอเครื่องว่าง `rg2_go.sh` (วนเฉพาะ gate 76)
- **rg14 เต็มแบบขนาน (code `6d431f2` · .19 · 10:04:49–10:48:24 UTC):** exit 0 · verdict PASS · เทียบ checkpoint ของชุดเดิม 50/50 world ทุกค่าเท่ากัน (ยกเว้น closure_sha ที่ไม่เทียบ)
- **F13 (main ใน shard):** ผล rc 77 ใน `probe_a5_7fe74e6` มาจากด่าน receipt ไม่ใช่ด่าน shard → ทดสอบใหม่ใน `shard_92/run_m` (สำเนา repo ไม่มี receipt) ได้ rc 77 reason "main รันได้เฉพาะ run dir ใต้ …" = ด่านใหม่ทำงาน

## ฉ2. เตรียม A-5 และ A-6: ผลตรวจราย finding (23 ธ.ค. · Engineer 4 รอบ: `69811c9` PASS-with-changes → `236e6bf` PASS → `326ab1b` PASS → `560721f` PASS)
| # | Material · Class | ผลตรวจของ Claude (หลักฐานที่เปิดเอง) | ตัดสิน |
|---|---|---|---|
| J1 `--also` ผิด path ถูกข้ามเงียบ | Y · B | จริง: output กับไม่ใส่ `--also` เท่ากันทุก byte | รับแบบปรับ: เทียบชื่อและ sha ทุกไฟล์กับ `report_inputs.txt` (`ad4_freeze.py:24-31`) แทนการพิมพ์จำนวนให้คนเทียบ |
| J2 card ที่ล็อกยังเขียน 7/40 | Y · B | จริง: card :11 :142 :144 :153 | รับ: errata + `<N>` จาก LEDGER |
| J3 เลข 16 อาจไม่มีแถวใน LEDGER | Y · C | จริงจากการอ่านแผน :105 | รับ: เพิ่มแถวหลัง `--apply` |
| J4 variant ที่ไม่ครบไม่มีที่ใส่ป้าย | N · C | จริง: `comparators()` หยุดเมื่อมีไฟล์นอกรายการ | รับแบบมีเงื่อนไข: ทำก่อน A-6 เฉพาะเมื่อมี variant ไม่ครบ |
| J5 ไม่เทียบบรรทัด NON-OP ของ c1full | N · C | จริง: แก้ 13 บรรทัดแล้วยังผ่านทุกเกณฑ์ | ไม่แก้ตัวรันที่ลงทะเบียนแล้ว · หลัง exit 0 เทียบ 13 บรรทัดนี้ด้วยและรายงาน (ข้อมูลชุดเดิม ควรเท่ากัน · ไม่ใช่เกณฑ์ตัดสิน) |
| J6 ไม่เตือนถ้าลืมใส่ variant ที่ครบ | N · C | จริง: `main()` ตรวจเฉพาะชื่อที่ใส่ | ไม่แก้ · คำสั่งวันจริงเขียนไว้ข้างล่าง |
| J7 ล้มหลังสร้าง `BASE` ต้องย้ายเอง | N · C | จริง: `report2.py:28` | ไม่แก้ · ตั้งใจให้ไม่รันซ้ำเอง (D-6) |
| K1 `--also` ต้องเป็นโฟลเดอร์แบน | N · C | จริง: `ad4_freeze.py:26,29` | รับ: เขียนในแผน §1 |
| K2 ที่วางแถว budget | N · C | จริง | รับ: เขียนในแผน §4 |
| K3 อ้าง `:157` ที่จะเลื่อน | N · C | จริง: §8 ใหม่ยาวกว่าเดิม 5 บรรทัด | รับ: อ้าง [R4-J] แทน |
| L1 โหมดจริงไม่ตรวจ gate บน pin จริง | N · C | จริงที่ `326ab1b` · ตอนนี้ลำดับ = apply, seal, check, GATE, scan, ledger | รับ |
| L2 ล้มกลางทาง card ค้าง | N · C | จริง | รับ: วิธีถอยใน docstring |
| L3 วันที่หัวข้อ §8 | N · C | จริง | รับข้อความของ Engineer |
| L4 `ledger_check` ก่อนเพิ่มแถว | N · C | จริง | ไม่แก้ code: แผนสั่งรันซ้ำก่อน commit |
| M1 emit จาก clone ใช้ code ของ repo หลัก | N · C | จริง: `ad1_card.py:33` `ad2_card.py:28` · ตอนซ้อม `Scripts/` สองที่เท่ากัน | รับ: ทำใน repo หลัก · ไม่แตะ path ตายตัว (CLOSURE_FILES) |
| M2 `--also` แบบ relative | N · C | จริง: code ไม่แปลงเป็น path เต็ม | รับ: ใช้ path เต็ม |

- **เกณฑ์ a–g ของข้อที่รับ (J1–J3, K, L1–L3, M):** a ปกป้องความถูกต้องของบันทึก freeze ซึ่งอยู่บนเส้น AD-4 · b มีหลักฐานตามตาราง · c fail-loud และแหล่งเดียว (single source) · d เพิ่ม reliability และ reproducibility · security, performance, scalability n/a (รันครั้งเดียว) · e เพิ่มราว 100 บรรทัดนอก CLOSURE/HOST_FILES · f ไม่กระทบ claim, pin หรือ receipt เดิม (`build()` เปล่าให้ค่าเดิม) · g ทางเลือกคือทำด้วยมือ ซึ่งเป็นรากของ J2 จึงไม่เลือก
- **เกณฑ์ a–g ของข้อที่ไม่รับหรือเลื่อน (J4–J7, L4):** b จริงทุกข้อแต่ทุกทางหยุดเองหรือมีขั้นอื่นครอบ · e/f แก้ตัวรันหลังลงทะเบียนมีต้นทุนต่อความน่าเชื่อถือของการลงทะเบียนมากกว่าประโยชน์
- **คำสั่งวันจริง:** A-5 = `report2.py c1restr blk7` (ใส่ทุก variant ที่ `check` ผ่าน) · A-6 = ใน repo หลัก branch ใหม่จาก `a4-commit-a` (branch `main` ในเครื่องตามหลัง 166 commit ห้ามใช้เป็นฐาน) → `commit_b.py "<repo path เต็ม>" --also "<archive path เต็ม>"` → LEDGER + STATUS → `ledger_check` → emit → commit → manifest
- **ยังไม่ได้ทดสอบ และเหตุที่รอ:** `ad4_main_fixture.py` หลัง seal (รันบน .19 ตอนนี้ load ~11.5 จะดันเกินเพดาน 12 ทำให้ comparators หยุดรอ) → รันหลัง comparators จบ ก่อน commit B

## ช. CE-1 (ฝั่งหา · branch `ce1`)
- **SE รอบ 1 ของ DRAFT 1 = FAIL · Claude Verify:** #1 จริง (`fit_signedR` ใช้ rl − rs) → รับ · #2 รับ เลื่อนไปขั้นที่สอง · #3 รับว่าเส้น 0.58 ผิด · ปรับ: ไม่ตั้งเส้นผ่าน ใช้กำไรเฉลี่ย v4 เป็นหน่วย · #4 #6 #7 #8 #9 #10 รับ · #5 รับแบบปรับ (δ คำนวณจาก score ที่กลับเครื่องหมายแล้ว) · สองขั้นและ positive control รับ
- **DRAFT 2 (`8c4d6f2`):** วัดความไวก่อน · script selftest ผ่านบน .19 · หนึ่งโลก 21 s → 1.5 s โดยขั้นคัดตัวแปรให้ผลเท่าเดิม
- **SE รอบ 2 (PASS-with-changes · 9 ข้อ) → Claude Verify:** ข้อเท็จจริงถูกทั้งหมด (เปิด `ce1_power_map.py`, card และ `direction_at_real_exit.py:209-221` เทียบเอง · ตัวเลข synthetic ของ SE ไม่ได้รันซ้ำ)

| ข้อ | ผล | เหตุ (a–g) |
|---|---|---|
| 1 ความไวของ pipeline ≠ ขีดจำกัดของข้อมูล | รับ · ดีกว่าแผนเดิม: เพิ่ม max\|corr\| ภายในกลุ่ม | a ตอบได้ว่าเปลี่ยนวิธีหรือเพิ่มข้อมูล · e เวลาเพิ่มน้อยมาก |
| 2 กติกาไม่ตรงกับ CLAIM-0010 | รับทางที่สองของ SE: วัด MDE ของกติกา CI เดิมด้วย | b g |
| 3 แยกทางด้วยค่ากลาง | รับ: ใช้ CI · ส่วนใหญ่ ≥ 10/18 | b d |
| 4 false alarm ตรวจบนชุดที่ตั้งเกณฑ์ | รับ: แบ่งครึ่ง เพดาน 6.9% | b d |
| 5 shard หายแต่ออกตาราง | รับ: ชุด draw ต้องตรงแผนพอดี | d f |
| 6 คำประกาศว่ารู้ผลแล้วหาย | รับ | a |
| 7 positive control | รับบางส่วน: เพิ่ม GBM และ corr · การเทียบทั้งเส้นใช้หลักฐานของ SE | e |
| 8 9 | รับ (ถ้อยคำ · ข้อจำกัด) | – |
- **DRAFT 3 (`2e5c2ef`):** selftest บน .19 ผ่านทั้งหมด รวมกรณีที่ report ต้องหยุดและ `verdict()` ทุกจำนวน · SE รอบ 3 ตรวจเฉพาะส่วนที่เปลี่ยน · ยังไม่รันงานจริง
- **SE รอบ 3 (PASS-with-changes · 5 ข้อ) → Claude Verify:** ข้อ 1 จริง (`direction_at_real_exit.py:235-237` ผลลบ = lift < 0 ทุก seed และไม่มีขอบล่าง > 0) → รับ · ข้อ 2 จริง (`verdict()` คืนข้อแรกข้อเดียว) → รับ · ข้อ 3 จริง (`world` และ `t_corr` ใช้อันดับภายในกลุ่มเหมือนกัน) → รับ · ข้อ 4 5 รับ (ρ = 0.05 · กติกาเมื่อ false alarm เกินเพดาน)
- **เปลี่ยนวิธีตรวจ (รอบ ≥ 3 ยังพบ class B):** กติกาตัดสินตรวจด้วยตารางความจริงที่เขียนแยก ไล่ทุกจำนวน ไม่ใช้การอ่านร้อยแก้วซ้ำ
- **DRAFT 4 (`8db3c99`):** selftest บน .19 ผ่านทั้งหมด · 17,840 โลก · SE ปิด 3 ข้อกำลังตรวจ · จะรันครั้งเดียวด้วย `ce1_wait.sh` หลัง rg14 เต็มจบ (เหลือครึ่งเครื่องให้งานร่วม)
- **SE รอบ 4 = PASS → Claude Verify:** 3 ข้อเป็น class C · รับทั้งหมด (S1 มี δ เท่ากันโดยวิธีฝัง: `world` ใช้อันดับภายในกลุ่ม · ขอบเขต S1 ในแถว C · พิมพ์ฐาน ρ = 0) · ค่า 0.750 ที่ SE พบมาจาก 8 ต่อ 8 โลก และ SE ตรวจซ้ำที่ ~215 ต่อครึ่งได้ใกล้ 5%
- **FROZEN `85bc03b` · ลำดับ:** `ce1_wait.sh` รอ rg14 เต็มจบ → `ce1_run.sh` (selftest → 6 shard → report) · รันครั้งเดียว · STOP = รายงาน ไม่รันซ้ำ · ผล → SE → Claude Verify → CLAIM ใน LEDGER

- **CE-1 คำนวณซ้ำอิสระ (SE) = ผลการรัน PASS · claim PASS-with-changes → claude-verify PASS** · Required 1–6 แก้ใน `52374da` · finding 9 ("จับได้" ไม่ใช่ lift > 0) ตรวจจาก csv เองแล้วรับ · claim L1 · Gate: PASS (แผนนิ่ง) · residual: ขั้นฝังสัญญาณไม่ได้สร้างซ้ำโดยอิสระ · เข้า main พร้อม NL-1

## ซ. ข้อผิดของ Claude ในโหมดนี้ (อ่านก่อนจบทุกรอบ)
| ข้อผิด | กฎที่ขัด | สิ่งที่ทำแทน |
|---|---|---|
| จบรอบด้วยรายงาน "รอ" ทั้งที่มีงานออกแบบที่ไม่ต้องรอ .19 (วินติงหลายครั้ง · เกิดซ้ำ 17:08 และ 17:13 น. 22 ธ.ค.) | skill §5.6 | ก่อนจบรอบเปิด §ข: มีแถว "ยังไม่ออกแบบ" = ร่าง card ต่อ |
| ถามวินเรื่องเทคนิคกลางทาง | skill §0 §0.1 | ตัดสินเองและบันทึกเหตุผล |
| รับเวลาแบบทีละงานโดยไม่หาทางขนาน (4 วัน · rg14 5.4 ชม.) | คำสั่งวิน 22 ธ.ค. | หาส่วนที่อิสระต่อกันก่อนประกาศเวลา · ผลต้องตรงกับแบบเดิมทุกค่า |
| เรียกว่าทำคู่กัน ทั้งที่ฝั่งหามีแค่งานออกแบบ | Honest Reporting | แยก "กำลังรัน" กับ "กำลังออกแบบ" ในรายงาน |
| รัน selftest ของ DE-1, SO-1 และ NL-1 บนเครื่องวิน (22 ธ.ค. · NL-1 = ซ้ำหลังบันทึกข้อนี้แล้ว) | CLAUDE.md §สนามรัน | push branch → clone บน .19 → รันที่นั่น |
| commit SO-1 `3b275a9` ทั้งที่ ledger_check FAIL (แก้แล้วใน `9a81dcb`) | Research DoD | ต่อคำสั่ง commit ด้วย `&&` หลัง ledger_check |
| ส่งงานให้ SE ก่อนรัน code (MG-1 หยุดทุกโลก · NL-1 `4d5e8d5` selftest ตกเสมอ) | skill §5.4 self-check ก่อน | รัน selftest ส่วนเร็ว + `world` 1 โลกบน .19 ให้ผ่านก่อนส่งทุกครั้ง |
| ตรวจผล SE แบบย่อ ไม่ครบ a–g | skill §2 | ตรวจทุกข้อก่อนเริ่มขั้นถัดไป (ของ A-3 ทำครบแล้ว §จ) |
| ด่านข้อมูลหยุดผิดหรือรันไม่ได้ 4 ครั้งใน XA-1 และ SV-1 (เกณฑ์จากตลาดอื่น · ฟังก์ชันที่ไม่เคยถูกเรียก) | skill §5.4 | ก่อนดึงข้อมูลใหม่ ซ้อมด่านทุกตัวด้วยข้อมูลจำลองที่รู้คำตอบ: ถูกต้องผ่าน · บางลงต้องผ่าน · เลื่อนเวลาต้องตก |
| เรียกต้นทางข้อมูลเดียวกันสองทางพร้อมกันจนได้ 429 (23 ธ.ค.) | ข้อจำกัดต้นทาง | ต้นทางหนึ่งแห่งมีคิวเดียว |
| จบรอบด้วยการรอ ทั้งที่รายงานเดียวกันเขียนว่า "ยังไม่ได้ซ้อม" งานที่ทำบนเครื่องวินได้ (23 ธ.ค. 09:48 และ 10:08 · วินติงทั้งสองครั้ง) | skill §5.6 | ก่อนส่งรายงาน อ่านทุกบรรทัดที่เขียนว่า "ยังไม่ได้ / ยังไม่เคย" ข้อที่ไม่ต้องรอผลอื่น = ทำก่อนส่ง |
| แก้ code ของ `commit_b.py` หลัง SE ให้ PASS แล้วรวมเข้า main และเขียนว่า Engineer PASS โดยยังไม่ส่งตรวจส่วนที่แก้ (23 ธ.ค. `560721f`) | skill §4 | PASS ใช้ได้กับ sha ที่ตรวจเท่านั้น · แก้ code แม้ตามข้อแนะนำ = ส่งส่วนที่แก้ก่อนรวม |
| claude-verify ของ AD-4 สามรอบวันที่ 23 ธ.ค. ไม่ได้เขียนผลราย finding และเกณฑ์ a–g ในรายงาน (ซ้ำข้อ "ตรวจผล SE แบบย่อ") | skill §2 §3 | หนึ่งแถวต่อหนึ่ง finding ใน tracker ก่อนเริ่มขั้นถัดไป · **ผิดซ้ำ 23 ธ.ค. 12:00 (XA-1 สองรอบ): a–g รวมหลายข้อ และรับตัวเลข Engineer เข้า LEDGER ก่อนตรวจ** → ใช้ตาราง a–g หนึ่งแถวต่อข้อเสนอแบบ §ฏ8.2 · ตัวเลขของ Engineer เข้า LEDGER ได้หลัง Claude วัดเองเท่านั้น |
| โลกจำลองของ XA-1 ใช้ข้อสมมติเดียวกับวิธีวัด (ความสัมพันธ์คงที่) จึงสอบเทียบผ่านทั้งที่วิธีหักทองรั่ว · รายงานวินว่าใช้ได้ก่อน SE ตรวจ (23 ธ.ค. 11:28) | Verify ≠ Self-grading | ใบที่หักตัวแปรควบคุมต้องมีด่านการรั่วบนตัวแปรจริงที่สลับผล · สอบเทียบผ่านแต่ SE ยังไม่ตรวจ = รายงานว่ายังไม่ตรวจ |
| เพิ่มโลกจำลองที่ความสัมพันธ์เปลี่ยนแรงราวสองเท่าของจริง แล้วเริ่มรันยาวโดยไม่เทียบก่อน (23 ธ.ค. · เสีย ~20 นาที) | CLAUDE.md ห้ามเลขเดา | วัดความแรงบนตัวแปรจริงก่อนตั้งโลกจำลอง (`xa1_left.py`) |

## ฌ. DE-1 (ฝั่งหา · branch `de1`)
- **DRAFT 0:** ก่อนหา edge บนเหตุการณ์ที่มากขึ้น วัดก่อนว่าข้อมูลเพิ่มจริงเท่าไรหลังหักความซ้ำซ้อนภายในวัน และทิศต้องแม่นแค่ไหนจึงคุ้มต้นทุน · ไม่ใช้ตัวแปรทำนาย · selftest ผ่านบนเครื่อง local (synthetic) · รอ SE รอบ 1
- **SE รอบ 1 (DRAFT 0) = FAIL** 11 ข้อ · Claude ออกแบบใหม่เป็น DRAFT 1 `13b350f`: ทดสอบทิศโดยตรงบนทุกชั่วโมง มีขั้นวัดความไวก่อน (ตาม Alternative ของ SE แบบปรับ: ไม่รอ CE-1 เพราะเหตุการณ์คนละชุด)

| # | หลักฐานที่ Claude เปิดเอง | ผล | การจัดการใน DRAFT 1 |
|---|---|---|---|
| 1 | `1bac52e` สูตร rho_be แปรตาม −floor และ §1 แถว 1 | จริง | ตัดเกณฑ์ไปต่อออก · selftest: ต้นทุนเพิ่มแล้วทุกค่าต้องแย่ลง |
| 2 | สูตรเดียวกัน · E\|x\| สูงสุด 10% = 2.063 (scipy) เทียบ 0.798 | จริง | หักทั้ง 68 ช่อง · รายงานทั้งทุกครั้งและ 10% |
| 3 | ตรรกะ: ตัวแปรที่ผลรวมรายวันเป็น 0 ให้ความแปรปรวนต่ำกว่าอิสระ | จริง (ไม่ได้รันเลขของ SE ซ้ำ) | วัดความซ้ำซ้อนจากตัวแปรจริงด้วยการเลื่อนวัน |
| 4 | `opportunity_validation.py:62,74,141` · catchup 42 ไม้อยู่ในวันสั้นทั้งหมด | จริง | ปิดที่แท่งสุดท้ายของวัน พิมพ์จำนวน · `claim4` วัดผลต่อ CLAIM-0004 |
| 5 | `1bac52e` budget() คืน rho_be ไม่มี CI | จริง | ไม่มีเกณฑ์จากค่าจุด · floor มี CI |
| 6 | HOUR รวมทุกชั่วโมงเป็นค่าเดียว | จริง | แยก 06–11, 12–16, 17–21 |
| 7 | `direction_predictor_v1.py:64–80` · CLAIM-0005/0007 | จริง | อ้างใน card §1 พร้อมส่วนที่ต่าง |
| 8 | `1bac52e` budget() ใช้ $ | จริง | หน่วย R และ $ |
| 9 | LEDGER:435 "ไม่มี real-payoff look" | จริง | card §3 ระบุสิ่งที่ขั้น 0 อ่านจาก payoff จริง · ให้ SE ตัดสินข้อโต้แย้งในรอบ 2 |
| 10 | `1bac52e` pick()/main ข้ามเงียบ | จริง | พิมพ์จำนวนที่ข้ามแยกเหตุ |
| 11 | ไม่ได้ตรวจบน cp874 | รับ | ตั้ง stdout เป็น UTF-8 |
- **Claude ผิด:** เกณฑ์ใน DRAFT 0 กลับทิศ · ใน DRAFT 1 รุ่นแรก ค่า E\|x\| ของ 10% ผิด (1.755 แทน 2.063) และ test ข้อนั้นตั้งช่วงกว้างจนไม่มีทางตก แก้ทั้งคู่ก่อน commit
- **SE รอบ 2 (DRAFT 1 `13b350f`) = PASS-with-changes** · Claude ไล่ code ทุกข้อ · แก้ใน `4551288`

| # | หลักฐานใน `13b350f` ที่ Claude เปิดเอง | ผล | การแก้ |
|---|---|---|---|
| N1 | `corr` หารด้วยผลรวมของทั้งแถวแม้คู่นั้นว่าง | จริง | หารเฉพาะช่องที่มีค่าทั้งสองฝั่ง · selftest: sd ของ t ช่วง 17–21 = 0.99 |
| N2 | `null` สุ่ม `integers(1, …)` | จริงโดยนิยามของ dist_pdh/pdl (ไม่ได้รันเลขของ SE ซ้ำ) | เลื่อน 5..L−5 |
| N3 | `load` ตรวจแค่วันซ้ำและช่วงปี | จริง | part + code sha ใน npz |
| N4 | `main` เทียบแค่ HEAD | จริง | บรรทัด FREEZE ใน card + ไฟล์ผลห้ามทับ |
| N5 | `econ` ใช้ `nanstd(d)` | จริง | ความชันต่อ score · selftest 0.213 เทียบ 0.212 |
| N6 | test เรียก `g.integers` ตรงๆ ไม่ผ่าน `null` | จริง | ตรวจ `shift` และ `null` ตรง · 240 โลก |
| N7 | card §3 แถว p > 0.05 | จริง | เพิ่มข้อความ power 80% |
| N8 | ผลรวมทุกการเลื่อนรวม 0 เป็นศูนย์ เพราะ score เฉลี่ยศูนย์ | จริง | แก้ถ้อยคำ |
- **selftest `4551288` บน .19:** ALL PASS · false alarm 4.2% (240 โลก) · power 0.88
- **SE รอบ 3 (DRAFT 2 `4551288`) = PASS-with-changes** · N1–N8 ปิด · SE ระบุว่าหลังแก้ P1 + selftest ผ่าน + Claude Verify ไปขั้น 0 ได้โดยไม่เปิดรอบใหม่ ถ้าไม่แก้ส่วนอื่น

| # | หลักฐานที่ Claude เปิดเอง | ผล | การจัดการ |
|---|---|---|---|
| P1 | `opportunity_validation.py:35` · `brain_v1_run.py:68` · `CODE` 5 ไฟล์ | จริง | `ee5a622`: 9 ไฟล์ + build หยุดเมื่อมี script นอกรายการ |
| P2 (C) | `load` ไม่มี digest ของ M1 | จริง | ไม่แก้ code · พิมพ์ sha ของ M1 ใน log การรัน (ทุก shard ใช้โฟลเดอร์เดียวกัน) |
| P3 (C) | ตัวหารแบบช่องที่ซ้อนกัน | รับตามเหตุผล (ไม่ได้จำลองซ้ำ) | residual ใน card §5 |
| P4 (C) | selftest ไม่มีกรณี `test` สำเร็จ/รันซ้ำ | จริง | residual · SE รันทั้งสองกรณีแล้วทำงานถูก |
- **ตัวล็อกย้ายโฟลเดอร์:** SE เห็นตรงกันว่าพอ · เพิ่มใน card: FREEZE บรรทัดใหม่หลังรัน `test` = 1 หน่วยใหม่ ต้องให้วินสั่ง
- **ขั้น 0 ของ `ee5a622` (.19 · 10:46–10:48 UTC · SIM-SEARCH):** 2313 วัน · 35342 เหตุการณ์ (ปิดที่แท่งสุดท้าย 2179) · corr ที่จับได้ 80% แบบทั้งวัน 0.019–0.071 · โยนเหรียญ −0.0185 R [−0.0211, −0.0159] · corr คุ้มทุน 0.052 [0.045, 0.059] เมื่อเทรดทุกครั้ง, 0.020 เมื่อเทรด 10% · **ค่าความไวรอยืนยัน:** SE ของ SO-1 พบว่า null แบบเลื่อนวันอาจผิดกับตัวแปรที่มีราคาในอดีต → ห้าม freeze และห้ามรัน `test` จนกว่าจะวัดบนโลกราคา (`probe_de1/pw.py`)
- **`claim4`:** 7 config ของ CLAIM-0004 เมื่อนับไม้ที่ถูกตัดทิ้ง n เพิ่ม 38–66 ไม้ต่อ config · ค่าเฉลี่ยขยับ +0.055 ถึง +0.237 $/ไม้ · ไม่มี config ใดที่ CI เปลี่ยนข้าง → ข้อสรุปเดิมคงอยู่ · annotate ใน LEDGER พร้อม commit ถัดไปของ DE-1
- **DRAFT 4 `574a148`:** คะแนนเทียบอดีตเท่านั้น + สลับเครื่องหมายทั้งวัน + รวมช่วง 02–05 (79 ช่อง) · เปลี่ยนวิธีตรวจ (รอบ ≥ 3 ยังเจอ class B): ใช้ script `de1_price_world.py` บนราคาที่ไม่มีอะไรให้ทำนายเป็นเจ้าของ PASS/FAIL ของสถิติ แทนการอ่าน code อย่างเดียว · โลกราคาจับข้อผิดได้ทันทีหนึ่งข้อ (ช่องที่ไม่มีความแปรปรวนให้ p ต่ำผิดๆ → แก้ให้หยุด) · selftest .19 ALL PASS · การสอบเทียบ 280 โลก = `probe_de1/cal.out` · เทียบ null เดิมกับใหม่ = `probe_de1/pw.out`
- **SE รอบ 4 (`574a148`) = PASS-with-changes** · SE ยืนยันว่าสถิติใหม่แก้ความเอียงของแบบเลื่อนวัน (ret20d: rms ของ t 1.15–1.32 → 0.98–1.00 · เลขของ SE · สังเคราะห์)

| # | หลักฐานที่ Claude เปิดเอง | ผล | การจัดการ (`ddd3308`) |
|---|---|---|---|
| Q1 | `total()` นับเฉพาะ false alarm ของฉากที่ส่งมา | จริง | ต้องครบฉาก ≥ 300/100 โลก · power · code เดียวกัน · seed ไม่ซ้ำ |
| Q2 | card §3 กติกา freeze · §8 ไม่บอกว่าเป็นข้อยกเว้น | จริง | บันทึกข้อยกเว้น · **ไม่รับ** "ให้วินรับก่อน" (กติกาของ Claude เอง ยังไม่ FREEZE ไม่เห็นผลด้านทิศ) → ส่งกลับ SE → SE ถอนเงื่อนไข (ปิด) |
| Q3 (C) | ขนาดตัวอย่างของเกณฑ์ | จริง | เพิ่มเป็น 400 โลก + false alarm รวม + rms ของ t เฉลี่ย |
| Q4 (C) | `world()` ใส่สัญญาณบน x ดิบก่อนคูณขนาดรายช่วง | จริง | ใส่บนคะแนน |
| Q5, Q7 (C) | card §5 §8 | จริง | แก้ถ้อยคำ |
| Q6 (C) | drift ทำให้บางช่องติดได้ | รับตามเหตุผล (ไม่ได้รันเลขซ้ำ) | card ถัดไปต้องเทียบถือ long และดูรายปี · ไม่เพิ่มฉาก drift กลับข้าง |
- **คิว .19:** `probe_de1/cal2.out` (selftest → check → 400 โลก → verdict) ต่อจาก selftest ของ NL-1 · คิวเดิม `cal.out` ยกเลิกโดยย้ายไฟล์ script ของมัน (จะจบด้วย error โดยตั้งใจ)
- **SE ตรวจ Q1/Q2 ที่ `ddd3308` = PASS** · ลำดับงาน: (1) selftest + 400 โลกราคา `cal2.out` ต้อง `sum exit=0` · FAIL = หาสาเหตุ ห้ามเปลี่ยน seed (2) ขั้น 0 `de1_1.sh e6af5d1` เริ่มเองเมื่อ (1) ผ่าน → `step1.out` (3) Claude ตรวจผลขั้น 0 → ใส่บรรทัด FREEZE ใน card → commit (4) `test` ครั้งเดียว = budget 1 หน่วย → SE → claude-verify → CLAIM

- **สอบเทียบ + ขั้น 0 + `test` (22 ธ.ค. · 12:03 UTC):** สอบเทียบ PASS (`sum exit=0`) · ขั้น 0 `power exit=0` · freeze `2b6667c` ก่อน `test` · `test` รันครั้งเดียว exit 0 · ผลอยู่ใน LEDGER CLAIM-0024 (ร่าง · branch `find-1` `c9aae3b`) · ผลดิบ `Research/find/`
- **branch `find-1`:** รวม `ce1` + `de1` + ร่าง claim สองใบ + annotation ของ CLAIM-0004 · เข้า main เมื่อ SE + claude-verify ผ่าน
- **เลข budget:** DE-1 ใช้หน่วยที่ 7 · แผนเดิมเขียนว่า freeze-commit ของ AD-4 = 7/40 → เลขของ AD-4 ต้องเลื่อนตามลำดับที่ charge จริง (ตรวจข้อความใน code/spec ที่ระบุ 7/40 ก่อน commit B)

- **SE execution review รอบ 1 (22 ธ.ค.) + claude-verify:** CE-1 = PASS-with-changes · DE-1 = PASS-with-changes · ทั้งคู่ยังไม่ได้คำนวณซ้ำเพราะ hook ปฏิเสธรูปแบบคำสั่ง (path ตัวแปร · รวม ssh กับ grep local) → ส่งกลับให้ทำต่อด้วยรูปแบบที่ hook ตรวจได้

| ข้อ | ผลตรวจของ Claude (เปิดเอง) | การตัดสิน |
|---|---|---|
| CE1-1 reproduce รันไม่ได้ · csv ไม่อยู่ใน repo | จริง (`ce1_power_map.py` main ต้องมี path) | รับ · csv 6 ชุด sha ตรงกับ output เดิม |
| CE1-2, 3 ขาดป้าย S1 และผล S2–S5 | จริง (นับจากตาราง: S5 pipeline 15/18 · corr 4/18 คร่อม 3/18) | รับ |
| CE1-4 corr ใช้ 1,486 ไม้ | จริง (`t_corr` ใช้ทุกไม้) | รับ |
| CE1-5, 6, 7 เกณฑ์ CI ไวต่ำ · แถว 17 ไม่มีความไวกำกับ | จริง (0–23% ที่ 0.41 ใน S1 · 66/66 ใหญ่กว่า) | รับ |
| CE1-8 ค่าดีที่สุด · คะแนนคำทำนาย | จริง | รับ (ถ้อยคำ) |
| CE1 งานถัดไป: พัก corr ตรงบนไม้ v4 | เหตุผลรับได้ (ความไว 10–37% ที่ ρ 0.05) | รับ · ทำกติกาเทรดจาก DE-1 ก่อน · สิ่งที่เสีย = ยังไม่รู้ว่าตัวแปรเดี่ยวช่วยที่จุดเข้า v4 ไหม |
| DE1-E1 ไม่ผ่าน BH ของโครงการ | จริง (`brain_research_workflow.md:73`) | รับ |
| DE1-E2 corr เทียบจุดคุ้มทุน | จริงบางส่วน: เส้นเทรดทุกครั้งใช่ แต่เส้น 10% (0.019) ต่ำกว่า corr ที่พบ | รับแบบปรับ: เขียนทั้งสองเส้น · ส่งกลับ SE แล้ว |
| DE1-E3, E4 ช่วง 06–16 · ความคลาดเคลื่อนของ p | จริง | รับ |
| DE1-E5 เลข budget ชน | จริง | รับ · กำกับใน freeze plan · card AD-4 แก้ได้ตอน freeze เท่านั้น (N11) |
| DE1-E6 เลข claim4 ไม่ตรงกัน | ผลดิบ = +0.055 ถึง +0.237 | รับ · เก็บผลดิบใน `Research/find/` |
| DE1-E7 reproduce ไม่มี argument | จริง | รับ |
- **กติกาเทรดจาก DE-1 (งานถัดไป):** วัด power ก่อนใช้ budget · เลือกช่องใหม่ภายในข้อมูลฝึกของแต่ละ fold · กติกาเดียวตรึงก่อนรัน · เทียบถือ long ตลอดและทิศ v4 · คิดเป็นรายวัน · guard 2021–23 ยังห้ามแตะ

- **DE-1 คำนวณซ้ำอิสระ (SE) = ผลการรัน PASS · claim PASS-with-changes ถ้อยคำ → claude-verify PASS** (Claude คำนวณ p และรายปีแยก · `probe_find/de1_cv.out`) · claim แก้แล้ว `bcf78e2` · Gate: PASS (แผนนิ่ง) · ข้อ E2 ที่ส่งกลับ: SE รับการเขียนสองเส้น = ปิด

- **วัดก่อนออกแบบกติกาเทรด (`probe_find/tr1_power.out` · ไม่ใช้ budget · ฝั่ง long/short ถูกสลับสุ่มทั้งวันแล้วใส่ corr ที่รู้ค่า · ใช้ครบ 9 ปีและรู้ช่องล่วงหน้า = ดีกว่า walk-forward จริง · ยังไม่ผ่าน SE):** โอกาสพิสูจน์ว่ากำไรสุทธิ > 0 (ด้านเดียว 5%)

| กติกา posrange | corr 0.03 | 0.042 | 0.059 | สุทธิที่ 0.03 / 0.059 |
|---|---|---|---|---|
| 12–16 ทุกครั้ง | 0.00 | 0.02 | 0.10 | −0.0077 / +0.0035 R |
| 12–16 เฉพาะ 10% | 0.17 | 0.35 | 0.69 | +0.0143 / +0.0432 R |
| 06–21 ทุกครั้ง | 0.00 | 0.01 | 0.12 | −0.0077 / +0.0032 R |
| 06–21 เฉพาะ 10% | 0.23 | 0.58 | 0.95 | +0.0104 / +0.0385 R |

  อ่านแต่ละแถวด้วย corr ที่พบของแถวนั้นเอง: 12–16 = 0.059 · 06–21 = 0.042 (ช่อง 0.95 จึงไม่ใช่ค่าที่ใช้ได้) · เทรดทุกครั้ง = ไม่คุ้มทำ · เฉพาะ 10% พิสูจน์ได้ก็ต่อเมื่อขนาดจริงใกล้ค่าที่พบ (ซึ่งน่าจะสูงเกินจริง) → ร่าง card ต้องตอบเรื่องนี้ก่อนใช้ budget

- **แนวทางหลัง DE-1 (SE: ทาง A walk-forward บน SEARCH = FAIL · B ตรึงสมมติฐานรอข้อมูลใหม่ = PASS-with-changes · C ข้อมูลฟรีก่อนปี 2011 = PASS-with-changes) → claude-verify (เปิด `w1.py`/`.out` เอง เลขตรง) → Claude ตัดสิน:** ไม่ทำ A · ทำ B = card DE-2 · C อยู่หลังทดสอบข้อมูลในมือครบ (คำสั่งวินข้อ 3) และหยุดถ้าต้องสมัครบัญชี · ปี 2011 มีในมือแล้ว (`Gloo/Data/XAUUSD_M1_2011.csv`) แต่ปีเดียว power ต่ำ ใช้รวมกับข้อมูลก่อนหน้าเท่านั้น

- **card DE-2 (SE รอบ 1 = PASS-with-changes · ข้อ 1–7 จริง) → รับทั้งหมด:** ตัดสินครั้งเดียวต่อข้อมูล · ผูก code · 200,000 ครั้ง + seed · เส้นผ่านของเกณฑ์รอง · ถ้อยคำ · guard ไม่ถึง power · เก็บ `.out` · ส่ง SE ตรวจเฉพาะส่วนที่แก้
- **event-functional (SE = ไม่คุ้มหนึ่งหน่วย budget):** หลักฐานเรื่องความไวและต้นทุนจริง (ตรวจ grep: ไม่มีเลขกลมใน `Scripts/`) · **ไม่รับข้อสรุปให้เลื่อน** เพราะวินสั่ง "รันได้จนครบทุกทาง ≤ 40 card" (requirement) และใช้ไป 8 · เสนอแทน: EV-1 = รวมทุกรูปแบบที่ SE ไล่ไว้ใน family เดียว ใช้ 1 หน่วย · ส่งกลับ SE แล้ว · **ปิด:** SE รับและถอนข้อสรุปให้เลื่อน (2026-12-22) เสนอ 14 ช่อง

## ญ. SO-1 (ฝั่งหา · branch `so1`)
- **DRAFT 0:** ช่วง 02:00–05:00 ที่ DE-1 ไม่ครอบ · ตัวแปรวันก่อนหน้า 11 ตัว · เป้า = ทิศ และผลเฉลี่ยสองฝั่ง · ใช้เครื่องมือสถิติของ DE-1
- **false alarm บนโลกสังเคราะห์ (.19 · `probe_so1/fa.py` · code `9a81dcb`):** SO-1 เลื่อน 200 ครั้ง 6.3% (1000 โลก · se 0.7) · เลื่อน 1000 ครั้ง 3.5% (200 โลก · se 1.5) · DE-1 เลื่อน 200 ครั้ง 4.7% (300 โลก · se 1.3) · การรันจริงใช้ 4,000 ครั้ง
- **SE รอบ 1 (`2bddb7d`) = FAIL**

| # | หลักฐานที่ Claude เปิดเอง | ผล |
|---|---|---|
| 1 | `ys` จัดอันดับ (L+S)/2R: อันดับเปลี่ยนตามรูปร่างได้โดยค่าเฉลี่ยไม่เปลี่ยน | จริงในตรรกะ · เลขของ SE ไม่ได้รันซ้ำ |
| 2, 3 | `null` เลื่อน ≥ 1 วัน · `scores` ใช้อันดับทั้งปี · ret5d/ret20d มีราคาวันก่อนๆ | จริงในตรรกะ · กำลังวัดผลเดียวกันบน DE-1 |
| 4 | หางเดียว 10% = 1.755 ไม่ใช่ 2.063 | จริง |
| 5 | โลกใน selftest สุ่ม x แยกจากราคา | จริง |
| 6 | `h0_features.py` บันทึกแท่ง settlement ชั่วโมง 0 ในยุค 2012–2017 | จริง |
| 7 | `p = j − 1` ไม่ตรวจความครบของวัน | จริง (ไม่ได้นับจำนวนซ้ำ) |
| 8 | card §3 | จริง |
| 9, 10 (C) | card §4 · `miss` ตัวเดียว | จริง |
- **การตัดสินของ Claude:** รับ Alternative ของ SE = ยุบ SO-1 เข้า DE-1 เป็นช่วงเวลา 02–05 เฉพาะเป้าทิศ ใช้ max |t| ชุดเดียวและ budget หน่วยเดียว · ตัดเป้าสองฝั่ง (ไม่ตอบเรื่องทิศ) → แถว magnitude ใน §ข ยัง open

## ฎ. NL-1 (ฝั่งหา · branch `nl1`)
- **DRAFT 0 `1e0e486`:** LightGBM (parameter เดิมของ `gate_c_wf.gbm()`) เรียนจากปีก่อนหน้า ทาย 2014–2020 บนเหตุการณ์รายชั่วโมงของ DE-1 · p ด้านเดียวจากการสลับเครื่องหมายทั้งวัน · ลอง 1 โลกสังเคราะห์บน .19: สัญญาณแบบผลคูณ corr 0.15 โมเดล p 0.0005 ทดสอบทีละตัว p 0.84 · selftest เต็มเข้าคิว (`probe_nl1/self.out`)
- **SE รอบ 1 (DRAFT 0) = FAIL** · claude-verify:

| # | หลักฐานที่ Claude เปิดเอง | ผล | การจัดการ (DRAFT 1) |
|---|---|---|---|
| 1 | อ่าน `sim.py` ของ SE: ใส่สัญญาณใน long/short แล้วผ่าน walk/judge จริง · ไม่ได้รันเลขซ้ำ | รับ | **รับแบบปรับ:** แทนโมเดลด้วยการทดสอบทุกคู่ 219 ช่อง (SE เสนอคัด 20–40 คู่ · Claude ไม่คัด เพื่อไม่เลือกเองว่าคู่ไหนน่าสนใจ แลกกับเกณฑ์ max t สูงขึ้น) |
| 2 | selftest ใส่ corr 0.15 เท่านั้น · ไม่มีโหมด power | จริง | `world`/`sum` วัด power ที่ 0.03/0.05/0.08 บนโลกราคา + `power` |
| 3 | `trades()` เทียบขนาดคำทายดิบกับต้นทุน | จริง | ตัดกติกาอ่านผลออก |
| 4 | card §5 | จริง | แก้ด้วยข้อ 1–2 |
| 5 | card ไม่ระบุลำดับกับ DE-1 | จริง | แบบกำหนดก่อนเห็นผล `test` ของ DE-1 (commit `edee12c`) |
| 6–11 (C) | — | ไม่ได้ตรวจทีละข้อ | code เดิมถูกแทน · ข้อ 11 ใส่ใน card |
- **SE รอบ 2 (`687f571`) = PASS-with-changes** · Claude รับข้อ 1 (แยกเกณฑ์ความถูกต้องออกจากความไวที่จุดคุ้มทุน) และข้อ 3 (อ่านผลรายช่อง) · ข้อ 2 (สัญญาณเดี่ยวรั่วเข้าคู่) ใช้ทางเลือกของ SE = หักส่วนเชิงเส้นของตัวแปรเดี่ยวด้วยสัมประสิทธิ์จากวันก่อนหน้า + เกณฑ์รั่ว ≤ 10% · ข้อ 4–6 ใส่ใน card/code · ข้อ 7–8 ไม่แก้ (class C)
- **DRAFT 2 `4d5e8d5`:** แก้ก่อนคิวสอบเทียบเดิมเริ่ม (ไม่มีผลใดถูกเห็น) · คิวใหม่ `probe_nl1/nl3.out` = 400 โลก (ใส่สัญญาณ 160) เริ่มหลัง CE-1 · 33.6 วิ/โลกที่ใส่สัญญาณ · รอบที่ 3 ของ card: ถ้าเจอ class B ใหม่ในสถิติ = เปลี่ยนวิธีตรวจ ไม่เปิดรอบ 4 แบบเดิม
- **SE รอบ 3 = PASS ที่ `41d408d`** (การรั่วหลังหัก 1–3/44 ต่อตัว · เลขของ SE · สังเคราะห์) · ข้อ 1: selftest ของ `4d5e8d5` ตกเพราะเงื่อนไขที่ Claude เพิ่มห้ามคะแนนศูนย์ → Claude วัดแยก: คะแนนอดีตเท่ากันทุกค่า แล้วแก้ · รับข้อ 2, 3 ที่ `b7d25cd` ก่อนคิวเริ่ม (test การหักช่วง 02–05: ถอนการหัก → BAD · code จริง → OK · สถิติไม่เปลี่ยน) · ข้อ 4, 5 = residual class C
- **ลำดับต่อ:** `nl3.out` ต้อง `sum exit=0` → ขั้น `power` บน npz ของ DE-1 → บรรทัด NL1-FREEZE → `test` ครั้งเดียว · power ช่องใดตกแบบเฉียด = รายงานตามจริง ห้ามแก้เกณฑ์

- **สอบเทียบ + `power` + `test` (22 ธ.ค. · 12:22–12:25 UTC):** `sum exit=0` · `power exit=0` · freeze `5e044d2` ก่อน `test` · `test` ครั้งเดียว exit 0 · หน่วย budget ที่ 8 · ผลอยู่ใน LEDGER CLAIM-0025 (ร่าง · `find-1` `b844099`) · SE กำลังตรวจ

- **SE execution review = ผลการรัน PASS · claim PASS-with-changes → claude-verify PASS** · ข้อ 1–7 จริงทุกข้อ รับทั้งหมด (scope แคบลง: หลังหักตัวแปรเดี่ยว + คงที่ทั้งวัน) · Gate: PASS (แผนนิ่ง) · CLAIM-0023/0024/0025 เข้า main แล้ว · residual: ผลของคู่เฉพาะช่วงเวลา (ต้องมี card และ budget แยก)

## ฑ2. EV-2 จบ (23 ธ.ค. 03:17 ไทย)
- สอบเทียบ PASS (`sum` ครั้งเดียว) → build + `power` → SE PASS-with-changes [ถ้อยคำ 2 ข้อ] → claude-verify คำนวณแยกตรง → FROZEN `abb2b47` → `test` ครั้งเดียว exit 0 → SE คำนวณซ้ำตรงทุกไม้ → CLAIM แก้ 4 ข้อ → claude-verify คำนวณซ้ำตรง (ช่วงหลังต้นทุน การตัดวันสุดขั้ว รายปี) · ตารางเข้าช้า = ค่าของ Engineer ไม่ได้รันซ้ำ · Gate: PASS
- ผล = LEDGER CLAIM-0027 · budget 10/40 · ด่านก่อนใช้ budget บนข้อมูลใหม่ตรึงใน card §6
- DE-2 `check` บน SEARCH = PASS (20:04 UTC · 65 วิ)

## ฒ2. AL-1 ความคืบหน้า (23 ธ.ค. 02:42 ไทย)
- **อัตราพบผิด (`al1_size.py sum` · ครั้งเดียว 19:41 UTC) = exit 0:** สี่แถวรวม 1,800 โลก 0.046–0.054 ต่ำกว่าเพดาน 0.0603 → เส้นตัดสิน 0.05 คงเดิม · บันทึกใน card `aa82775`
- **ความไว:** `Research/find/al1_power.py` (`252d0ff`) แบ่ง 24 แถว × 100 ชุดรันขนาน · ตารางและ `judge()` เดิม ต่างเฉพาะสายเลขสุ่ม · วัดได้ 2 วิ/ชุด → ~20 นาทีที่ 4 core แทน ~80 นาที
- **จบ (03:45 ไทย):** ความไว PASS → SE PASS → เทียบสูตรอันดับ 60 ชุดตรง → FROZEN `964327c` → `test` ครั้งเดียว exit 0 → SE คำนวณซ้ำตรง 62 ค่า · CLAIM แก้ 3 ข้อ → claude-verify คำนวณด้านลบซ้ำตรง · Gate: PASS · budget 11/40
- **คิวฝั่งหาบน .19 (ทีละงาน ไม่เกิน 4 core):** EV-2 (~20:05 UTC) → DE-2 `check` → AL-1 ความไว (`probe_al1/pw.sh`) → NL-2 สอบเทียบ · รอด้วยไฟล์ `.done` ของงานก่อนหน้า

## ฏ0. NL-2 (ฝั่งหา · branch `nl2`)
- **ที่มา:** CLAIM-0025 not-yet-supported "ผลที่มีเฉพาะบางช่วงของวัน" · 153 คู่ × 3 ช่วง = 459 ช่อง · card `Plan/TRELLIS-010_card_NL2_windows.md` · `Scripts/nl2_windows.py` · ทำก่อน MG-1 เพราะ MG-1 ไม่ตอบเรื่องทิศ
- **SE รอบ 1 (`2c76ba0`) = PASS-with-changes [Required 1–2]** → claude-verify จริงทั้ง 7 ข้อ (จุดคุ้มทุนต่อช่วงใน card DE-1 §9 · โอกาสตกโดยบังเอิญคำนวณซ้ำได้ 3.1% / 8.4%) → รับ Required และ Recommended ทั้งหมดที่ `837d5cd`: จุดคุ้มทุน 0.039 / 0.048 / 0.088 · ผ่าน ≠ พิสูจน์ว่าเฉพาะช่วง · ปิดรายช่อง · กติกากรณีตกแบบเฉียด · SE ไม่ขอเปิดรอบกลไกใหม่
- **สถานะ:** selftest ผ่าน · `power`/`test` รันบนราคาสังเคราะห์ได้ครบ · สอบเทียบ 400 โลก (200 โลกใส่สัญญาณ) เข้าคิวต่อจาก EV-2 (`probe_nl2/nl2_w.sh`) · ยังไม่ freeze ยังไม่ใช้ budget

- **จบ (23 ธ.ค. 04:36 ไทย):** สอบเทียบ 400 โลก PASS → ความไว 3/107/153 ช่อง → SE PASS → FROZEN `712da0e` → `test` (ครั้งแรก exit 2 ก่อนคำนวณ เพราะ clone บน .19 ชี้ remote ไป `repo_q` · ครั้งที่สอง exit 0) p 0.64 → CLAIM ใส่ L1 ก่อนมีการคำนวณซ้ำ = SE PASS-with-changes → ลดเป็น L0 → SE คำนวณซ้ำตรง 459 ช่อง → L1 · Gate: PASS · CLAIM-0029 · budget 12/40
- **กันซ้ำ:** ก่อน `test` เทียบ `git rev-parse HEAD` บน .19 กับ commit ที่ freeze · ร่าง CLAIM เริ่มที่ L0 เสมอ
- **DE-2 fetch เริ่ม 21:27 UTC (`probe_de2/raw0310`):** ต้นทางตอบ 429 ตั้งแต่คำขอแรก · โปรแกรมถอยรอเองและหยุดเมื่อล้มเหลวติดกัน 5 ชั่วโมงข้อมูล · ไม่เลี่ยงข้อจำกัดของต้นทาง

## ฏ2. TD-1 (ฝั่งหา · branch `td1` · ถือข้ามวัน)
- **ที่มา:** ขอบ horizon ไม่เคยถูกขยับ (ทุกใบวัดไม่เกินสิ้นวัน) · ข้อมูลฟรี fixing รายวันของธนาคารกลางอังกฤษ 1979–2017 · เปิดระหว่างที่ DE-2 ถูกต้นทางจำกัดความเร็ว · คำสั่ง 3 (ข้อมูลฟรีหลังทดสอบข้อมูลในมือครบ)
- selftest ผ่าน · สอบเทียบ 2,007 โลก พบผิด 0.047 PASS · ความไว 0.84 ที่กำไรต่อความเสี่ยง 0.5 ต่อปี PASS (รอบแรกหยุดที่แถวไม่ใส่สัญญาณเพราะสุ่มแค่ 600 ครั้ง · card §3) · ส่ง SE แล้ว · ยังไม่ freeze ยังไม่ใช้ budget

- **จบ (23 ธ.ค. 04:51 ไทย):** SE PASS-with-changes [ข้อมูลยืนยัน] → FROZEN `293b755` → `test` ครั้งเดียว p 0.015 พบระดับ card ไม่ผ่าน BH → SE คำนวณซ้ำตรง PASS-with-changes [ถ้อยคำ 2] → claude-verify คำนวณซ้ำตรง (t 0.74 กับ 0.12 ต่างที่นิยาม เขียนทั้งสอง) · Gate: PASS · CLAIM-0030 · budget 13/40
- **ค้าง:** ยืนยันแนวโน้มไม่ได้โดยไม่เปิด guard · "แนวโน้มเฉพาะช่วงผันผวนต่ำ" = เห็นหลังผล ต้องใช้ข้อมูลใหม่ · **กันซ้ำ:** ส่วนบรรยายของ `test` พิมพ์กำไรต่อความเสี่ยงของทั้งสองฝั่งในหน่วยเดียวกับสถิติหลัก · ด่าน `power` เขียนกติกากรณีเฉียดก่อนรัน

## ฏ3. FX-1 (ฝั่งหา · branch `fx1` · data channel นอกราคาทอง)
- **จบ (23 ธ.ค. 05:24 ไทย):** สอบเทียบ 1,008 โลก + ความไว PASS รอบเดียว → SE PASS-with-changes [ดอลลาร์มีแนวโน้มเองก็พบได้] → FROZEN `9e854cc` → `test` ครั้งเดียว p 0.0095 พบระดับ card ไม่ผ่าน BH → SE คำนวณซ้ำตรง PASS-with-changes [ถ้อยคำ 2] → claude-verify วัดซ้ำได้ข้อสรุปเดียวกัน · Gate: PASS · CLAIM-0031 · budget 14/40
- **ค้าง:** ยืนยัน TD-1 และ FX-1 ได้เฉพาะบนข้อมูลที่ไม่เคยใช้ · 2017–2020 สั้นเกินไป · guard/lockbox = วินตัดสิน
- **กันซ้ำ:** "มีในช่วง A ไม่มีในช่วง B" ต้องมี p ของความต่าง และนับทุกจุดแบ่งที่เลือกได้ · ใบที่ใช้ตลาดอื่นต้องมีโลกจำลองที่ตลาดนั้นมีแนวโน้มของตัวเอง · คำสั่ง ssh ไม่ต่อท้ายด้วยคำสั่งที่อ้างไฟล์ในเครื่องหรือ commit (hook ปฏิเสธ 2 ครั้งในใบนี้)

## ฏ4. MX-1 (ฝั่งหา · branch `mx1` · แนวโน้มดอกเบี้ย/หุ้น/น้ำมัน)
- **เหตุที่เลือก:** งานอื่นรอข้อมูล (DE-2) หรือรอ AD-4 · ทางที่ยังไม่เคยทดสอบและมีข้อมูลฟรียาวพอ = ตลาดอื่นนอกราคาทอง · รวมสามตลาดเป็น 1 หน่วย budget
- **จบ (23 ธ.ค. 06:30 ไทย):** SE แบบ PASS-with-changes [ตัวโหลดล้มบนไฟล์น้ำมันจริง → แก้ · เริ่มสอบเทียบใหม่] → สองด่าน PASS → SE PASS → FROZEN `fdd42d2` → `test` ครั้งเดียว p 0.51 ไม่พบ → SE คำนวณซ้ำตรง PASS → claude-verify วัด p ของช่องที่ดูใหญ่ได้ตรงกัน · CLAIM-0032 · budget 15/40
- **กันซ้ำ:** ใบที่ใช้ไฟล์ภายนอกต้องรันตัวโหลดกับไฟล์จริงก่อนงานยาว · ตารางย่อยต้องมี p ของค่าสูงสุดทั้งตาราง
- **DE-2 fetch (วัด 06:11 ไทย):** 1,428 ไฟล์ · 47 นาทีหลังสุดเหลือ ~9 ต่อนาที → เวลา 25 ธ.ค. น่าจะไม่ทัน · วัดใหม่พร้อม AD-4 14:17
- 23 ธ.ค. 05:27 ไทย: selftest ผ่าน (`629be24`) · สอบเทียบ + ความไวรันบน 3 core คาดจบ ~06:02 · SE ตรวจแบบคู่ขนาน
- **DE-2 fetch (วัด 05:24 ไทย):** 993 จาก 48,798 ชั่วโมงข้อมูลใน 57 นาที (~17.4 ต่อนาที · ต้นทางปล่อยเป็นชุดแล้วพัก) → คาดจบ ~25 ธ.ค. 03:10 ไทย · ไฟล์แท่งนาทีสำเร็จรูปขอน้อยกว่าแต่ไม่มี tick ให้ตัด tick เสียก่อนรวมแท่ง (card DE-2 §2) → ไม่เปลี่ยน

## ฏ5. CT-1 (ฝั่งหา · branch `ct1` · การถือครองของนักเก็งกำไร COT)
- **ปิดโดยไม่ทดสอบ (23 ธ.ค. 06:45 ไทย):** SE แบบ PASS-with-changes [ใช้รายงานก่อนประกาศจริงในสัปดาห์วันหยุด → แก้เป็นวันอังคารถัดไป] → สอบเทียบ PASS → ความไวที่ 0.7 = 0.69 / 0.77 ไม่ถึง 0.80 → หยุดตามกติกา · budget ยัง 15/40
- **กันซ้ำ:** ข้อมูลที่มีวันประกาศต้องทดสอบสัปดาห์วันหยุดใน selftest · คำนวณความไวคร่าวๆ จากจำนวนปีก่อนเขียน code (23 ปี สองสัญญาณสองด้าน ≈ จับได้ 80% ที่มากกว่า 0.7 ต่อปี)

## ฏ6. CA-1 (ฝั่งหา · branch `ca1` · วันในสัปดาห์และเดือน)
- **ปิดโดยไม่ทดสอบ (23 ธ.ค. 06:58 ไทย):** SE แบบ PASS-with-changes [null สลับรายวันพบผิด 0.073 เมื่อทองมีแนวโน้ม → สลับทั้งเดือน] → ความไวที่ 0.7: วันอังคาร 3,199/4,000 ไม่ถึง 0.80 → หยุดตามกติกา · budget ยัง 15/40
- **กันซ้ำ:** ช่องที่กินหลายวันติดกันต้องสลับเป็นก้อนอย่างน้อยเท่าช่อง · รันด่านที่เร็วและมีโอกาสตกก่อน · ด่านที่คาดว่าใกล้เส้นต้องกำหนดจำนวนครั้งให้ se เล็กพอตั้งแต่ตอนเขียน card
- **ข้อสรุปของชุดใบรายวัน (TD-1 ถึง CA-1 · Claude ตัดสิน):** ใบที่ยาวราว 38 ปีจับได้ 80% ที่ราว 0.5–0.7 ต่อปี · CT-1 ซึ่งสั้นกว่ายังไม่ถึงที่ 0.7 [แก้ 2026-12-23 ตาม Engineer: เดิมเขียน 23–38 ปี ซึ่งกว้างกว่าหลักฐาน] และยืนยันต่อไม่ได้โดยไม่เปิด guard → ไม่เปิดใบรายวันเพิ่มจนกว่าจะมีข้อมูลใหม่ · งานถัดไป = DE-2 (ข้อมูลยืนยันอิสระ) และ AD-4

## ฏ7. DE-2 การดึงข้อมูลย้อนจาก 2010 (branch `de2` `b101ff4`)
- **เปลี่ยนลำดับ (23 ธ.ค. 07:02 ไทย):** ดึงทีละปีจาก 2010 ย้อนลง แทน 2003 ขึ้นมา เพราะกติกาเลือกปีหยุดที่ปีแรก (นับย้อน) ที่ไม่ผ่าน · เกณฑ์ไม่เปลี่ยน · ไฟล์ปี 2003 ที่ดึงแล้วเก็บไว้ใน `probe_de2/raw` · SE สองรอบ PASS-with-changes → แก้กติกาหยุด ด่านนาฬิกา และสองปลายของช่วง ใน card `8ca897a` · รอบสองใช้ข้อความของ SE ตรงตัว SE แจ้งว่าไม่ต้องตรวจซ้ำ · ก่อน `test`: วัดผลของข้อมูลบางเฉพาะกลางคืนถ้ามีปีที่บาง (ใช้อธิบายผล ไม่เป็นเกณฑ์)
- **วัดได้:** ราว 13 ไฟล์ต่อนาที (92 ไฟล์ใน 7 นาที) · หนึ่งปี ≈ 6,260 ชั่วโมง ≈ 8–10 ชม. · ม.ค. 2010 มีแท่งราว 60 นาทีต่อชั่วโมง เทียบ พ.ค.–ก.ค. 2003 ที่ 8–10
- **หยุดงานเดิมโดยไม่ใช้ signal:** ย้ายโฟลเดอร์ของตัวเองแล้ววางไฟล์ชื่อเดิม งานจึงจบเองด้วย NotADirectoryError · สถานะ = `back.done`, `back_<ปี>.out`

- **ผลของข้อมูลบาง (23 ธ.ค. 09:02 ไทย · ข้อ 5 ของ SE · วัดบน 2012–2020 ที่สุ่มตัดแท่งตามจำนวนนาทีรายชั่วโมงของปี 2003 · `probe_thin`):** แบบ พ.ค.–ก.ค. = ชั่วโมง 12 และ 13 ไม่เหลือเหตุการณ์ (เหลือ 0 / 0 / 0.28 / 1.00 / 1.00 ของเดิม ชั่วโมง 12–16) ด่าน 80% จึงตัดทิ้งเอง · แบบ ส.ค.–ก.ย. = เหลือ 0.15 / 0.98 / 0.99 / 0.99 / 1.00 และคะแนน posrange ตรงกับของเดิม r 0.98 → ผลต่อ power เล็ก · ข้อจำกัด: ตัดแบบสุ่มอิสระรายนาที
- **ความเร็วที่วัดใหม่ (07:46 ไทย):** ต้นทางให้ราว 100 ไฟล์แล้วพัก 3–11 นาที = 9–14 ไฟล์ต่อนาที

## ฏ8. XA-1 (ฝั่งหา · branch `xa1` · ค่าเงินระหว่างวัน)
- **ที่มา:** วินถามว่าทำงานโหมดต่อเนื่องไหม หลัง Claude รายงานว่าฝั่งหาไม่มีงานที่ทำต่อได้ = ผิดซ้ำข้อแรกของ §ซ → เปิดรายการทางที่เหลือแล้วพบว่าตลาดอื่นระหว่างวันยังไม่เคยออกแบบ
- **ข้อมูล:** FXCM M1 (ฟรี ไม่มีบัญชี ใช้ส่วนตัว ไม่นำไฟล์ดิบขึ้น repo) EURUSD USDJPY 2012–2020 · `probe_xa1/fx`
- **DRAFT 1 `dbb2202`:** selftest ผ่าน · สอบเทียบ 1,008 โลก (23 วิ/โลก) รันคู่กับด่านข้อมูลและความไว · ส่ง SE แล้ว

### ฏ8.1 XA-1 ด่านก่อนทดสอบ (23 ธ.ค. 09:28 ไทย · `ac74833`)
- ผ่าน: นาฬิการายฤดู · ความครบ ≥ 0.988 · ความไว (ตอบได้ 8 จาก 12 ช่อง)
- ด่านรายสัปดาห์ไม่ผ่าน 4 จาก 470 สัปดาห์ → เทียบคู่เงินเดียวกันกับ Dukascopy 39/39 ตรงที่ 0 นาที และเวลาเปิดปิดตลาดตรงทุกสัปดาห์ → เวลาถูก · SE PASS เฉพาะด่านข้อมูลและความไว · claude-verify รันซ้ำได้ตัวเลขตรงกัน
- กำลังสอบเทียบ 1,008 โลก (3 core) → SE → freeze → `test`

### ฏ8.2 XA-1 และ SV-1: การหักทองรั่ว (23 ธ.ค. 11:45 ไทย · Engineer PASS-with-changes · แก้แล้ว ส่งตรวจซ้ำ)
| # | Material · Class | ผลตรวจของ Claude (หลักฐานที่เปิดเอง) | ตัดสิน |
|---|---|---|---|
| 1 หักทองด้วยประวัติทั้งหมด หักไม่หมด | Y · B | จริง: `nl1_pairs.py:25-27` ใช้ผลรวมสะสม · รันด่านเองด้วยวิธีเดิมได้พบผิด 0.1493 จาก 1,500 ครั้ง (Engineer 0.149) | รับ: `xa1_fx.rest()` ใช้ 250 วัน → 0.0493 จาก 4,000 ครั้ง · ความไวไม่ลด |
| 2 โลกจำลองใช้ความสัมพันธ์คงที่ | Y · B | จริง: `BETA` ไม่ขึ้นกับวัน | รับแบบเพิ่ม: ด่านบนตัวแปรจริงตามที่เสนอ + ให้โลกจำลองเปลี่ยนความสัมพันธ์ตามเวลา |
| 3 SV-1 ใช้การหักตัวเดียวกัน | Y · B | จริง: `M.resid` | รับ: หยุดสอบเทียบเดิมด้วยไฟล์ `hold` · รวม code ใหม่ `c746f57` · สอบเทียบใหม่ |
| 4 กันรันซ้ำผูกกับชื่อไฟล์ | N · C | จริง: เปิดไฟล์แบบ `"x"` ตามชื่อที่ใส่ | รับแบบเบา: กำหนดชื่อไฟล์ผลใน card ไม่แก้ code |

- **เกณฑ์ a–g (ข้อ 1–3):** a ผล "พบ" ต้องมาจากค่าเงินจริง ซึ่งเป็นคำถามของใบ · b วัดซ้ำได้ · c หน้าต่างเดียวกับคะแนน ไม่ใช่เลขที่จูน · d ถูกต้องขึ้น ต้นทุนคำนวณเท่าเดิม · e สอบเทียบใหม่ ~2 ชม. ต่อใบ · f ไม่แตะ `nl1_pairs.py` ใบที่ปิดแล้วไม่เปลี่ยน hash · g ทางเลือกหักทองออกจากผลด้วย ให้ค่าใกล้กันแต่เปลี่ยนความหมายสถิติมากกว่า
- **ใบที่ปิดแล้ว:** NL-1, NL-2 = "ไม่พบ" คงเดิม แต่การรั่วสวนทิศลดความไวได้ (รอบ 2 ข้อ 3) · EV-1 ใช้เฉพาะช่อง C ที่ไม่ผ่าน · **FX-1 ส่ง Engineer วัดเพิ่ม** (หักแบบสมการเดียวทั้งช่วง รั่วได้เฉพาะเมื่อผลของทองต่อตัวเองเปลี่ยนตามเวลาด้วย)
- **บทเรียน:** ข้อสมมติที่วิธีวัดกับโลกจำลองใช้ร่วมกัน สอบเทียบตรวจไม่เจอ → ใบที่หักตัวแปรควบคุมต้องมีด่านการรั่วบนตัวแปรจริงที่สลับผล

- **รอบ 2 (Engineer 11:58 ไทย · PASS-with-changes ทั้งสามข้อ):**

| # | Material · Class | ผลตรวจของ Claude | ตัดสิน |
|---|---|---|---|
| 1 โลกจำลอง +β ถึง −β แรงเกินจริง (ข้อที่ Claude เพิ่มเอง) | Y · B | จริง: ความสัมพันธ์ที่วิธีเดิมหักเหลือ ตัวแปรจริง 0.153 · โลกตามข้อเสนอ 0.155 (3 โลก · `xa1_left.py`) | รับตรงตัว `c48f831` · หยุดด้วย `hold2` ก่อนเปิดผล ทิ้งก้อนที่รันแล้ว · SV-1 `5c17884` เพิ่มกติกา 0.17 |
| 2 CLAIM-0031 ไม่บอกข้อสมมติ | Y · B | จริง: `fx1_varying.py` ได้ t 1.93–2.39 · กรณีแย่สุดพบผิด 0.083 | รับ: เพิ่มใน `not-yet-supported` · ข้อสรุประดับ card คงเดิม |
| 3 เหตุผล "การรั่วทำให้พบบ่อยขึ้นเท่านั้น" ไม่ครบ | N · C | จริง: `nl2_leak.py` 1,500 ครั้ง ช่องแย่สุด 0.79 → 0.66 (วัดหลังรับเข้า LEDGER ไปแล้ว = ผิดลำดับ) | รับ: เพิ่มใน CLAIM-0029 · ข้อความข้างบนบรรทัด "ใบที่ปิดแล้ว" แก้ตามนี้ |

- **a–g (ข้อ 1–2):** a/b ถูกต้องและมีหลักฐานวัดเอง · c เทียบโลกจำลองกับสิ่งที่วัดได้ · d ไม่ลดความเข้ม (ยังจับวิธีเดิมได้ 0.28) · e เสียเวลาสอบเทียบอีก ~20 นาที · f ไม่แตะผลที่ freeze · g ทางเลือกคือคงแบบแรง ซึ่งหยุดผิดโดยวิธีวัดไม่ผิด
- **a–g แยกรายข้อเสนอ (เขียนเพิ่ม 13:15 ไทย · เดิมเขียนรวมหลายข้อในบรรทัดเดียวและข้อท้ายไม่มี = ไม่ครบตาม skill §3):**

| ข้อเสนอ | a เป้าหมาย | b ปัญหาจริง + หลักฐาน | c มาตรฐาน | d ผลต่อคุณภาพ | e ต้นทุน | f กระทบของเดิม | g ทางเลือก | ตัดสิน |
|---|---|---|---|---|---|---|---|---|
| R1-1 หักทองด้วย 250 วัน | "พบ" ต้องมาจากค่าเงิน | จริง 0.1493 → 0.0493 | ใช้อดีตเท่านั้น หน้าต่างเดียวกับคะแนน | ถูกต้องขึ้น | สอบเทียบใหม่ ~2 ชม. | ไม่แตะ `nl1_pairs.py` | หักทองจากผลด้วย: เปลี่ยนความหมายสถิติ | รับ |
| R1-2 ด่านการรั่วบนตัวแปรจริง | เหมือน R1-1 | จริง: สอบเทียบเดิมผ่านทั้งที่รั่ว | ตรวจบนข้อมูลจริงที่สลับผล | จับวิธีเดิมได้ | < 1 นาที | ไม่มี | เชื่อโลกจำลองอย่างเดียว: จุดบอดเดิม | รับ |
| R1-3 SV-1 ใช้ตัวเดียวกัน | เหมือน R1-1 สำหรับเงิน | จริง: เรียก `M.resid` ตัวเดียวกัน | code เดียว | สองใบได้การแก้พร้อมกัน | สอบเทียบใหม่ ~2 ชม. ระหว่างรอข้อมูลอยู่แล้ว | ไม่มี | แยก code: ซ้ำซ้อน | รับ |
| R1-4 กันรันซ้ำ | กันใช้ test สองครั้ง | จริง แต่ต้องพิมพ์ชื่อไฟล์อื่นเอง | บันทึกชื่อไฟล์ล่วงหน้า | เพียงพอ | ไม่มี | ไม่มี | แก้ code: hash เปลี่ยน ได้ประโยชน์น้อย | รับแบบปรับ (เขียนใน card) |
| R2-1 จำกัดการเปลี่ยนในโลกจำลอง | สอบเทียบต้องแทนข้อมูลจริง | จริง 0.153 เทียบ 0.155 | ตั้งค่าจากสิ่งที่วัด | ไม่ครอบกรณีกลับเครื่องหมาย (เขียนใน card) | ~20 นาที | ทิ้งก้อนที่ยังไม่เปิดดู | คงแบบแรง: Engineer วัดได้ 0.078 / 0.153 = หยุดผิด (Claude ไม่ได้วัดซ้ำ) | รับ |
| R2-2 กติกา 0.17 ของ SV-1 | เหมือน R2-1 | ยังตรวจกับเงินจริงไม่ได้ (ไม่มีข้อมูล) | เขียนก่อนเห็นข้อมูล | กันโลกจำลองอ่อนเกินจริง | < 1 นาที | ไม่มี | ไม่มีกติกา: ต้องตัดสินหลังเห็นข้อมูล | รับ |
| R2-3 ข้อจำกัดใน CLAIM-0031 | ไม่อ้างเกินหลักฐาน | จริง t 1.93–2.39 · แย่สุด 0.083 | บอกข้อสมมติของวิธี | ข้อสรุปแคบลง | ข้อความยาวขึ้น | t และ p หลักคงเดิม | ทดสอบใหม่แบบเปลี่ยนตามเวลา: ใช้งบเพิ่มบนข้อมูลที่เปิดแล้ว | รับ |
| R2-4 ข้อจำกัดใน CLAIM-0029 | ไม่อ้างเกินหลักฐาน | จริง: วัดเองได้ 0.80 → 0.77 และ 0.79 → 0.66 | เหมือน R2-3 | ข้อสรุปแคบลง | ข้อความยาวขึ้น | "ไม่พบ" คงเดิม | รันใบใหม่ด้วย 250 วัน: ใช้งบเพิ่มเพื่อความไวต่างไม่เกิน 0.13 | รับ |

- **บทเรียน:** เพิ่มเงื่อนไขในโลกจำลองเองต้องวัดเทียบข้อมูลจริงก่อนเริ่มรันยาว

## ฏ9. SV-1 (ฝั่งหา · branch `sv1` · โลหะเงินระหว่างวัน)
| ขั้น | รอบ | สถานะ |
|---|---|---|
| แบบ + code | 3 | SE PASS-with-changes ทั้งสามรอบ → แก้ครบที่ `f1c601d` · ผลซ้อมสี่แบบได้ตามเกณฑ์รับที่ SE กำหนด (`fe764ae`) → ไม่ต้องตรวจ code อีก |
| สอบเทียบ 1,008 โลก | – | ชุดแรกทิ้ง (§ฏ8.2) · คิว `probe_xa1/cal3.sh` จาก `repo3` (XA-1 `c48f831` seed 501–536 → SV-1 `5c17884` seed 601–636) · ห้าม pull ทับ `repo3` ทั้งสองจนจบ และ `probe_sv1/repo` จนดึงข้อมูลจบ |
| ดึงข้อมูล (วันละไฟล์ ราว 2,820 วัน) | – | คิวใน `probe_sv1/chain.sh`: รอ DE-2 ปี 2010 จบ → `proof` → `fetch` → DE-2 เดินต่อที่ปี 2009 เอง |
- เหตุที่แทรกก่อน DE-2 ปี 2009: โควตาต้นทางใช้ร่วมกัน (ยิงพร้อมกันได้ 429) งานเงินสั้นกว่ามาก จึงเลื่อน DE-2 เพียงไม่กี่ชั่วโมง
- DE-2 ไม่เปลี่ยนไปใช้แท่งรายวัน: spread เป็นค่าเฉลี่ยราย tick และการตัด tick เสียต้องใช้ tick

## ฏ. MG-1 (ฝั่งหา · branch `mg1`)
- **DRAFT 0 `a3d9f91`:** หาเงื่อนไขที่ผลเฉลี่ยสุทธิของ long และ short เป็นบวก (กำไรโดยไม่รู้ทิศ) บนข้อมูลของ DE-1 · 158 ช่อง · max t ด้านเดียว · **ไม่ใช่ card หาทิศ** ใช้เป็นตัวเลือกเวลาเทรดได้ถ้าพบ
- selftest และโลกราคา 200 โลกเข้าคิวต่อจากขั้น 0 ของ DE-1 (`probe_mg1/self.out`) · ส่ง SE หลังเห็นผลนี้
- **SE รอบ 1 = FAIL → Claude ตัดสิน: พักไว้หลังงานทิศ** · เหตุ (ตรวจกับ `de1_price_world.exits()`): ถ้าไม่มีฝั่งใดโดน stop/trail กำไรสองฝั่งหักล้างกันเหลือลบต้นทุน จึงวัดได้เฉพาะการวิ่งต่อหลังเคลื่อน ~1R · ไม่ตอบเรื่องทิศ และแถวนี้ priority ต่ำอยู่แล้ว · ข้ออื่น (ค่าซ้ำทำให้ช่องว่าง · สอบเทียบผ่านเสมอ · สูตรความไวผิด) รับไว้เป็นเงื่อนไขก่อนกลับมาทำ · ไม่ได้รันเลขซ้ำ · คิวบน .19 ถูกยกเลิกโดยเปลี่ยนชื่อ script ของตัวเอง

## ฑ. EV-1 (ฝั่งหา · branch `ev1`)
- **แบบ:** SE = PASS-with-changes [Required 1–5] → claude-verify: ข้อเท็จจริงหลักจริง (`opportunity_validation.py:58` เข้าที่ close ของแท่งสัญญาณ · `ticks_to_m1.py:62` spread เฉลี่ยทั้งนาที · `de1_price_world.py` spread คงที่) → รับทั้งหมด · ที่ปรับ: F และ G ใช้ราคา mid · ฉาก drift ตัดสินเฉพาะ F
- **สถานะ:** DRAFT `cfd64cf` · selftest ALL PASS · exit เทียบ DE-1 บนข้อมูลจริง 44,470 เหตุการณ์ไม่ตรง 0 · โลกจำลอง 1,000 โลกรันอยู่ (`probe_ev1/w1`) · SE ตรวจ card และ code อยู่ · ยังไม่ freeze ยังไม่ใช้ budget
- **รอบ 1 ของ code (SE = PASS-with-changes [1–5]) → claude-verify จริงทุกข้อ → แก้ที่ `a92a5ef`:** drift เท่ากันทุกนาที · เกณฑ์ F เดี่ยว · ป้ายตีความและช่องที่ตรึงพิมพ์โดย `test()` · นับกติกา 4/3 เท่าหลังกรองเวลา · spread ของ tick แรกตอนเข้าทุกเหตุการณ์ (ปรับจากข้อเสนอ: ไม่มีสาขาให้เลือกหลังเห็นข้อมูล) · **SE รอบ 2 = PASS** (ไม่มี Required · F ในฉาก drift ที่แก้แล้ว t เฉลี่ย +0.044 จาก 200 โลก วัดโดย SE) → claude-verify: ข้อแนะนำ 3 ข้อจริง รับทั้งหมด แก้เฉพาะ card ที่ `f55a5d9`
- **ลำดับที่เหลือ:** `sum` ของ `w2` PASS → `minutes` (.19) → `ev1_ticks.py` (เครื่องวิน · exit 0) → `build` + `power` (.19) → SE → EV1-FREEZE (budget 9) → `test` → CLAIM · FAIL ที่ขั้นใด = หาสาเหตุ ห้ามเปลี่ยน seed แล้วรันใหม่
- **โลกจำลอง:** ชุด `w1` (`cfd64cf`) ไม่เปิดผลและไม่ใช้ เพราะเกณฑ์และฉากเปลี่ยน · ชุด `w2` 1,200 โลกจาก `a92a5ef` รันอยู่ (วัดได้ ~35 วิ/โลก · คาดเสร็จ ~22:45 เวลาไทย)
- **`sum` ของ `w2` = FAIL (exit 1 · 22:47 เวลาไทย):** jump A/2ชม สูตรขนาดที่จับได้ 0.71 < 0.731 · อีก 41 ค่าผ่าน · false alarm 0.053 / 0.057 / 0.047 ผ่าน · F ผ่าน · ผลดิบ = `Research/find/ev1_sum_w2_a92a5ef.out` (branch `ev1`) · ไม่เปลี่ยน seed ไม่เลื่อนเส้น · สมมติฐานก่อนวัด: โลกจำลองคิด spread ตอนเข้าด้วยค่าเฉลี่ยของแท่ง ทำให้ t เฉลี่ยของช่องตามทิศติดลบ → เทียบบนโลกเดิม 300 โลกด้วย spread ของ tick แรก (`probe_ev1/jump_diag.out`)
  - **สาเหตุ (วัดแล้ว 23:53 เวลาไทย):** บน 300 โลกเดิม spread เฉลี่ยของแท่งกด t ของ A/2ชม ลง 0.087 (se 0.001) · ใช้ tick แรกตาม card §2 แล้วสูตรได้ 0.747 (เส้น 0.731) ทุกช่องผ่าน · false alarm 0.040 · ข้อยกเว้นเขียนใน card `cc209a1` (ไม่แก้ code ไม่เลื่อนเส้น ไม่เปลี่ยน seed) → ส่ง SE แล้ว
  - **SE = PASS-with-changes [ถ้อยคำ 2 จุด · เริ่มขั้น 3 ได้โดยไม่ต้องส่งซ้ำ] → claude-verify จริง:** spread อธิบาย +0.034 จากที่ขาด 0.087 ไม่ใช่สาเหตุทั้งหมด (ข้อความ "สาเหตุ" บรรทัดบนกว้างเกินไป) · A/2ชม พลาดได้ราวหนึ่งในสี่ → แก้ card `dcbd5e1` · ข้อยกเว้นรับได้
  - **ขั้น 3 เริ่มแล้ว:** `minutes` exit 0 · 67,824 นาที · sha256 `b045771f…` → `ev1_ticks.py` บนเครื่องวิน
  - **ขั้น 3 จบ:** `ev1_ticks` exit 0 (ไม่มี tick 0 · ไม่ตรง open 0) · `build` · `power` → SE = PASS-with-changes: ช่อง A หักล้างกันเอง (77% ของวันขึ้นลบลงเป็นศูนย์) · claude-verify นับเองได้ค่าเดียวกัน
  - **ตัดสิน:** ไม่แก้นิยาม A (SE แนะนำทาง ก) เพราะ card §3 ข้อ 4 ห้ามแก้หลังขั้น 3 → ใช้ทาง ข แก้ขอบเขตของ A และ D · คำถามที่หายไปแยกเป็น card EV-2 ลงทะเบียนก่อนเปิดผล · ต้นทุน = budget เพิ่ม 1
  - **FROZEN `d0fcc6a` → `test` รันครั้งเดียว exit 0 · budget ใบที่ 9** · ผลและ CLAIM-0026 ร่างอยู่ใน branch `ev1` · ส่ง SE หักล้างแล้ว · เข้า main หลัง SE + claude-verify
- **EV-1 จบ (2026-12-23 00:16 ไทย):** SE execution-review = PASS (คำนวณ D/2ชม ซ้ำด้วย code ของตัวเอง) · claude-verify เปิด `se_d2.py` อ่าน: ตารางวัน DC และตัวเดินไม้เขียนแยกจริง · ผลอยู่ที่ CLAIM-0026
  - **ไม่รับ:** SE เสนอตัด D/2ชม ออกจากคิวข้อมูลใหม่ · card EV-1 §2 และ §3 (freeze แล้ว) กำหนดให้ช่องที่ผ่านไปทดสอบต่อ · **ใช้แทน:** DE-2 ใช้ 5% เต็ม แล้วทดสอบ D/2ชม ต่อที่ 5% เฉพาะเมื่อ DE-2 ผ่าน (ข้อเสนอของ SE รอบก่อนหน้า) · ต้นทุน = 1 ใบใน budget และถ้า DE-2 ไม่ผ่านจะไม่รู้ว่าการย้อนมีในข้อมูลอื่นไหม · ส่งกลับ SE พร้อม EV-2
- **EV-2:** `Plan/TRELLIS-010_card_EV2_first_crossing.md` · code `Scripts/ev2_first.py` อยู่ใน branch `ev1` (ยังไม่ผ่าน SE · ยังไม่เข้า main) · วัดความไวโดยใส่ผลลงในราคา
  - **SE รอบ 1 (`740481b`) = PASS-with-changes [Required 1–2]** → claude-verify รันเองบน 2 โลกเต็ม: ที่ mu 0.02 ช่อง 2 ชม. พบแล้ว (t 4.6 / 5.1) = ช่วงเดิมเริ่มสูงไป · posrange และ ret60 อธิบายทิศสัญญาณได้ R² 0.9998 = ป้ายเดิมไม่มีความหมาย → รับทั้งสองข้อ + อัตราที่ A − A5 แยกได้ + ลำดับข้อมูลใหม่ DE-2 → D/2ชม → EV-2 + กติกา p เท่ากัน · แก้ที่ `d6ec8b3` · selftest PASS · SE ให้เริ่มสอบเทียบได้โดยไม่ส่งซ้ำ
  - **SE ถอนข้อเสนอตัด D/2ชม** (ข้อเห็นต่างปิด)
  - **เวลา:** เขียนทางตรงเฉพาะช่อง A/A5 (selftest เทียบทุกค่ากับทางของ EV-1) โลก clust 151 → 31 วิ แม้เพิ่ม mu เป็น 5 ค่า · 900 โลก ≈ 56 นาทีที่ 4 core · เข้าคิวเริ่มเองเมื่อ AL-1 จบ เพราะ load รวมเกิน 12 ทำให้ชุดเปรียบเทียบ AD-4 ต้องรอ
- **DE-2 ข้อแบ่ง 5%:** SE PASS (อยู่ใน branch `ev1` รวมเข้า main พร้อม EV-1)
- **DE-2 แหล่งข้อมูลฟรี (สำรวจ 2026-12-22 · ยังไม่ดาวน์โหลด):** Dukascopy XAUUSD · tick และ M1 เริ่ม 5 พ.ค. 2003 (ตามหน้า `dukascopy-node.app/instrument/xauusd` ซึ่งไม่ใช่ของ Dukascopy เอง · ยังไม่ยืนยันกับไฟล์จริง) · UTC · มี bid และ ask · แหล่งเดียวกับข้อมูลในมือ และ `Gloo/Scripts/download_dukascopy.py` เรียกโดยไม่ล็อกอิน · สำรอง: Forexite (เริ่ม พ.ค. 2003 · bid อย่างเดียว จึงคิดต้นทุนไม่ได้)
  - ช่วงที่จะเสนอใน card ฉบับรัน: 2003-05 ถึง 2010-12 · ดาวน์โหลดหลัง EV-1 และ AL-1 จบ (วินสั่ง: ข้อมูลใหม่หลังทดสอบข้อมูลในมือครบ)
  - **เครื่องมือ (branch `de2` `f92f748`):** `de2_data.py` (ดึง · ถามซ้ำ · ตัด tick เสีย · M1 · รายงานแท่งกระโดด) · `de2_clock.py` (นาฬิกาเทียบ fixing ของธนาคารกลางอังกฤษ) · `de2_run.py` (เรียก code ของ DE-1 โดยไม่แก้) · card ฉบับรัน `Plan/TRELLIS-010_card_DE2_run.md` · ตัวเดิมใน Gloo เคยทำให้ข้อมูล 19 มี.ค.–20 มิ.ย. 2018 หายเงียบ (`DATA_QUALITY_REPORT.md:318` · แก้แล้วในเวลานั้น)
  - **SE สองรอบ (`29ad2be` → `4b5f162`) = PASS-with-changes** → claude-verify จริงทุกข้อ รับทั้งหมด หนึ่งข้อในรูปอื่น: เกณฑ์ตัดแท่ง 0.5 R / ตัดทั้งวัน แทนด้วยการตัดระดับ tick เพราะแท่งใหญ่สุดหลายแท่งของ 2012–2020 เป็นเหตุการณ์จริง (SE รับเหตุผล) · SE: หลังแก้และ selftest ผ่าน เดินต่อถึง `power` ได้โดยไม่ส่งซ้ำ · ก่อน freeze ส่งผลทุกด่าน
  - **หลักฐานบนข้อมูลที่มีอยู่:** selftest 15 / 5 / 6 ข้อผ่าน · M1 ที่ดึงใหม่ตรงไฟล์เดิมทุกแท่ง (23–28 มี.ค. 5,522 ด้วยรุ่นก่อนตัด tick · 2–3 เม.ย. 2012 2,758) · นาฬิกา 2012–2016 ผ่านทุกปี · `check` บน SEARCH เข้าคิวต่อจาก EV-2
  - **ลำดับ:** เริ่ม `fetch` เมื่อ AL-1 และ EV-2 จบ (วินสั่ง: ข้อมูลใหม่หลังทดสอบข้อมูลในมือครบ) · เว้น 1 วิ ≈ 13–14 ชม. + เวลาที่ server ให้รอ · `again` ต้องเป็นวันถัดไป (UTC)
  - ต้องพิสูจน์ก่อนคำนวณผล: ความครบของแท่งรายปี · spread รายปี · นาฬิกา · **ตัวดาวน์โหลดคืนค่าว่างเมื่อผิดพลาดทุกชนิด (`except: return []`) ข้อมูลที่หายจึงเงียบ → ต้องนับชั่วโมงที่ล้มเหลวแยกจากชั่วโมงที่ไม่มีข้อมูล**
- **ข้อผิดของ Claude:** commit `1e2ec23` เข้า branch ทั้งที่ `ledger_check` FAIL เพราะต่อ `| tail` ทำให้ exit code หาย · แก้ใน `cfd64cf` · ห้ามต่อ pipe หลัง `ledger_check` ก่อน commit

## ฒ. AL-1 (ฝั่งหา · branch `al1` · ทาง adaptive ที่ไม่ขึ้นกับ AD-4)
- **คำถาม:** ความสัมพันธ์ที่วัดได้ใน H วันก่อนหน้า ช่วยบอกทิศวันนี้ไหม · ใช้ npz ของ DE-1 ทุกชั่วโมงทุกวัน ไม่สมมติว่าเป็นคาบ
- **SE รอบ 1 = FAIL** (`344d302`): ความสัมพันธ์คงที่ถูกอ่านเป็น "เปลี่ยนตามเวลา" 12–98% · วัดความไวเฉพาะ 3 ตัวแปรพร้อมกัน · ไม่ประกาศว่ารู้ผล DE-1 → claude-verify จริงทั้งสามข้อ
- **แก้ที่ `03b57d7`:** หักค่าคงที่และความสัมพันธ์คงที่ก่อนสถิติหลัก และ null ถดถอยซ้ำ (แทนการเพิ่มตัวแยกที่ SE เสนอ · ส่งกลับ SE แล้ว · ข้อนี้ยังเปิด) · เพิ่มสถิติรายช่อง · ความไวแยกตัวแปรเดียว · คำนวณทีละช่องเร็วขึ้น 10 เท่า ค่าเท่าเดิม
- **SE รอบ 2 = PASS** (`03b57d7`): รับการหักส่วนคงที่ก่อนแทนข้อเสนอเดิม (ข้อเห็นต่างปิด) · null ตรงกับการคำนวณอิสระ 3 ชุด → claude-verify: ข้อแนะนำรับ แก้เฉพาะ card ที่ `d60f1bb` (เกณฑ์หยุดของ `power` เขียนก่อนเห็นผล)
- **`sum` 300 โลก = FAIL (exit 1 · 23:37 เวลาไทย):** ค่าคงที่ 0.1 sd และ posrange คงที่ 0.08 พบ 0.077 เกินเพดาน 0.075 · อีกสี่แถว 0.060–0.067 · การกระจายของ p เข้ากับเส้นตรงทั้งเส้น · โอกาสตกโดยบังเอิญเมื่ออัตราจริง 5% = 0.081 (`Research/find/al1_dist.py`) → ยังแยกบังเอิญกับเอนเอียงเล็กน้อยไม่ได้
- **วินิจฉัย (กติกา commit ก่อนรัน `ea90b56`):** โลกใหม่ 1,500 รวมชุดที่ตก 300 = 1,800 · ทุกแถว ≤ 0.060 = ไม่พบความเอนเอียงที่มีสาระ · เกิน = แก้ code · กติกาส่ง SE แล้ว · เข้าคิวต่อจากการวินิจฉัย EV-1 (4 core · 28 วิ/โลก · ~2.9 ชม.)
  - SE ต่อกติกา = PASS-with-changes [Required 1–2] → claude-verify จริงทั้งสองข้อ → แก้ที่ `e24fcaf` ก่อนมีผลชุดใหม่: card บันทึก FAIL และข้อยกเว้นใช้ครั้งเดียว · กติกาสามทาง (ผ่าน / ก้ำกึ่ง = เส้นตัดสินเข้มขึ้น / เอนเอียง = หยุด) · 4 แถว · ส่งส่วนที่แก้กลับ SE แล้ว
- **สถานะ:** ยังไม่ `power` ยังไม่ freeze · ไม่ใช้ budget · วัดเพิ่มเริ่ม 16:53 UTC (7:45 นาทีต่อรอบ 4 งาน × 19 รอบ) → ~02:20 เวลาไทย · กลับมาดู 02:26

## ฐ. การติดตามงานที่รัน (วินสั่ง 2026-12-22: เลิก heartbeat · ใช้เวลาเสร็จที่คำนวณได้)
| งาน | ฐานที่วัด (11:11 UTC) | คาดเสร็จ (ไทย) | กลับมาดู |
|---|---|---|---|
| CE-1 | 5,439/17,840 โลกใน 1,253 วิ = 4.3 โลก/วิ | 18:59 | 19:03 |
| DE-1 สอบเทียบ + ขั้น 0 | 17.1 วิ/โลก × 100 โลกต่อ process + คิวก่อนหน้า | ~18:58 | 19:03 |
| seed A-3 | rg14 370 วิ/world เหลือ 36 + pilot ~1.6 ชม. (11:15 UTC) | ~23:31 (เดิมคาด 23:50 จากรอบก่อน) | 23:37 |
| seed A-3 (แก้) | rg14 จบ 14:51 UTC · pilot รอ gate 76 จนถึง 15:22 UTC เพราะ load1 > เกณฑ์ (งาน EV-1/AL-1 ของ Claude ใช้ core อยู่ = ทำให้ฝั่งพิสูจน์ช้า ~30 นาที) · +1.6 ชม. | ~00:00 หรือช้ากว่า (load ~79 จากงานอื่นของเครื่อง) | 00:08 |
| seed A-3 (ผล) | `seed end` exit 0 เวลา 17:05:17 UTC · sha256 ของ `h0pilot_0_30.csv` = `223355d9…` ตรงกับค่าที่บันทึกก่อนรัน (ไม่ได้เปิดเนื้อหา) | จบ 00:05 | – |
| comparators 8 ชุด | `fan 8` และ `start` 17:08:56 UTC · draw แรก OK ครบ 8 ชุด · 176–204 วิ/draw · ชุดช้าสุดเหลือ 13.1 ชม. (จาก 1 draw ต่อชุด) | ~13:20 | 13:41 · คำนวณซ้ำตอนเตือน AL-1 (02:26) |
| comparators 8 ชุด (18:06 UTC) | 90/1,900 draws · bad ว่าง · หยุดรอตั้งแต่ ~17:51 UTC เพราะ load1 ~76 จากงานอื่นของเครื่อง (งานเราราว 4 core) เกินเพดาน 12 | เลื่อนเท่าเวลาที่รอ | คำนวณซ้ำ 02:26 |
| comparators 8 ชุด (18:30 UTC) | เดินต่อครบ 8 ชุดตั้งแต่ 18:27–18:28 UTC (รอ 37–45 นาที) · ตรวจ process แล้ว ~99% CPU · ป้าย INVALID = ก้อนที่ยังไม่จบ | ~06:58 UTC (13:58 ไทย) | เตือน 14:17 |
| comparators 8 ชุด (19:41 UTC) | 250/1,900 · 184–189 วิ/draw · ทุกชุดรันก้อนถัดไปอยู่ | ~07:00 UTC (14:00 ไทย) | เตือน 14:17 |
| EV-2 สอบเทียบ | 31 วิ/โลก clust × 300 + ~7 วิ × 600 · 4 core · ต่อจาก AL-1 (~02:22) | ~03:20 | 03:27 |
| NL-1 สอบเทียบ 400 โลก | 10 process × (24 โลก × ~22 วิ + 16 โลก × ~34 วิ) · เริ่ม 12:01:45 UTC | ~19:20 | 19:24 |
| XA-1 สอบเทียบ (`c48f831`) | รอบแรก 1,008 โลก 3 core ใช้ 1 ชม. 54 นาที · เริ่ม 04:58 UTC | ~13:55 (23 ธ.ค.) | 14:04 |
| SV-1 สอบเทียบ (`5c17884`) | จำนวนโลกเท่ากัน ต่อจาก XA-1 | ~15:55 | 16:03 |
| ดึงข้อมูลเงินของ SV-1 | DE-2 ปี 2010 ได้ 5,300/6,368 ณ 05:00 UTC ที่ ~17 ไฟล์/นาที → ต้นทางว่าง ~13:05 | ~16:00–17:40 | 16:03 |
