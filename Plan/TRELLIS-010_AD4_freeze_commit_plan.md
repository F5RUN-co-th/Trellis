# TRELLIS-010 · AD-4 freeze-commit plan (ฉบับรวม · 2026-12-22)

> decision-state ของแผน · ผลวิจัยอยู่ที่ LEDGER · กฎของ card อยู่ที่ `Plan/TRELLIS-010_card_AD4_fine_cadence.md` (ที่นี่เป็น pointer)
> ที่มา: ร่างของ Claude → Engineer review (F1–F11 · PASS-with-changes) → Claude Verify → ส่งกลับ S1/S2 → Engineer (S1-1 · S2-1..3 · PASS-with-changes) → Claude Verify รับทุกข้อ
> ฉบับแก้ 2 (2026-12-22): Engineer review ฉบับรวม (P1–P9) + ส่วน comparators (C1–C7) = PASS-with-changes → Claude Verify รับทุกข้อ (P2 · C4 รับแบบปรับ → ส่งกลับ → Engineer Q1–Q6 PASS → Claude Verify PASS) → แก้ตามนี้ · ส่วนที่เปลี่ยน = §1 · A1 · A2 · A3 ข้อ 5–6 · phase-1 · A4 · A5 · §4 · §6 · §7
> ฉบับแก้ 3 (2026-12-22): Engineer review ฉบับแก้ 2 (F1–F6 · PASS-with-changes) → Claude Verify ส่งกลับ (จุดแก้ที่ขาด `:390` · `host19_run.py:424` + MODE_KIND) → Engineer V1–V3 → Claude Verify ส่งกลับ G1 (class ของ main ที่ rc ≠ 0) → Engineer M1–M7 → Claude Verify ยก M7 เป็น B → Engineer N1–N6 → Claude Verify รับทุกข้อ · ส่วนที่เปลี่ยน = §1 (F2 · F3) · A3 ข้อ 1 + ข้อ 9 ใหม่ + exit code · A4 · A5 test เบา + selftest · §7
> ฉบับแก้ 4 (2026-12-22): Engineer ตรวจข้อความฉบับแก้ 3 (K1–K6 · PASS-with-changes) → Claude Verify รับทุกข้อ (K4 รับแบบปรับ: กติกา archive ย้ายเข้า A3) · ส่วนที่เปลี่ยน = :6 · §1 F2 (K6) · A3 หัว phase-0 (K2) · ข้อ 9 (K1) · exit code (K4) · A4 may_spawn/judge (K1) · accept (K3) · A5 selftest (K1) · §7 (K4)

## 0. ข้อเท็จจริงที่แผนนี้ตั้งอยู่ (frozen · ไม่ตัดสินใหม่)
- branch R6 = **ESTIMATION** · null ของ main = c1full · α*_dec 0.0500 · thr 5 · ผลอยู่ที่ `Scripts/ad4_cert_out_v2/report_d54e50e/` (commit `44bcbe0` · `d3e0b3e`)
- branch rule-determined ไม่มี human-choice (card :77) · วินสั่ง freeze = ยอมรับ charge +1 ⇒ 7/40 (card :78 · :142)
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
- **เกณฑ์อ่าน `cert_report_v2` ครั้งที่ 2 (C7):** commit ลงทะเบียนก่อนรัน (แบบ `ef73530`): (ก) บรรทัดของ c1full ใน OPERATIVE block (eligibility c1full · null ของ main · α*_dec · R6) ต้องเท่ากับ output `ec9fcde2…` ทุกตัวอักษร ไม่เท่า = หยุด รายงานวิน (N5 ลำดับ c1full eligible → ไม่เลื่อน `ad4_card.py:683`) (ข) eligibility ของ c1restr/blk7 = descriptive ไม่ใช่ branch (ค) epoch table = 1 epoch `9ed0224ca8…` · ระหว่างรัน chunk/log ของ comparators มี p ราย draw (`ad4_card.py:567`) → ใช้ข้อห้ามแสดงเนื้อหาแบบ A1-7′ จนกว่า report ครั้งที่ 2 รัน · [แก้ 3: F3] archive ของ report ครั้งที่ 2 เก็บ `report_inputs` (ชื่อ chunk · run dir ต้นทาง · sha256) · baseline (ii) ของ A1 รันจากรายการนี้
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
  - `report_inputs` ของ `cert_report_v2` ครั้งที่ 2 = c1full 58 chunk + เฉพาะ variant ที่ครบ · `chunks_all` = sha256 ของ chunk v2 **ทุกไฟล์ที่มีอยู่** (card :144) รวมของ variant ที่ไม่ครบ พร้อมป้าย variant ที่ไม่ครบหรือ FAIL-loud · รายงานประกาศชื่อ เหตุ และจำนวน draw ที่ OK
  - กรณีอื่นทั้งหมด (exception อื่น · RG12 ใน world ที่ card ไม่ raise · deadline-wall · ไฟล์ไม่มีผู้ยืนยัน) = หยุด รายงานวิน ไม่มีการรันใหม่จนกว่าวินตัดสิน
