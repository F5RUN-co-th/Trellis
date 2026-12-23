# TRELLIS-010 · AD-4 freeze-commit plan (ฉบับรวม · 2026-12-22)

> decision-state ของแผน · ผลวิจัยอยู่ที่ LEDGER · กฎของ card อยู่ที่ `Plan/TRELLIS-010_card_AD4_fine_cadence.md` (ที่นี่เป็น pointer)
> ที่มา: ร่างของ Claude → Engineer review (F1–F11 · PASS-with-changes) → Claude Verify → ส่งกลับ S1/S2 → Engineer (S1-1 · S2-1..3 · PASS-with-changes) → Claude Verify รับทุกข้อ
> ฉบับแก้ 2 (2026-12-22): Engineer review ฉบับรวม (P1–P9) + ส่วน comparators (C1–C7) = PASS-with-changes → Claude Verify รับทุกข้อ (P2 · C4 รับแบบปรับ → ส่งกลับ → Engineer Q1–Q6 PASS → Claude Verify PASS) → แก้ตามนี้ · ส่วนที่เปลี่ยน = §1 · A1 · A2 · A3 ข้อ 5–6 · phase-1 · A4 · A5 · §4 · §6 · §7
> ฉบับแก้ 3 (2026-12-22): Engineer review ฉบับแก้ 2 (F1–F6 · PASS-with-changes) → Claude Verify ส่งกลับ (จุดแก้ที่ขาด `:390` · `host19_run.py:424` + MODE_KIND) → Engineer V1–V3 → Claude Verify ส่งกลับ G1 (class ของ main ที่ rc ≠ 0) → Engineer M1–M7 → Claude Verify ยก M7 เป็น B → Engineer N1–N6 → Claude Verify รับทุกข้อ · ส่วนที่เปลี่ยน = §1 (F2 · F3) · A3 ข้อ 1 + ข้อ 9 ใหม่ + exit code · A4 · A5 test เบา + selftest · §7
> ฉบับแก้ 4 (2026-12-22): Engineer ตรวจข้อความฉบับแก้ 3 (K1–K6 · PASS-with-changes) → Claude Verify รับทุกข้อ (K4 รับแบบปรับ: กติกา archive ย้ายเข้า A3) · ส่วนที่เปลี่ยน = :6 · §1 F2 (K6) · A3 หัว phase-0 (K2) · ข้อ 9 (K1) · exit code (K4) · A4 may_spawn/judge (K1) · accept (K3) · A5 selftest (K1) · §7 (K4)

## 0. ข้อเท็จจริงที่แผนนี้ตั้งอยู่ (frozen · ไม่ตัดสินใหม่)
- branch R6 = **ESTIMATION** · null ของ main = c1full · α*_dec 0.0500 · thr 5 · ผลอยู่ที่ `Scripts/ad4_cert_out_v2/report_d54e50e/` (commit `44bcbe0` · `d3e0b3e`)
- branch rule-determined ไม่มี human-choice (card :77) · วินสั่ง freeze = ยอมรับ charge +1 ⇒ 7/40 (card :78 · :142) · **[2026-12-22] เลข 7/40 ทุกจุดในไฟล์นี้ = เลขที่จองไว้เดิม · หน่วยที่ 7 ถูกใช้โดย DE-1 แล้ว → ตอน freeze ใช้เลขถัดไปตามที่ LEDGER charge จริง (ยังเป็น +1 เท่าเดิม)**
- เงื่อนไข freeze (card :4): spec + prediction + FROZEN_CERT + branch อยู่ใน commit ที่วินสั่ง **ก่อน** P&L-touch run
- นิยาม FROZEN_CERT (card :144): SHA-256 ของทุก chunk v2 + reproduce 3 draws ตามกฎ 6 ทศนิยม ที่ main เป็น code-drift probe · triple ที่ pin ไว้ card :114 = `(c1full, h0cal, k=0)` · `(c1full, flip, c0, k=0)` · `(c1full, stable, k=0)`
- N11 G2 (card :18): หลัง `cert_report_v2` แก้ card ได้เฉพาะ §8 + errata · `SPEC_SHA_CERT` / `SPEC_SHA` แยก · ต้อง implement ที่ขั้น 4a ก่อน reseal
- venue ของ main = .19 ผ่าน `host19_run.py` (CLAUDE.md §สนามรัน 2026-10-21 ตอบ marker "วินตัดสินที่ขั้น 4a" ใน Progress Log :392 แล้ว)