- **driver (A-2 F2):** `c_comp_d54e50e.sh` · variant บังคับระบุ · ลำดับ `phase1 c1restr` → `phase1 blk7` → ประกาศ cost ที่วัดได้ → `all c1restr` → `all blk7` → `final` (check ครบ 3 variant) · เฝ้าโดย Claude ทุก 2 ชม. (CronCreate ของ session · ความถี่เดียวกับ A1-9) ด้วย status check อ่านอย่างเดียว: บรรทัด `===` ท้าย output + mtime + exit ของ `next … --variant <variant ที่รัน>` · session ปิด = ไม่มีผู้เฝ้า (driver รันต่อเอง) · ไม่ใช้ `host19_watch.py` (ผูกกับ A-1)
- หลังรันจบ: accept ทั้ง run dir (judge ครอบทุก post key) · archive a1 เดิมไม่แก้ (header `host19_d54e50e_a1/SHA256SUMS:2` เขียนกรณีนี้ไว้แล้ว)
- archive เต็ม `host19_d54e50e/` = ทำหลัง comparators จบ (ชุด chunk ครบในครั้งเดียว) · ไฟล์ชั่วคราวบน .19 (`report_in.tar` CRLF · `list_*.txt` · tar ของ output) = ลบพร้อมขั้นนี้ ใต้ `/home/dev-ai/trellis-test/` เท่านั้น

## 2. โครงสร้าง: 2 commit (F10)
- **commit A (ขั้น 4a · code + test)** — `FROZEN_CERT` ยังว่าง → `mode_main` ยังปฏิเสธรัน
- **commit B (freeze-commit · วินสั่ง)** — §8 + errata card · pin `FROZEN_CERT` · seal · LEDGER 7/40
- งาน .19 ที่ผูก closure (run dir ใหม่ → preflight → regress → rg14 → main) ทำ**หลัง B ครั้งเดียว** · main = วินสั่งแยก (นอกแผนนี้)

## 3. commit A — ขั้น 4a
### A1 SPEC lineage (G2 · card :18)
- เพิ่ม `SPEC_SHA_CERT = "98f2e73b2202f77d29c102e27103afa57cca9ff39fd837fb11ce0ebddaf82bbb"` (= `SPEC_SHA` ปัจจุบัน `ad4_card.py:1106` = `card_sha_runtime` ใน header ของ chunk)
- `cert_report_v2` (`ad4_card.py:661`) เทียบ `card_sha_runtime` กับ `SPEC_SHA_CERT` · pooling invariant (`:654` ฟิลด์ `SPEC_SHA`) เทียบกับ `SPEC_SHA_CERT`
- `pin_ad4.py --seal/--check` · `card_scan (J)` · `mode_main` เทียบ `SPEC_SHA` · `--seal` เขียน `SPEC_SHA` เท่านั้น ไม่แตะ `SPEC_SHA_CERT`
- regression test ของ A1 (C2 · baseline 2 ชุด): รัน `cert_report_v2` ซ้ำบน .19 ในสำเนาแบบ `report_d54e50e` (child_env เดิม · v1 oracle LF) (i) สำเนาที่มีเฉพาะ c1full 58 chunk → sha `ec9fcde2…` เท่าเดิม (ii) ชุดเต็มหลัง comparators → sha ของ output ครั้งที่ 2 ที่ archive แล้ว (F9: mode นี้ไม่พิมพ์ closure/SPEC ปัจจุบัน `ad4_card.py:1117-1118`)

### A2 สำเนา chunk สำหรับ main (S1-1 · S1-3)
- วางสำเนาไบต์เดียวกันของ **39 chunk ที่ OPERATIVE อ่าน** (h0cal 9 · h0val 9 · flip c0–c6 21 · `ad4_card.py:669-708`) ที่ `Research/ad4_frozen_cert/c1full/<ชื่อเดิม>.csv` · `.gitattributes` `Research/ad4_frozen_cert/** -text -diff` เพิ่ม**ก่อน** `git add` (P7) · เกณฑ์ผ่าน `git ls-files --eol` = `i/lf w/lf attr/-text` 39/39
- ห้ามวางใต้ `Scripts/ad4_cert_out_v2/` (gate `host19_preflight.py:247` · `host19_run.py:327`)
- ตรวจตอน commit: `git hash-object` ของทุกสำเนา == blob ของไฟล์ชื่อเดียวกันใน `host19_d54e50e_a1/repo/Scripts/ad4_cert_out_v2/c1full/` (git เก็บ blob เดียว ไม่เพิ่มขนาด repo)
- `host19_preflight.py input_set()` เพิ่ม 39 path นี้ → manifest พาไปเป็น git blob ที่ตรวจ sha ทุกไฟล์ (กลไกเดิม `mode_manifest :87-104`)

### A3 `mode_main` (card :144 ขั้น 4a · :262-267 residual)
**phase-0 (~~ก่อนแตะ real P&L~~ [แก้ 4: K2] ก่อน persist marker `real_observed` · load real ใน memory ได้ ไม่ emit · ห้าม fit/S1/statistic · card :144 · fail = tool-error ไม่ charge · Progress Log :385)**
1. `FROZEN_CERT` ว่าง → ~~SystemExit เดิม~~ [แก้ 3: N6] ข้อความเดิม (`ad4_card.py:1100`) ลง stderr แล้ว `SystemExit(70)` (card :144 จัดเป็น phase-0) · `:1138` unknown mode คง rc 1
2. `annual_fn_ast_check()` · `rg9_check()` · `require_receipt()` (closure + SPEC ปัจจุบัน)
3. `SPEC_SHA` == sha256(LF card) ปัจจุบัน
4. อ่าน chunk จาก `Research/ad4_frozen_cert/c1full/` ตาม `FROZEN_CERT["chunks_operative"]` เท่านั้น (ไม่ใช้ `read_chunks` ทั้ง dir · F4) → sha ราย chunk == pin · header: `closure_sha` == `FROZEN_CERT["closure_sha_cert"]` · `card_sha_runtime` == `SPEC_SHA_CERT` (F8: ไม่เทียบ closure ปัจจุบัน)
5. re-derive ด้วยฟังก์ชันร่วมกับ `cert_report_v2` (refactor ไม่ duplicate · Rule 3): eligibility (ks_units · collapse rows) · α*_dec · thr · max detection · branch → == pin ทุกค่า (F11) · ค่า float เทียบ `abs(x − pin) < 1e-9` (P9 · แบบ `ad2_card.py:281,283`) · int/string เทียบเท่ากันตรง
6. 3-draw code-drift probe **in-memory** (S2-2): `make_world` + `p_one` บน triple ของ card :114 → format `f"{x:.6f}"` เทียบ string ทุก field ตัวเลขของแถว (กฎ 6 ทศนิยม card :91) = gate · sha ของแถวที่ได้ = ข้อมูลเสริม ไม่ใช่ gate · ห้ามเรียก `cert_chunk` (`ad4_card.py:577` เขียนไฟล์) · ค่าคาดหวังของทั้ง 3 triple = `FROZEN_CERT["probe3"]` ที่ **script ดึงจากแถว k=0 ของ chunk ใน a1 ตอนทำ commit B** (P4 · แหล่งเดียวทั้ง 3 triple · ไม่พิมพ์เอง)
7. ทุก check ใช้ `raise` ไม่ใช้ `assert` (ถูกตัดใต้ `python -O` · card :263 · F7(ก))
8. pin threads=1 + บันทึกใน marker (F7 เดิม · `ad4_card.py:16`)
9. [แก้ 3: M5] ท้าย phase-0 ก่อน persist marker: คำนวณตัวตน (closure_sha · SPEC_SHA · data hash · tag) แล้วอ่านประวัติจาก record (ที่เก็บตาม "exit code" ข้างล่าง) · มี completion หรือ (a) แล้ว → rc 70 · [แก้ 4: K1] ประวัติมี infra ≥ 4 (นับ attempt ที่มี marker แต่ไม่มี record) → เขียน crash record (a) แล้วออก rc 72 โดยไม่ persist marker ใหม่ (charge นับแล้วตาม R3)