## 1. comparators (การตัดสินทางเทคนิคของ Claude · 2026-12-22)
- ~~ร่างแรกจัดเป็นคำถามให้วินตัดสิน~~ [แก้ 2026-12-22: วินชี้ว่าเรื่องเทคนิค Claude ตัดสินเอง · comparators ไม่เข้า branch/charge/α* และไม่แตะ real (card :88) = ขอบเขตการวัด ไม่ใช่ requirement]
- **ตัดสิน: รัน comparators (c1restr · blk7) ก่อน commit A** ใน run dir เดิม `run_d54e50e` บน .19 (closure `9ed0224c…` · SPEC `98f2e73b…` เดียวกับ c1full) ผ่าน `host19_run.py cert_v2` ~~ตามกลไกเดิม~~ [แก้ 2: C1 · `cert_plan.py:20-21` ตรึง VARIANT = c1full และ SERIES · `:168` key นอก A-1 → หยุด · `:204-205` ผลรวม post_n ต้อง = A1_TOTAL 1150 → กลไกเดิมรัน comparators ไม่ได้]
- **ตัวจัดลำดับ (C1):** ขยาย `cert_plan.py` ให้รับ variant ∈ {c1full, c1restr, blk7} · SERIES ของ comparators = h0cal · h0val · stable · flip c0–c6 (ไม่มี h0stress · h0stress ของ variant ≠ c1full ต้องมี `AD4_CONTINGENCY` `host19_state.py:146` · 950 draws ต่อ variant ตาม card :88) · ยอดรวมตรวจแยกต่อ variant (c1full = 1150 เดิม) · คงกฎขนาด chunk A1-2′ และ deadline G-1 เดิม · selftest + mutation ใหม่ + `check` ของ c1full ต้องได้ผลเท่าเดิม (regression) · [แก้ 3: F2] `extra`/`rows` ของ `check` จำกัดเฉพาะ variant ที่ตรวจ (`cert_plan.py:216-217` ตอนนี้ครอบทุก variant → c1full ล้ม "series นอก A-1" หลัง comparators) + mutation "check c1full บน run dir ที่มี comparators = PASS" · [แก้ 4: K6] M15 (`cert_plan.py:444`) ยังต้องจับ series นอก SERIES ของ variant ที่ตรวจ · Engineer review ก่อนรัน · `cert_plan.py` อยู่นอก HOST_FILES → ไม่เปลี่ยน host_sha/fp
- **fingerprint (C4 · Q6):** ไม่มีขั้นตรวจล่วงหน้าแยก · runner ตรวจ fp ก่อนสร้าง LOG และไม่ใช้โควตารันซ้ำ (`host19_run.py:396-398`) → chunk แรกคือการตรวจ · fp ต่าง = gate 77 ไม่มี attempt → ใช้ fallback
- **fallback เมื่อ gate 77 จาก fp (C4 · Q4 · Q5):** run dir ใหม่ที่ commit เดิม (ก่อน A) = epoch เดิม เพราะ epoch = `closure_sha` (`ad4_card.py:661`) และ pooling invariant (`:654`) ไม่มี run dir/fp → R-A + pilot ใน run dir ใหม่ (`host19_state.py:344` cert_v2 ต้องมี pilot_ok) → ก่อน comparators รัน 3 draw ของ c1full แบบ Rec-4 (triple card :114) เทียบ sha กับ chunk เดิม → บันทึก MATCH/MISMATCH เป็นป้าย descriptive ของ pairing ข้าม env (ไม่ป้อน branch) · สำเนาสำหรับ report = c1full ทั้งหมดจาก `run_d54e50e` + ~~c1restr/blk7 จาก run dir ใหม่เท่านั้น~~ variant ที่ครบแล้วจาก run dir ที่ครบ + variant ที่ยังไม่ครบจาก run dir ใหม่ เริ่ม k=0 (นิยาม "ครบ" = กติกาข้างล่าง · A-2 G2) (h0pilot ไฟล์เดียว · ไม่งั้น continuity assert ล้มที่ `ad4_card.py:607`) · accept + archive ทั้งสอง run dir · บันทึก fp ของทั้งสองชุดใน Progress Log (epoch table มองไม่เห็นความต่างของ env)
  - [2026-12-22] ใช้จริงแล้ว: run dir `run_d54e50e_c2` · ข้อที่ต่างจากข้อความนี้ (Rec-4b แทน 3 draw ภายใต้เงื่อนไข fingerprint · A5 ก่อน comparators) = Progress Log 2026-12-22 (A-3 · fallback)
  - [2026-12-22 · วินสั่งรันขนาน] `run_d54e50e_c2` ไม่ถูกรัน · แทนด้วยหลายชุดพร้อมกันจาก R-A ชุดเดียว (`Scripts/cert_shards.py`) · กติกาและข้อที่ต่างจาก §1 = Progress Log 2026-12-22 (A-3 · รันขนาน)