**phase-1 (real · เริ่มเมื่อ persist marker `real_observed`)**
- S1 point per-refitted-trade (Q2–Q4) บน real 2016–2020 · run-time null mean · point−null · p ด้วย B_PERM=1000 rank rule + escalation B_ESC=5000 ตามตรรกะ `ad2_card.py:119-136` (ไม่รวม print ระหว่างรัน · buffer emit) · escalation **ต่อ list เดิม** จนครบ B_ESC (`ad2_card.py:131-136` ตั้ง `B = B_ESC` ใน loop เดิม) → จำนวน perm สูงสุด = B_ESC (Q2)
- E-12 ตามที่ card :144 ลงทะเบียน: (a) exception นอกชุด infra {MemoryError, KeyboardInterrupt, OSError} หลัง marker = (a) · (b) verdict = p_ge + slot ตามรหัส · completion record ด้วย `os.replace` · data hash = X_sha + dayix_sha + sha256 rl/rs/pL/pS ครบ dtype/ลำดับ · in-run identity check · obs ผ่าน `p_one` · `world="main"` · infra rerun ≤ 3 · charge 1 ครั้งต่อตัวตน test (R3) · KeyboardInterrupt นอก stop rule (Progress Log :387)
- handler `BaseException` ไม่ re-raise · emit เฉพาะชนิด + phase + exit code (F5) · F6 Ctrl-C/ความยาว run · F8-i/iii · G6 · G7 argv/warnoptions ใน banner/marker (Progress Log :391)
- F11 ของ card: ห้ามสร้าง real cache ก่อน freeze (card :138 · :145)

**exit code ของ mode_main (ใช้กับ runner A4)**
- ~~0 = completion … · 70 = phase-0 fail · อื่น = ตามที่ E-12 กำหนด (phase-1)~~ [แก้ 3: G1 · M1–M5 · handler ไม่พิมพ์ traceback → `last_exc` (`host19_state.py:270-277`) คืน None → infra ตก INVALID ที่ `:363` · (b) = ESTIMATION ไม่โมฆะ (card :144) · stop rule + ≤ 3 ต้องรู้ประวัติของตัวตน]
- **ผู้ตัดสินเดียว = `mode_main`** · record ของตัวตน (marker `real_observed` · บันทึก attempt · crash record · completion record) อยู่ใต้ `/home/dev-ai/trellis-test/` นอก `run_<x>/` ชื่อตาม hash ของตัวตน (closure_sha · SPEC_SHA · data hash · tag · card :144) → run dir ใหม่เห็นประวัติเดิม (M5) · [แก้ 4: K4] ตอน accept ของ main คัดลอก record ของตัวตนเข้า archive ของ run dir นั้น พร้อม SHA256SUMS ที่คำนวณบน .19 ก่อน pull
- phase-1 บันทึก attempt ทุกครั้งด้วย `os.replace` · เมื่อมี exception: ชนิด = ราก `__context__` · (a) เมื่อ นอกชุด infra {MemoryError, KeyboardInterrupt, OSError} ∨ ชนิด + phase ซ้ำกับครั้งก่อนของตัวตน (ยกเว้น KeyboardInterrupt) ∨ infra ครั้งที่ 4 ขึ้นไป · นอกนั้น = infra · เขียน crash record ที่ระบุคำตัดสิน · attempt ที่ถูก kill (marker แต่ไม่มี completion/crash record) นับเป็น infra ตาม card
- **rc:** 0 = completion record + บรรทัด completion (รวม (b) ที่จบพร้อม verdict + slot) · 70 = phase-0 (ไม่มี marker ใหม่ · ไม่ charge) · 71 = infra · 72 = (a) · ไม่ชนกับ gate 75/76/77 และ `CUT_RC` (`host19_state.py:52`) (M6 · N5)