- **เกณฑ์อ่าน `cert_report_v2` ครั้งที่ 2 (C7):** commit ลงทะเบียนก่อนรัน (แบบ `ef73530`): (ก) บรรทัดของ c1full ใน OPERATIVE block (eligibility c1full · null ของ main · α*_dec · R6) ต้องเท่ากับ output `ec9fcde2…` ทุกตัวอักษร ไม่เท่า = หยุด รายงานวิน (N5 ลำดับ c1full eligible → ไม่เลื่อน `ad4_card.py:683`) (ข) eligibility ของ c1restr/blk7 = descriptive ไม่ใช่ branch (ค) epoch table = 1 epoch `9ed0224ca8…` · ระหว่างรัน chunk/log ของ comparators มี p ราย draw (`ad4_card.py:567`) → ใช้ข้อห้ามแสดงเนื้อหาแบบ A1-7′ จนกว่า report ครั้งที่ 2 รัน · [แก้ 3: F3] archive ของ report ครั้งที่ 2 เก็บ `report_inputs` (ชื่อ chunk · run dir ต้นทาง · sha256) · baseline (ii) ของ A1 รันจากรายการนี้
  - **ลงทะเบียนตัวรัน (2026-12-23 · ก่อน comparators จบ · Engineer PASS):** `Scripts/ad4_cert_out_v2/host19_a5/report2.py` sha256 `6c7f688a1960a1e88049a0ade681290dc74c838ad92efeab74214b731ac8d7b3` · รันบน .19 ครั้งเดียว `report2.py <variant ที่ครบ>` หลัง `cert_shards.py check <variant>` ผ่าน · เกณฑ์ (ก) (ค) + ไม่มี `[staging]` + มีผล eligibility ของทุก variant ที่ใส่ ตัดสินโดย script · exit 0 = เปิดอ่านรายงานได้ · exit 1 = หยุดรายงานวิน · exit 2 = เตรียมไม่ครบ ยังไม่รัน · exit 76 = เครื่องแน่น ยังไม่รัน · archive วาง `c1restr/` `blk7/` ไว้ข้าง `report_inputs.txt` (รูปแบบที่ `ad4_freeze.py --also` อ่าน)
  - **การอ่าน comparators (เขียน 2026-12-23 ก่อนเห็นผล · card :132 (3)):** (1) เทียบกับ c1full เพียง 2 ค่าต่อ variant ที่ α*_dec เดียวกัน แบบ `≤`: อัตราพบรวม 7 ช่อง (350 โลก) และ FPR ของ H0 รวม (400 โลก) = 4 การเทียบ ไม่ได้ปรับจำนวนการเทียบ (ถ้าไม่มีอะไรต่างเลย โอกาสเห็น "ต่าง" อย่างน้อยหนึ่งครั้งราว 19% ถ้าอิสระกัน) (2) เรียกว่า "ต่าง" เมื่อ |Δ| > 1.96·√(p₁(1−p₁)/n + p₂(1−p₂)/n) · ไม่ถึง = "ไม่เห็นความต่างที่ความละเอียดนี้" ห้ามเขียนว่า "เท่ากัน" · ความละเอียดโดยประมาณ ±3.5 จุด% (อัตราพบ ที่ 6%) และ ±3.0 จุด% (FPR ที่ 5%) (3) FPR ของ variant "ต่าง" จาก c1full → ห้ามอ่านอัตราพบที่ต่างว่าเป็นกำลังตรวจจับที่ต่าง · เรียกว่า "กำลังตรวจจับต่าง" ได้เฉพาะเมื่อ |Δอัตราพบ − ΔFPR| > 1.96·√(ผลรวม p(1−p)/n ของทั้งสี่ค่า) (ความละเอียดราว ±4.6 จุด%) (4) variant ที่ INELIGIBLE = ไม่อ่านอัตราพบเป็นกำลังตรวจจับ (5) ค่ารายช่อง · max-over-21 · ค่าอื่น = พิมพ์ตามจริง ไม่ใช้อ้าง (6) ผลใดก็ไม่เปลี่ยน null ของ main · α* · branch · charge · ข้อความ §8 (7) บรรทัด NON-OP ของ c1full ไม่เท่าครั้งแรก = หยุด หาสาเหตุก่อน commit B
- เหตุ: (1) card :183 (2) ออกแบบ "PRIMARY-fixed C1-full + comparators descriptive บน shared worlds" เพื่อเก็บความรู้ว่าผลอ่อนไหวต่อการเลือก null แค่ไหน · ไม่รันคือดรอปความรู้นี้ (2) รันใน epoch เดิมก่อนเปลี่ยน code = chunk ใหม่มี `card_sha_runtime`/closure เดียวกับ c1full → `cert_report_v2` pool ได้โดยไม่ต้องสร้าง path ของ epoch ใหม่ (F4) · ถ้ารันหลัง freeze ต้องเพิ่มกลไก (3) ไม่ charge · ไม่แตะ real · main ไม่ขึ้นกับผล (อ่าน chunk ตามรายการ pin)
- trade-off: เวลาเครื่อง .19 (card :88 ประมาณ 950 draws ต่อ variant ที่ ~82 s/draw ก่อนวัด · ค่าวัดจริงที่ .19 = 174–186 s/draw จาก Rec-4 Progress Log :435) และเลื่อน commit A ออกไปจนรันจบ · `cert_report_v2` ต้องรันซ้ำหลัง comparators จบ (readout ส่วน NON-OP ของ comparators) แล้วเก็บ output ชุดใหม่แยกจาก `report_d54e50e/` (ไม่ทับ)
- **cost (C5):** 1,900 draws (card :88) · อัตราที่วัดแล้วมีเฉพาะ c1full = 174 · 179 · 186 s/draw (`probe_rec4_d54e50e/rec4r2.out:4,6,8`) → ถ้าเท่ากัน 1,900 × 174–186 s ≈ 91.8–98.2 ชม. serial (Claude คำนวณ 2026-12-22) · อัตราของ c1restr/blk7 = วัดจาก chunk แรกของแต่ละ series (phase 1 แบบ A1-1′) แล้วประกาศ cost ที่วัดได้ก่อนลงทุนส่วนที่เหลือ · ระหว่างรันห้าม trellis run อื่นบน .19 (global `trellis.lock` · supervisor :251) → test ที่เป็น workload ของ commit A รอจน comparators จบ
- **กติกาเมื่อ comparator ไม่ผ่าน (ลงทะเบียนก่อน draw แรกของ comparators · 2026-12-22 · A-2 F3):**
  - ผลของ c1full (PRIMARY) ยึด accept PASS + archive ใน `host19_d54e50e_a1/` ทุกกรณี · เหตุ: card :88 "ไม่กระทบ validity (comparators ไม่ป้อน α*/eligibility ของ PRIMARY/R6)" · accept ของ run dir สดที่เป็น POST_FAIL เพราะ key ของ comparator = บันทึกตามจริง ไม่ย้อนไปแก้สถานะของ c1full
  - (ก) infra ล้มถาวร (CUT ครั้งที่สอง · INVALID จาก infra): variant นั้น "ไม่ครบ" · รันต่อได้เฉพาะใน run dir ใหม่ตาม fallback ของ gate 77 ข้างบน (R-A + Rec-4 + สำเนา report แยกที่มา) · ไม่รัน c1full ใหม่ (แทน supervisor :250 (ก) เฉพาะ key ของ comparator)
  - (ข) RG12Collapse ใน stable/flip ของ comparator: variant นั้น = "certify FAIL-loud" · ห้ามรันใหม่ทั้ง retry และ run dir ใหม่ · รายงานเป็นผลของ comparator · variant ที่เหลือรันต่อใน run dir ใหม่ตาม (ก) ได้
  - ข้อความของ card ที่อ่านได้สองทาง: :12 "collapse ใน stable/flip = certify FAIL-loud (raise)" ไม่ระบุ variant · :88 ระบุเรื่อง comparators ตรง → ใช้ :88 (ข้อความเฉพาะกว่า) · การตีความนี้เลือกก่อนเห็นผลของ comparators
  - นิยาม "ครบ" = `check <variant>` PASS ตอนจบ `all <variant>` · เก็บ output ของ driver + `sha256sum` ของ chunk ทุกไฟล์ของ variant นั้น (`comp_<variant>.sha256` นอก run dir) ก่อนเริ่ม `all` ของ variant ถัดไป · หลังจากนั้น variant อื่นล้ม (check/accept ของ run dir ไม่ PASS) ไม่ทำให้ variant ที่ครบแล้วกลายเป็นไม่ครบ
  - variant ที่ครบแล้วใช้จาก run dir ที่ครบ ไม่รันใหม่ · variant ที่ยังไม่ครบ = เริ่ม k=0 ใน run dir ใหม่ ไม่ผสมสอง run dir ใน variant เดียว · trade-off: c1restr กับ blk7 อาจมาจากคนละ env → ติดป้าย pairing ตาม fallback
    - [2026-12-22 · รันขนาน] หลาย run dir ใน variant เดียวใช้ได้เมื่อครบทุกข้อ: คัดลอกจาก R-A + pilot ชุดเดียว · fingerprint เดียว · closure/SPEC เดียว · ทุก series อยู่ในชุดเดียวตั้งแต่ k=0 จนครบ (`check <variant>` ของ `cert_shards.py`)
  - `report_inputs` ของ `cert_report_v2` ครั้งที่ 2 = c1full 58 chunk + เฉพาะ variant ที่ครบ · `chunks_all` = sha256 ของ chunk v2 **ทุกไฟล์ที่มีอยู่** (card :144) รวมของ variant ที่ไม่ครบ พร้อมป้าย variant ที่ไม่ครบหรือ FAIL-loud · รายงานประกาศชื่อ เหตุ และจำนวน draw ที่ OK
  - กรณีอื่นทั้งหมด (exception อื่น · RG12 ใน world ที่ card ไม่ raise · deadline-wall · ไฟล์ไม่มีผู้ยืนยัน) = หยุด รายงานวิน ไม่มีการรันใหม่จนกว่าวินตัดสิน
- **driver (A-2 F2):** `c_comp_d54e50e.sh` · variant บังคับระบุ · ลำดับ `phase1 c1restr` → `phase1 blk7` → ประกาศ cost ที่วัดได้ → `all c1restr` → `all blk7` → `final` (check ครบ 3 variant) · เฝ้าโดย Claude ทุก 2 ชม. (CronCreate ของ session · ความถี่เดียวกับ A1-9) ด้วย status check อ่านอย่างเดียว: บรรทัด `===` ท้าย output + mtime + exit ของ `next … --variant <variant ที่รัน>` · session ปิด = ไม่มีผู้เฝ้า (driver รันต่อเอง) · ไม่ใช้ `host19_watch.py` (ผูกกับ A-1)
- หลังรันจบ: accept ทั้ง run dir (judge ครอบทุก post key) · archive a1 เดิมไม่แก้ (header `host19_d54e50e_a1/SHA256SUMS:2` เขียนกรณีนี้ไว้แล้ว)
- archive เต็ม `host19_d54e50e/` = ทำหลัง comparators จบ (ชุด chunk ครบในครั้งเดียว) · ไฟล์ชั่วคราวบน .19 (`report_in.tar` CRLF · `list_*.txt` · tar ของ output) = ลบพร้อมขั้นนี้ ใต้ `/home/dev-ai/trellis-test/` เท่านั้น

## 2. โครงสร้าง: 2 commit (F10)
- **commit A (ขั้น 4a · code + test)** — `FROZEN_CERT` ยังว่าง → `mode_main` ยังปฏิเสธรัน
- **commit B (freeze-commit · วินสั่ง)** — §8 + errata card · pin `FROZEN_CERT` · seal · LEDGER <N>/40
- งาน .19 ที่ผูก closure (run dir ใหม่ → preflight → regress → rg14 → main) ทำ**หลัง B ครั้งเดียว** · main = วินสั่งแยก (นอกแผนนี้)

## 3. commit A — ขั้น 4a [ฉบับ 5 · 2026-12-22 · แทนฉบับแก้ 4 ทั้งหัวข้อ (อยู่ใน git `166a2fd`)]
> เหตุที่เขียนใหม่: กติกาสถานะของ main ย้ายไปอยู่ใน `Scripts/host19_main_state.py` (SE PASS รอบ 3) แล้ว ฉบับเดิมขัดกับโมดูล 7 จุด (rc 70 · มี completion แล้วเรียกซ้ำ · ABORT · เพดาน attempt · stop rule · การเทียบ record · ผลของ judge) และอ้างเลขบรรทัด/คำสั่งที่ไม่ตรง 7 จุด (เช่น `host19_run.py --selftest` ไม่มีจริง) · **หัวข้อนี้ไม่เขียนกติกาสถานะซ้ำ**