### A4 runner (F2 · S2-3 · แก้ 2: P1 · P3 · Q2)
- ~~`POST_MODES` += `"main"` · `MAIN_KEY = "c1full/main/-/0/1"`~~ [แก้ 2: P1 · `check_key` ตรวจ world ∈ WORLDS (`host19_state.py:139` · `ad4_card.py:44` ไม่มี main) · `classify_attempt` ให้ POST ได้ OK เฉพาะเมื่อ `chunk_attested` (`host19_state.py:361` · `:280-291` ต้องมีไฟล์ chunk) → main ได้ INVALID ทุกครั้ง]
- **main = mode ประเภทที่ 3** (ไม่อยู่ใน POST_MODES · ไม่มี key) · `CMDS["main"] = ["Scripts/ad4_card.py", "main"]`
- [แก้ 3: F1 · V1–V3 · `host19_state.py:312` `b_cut` = mode ∉ POST_MODES → main ถูกนับเป็น B → judge `:455` INVALID · `:332-333` main ผ่าน may_spawn โดยไม่ตรวจ rg14 · `:390` CUT เฉพาะ post · `host19_run.py:424-425` `DEADLINE[main]` KeyError]
- **`MODE_KIND`** ตารางเดียวใน `host19_state.py`: preflight/regress/rg14 = B · pilot/cert_v2 = POST · main = MAIN · lookup ผ่าน `mode_kind(m)` เท่านั้น (`t-*` → "T" · ไม่รู้จัก → `ToolError` · ห้าม `.get(m, "B")`) · `POST_MODES`/`B_MODES` คำนวณจากตารางโดยคงลำดับเดิม (`:241` ข้อความ · `cert_plan.py:123`) · ทุกจุดเลือกทางตาม kind:
  - `b_cut` (`:312`) นับเฉพาะ B
  - `may_spawn` (`:332`): B ปฏิเสธเมื่อมี POST หรือ MAIN แล้ว · MAIN ต้องมี `atts[b_cut]` = rg14 PASS ∧ ไม่มี POST ใน run dir ∧ (main attempt < 4 ∨ [แก้ 4: K1] = 4 และทั้ง 4 ∈ {INFRA, CUT ที่ cause ∉ deadline}) ∧ ยังไม่มี OK/TERMINAL ∧ attempt ก่อนหน้าไม่ใช่ CUT ที่ cause ∈ {deadline-wall, deadline-stall} (N1/N2 · ปฏิเสธแล้วรายงานวินพร้อมทางต่อ: wall = แก้ deadline → commit ใหม่ → run dir ใหม่ ตัวตนเดิมเพราะ `host19_*` ไม่อยู่ใน `CLOSURE_FILES` `ad4_card.py:51` · stall = วินตรวจเครื่อง → run dir ใหม่ที่ commit เดิม) · CUT จาก signal/leaf-missing/spawn-fail รันซ้ำได้ · POST ปฏิเสธเมื่อมี MAIN แล้ว
  - `classify_attempt` (`:361` · `:390`): MAIN rc 0 ∧ บรรทัด completion → OK · 71 → INFRA · 72 → TERMINAL · ไม่มี end/128+signal/reboot → CUT (เหมือน POST `:393-394` · `:400` · `:403`) · 137 ที่มี oom → INFRA (`:356`) · 70 และรหัสอื่น → INVALID
  - judge (`:445-455`): ช่วงหลังจุดตัด = POST (กติกาเดิม) หรือ MAIN (attempt สุดท้าย ∈ {OK, TERMINAL} ∧ ตัวก่อนหน้า ∈ {INFRA, CUT} ∧ ~~≤ 4~~ [แก้ 4: K1] ≤ 5 (attempt ที่ 5 มีไว้ให้ `mode_main` ออก 72 ใน phase-0 เท่านั้น) · เพดาน 1 + 3 ตาม card เป็นกันชน ผู้นับจริงคือ `mode_main`) · มีทั้ง POST และ MAIN = INVALID
  - deadline: `main_deadline()` แยกจาก `post_deadline(key)` (`:150-153`) · เรียกที่ `host19_run.py:424-425` ตาม kind
  - `host19_run.py:334-337` gate receipt ครอบ MAIN ด้วย · `host19_run.py:70` · `host19_state.py:176`/`:241` · `cert_plan.py:123` · `pilot_ok` ไม่ต้องแก้ (main ไม่มี key/args/chunk) · comment `host19_state.py:22` · `host19_accept.py:297` · `host19_run.py:29` · `:50` ปรับถ้อยคำตาม kind