### A1 SPEC lineage (card :18)
- `SPEC_SHA_CERT` = SPEC_SHA ณ certify · `cert_report_v2` เทียบทั้ง `card_sha_runtime` และ `SPEC_SHA` ใน header กับค่านี้ · `SPEC_SHA` = card ปัจจุบัน (`pin_ad4` · `card_scan` (J) · receipt · main) · `--seal` เขียนเฉพาะ `SPEC_SHA` · `ad4_report_fixture.py` ใช้ `SPEC_SHA_CERT`
- สูตรตัดสิน (eligibility · α*_dec · threshold · rank · branch) แยกเป็น `decide_*` ใน `ad4_card.py` ใช้ร่วมกันระหว่าง `cert_report_v2` กับ gate ของ main
- เกณฑ์ผ่าน: `cert_report_v2` ในสำเนาที่มีเฉพาะ c1full 58 chunk → sha256 ของ output = `ec9fcde2…` เท่าเดิม · ถ้ามี comparators ครบ ทำซ้ำกับ output ครั้งที่ 2

### A2 pin ของ certify
- `chunks_all` = sha256 ของ chunk v2 ทุกไฟล์รวม h0pilot (card :144) · `Scripts/ad4_freeze.py` สร้าง `FROZEN_CERT` จาก `report_d54e50e/cert_report_v2.out` + chunk ใน `host19_d54e50e_a1/` (ไม่พิมพ์ค่าเอง) · commit A รันแบบพิมพ์อย่างเดียว · `--apply` (คัด 39 chunk ไป `Research/ad4_frozen_cert/c1full/` + เขียนลง `ad4_card.py`) = commit B
- `.gitattributes`: `Research/ad4_frozen_cert/** -text -diff` เพิ่มใน commit A (ก่อนมีไฟล์)
- manifest: `host19_preflight.input_set` อ่านรายการ 39 ไฟล์จาก `FROZEN_CERT["chunks_operative"]` ด้วย AST → pin กับ package มาจากแหล่งเดียว

### A3 `mode_main` (`ad4_card.py`)
- ลำดับ phase · rc · record · โมฆะ = `main_drive` · `ad4_card.py` ให้เฉพาะ 3 ส่วน:
  - `open_store`: ปฏิเสธเมื่อ `FROZEN_CERT` ว่าง → โหลด real (ปิด stdout) → ตัวตน (closure · SPEC · data hash ตาม card :144 · tag `ad4_v2_main`) · record อยู่ที่ `/home/dev-ai/trellis-test/main_record/<hash ของ closure+SPEC+tag>/` · data hash อยู่ใน ident ของทุก record: ข้อมูลต่างใต้ closure เดิม = rc 70 ไม่ใช่ตัวตนใหม่
  - `check` (`main_check`): threads=1 · ไม่ใช่ `-O` · AST · RG9 · receipt · card = SPEC_SHA · re-derive คำตัดสินจาก 39 chunk = pin ทุกค่า · 3-draw code-drift ตรงทุก field ที่ 6 ทศนิยม
  - `compute` (`main_compute`): obs/null ผ่าน `p_one` เท่านั้น · zero-shift ≡ obs ทุก bit · finite · rank rule เดียวกับ certify (`rank ≤ floor(α*_dec·(B+1))`) · slot ตามรหัสยุบ · p/verdict/readout ครบในผลที่บันทึก
- **escalation:** p รอบแรก ∈ [α/2, 2α] → เรียก `p_one` ใหม่ด้วย B=5000 และ tag เดิม · rng เดิม → 1000 draw แรกคือ list เดิม · trade-off: จ่าย perm ซ้ำ 1000 แลกกับไม่แตะ `p_one` ที่ certify แล้ว
- **d-ACF post-freeze** (card :50 :127 :144): คำนวณใน `main_compute` เก็บใน record เป็น NON-OPERATIVE · d = rl − rs เฉลี่ยรายวัน · lag 1–40 · cutoff 0.1 · สูตร `ad1_card.mode_acf` (`ad1_card.py:216-232`) · ไม่ใช้เลือก b · ทำที่นี่เพราะ completion เขียนครั้งเดียว: ทำทีหลัง = แตะ real เพิ่มหลังเห็นผล
- phase-0 ที่ล้มด้วย `GateError` พิมพ์ชื่อ gate ลง stderr (มีเฉพาะชื่อไฟล์/pin ของ certify) · phase-1 พิมพ์เฉพาะชนิดตาม card :144
- **finite check** (เพิ่มจาก card :263 residual C): obs เป็น NaN จะได้ p = 1/(B+1) เงียบ → raise = (a) · input จริง finite ทั้งหมด (card :263) จึงไม่คาดว่ายิง

### A4 runner
- `MODE_KIND` ตารางเดียว (B/POST/MAIN) · main ไม่มี key · อยู่ใน run dir ที่ไม่มี pilot/cert_v2 · ต้องตามหลัง rg14 PASS
- `may_spawn` ใช้ `main_can_spawn` · `judge` ใช้ `main_accept` ผ่าน `judge_main` (หา record · ที่มาของแต่ละ start · B-part ของ run dir นั้น · `rules` จาก manifest ของ run dir ที่ถูกตัดสิน) · record อ่านไม่ได้/ขัดกัน = INVALID
- **ที่มาของ start:** หา `run_id` ใน run dir ที่ถูกตัดสินก่อน แล้วจึง sibling ชื่อเดิม → archive เปลี่ยนชื่อ run dir ได้เมื่อทุก start อยู่ใน run dir เดียว · **ถ้ามีหลาย run dir archive ต้องวางคู่กันด้วยชื่อ `run_<x>` เดิม** (ไม่งั้น DISCLOSE)
- **archive ของ record:** คัดลอก directory ของตัวตนทั้งก้อนเข้า archive พร้อม SHA256SUMS ที่คำนวณบน .19 ก่อนดึง · judge ซ้ำบน archive ด้วย `--main-record`
- `host19_accept.py`: exit 11 VOID · 12 DISCLOSE · `--main-record <dir>` สำหรับ archive
- deadline: `main_deadline()` = 3600 + (4 + (B_PERM+B_ESC)/(B0_CAL+1))·600 s = 42,000 s · อ่านค่าคงที่จาก `ad4_card.py` ด้วย AST (แยก `B_PERM`, `B_ESC` เป็นคนละบรรทัด)
- `write_json_atomic` เขียนจนครบทุก byte หรือ raise · `HOST_FILES` + `host19_main_state.py`
- ผลเปิดด้วย `Scripts/ad4_main_report.py` เท่านั้น: judge = PASS หรือ DISCLOSE ที่ระบุบันทึกของวิน · จัดรูปอย่างเดียว

### A5 test (บน .19 · หลัง commit code)
| test | เกณฑ์ผ่าน |
|---|---|
| `host19_main_enum.py` + `--mutation` | PASS · จับครบ (โมดูลไม่เปลี่ยน แต่ `host19_state.py` ที่ใช้คู่เปลี่ยน) |
| `host19_main_real.py` + `--mutation` | R1–R5 PASS · จับครบ 17 (test ต้องล้มด้วย exit 1 ไม่ใช่พัง) + ตัวควบคุมทุก shard |
| `host19_accept.py --selftest` + `--mutation` | PASS ทุกข้อ · 13 + M0 |
| `cert_plan.py --selftest` + `--mutation` · `host19_watch.py` selftest | เท่าเดิม |
| `ad4_main_fixture.py --probe` | PASS · รวม `main_check` ครบทุก gate และ `mode_main` ทั้งเส้น (compute ถูกแทน: ไม่มี S1 บน real) |
| `ad4_report_fixture.py` | PASS |
| judge ก่อน/หลังแก้ บน archive 6 ชุด (`host19_*`) | state + notes เท่ากันทุกชุด |
| `cert_report_v2` ซ้ำ (A1) | sha `ec9fcde2…` |
| run dir ของ commit A ผ่าน runner: `preflight` → `regress` → `main` | regress PASS บน closure ใหม่ · `main` ก่อน rg14 = gate 77 |
| `pin_ad4 --check` · `card_scan` · `ledger_check` | PASS |

- **`preflight_ref` ใหม่ใน commit A:** closure เปลี่ยนเพราะ `ad4_card.py` เปลี่ยน → code นิ่ง → `host19_preflight.py emit` (local · hash ของ input เท่านั้น) → commit ref คู่กับ code → manifest · ทำซ้ำทุกครั้งที่แก้ไฟล์ใน `CLOSURE_FILES` บน branch (ลืม = preflight rc 78)
- commit ก่อน test เพราะ hook ของ .19 รับเฉพาะ HOST_FILES ที่ commit แล้ว · commit A ลง branch `a4-commit-a` · test ไม่ผ่าน = แก้บน branch · ผ่านครบ + SE ตรวจผล → fast-forward เข้า main
- ไม่ครอบ: main ผ่าน runner จนจบ (ต้องมี `FROZEN_CERT` + rg14 ≈ 7 ชม.) → เกิดครั้งแรกใน run dir หลัง commit B

## 4. commit B — freeze-commit (วินสั่ง)
- **card §8** แทน "ยังไม่เขียน" (ข้อความเต็มใน §6) · **errata :156** (§6) · **errata :88 (ข)** (§6 · C6)
- แจ้งวินในรายงาน commit B (ข้อเท็จจริง ไม่ใช่คำถาม · P5): errata :156 ตัด "∧ point ไม่เกิน MDE floor" ออกจาก prediction ตามตัวอักษร แต่ไม่เปลี่ยนการตัดสิน เพราะ :157 และ N8 (:15) ตัด conjunct นี้ไว้แล้ว
- **`FROZEN_CERT`** [ฉบับ 5: `python Scripts/ad4_freeze.py --apply` · `--also <dir>` เมื่อมี comparators] (ค่าทุกตัวคัดจาก output ใน `report_d54e50e/` และ a1 · ไม่พิมพ์เอง): `null_of_main "c1full"` · `alpha_dec 0.05` · `q05 0.05` · `thr_rank 5` · `ks_units 400` · `collapse_rows 0` · `max_det_rank 7` (14.0% ที่ N=50) · `branch "ESTIMATION"` · `charge` = เลขถัดไปจาก LEDGER ที่ `ad4_freeze.py` อ่านเอง (`next_charge()`) · `closure_sha_cert` (header chunk) · `SPEC_SHA_CERT` · `chunks_all` = (ชื่อ, sha256) ของทุก chunk v2 **หลัง comparators จบ** (c1full 58 + c1restr + blk7 · card :144 · C2 · กรณี variant ไม่ครบ = §1 กติกาเมื่อ comparator ไม่ผ่าน) ~~ครบ 58~~ · `chunks_operative` = 39 รายการ · `probe3` = string 6 ทศนิยมของ 3 triple (script ดึงจาก a1 · P4) · ค่า float ที่ pin เทียบกับ output ด้วย `abs < 1e-9` (P9)
- `pin_ad4 --seal` → `SPEC_SHA` ใหม่ · `card_scan --require-pin` PASS · `cert_report_v2` ซ้ำ = baseline (i) `ec9fcde2…` และ (ii) ของ A1 (หลัง seal · [2026-12-23 Engineer] ทำบน .19 ในสำเนาของ repo จาก run dir ใหม่ ไม่ใช่ใน run dir เอง · เสร็จก่อน main ไม่จำเป็นต้องก่อน commit B) · regress fixture phase-0 บน pin จริง PASS (ไม่แตะ real)
- [ฉบับ 5] ลำดับ: แก้ card → `--apply` → `--seal` → [2026-12-23: สามขั้นนี้ + `card_scan --require-pin` + `ledger_check` = `Scripts/ad4_cert_out_v2/host19_a5/commit_b.py <repo> --also <archive>` คำสั่งเดียว · ซ้อมบน clone ชั่วคราวด้วย `--rehearse`] → สร้าง `preflight_ref` ใหม่ (closure/SPEC เปลี่ยน · `host19_preflight.py` emit) → commit · ก่อน `--apply`: รวม branch ล่าสุดของ main และเช็คเลข budget สูงสุดของทุก branch · `--also` = โฟลเดอร์ archive ของ report ครั้งที่ 2 ที่มี chunk ของ comparators และ `report_inputs.txt` · เงื่อนไขก่อน B: Rec-4b MATCH 3/3 ใต้ env ปัจจุบันของ .19 (gate 3-draw ของ main ใช้ env นั้น)
- LEDGER: เพิ่มแถว `- **budget:** **<N>/40 family v3** (charge ที่ freeze-commit ของ AD-4)` **หลัง** `--apply` (เพิ่มก่อน = เลขเกินไป 1) · วางเป็นรายการของ AD-4 เอง นอกบล็อก CLAIM ของ card อื่น และอยู่หลังแถว budget ล่าสุด (`next_charge()` บังคับเลขเรียงจากน้อยไปมาก) · แก้ `7/40` ใน LEDGER แถว adaptive และ `STATUS.md` ใน commit เดียวกัน (charge ณ freeze-commit · card :87 (3)) · FRONTIER · ยังไม่จอง CLAIM (CLAIM หลัง main · card :144) · Progress Log + STATUS · `ledger_check` PASS
- Progress Log :392 annotate marker venue ว่าตอบแล้วโดย CLAUDE.md §สนามรัน