- ~~`may_spawn("main")`: … ≤ 3 attempt ต่อ run dir …~~ [แก้ 3: M4 · card "infra rerun ≤ 3 … เกินนั้น = (a)" = 1 + 3 = 4] · ~~class `PRE` · rc=70 ไม่นับ~~ [แก้ 2: P3 · charge ผูกกับ marker บนดิสก์ (R3 card :264)]
- **accept ของ main (P8 · แก้ 3):** judge ของ runner + เทียบ class กับ record บนดิสก์: OK ↔ completion · TERMINAL ↔ crash record (a) · INFRA ↔ crash record infra หรือไม่มี record · [แก้ 4: K3] CUT ↔ ไม่มี crash/completion record ของ attempt นั้น · ไม่ตรง = INVALID → รายงานวิน (record เป็นตัวที่มีอำนาจ) + execution-review ตาม card :144
- **deadline ของ main (P2 ฉบับปรับ · Q1–Q3):** wall = `POST_WALL_BASE + 3·POST_WALL_PER_DRAW + B_ESC·(197.0/(B0_CAL+1))·3.05` · ที่มา: `host19_state.py:47` (197.0 s/draw ที่ pilot วัดบน .19 · margin 3.05×) · หนึ่ง draw ของ certify = obs + B0_CAL 99 perm (`ad4_card.py:34`) ผ่าน `p_one` → `s1_quart` เส้นเดียวกับ main (`:328` · `:334-335`) · ต้นทุนต่อ perm ไม่ขึ้นกับ label เพราะ `fit_signedR` วนคงที่ 2000 รอบ (`direction_predictor.py:112,120`) · 197 s รวมการสร้าง world + obs → ค่าต่อ perm เอนสูง (ปลอดภัย) · B_ESC = จำนวน perm สูงสุด (Q2) · คำนวณใน `host19_state.py` จากค่าคงที่ที่มีอยู่ ไม่มีตัวเลขพิมพ์ใหม่ · ~~วัด `t_perm` ใน A5~~ [แก้ 2: ไม่ต้องรัน workload วัด]
- เปลี่ยน HOST_FILES → `host19_run.py --selftest` + smoke ตาม spec §11 · host_sha ใหม่ = run dir ใหม่ (R15-6) ซึ่งเกิดหลัง B อยู่แล้ว

### A5 errata code + test
- errata: docstring `ad4_card.py:10` schema 41/42/44 · `:199` "sd=0" (Progress Log :390)
- ~~test บน .19 (ไม่ผ่าน runner …)~~ [แก้ 2: P2 · CLAUDE.md:148 "workload (preflight · regress · RG14 · pilot · certify) รันผ่าน `Scripts/host19_run.py` เท่านั้น"]
- **workload ผ่าน runner** ใน run dir ของ commit A (หลัง comparators จบ · lock): `preflight` → `regress` (RG1–RG13 · RG15 · RG14 SKIPPED) PASS บน closure ของ A · run dir นี้ใช้ test เท่านั้น (main รันใน run dir หลัง B · §5)
- **test เบา** (selftest · fixture · probe ที่ B เล็ก) [แก้ 3: F4 · รันบน .19 หลัง comparators จบเท่านั้น · กันโหลดปนกับ s/draw ที่ `cert_plan.py:184` ใช้กำหนดขนาด chunk] รันตรงด้วย `nice -n 19 python/bin/python3.11 -I -B` ใต้ `/home/dev-ai/trellis-test/` นอก `run_<x>/` · ไม่มี real P&L:
  - fixture ที่ inject `FROZEN_CERT` ชั่วคราว: phase-0 ข้อ 1–8 PASS บน pin ที่ถูก · mutation ต่อข้อ (sha chunk ผิด · α* ผิด · thr ผิด · branch ผิด · probe string ผิด 1 หลัก · SPEC ผิด) → rc=70 ทุกตัว
  - phase-1 ตรรกะบน synthetic world (`world` ≠ main) ที่ B เล็ก (เช่น B_PERM 20 · escalation ถึง 40): E-12 รหัส · BaseException handler · completion record + บรรทัด completion · ไม่ print ระหว่างรัน · escalation ต่อ list เดิม
  - fault-injection: E16 · E17 · F4 NaN → รหัส 3 · F5 sd-ratio nan (card :263-264)
  - A1 regression: `cert_report_v2` ซ้ำ ทั้ง baseline (i) และ (ii) ของ A1
  - runner: `host19_run.py --selftest` + `host19_state` selftest ครอบ mode main (ไม่มี key · OK จากบรรทัด completion · หลัง rg14 PASS · deadline สูตร A4) ~~≤ 3 attempt~~ [แก้ 3] + judge ของ cert_v2/pilot เดิมไม่เปลี่ยน (regression)
  - [แก้ 3] `MODE_KIND`: `set(CMDS) == set(MODE_KIND)` (ไม่รวม `t-*`) · `set(DEADLINE)` = mode ที่ kind B · ทุก MAIN มี `main_deadline` · mode ไม่รู้จัก → `ToolError`
  - [แก้ 3] judge/may_spawn: main OK หลัง rg14 PASS → judge ผ่าน · main ก่อน rg14 → ปฏิเสธ · preflight หลัง main → ปฏิเสธ · POST + MAIN ใน run dir เดียว → INVALID · rc 71 → INFRA → รันซ้ำได้ · rc 72 → TERMINAL → ปฏิเสธ · rc 0 + collapse (b) → OK · ~~attempt ที่ 5 → ปฏิเสธ~~ [แก้ 4: K1] attempt 4 = SIGKILL → attempt 5 อนุญาต → `mode_main` ออก 72 ใน phase-0 → TERMINAL → judge ผ่าน · attempt ที่ 6 → ปฏิเสธ · CUT deadline-wall → ปฏิเสธ · CUT deadline-stall → ปฏิเสธ · CUT signal → อนุญาต · record ไม่ตรงกับ rc → INVALID · rc 70 และ 120 → INVALID
  - [แก้ 3] `mode_main` (fixture · record ใน `/tmp/trlrev.*`): OSError ซ้ำชนิด + phase เดิม → 72 · KeyboardInterrupt ซ้ำ → 71 · infra ครั้งที่ 4 → 72 · run dir ใหม่ที่มี record เดิม 3 infra → infra ครั้งถัดไป = 72 · FROZEN_CERT ว่าง → rc 70 · มี completion แล้ว → rc 70 · [แก้ 4: K1] record มี 3 infra + 1 marker ไม่มี record → rc 72 ใน phase-0
  - [แก้ 3] regression ของ judge บน archive (MODE_KIND เปลี่ยน predicate ทุก judge): `host19_d54e50e_a1` · `host19_d54e50e_ra` · `host19_958974d` · `host19_c81b4cf` · `host19_smoke` · `host19_smoke_r15` → verdict ก่อน = หลังแก้ทุกชุด
  - `cert_plan.py` selftest + mutation (C1 · ทำก่อน comparators ใน §1 ไม่ใช่ใน A)
- `pin_ad4 --check` · `card_scan` · `ledger_check` PASS