## 5. หลัง B (วินสั่งแยก · นอกแผนนี้)
run dir ใหม่บน .19 → preflight → regress → rg14 (R-A ≈ 7.4 ชม. · Progress Log :430) → main (phase-0 → phase-1) → CLAIM → execution-review · scope-tag ของผลลบใน CLAIM = คัดจาก card :28 ตรงตัว ห้ามเขียนใหม่หลังเห็นเลข
- [2026-12-23] คำสั่งล่วงหน้าของวิน 2026-12-22 ครอบขั้นนี้แล้ว · แต่ละขั้นผ่าน Engineer และ claude-verify ก่อน
- **ด่านก่อน main (B1 · 2026-12-23):** `may_spawn` และ `judge` ใช้ `host19_state.b_part` ตัวเดียวกัน → main เริ่มได้เมื่อ preflight OK ∧ regress OK ∧ ไม่มี REGRESS_FAIL ∧ attempt สุดท้ายของ B = rg14 PASS · **main ครั้งแรกของ run dir:** `host19_accept.py <run_dir> && host19_run.py <run_dir> main` · เก็บ output ของ accept (ต้อง exit 0 และ `STATE = PASS` · ไม่ได้ = ห้ามเริ่ม main ใช้ run dir ใหม่) · **รันซ้ำใน run dir เดิม:** ไม่ใช้ accept เต็ม (มี attempt ของ main แล้วจึงไม่ใช่ PASS) · ต้องได้ `judge(..., b_only=True)` = PASS แล้วสั่ง `host19_run.py <run_dir> main` · runner ตัดสินเองว่ารันซ้ำได้ไหม · ก่อนรันซ้ำบันทึกเหตุใน Progress Log · เกิน deadline = หาเหตุก่อน แล้วใช้ run dir ใหม่ที่ผ่าน B ครบ · ห้ามลบหรือย้าย `main_record` · เหตุ: `b_part` ครอบเฉพาะลำดับของ attempt ส่วนบรรทัดสดของ rg14, checkpoint และเวลา receipt มีเฉพาะใน `judge`
- **การเขียนผล main (เขียน 2026-12-23 ก่อนแตะข้อมูลจริง):**
  1. p ≥ α*_dec → "ไม่พบ · กำลังตรวจจับต่ำ (ช่องที่แข็งสุดตอน certify พบ 7/50 · ขอบบน 26.2%)" + scope จาก card :28 ตรงตัว · KILL = ปิด card นี้ ไม่ใช่ปิดสมมติฐาน · FRONTIER = "ไม่พบ · ยังไม่ปิด"
  2. p < α*_dec → "SIGNAL-CANDIDATE ระดับ card" + ผลเทียบ BH ของโครงการ (family 40 ใบ) + "ยังไม่ใช่กำไร" + ต้องวัดใหม่ใต้ตาราง refit ที่ใช้จริงได้ (card :28) · ขนาดที่พบน่าจะสูงเกินจริงเพราะกำลังต่ำ
  3. VOID → ไม่มี CLAIM ของผล · charge 17/40 คงอยู่ · บันทึกเหตุใน LEDGER
  4. DISCLOSE → ไม่เปิดผลจนวินตัดสิน · CLAIM ต้องระบุเหตุ
  5. caveat ของ card :87 ไม่ทำงาน: rejection@redundant 8/200 (CI 2.0–7.7%) กับ FPR 23/400 (CI 3.9–8.5%) ทับกัน
  6. ไม่มีตัวเลขรายเดือน (card §8)
  7. p < α*_dec แต่ S1 ≤ 0 → "ต่างจาก null แต่ refit รายไตรมาสไม่ดีกว่ารายปีเป็นเงิน" · ไม่ใช้คำว่า SIGNAL-CANDIDATE เดี่ยวๆ · อ่าน S1 เทียบค่าเฉลี่ยของ null (G1)
  8. `rg12_collapse` > 0 → ใส่ข้อความ slot ของ card :144 นำหน้าผล · รหัส 1 และ 2 = "test ไม่มี resolution บนข้อมูลจริง" แทน "ไม่พบ" · รหัส 3 = verdict ตาม p พร้อม caveat ว่าไม่มีกำลัง
  9. accept = INVALID → ไม่เปิดผล · ทำตามเงื่อนไขรันซ้ำ · ถ้ารันซ้ำใน run dir เดิมไม่ได้ = รายงานวิน
  10. `p_Q4only`, `p_gt`, ค่ารายปีและรายไตรมาส = descriptive ห้ามใช้อ้างแทน p หลัก · ห้ามเทียบ S1 กับ `q95_eo`