## 4. commit B — freeze-commit (วินสั่ง)
- **card §8** แทน "ยังไม่เขียน" (ข้อความเต็มใน §6) · **errata :156** (§6) · **errata :88 (ข)** (§6 · C6)
- แจ้งวินในรายงาน commit B (ข้อเท็จจริง ไม่ใช่คำถาม · P5): errata :156 ตัด "∧ point ไม่เกิน MDE floor" ออกจาก prediction ตามตัวอักษร แต่ไม่เปลี่ยนการตัดสิน เพราะ :157 และ N8 (:15) ตัด conjunct นี้ไว้แล้ว
- **`FROZEN_CERT`** (ค่าทุกตัวคัดจาก output ใน `report_d54e50e/` และ a1 · ไม่พิมพ์เอง): `null_of_main "c1full"` · `alpha_dec 0.05` · `q05 0.05` · `thr_rank 5` · `ks_units 400` · `collapse_rows 0` · `max_det_rank 7` (14.0% ที่ N=50) · `branch "ESTIMATION"` · `charge "7/40"` · `closure_sha_cert` (header chunk) · `SPEC_SHA_CERT` · `chunks_all` = (ชื่อ, sha256) ของทุก chunk v2 **หลัง comparators จบ** (c1full 58 + c1restr + blk7 · card :144 · C2 · กรณี variant ไม่ครบ = §1 กติกาเมื่อ comparator ไม่ผ่าน) ~~ครบ 58~~ · `chunks_operative` = 39 รายการ · `probe3` = string 6 ทศนิยมของ 3 triple (script ดึงจาก a1 · P4) · ค่า float ที่ pin เทียบกับ output ด้วย `abs < 1e-9` (P9)
- `pin_ad4 --seal` → `SPEC_SHA` ใหม่ · `card_scan --require-pin` PASS · `cert_report_v2` ซ้ำ = baseline (i) `ec9fcde2…` และ (ii) ของ A1 (หลัง seal) · regress fixture phase-0 บน pin จริง PASS (ไม่แตะ real)
- LEDGER: budget 6/40 → 7/40 (charge ณ freeze-commit · card :87 (3)) · FRONTIER · ยังไม่จอง CLAIM (CLAIM หลัง main · card :144) · Progress Log + STATUS · `ledger_check` PASS
- Progress Log :392 annotate marker venue ว่าตอบแล้วโดย CLAUDE.md §สนามรัน

## 5. หลัง B (วินสั่งแยก · นอกแผนนี้)
run dir ใหม่บน .19 → preflight → regress → rg14 (R-A ≈ 7.4 ชม. · Progress Log :430) → main (phase-0 → phase-1) → CLAIM → execution-review

## 6. ข้อความ card ที่จะเขียนใน commit B (ร่าง)
**§8 (แทนบรรทัด :155 "## 8. PREDICTION — ยังไม่เขียน" และ :156):**
```
## 8. PREDICTION (2026-12-22 · หลัง certify v2 · ก่อน main · N11 G2)
- operative (= §0 N4) · claim เดียว one-sided-aware [CLAIM-0020 §8]: ทิศที่ประกาศ = recency-content ≤ 0 → คาด p ≥ α*_dec = 0.0500 (FROZEN_CERT)
- branch = ESTIMATION (rule R6 · `cert_report_v2` ใน `Scripts/ad4_cert_out_v2/report_d54e50e/`) · charge +1 ⇒ 7/40 ณ freeze-commit
- readout (ไม่ใช่ conjunct · R4-J :157): S1 point per-refitted-trade · run-time null mean · point−null · `q95_eo` ไม่เทียบกับ obs ที่ main (N8 :15)
- R6 ไม่ใช่ power ของ instrument (:131 (vi)) · volume descriptive ไม่ผูกทิศ
```
**errata :156** — ข้อความเดิมคงไว้แบบขีดฆ่า + ชี้แหล่ง:
```
~~เขียนหลัง design freeze + certify · … คาด p ≥ α*_dec ∧ point ไม่เกิน MDE floor …~~ [errata 2026-12-22: "∧ point ไม่เกิน MDE floor" ขัด N8 (:15) และ :157 ที่ให้ point/MDE เป็น readout ไม่ใช่ conjunct · operative ที่ใช้ = §8 ข้างบน]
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
- [แก้ 3] record ของตัวตนอยู่นอก repo copy และนอก `run_<x>/` → ~~ต้องมีกติกา archive แยก (กำหนดใน commit A)~~ [แก้ 4: K4 · กติกาอยู่ที่ A3 exit code (record ของตัวตน)]