## 6. ข้อความ card ที่จะเขียนใน commit B (ร่าง)
**§8 (แทนบรรทัด :155 "## 8. PREDICTION — ยังไม่เขียน" และ :156):**
```
## 8. PREDICTION (ร่าง 2026-12-22 · มีผล ณ freeze-commit · หลัง certify v2 · ก่อน main · N11 G2)
- operative (= §0 N4) · claim เดียว one-sided-aware [CLAIM-0020 §8]: ทิศที่ประกาศ = recency-content ≤ 0 → คาด p ≥ α*_dec = 0.0500 (FROZEN_CERT)
- branch = ESTIMATION (rule R6 · `cert_report_v2` ใน `Scripts/ad4_cert_out_v2/report_d54e50e/`) · charge +1 ⇒ <N>/40 ณ freeze-commit (N = `FROZEN_CERT["charge"]`)
- readout (ไม่ใช่ conjunct · scoring note [R4-J]): S1 point per-refitted-trade · run-time null mean · point−null · `q95_eo` ไม่เทียบกับ obs ที่ main (N8 :15) · **ไม่ทำที่ main (ตัดก่อนแตะข้อมูลจริง):** monthly cadence ที่ :127 = refit รายเดือน · certify ครอบเฉพาะรายไตรมาส จึงไม่มี null ที่ calibrate ไว้ให้เทียบ · "monthly" ที่ :70 ก็ไม่ทำ ไม่ว่าอ่านเป็น refit รายเดือนหรือแบ่งผลรายเดือน · ทั้งสองเป็น descriptive ไม่เข้าการตัดสิน · CLAIM ต้องระบุว่าไม่มีตัวเลขรายเดือน
- R6 ไม่ใช่ power ของ instrument (:131 (vi)) · volume descriptive ไม่ผูกทิศ
```
**errata :156** — ข้อความเดิมคงไว้แบบขีดฆ่า + ชี้แหล่ง:
```
~~เขียนหลัง design freeze + certify · … คาด p ≥ α*_dec ∧ point ไม่เกิน MDE floor …~~ [errata 2026-12-22: "∧ point ไม่เกิน MDE floor" ขัด N8 (:15) และ scoring note [R4-J] ที่ให้ point/MDE เป็น readout ไม่ใช่ conjunct · ใช้ §8 ข้างบนแทนบรรทัดนี้]
```
**errata เลข budget** — บรรทัดเดียวใต้ §8 (`:11` `:142` `:144` `:153` คงข้อความเดิม):
```
[errata ณ freeze: "7/40" ที่ N4 (:11) :142 :144 :153 = เลขที่จองไว้เดิม · หน่วยที่ 7 ถูกใช้โดย DE-1 [CLAIM-0024] · หน่วยจริงของ AD-4 = <N>/40 · ยังเป็น +1 เท่าเดิม]
```
**errata :88 (ข) (C6)** — ต่อท้ายข้อความเดิม (ไม่ลบ):
```
[errata 2026-12-22: ผู้ตัดสินของ (ข) = Claude (เรื่องเทคนิค · คำสั่งวิน 2026-12-22 "เรื่องเทคนิคคอล industry standards/Best Practice/Enterprise Grade ไม่ควรถาม user claude ควรจะคิดวิเคราะห์แยกแยะและตัดสินใช้" · คำสั่งปัจจุบันของวิน > doc · CLAUDE.md §Authority Order) · ตัดสินรัน comparators เก็บ descriptive ก่อน freeze · ไม่กระทบ validity ตามข้อความเดิม]
```

## 7. residual ที่ประกาศ (ไม่ทำในแผนนี้)
- 3-draw reproduce บนเครื่องเดียว (.19) · ไม่ครอบข้ามเครื่อง
- E1 ตัวขับ report ไม่ส่ง rc ของ aux · ราก `.gitattributes eol=lf` ระดับ repo
- ~~เวลาของ main ยังไม่มีค่าวัด จนกว่า A5 วัด `t_perm`~~ [แก้ 2] เวลาของ main ไม่มีค่าวัดตรง · deadline อนุมานจากต้นทุนต่อ perm ของ pilot (A4) · ค่าจริงรู้เมื่อ main รัน
- กรณี fallback (§1): pairing ของ shared worlds ข้าม env พิสูจน์ได้เฉพาะ 3 draw ที่ตรวจ · ความเท่ากันทุกบิตข้าม libm ไม่เคยพิสูจน์ (supervisor :225)
- อัตรา s/draw ของ c1restr/blk7 ยังไม่ได้วัด (วัดที่ chunk แรก §1)
- [แก้ 3] CUT จาก deadline (ไม่มี record) นับเป็น infra 1 ครั้งตาม card :144 → deadline ที่ต่ำเกินใช้โควตา 1 ใน 4 (N4)
- [แก้ 3] record ของตัวตนอยู่นอก repo copy และนอก `run_<x>/` → ~~ต้องมีกติกา archive แยก (กำหนดใน commit A)~~ [แก้ 4: K4 · กติกาอยู่ที่ A3 exit code (record ของตัวตน)] [ฉบับ 5: อยู่ที่ A4]
