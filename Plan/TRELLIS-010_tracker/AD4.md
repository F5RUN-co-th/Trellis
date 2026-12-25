# AD-4 ทุกขั้น
> ไฟล์บันทึกของโหมดต่อเนื่อง · สถานะและสารบัญ = `Plan/TRELLIS-010_continuous_tracker.md`

## ก. AD-4 (fine-cadence)
| ขั้น | งาน | profile | สถานะ | หลักฐาน / gate |
|---|---|---|---|---|
| A-1 | กติกาสถานะของ main เป็น predicate + enumerator (ปิด Q1–Q3) | research-19 | **PASS** (SE รอบ 3 + Claude Verify + test) · เข้า `Scripts/` แล้ว · ต่อสาย = A-4 | §ค |
| A-2 | ขยาย `cert_plan.py` ให้รับ variant comparators (แผน §1 C1) | research-19 | **PASS** (SE รอบ 3 + Claude Verify + test) · เข้า `Scripts/` แล้ว | §ง |
| A-3 | รัน comparators c1restr · blk7 (1,900 draws · ~91.8–98.2 ชม. serial ถ้าอัตราเท่า c1full) | research-19 | gate 77 ก่อน draw แรก (ใน `run_d54e50e`) → **ใช้ fallback ของแผน §1: run dir ใหม่** · วินสั่งรันขนาน → 8 ชุด (`cert_shards.py` · branch `a3-shards`) · **เสร็จ 23 ธ.ค.** | §จ |
| A-4 | commit A: SPEC lineage · chunk 39 ไฟล์ · `mode_main` · runner · test (แผน §3) | research-19 | **PASS · รวมเข้า main แล้ว (`5d9dceb`)** · A5 ไม่มีชุดล้ม · rg14 เต็ม STATE = PASS และเท่าชุดเดิม 50/50 | §ฉ |
| A-5 | `cert_report_v2` ครั้งที่ 2 | research-19 | **เสร็จ 23 ธ.ค.** (`report2_d54e50e`) | ~~รอ A-3~~ · ตัวรัน `report2.py` พร้อม (Engineer 2 รอบ → PASS · Claude Verify PASS · เกณฑ์ลงทะเบียนในแผน freeze §1) |
| A-6 | commit B = freeze-commit (budget +1 ตามลำดับใน LEDGER) | research-19 | **เสร็จ 23 ธ.ค.** (17/40) | ~~รอ A-4 · A-5~~ · `ad4_freeze.py` แก้แล้ว: เลข budget จาก LEDGER · หยุดเมื่อ chunk ไม่ตรง `report_inputs.txt` · ถ้ามี variant ไม่ครบต้องแก้ code ก่อน (Engineer J4) · ส่วนเครื่องของ commit B = `host19_a5/commit_b.py` (Engineer PASS ที่ `560721f` · Claude Verify PASS §ฉ2 · ซ้อมบน clone ชั่วคราวด้วย chunk ปลอมผ่าน) · ~~เหลือวันจริง:~~ ทำแล้ว 23 ธ.ค.: archive ของ report ครั้งที่ 2 → `commit_b.py` → แถว budget + LEDGER + STATUS → `ledger_check` → `preflight_ref` ใหม่ → commit · ซ้อมเพิ่ม 23 ธ.ค. 10:26 ไทย: emit rc 0 (13 วิ · เปลี่ยนเฉพาะ SPEC_SHA, card_sha_runtime, closure_sha) · manifest + tar rc 0 (74 ไฟล์ · frozen 39 · M1 10) · ยังไม่เคยซ้อม: `check` ของชุดใหม่บน .19 และ chunk จริงของ comparators |
| A-7 | main → CLAIM | research-19 | **เสร็จ 23 ธ.ค.** CLAIM-0034 | ~~รอ A-6~~ |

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

- **comparators จบ (23 ธ.ค. 07:26:17 UTC / 14:26 ไทย):** `cert_shards.py check c1restr` PASS 950/950 · `check blk7` PASS 950/950 (07:29 UTC) = ความครบและความถูกต้องของการรันเท่านั้น ไม่ใช่ผล

- **ผลตรวจก่อน readout ครั้งที่ 2 (skill `claude-verify` · เขียนก่อนแก้แผน · 23 ธ.ค.) · Engineer: PASS-with-changes [R1, V1] · Claude Verify: ยังไม่ PASS · ยังไม่รัน `report2.py`:**

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| F1 ไม่มีเกณฑ์ว่า comparator "ต่าง" แค่ไหน | ใหม่ | Y | B | Verified | card :132 (3) "ประกาศ resolution/margin ก่อนรัน" · :61 "ถ้า power ต่างมาก" ไม่มีตัวเลข | จริง · รายงานพิมพ์ FPR และอัตราพบรายช่องของทุก variant ที่ α*_dec เดียวกัน (`ad4_card.py:743-780`) จึงเลือกช่องเด่นมาเล่าได้ |
| F2 ชุดบน .19 ยังไม่มีผู้ตรวจอิสระ | ใหม่ | Y | – | Verified | คำสั่งของ Engineer ถูก hook ปฏิเสธเพราะรูปแบบ (มีคำต้องห้ามในตัวกรอง) ไม่ใช่เพราะสิ่งที่ทำ | จริง · Claude ตรวจเองผ่านแล้ว (`check` 950/950 สองชุด, accept 8/8) แต่เป็นการตรวจตัวเอง |
| F3 NON-OP ของ c1full ไม่เท่าแล้วทำอะไร ไม่ได้เขียน | ต่อจาก J5 | N | C | Verified | แถว J5 ข้างบน เขียนแค่ "เทียบและรายงาน" | จริง |

  - **R1 (เกณฑ์อ่าน 6 ข้อ):** a รักษาความซื่อตรงของการอ่านผล · b จริงตาม F1 · c ตรง pre-registration · d กันการเลือกเล่า · e ข้อความอย่างเดียว ไม่แก้ตัวรัน · f ไม่แตะ branch/α*/charge · g มีรูปที่ดีกว่าเล็กน้อย → **รับแบบปรับ** เพิ่มสองจุด: (i) ถ้า FPR ของ variant "ต่าง" จาก c1full ห้ามอ่านอัตราพบที่ต่างว่าเป็นกำลังตรวจจับที่ต่าง เพราะ FPR ที่สูงกว่าทำให้พบบ่อยขึ้นเอง (ii) ประกาศว่ามี 4 การเทียบ ไม่ได้ปรับจำนวน · ความละเอียดคำนวณซ้ำได้ 3.52 / 3.02 / 9.31 จุด% ตรงกับ Engineer
  - **V1 (ตรวจบน .19 ต่อ):** a b c d ปิด F2 · e อ่านอย่างเดียว · f ไม่มี · g ให้ script อ่าน class ของ attempt ภายในโดยไม่พิมพ์เนื้อหา ตรงข้อห้ามเดิม → **รับ**
  - ส่งกลับ Engineer: ข้อความ R1 ที่ปรับ และ V1

- **ผลตรวจก่อน readout ครั้งที่ 2 รอบ 2 (skill `claude-verify` · เขียนก่อนแก้และก่อนรัน · 23 ธ.ค. ~14:37 ไทย) · Engineer: PASS · Claude Verify: PASS:**

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| V1 ความครบ/sha (ปิด F2) | ซ้ำ F2 | Y | – | Verified | `sha256sum` 200+200 ไฟล์ใน `shard_*/run_a3` เทียบ `report_inputs_*.txt`: ไม่ตรง 0 · ชื่อซ้ำ 0 · output ครั้งแรก `ec9fcde2…` · `report2_d54e50e` ยังไม่มี | จริง |
| V1 retry = 0 | ซ้ำ F2 | Y | – | ไม่ได้ตรวจซ้ำเอง | [Engineer · 400 key 400 attempt class OK] · ตัวจัด class เป็นของโปรเจกต์ | ยอมรับพร้อมป้าย · `check` และ accept 8/8 สอดคล้อง |
| G1 FPR ต่างต่ำกว่าความละเอียดแต่ดันอัตราพบ | ผลจากการแก้ | N | C | Verified (ตรรกะ) | ข้อ (3) ในแผน | จริง |

  - **P1 (ต่อท้ายข้อ (3)):** a อ่านผลซื่อตรงขึ้น · b ปิดช่อง G1 · c ปกติของการเทียบสองอัตรา · d – · e หนึ่งประโยค · f ไม่แตะ branch/α*/charge · g ทางเลือก "ห้ามอ้างกำลังเลย" ทิ้งความรู้ที่ card :61 ต้องการ → **รับ** · ความละเอียดคำนวณซ้ำ 4.64 จุด% · trade-off หยาบกว่า 3.5
  - ระบุโอกาสเห็น "ต่าง" อย่างน้อยหนึ่งครั้งโดยบังเอิญ 18.5% ถ้าอิสระกัน (คำนวณซ้ำ 0.1855) → รับ

- **A-5 readout ครั้งที่ 2 (23 ธ.ค. 07:35:33 UTC / 14:35 ไทย · synthetic-certify · รันครั้งเดียว):** `report2.py c1restr blk7` exit 0 ผ่านทุกเกณฑ์ · archive `Scripts/ad4_cert_out_v2/report2_d54e50e/` · output sha `9c5e5088…` · inputs sha `c22cbc2d…` · บรรทัด NON-OP เดิม 19 จาก 20 เหมือนครั้งแรกทุกตัวอักษร ต่างบรรทัดเดียวคือจำนวน series 12 → 32 ตามที่คาด
  - อ่านตามกติกาที่เขียนก่อนเห็นผล (`host19_a5/read2.py`): c1full พบ 21/350 FPR 23/400 · c1restr 16/350, 25/400 · blk7 14/350, 25/400 → ทั้ง 4 การเทียบและกำลังตรวจจับ = **ไม่เห็นความต่างที่ความละเอียดนี้** (±3.2–3.3 จุด% · กำลัง ±4.6–4.7) · null ของ main = c1full, α*_dec 0.0500, branch ESTIMATION ไม่เปลี่ยน
  - `ad4_freeze.build(--also report2_d54e50e)` รับ archive: 458 chunk (operative 39) · เลข budget ถัดไป 17/40

- **ผลตรวจ readout ครั้งที่ 2 และร่าง freeze (skill `claude-verify` · เขียนก่อนแก้ · 23 ธ.ค.) · Engineer: A = PASS · B = PASS-with-changes [B1, B2] · Claude Verify: ยังไม่ PASS · ยังไม่ freeze:**

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| B1 main เริ่มได้แม้ preflight/regress ไม่ผ่าน | ใหม่ | Y | B | Verified | `host19_state.py:388-394` `may_spawn` ดูแค่ attempt สุดท้ายของ B = rg14 PASS · `:542-546` `judge` ต้องมี preflight OK, regress OK, ไม่มี REGRESS_FAIL | จริง · main จะแตะข้อมูลจริงแล้วผลเปิดไม่ได้ · ช่องเดียวกันมีกับ pilot/cert ด้วย (เงื่อนไขชุดเดียว) แต่งานที่รันแล้ว accept PASS ทุกชุด จึงไม่กระทบผลเดิม |
| B2 ไม่มีกติกาเขียนผล main | ใหม่ | Y | B | Verified | ค้น "BH" ใน card AD-4 = 0 บรรทัด · แผน §5 มีแค่ scope-tag ของผลลบ · Progress Log :73 family = 40 ใบ | จริง |
| A1 เกณฑ์ไม่ใช้การจับคู่ของโลก | ใหม่ | N | C | Verified (ตรรกะ) · เลขแบบคู่ [Engineer · Claude ไม่ได้ตรวจ] | null สามแบบใช้โลก seed เดียวกัน (card :88) | จริง · ห้ามเปลี่ยนกติกาหลังเห็นผล |
| B3 STATUS :36 และ "budget คง 6/40" ค้าง | ใหม่ | N | C | Verified | STATUS :10 :36 | จริง |
| B4 LEDGER :57 "live→claim เมื่อ freeze-commit" | ใหม่ | N | C | Verified | LEDGER :57 | จริง |
| B5 เลขบรรทัด `ad4_card.py` ใน card เลื่อน | ผลจากการแก้ | N | C | Verified (12 จุดอ้าง) | `grep -o "ad4_card.py:[0-9]"` | จริง · ไม่แก้ card ที่ seal |

  - **ข้อเสนอ B1:** a กันการใช้ข้อมูลจริงเสียเปล่า · b จริง · c ฝั่งอนุญาตกับฝั่งตัดสินใช้ predicate เดียว (CLAUDE.md class-fix (จ)) · d ปลอดภัยขึ้น · e แก้ฟังก์ชันเดียว ไม่แตะ CLOSURE_FILES · f `host_sha` เปลี่ยน ไม่กระทบชุดที่รันแล้ว · g ใช้ฟังก์ชันร่วมกับ `judge` และครอบ pilot/cert ด้วย พร้อมไล่ทุกลำดับ แทนการเติมเงื่อนไขเฉพาะ main → **รับแบบปรับ**
  - **ข้อเสนอ B2:** a b c d กันการตีความหลังเห็นผล · e ข้อความอย่างเดียว · f ไม่แตะ card · g – → **รับ** · ตรวจเลขเอง: 7/50 ขอบบน 26.2% · caveat :87 CI 2.0–7.7% กับ 3.9–8.5% ทับกัน = ไม่ทำงาน
  - **A1 B3 B4 B5: รับ** ทำใน commit B (A1 เติมว่าเกณฑ์ไม่ใช้การจับคู่ และห้ามย่อว่า "เท่ากัน" · B5 ลง Progress Log)
  - ส่งกลับ Engineer: รูปที่ปรับของ B1 และทุกส่วนที่แก้

- **ผลตรวจร่าง freeze รอบ 2 (skill `claude-verify` · เขียนก่อน commit freeze · 23 ธ.ค.) · Engineer: PASS-with-changes [R2-1 · ใช้ข้อความตามที่เสนอ = ไม่ต้องตรวจซ้ำ] · Claude Verify: PASS หลังเติมข้อความ:**

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| R2-1 `judge` มีเงื่อนไขหลัง `b_part` ที่ `may_spawn` ไม่ดู | ส่วนที่เหลือของ B1 | Y | B | Verified (ทาง code) · โอกาสเกิด Inferred | `ad4_card.py:1609-1610` เขียน checkpoint ก่อนพิมพ์บรรทัดสด · `host19_state.py` "ไม่มีบรรทัดสด (unattested)" → NEWDIR · `host19_accept.py:59-74` คืน 0 เฉพาะ STATE = PASS | จริง |
| R2-2 mutation ของ `cert_plan` ยังไม่จบ | ใหม่ | N | C | Verified | `probe_b2/b3.out` | จริง · ไม่อยู่ในเส้น main |

  - **R2-1:** a กันข้อมูลจริงเสียเปล่า · b จริง · c ใช้ `judge` ตัวจริงทั้งก้อน · d พึ่งการทำตาม จึงผูกเป็นคำสั่งเดียว `host19_accept.py <run_dir> && host19_run.py <run_dir> main` · e ไม่แก้ code · f ไม่มี · g ให้ runner เรียก `judge` เองต้องแก้ HOST_FILES อีกรอบ ไม่คุ้มกับช่องที่แคบ → **รับตามข้อความ** · residual: คนเรียก `main` ตรงยังข้ามได้
  - main ที่รันซ้ำหลังถูกตัด: `accept` จะไม่ใช่ PASS เพราะมี attempt ของ main แล้ว → ใช้ผล accept ครั้งแรกของ run dir เดียวกัน (`may_spawn` ห้ามเพิ่ม attempt ของ B หลัง main เริ่ม) · ข้อนี้ Claude เติมเอง ส่ง Engineer ตรวจพร้อมขั้นรัน

- **freeze แล้ว (23 ธ.ค.):** `575a1e9` รวมเป็น `01f5fa9` บน main · 17/40 · SPEC_SHA `e8994943…`
  - ทดสอบบน .19 (`probe_b2`): accept 237/237 · mutation ของ accept 24/24 · enum PASS · real 33/33 · mutation ของ real 4 ส่วน rc 0 · judge เก่า/ใหม่เท่ากัน 11 run dir · `cert_plan` selftest 90/90
  - `cert_plan` เคยล้ม 25/90 กับด่านใหม่ เพราะ fixture มีแต่ rg14 ไม่มี preflight/regress → เติมใน fixture (`4edb1ed`)
  - หลัง seal: `cert_report_v2` ในสำเนาสองชุดได้ sha เท่า archive (`ec9fcde2…`, `9c5e5088…`) (`probe_frz/post_seal.out`)
  - `run_01f5fa9` = clone ของ main + M1 · 74 ไฟล์ไม่ตรง 0 · preflight rc 0 08:01:30 UTC · ลำดับถัดไป regress → rg14 → accept (`probe_frz/frz_go.sh` หยุดเมื่อ rc ≠ 0 · ไม่เริ่ม main)

- **ผลตรวจขั้นก่อน main (skill `claude-verify` · เขียนก่อนแก้แผน · 23 ธ.ค.) · Engineer: PASS-with-changes [R3-1, R3-2]** · run dir ตรง freeze 74/74 ไฟล์ และไม่มีทางแตะข้อมูล 2021 ขึ้นไป [Engineer · Claude ไม่ได้ตรวจซ้ำ นอกจาก sha ตอนประกอบ]

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| R3-1 `accept && main` ติดเมื่อรันซ้ำ | ผลจากการแก้ (R2-1) | Y | B | Verified ทาง code · ตาราง fixture ของ Engineer อ่าน script แล้ว ไม่ได้รันซ้ำ | `host19_accept.py:67` เรียก `judge` โดยไม่ใส่ `b_only` · `host19_state.py:508-535` ถ้ายังไม่มี completion ผลเป็น INVALID/VOID ได้ ไม่ใช่ PASS | จริง · ข้อความ "ทุกครั้ง" ที่ใส่รอบก่อนผิด |
| R3-2 กติกาเขียนผลขาด 3 แบบ | ใหม่ | Y | B | Verified | card :144 slot รหัส 1–3 · `ad4_card.py:1684` `MAIN_SLOTS` · verdict มาจาก rank อย่างเดียว (:1761-1763) · guard G1 ใน `ad4_main_report.py` "อ่าน point เทียบ null mean ไม่ใช่เทียบ 0" | จริง · ข้อ 7 ไม่เปลี่ยน verdict |
| R3-3 report พิมพ์ `p_gt`, `p_Q4only`, `q95_eo` ข้างผล | ใหม่ | N | C | Verified | `ad4_main_report.py` บรรทัด NON-OPERATIVE พิมพ์ทุก field · card :15 ห้ามเทียบ obs กับ `q95_eo` | จริง · ข้อ 10 ปิด |

  - **R3-1:** a ให้รันซ้ำตาม card ได้ · b จริง · c ใช้ `judge` ตัวเดิม · d ปลอดภัยเท่าเดิม · e ขั้นมือหนึ่งขั้นเฉพาะตอนรันซ้ำ · f ไม่แตะ run dir · g แก้ runner ต้องเริ่ม B ใหม่ → **รับตามข้อความ**
  - **R3-2:** a ผลเขียนตรงความหมาย · b จริง · c กติกาก่อนเห็นผล · d ลดดุลพินิจ · e ข้อความ 4 ข้อ · f ไม่ขัด card (verdict ตาม p คงเดิม · slot คัดจาก :144) · g ไม่มีทางที่ง่ายกว่า → **รับตามข้อความ**
  - Material = Y ทั้งสองข้อ → ส่ง Engineer ดูข้อความที่ใส่จริงก่อนเริ่ม main

- **ผลตรวจข้อความที่ใส่จริง (skill `claude-verify` · 23 ธ.ค.) · Engineer: PASS · Claude Verify: PASS · Gate: PASS**

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| R4-1 ไม่มีคำสั่งเต็มของ `b_only` ใน `Plan/` | ใหม่ | N | C | Verified | grep `b_only=True` ใน `Plan/` = แผน :113 บรรทัดเดียว | จริง · R3-1 R3-2 R3-3 ปิด |

  - **R4-1:** a ใช้เมื่อต้องรันซ้ำ · b จริง · c อ่านอย่างเดียว · d ผู้รันไม่ต้องเดา · e ไฟล์เดียว · f ไม่แตะ run dir · g ไม่มี → **รับ** เก็บเป็น `host19_b_01f5fa9/b_only.py`
  - เทียบ `01f5fa9` กับ HEAD: เปลี่ยนเฉพาะแผน, tracker และ `host19_b_01f5fa9/` ไม่มีไฟล์ที่ run ใช้

| ลำดับ | ทำอะไร | เกณฑ์ผ่าน | ถ้าไม่ผ่าน | เวลา | รอวิน |
|---|---|---|---|---|---|
| 1 | regress → rg14 → accept (`frz_go.sh`) | rc 0 · `STATE = PASS` | หยุด ไม่รันซ้ำ | ~62 นาทีรวม | ไม่ |
| 2 | `accept && main` (`main_go.sh` · รอขั้น 1 เอง · ครั้งเดียว · ไฟล์ `hold_main` = ไม่เริ่ม) | rc 0 | หยุด · ดูกติกาแผน §5 | 0.5–3.3 ชม. | ไม่ (คำสั่งล่วงหน้า 22 ธ.ค.) |
| 3 | `host19_accept` + `ad4_main_report` | `judge` = PASS | INVALID/VOID ตามแผน §5 · DISCLOSE = วินตัดสิน | สั้น | เฉพาะ DISCLOSE |
| 4 | archive → ร่าง CLAIM ตามกติกา 1–10 → Engineer → claude-verify → LEDGER | `ledger_check` PASS | แก้แล้วตรวจใหม่ | - | ไม่ |

- **ผลตรวจ `main_go.sh` (skill `claude-verify` · เขียนก่อนปลด hold · 23 ธ.ค.) · Engineer: PASS · Claude Verify: PASS · Gate: PASS** · script นี้ตั้งบน .19 ก่อนส่งตรวจ (ข้ามขั้น) → วาง `hold_main` 08:10 UTC แล้วส่งตรวจ · main ยังไม่เริ่ม (ไม่มี `main_record`)

| # | Tag | Material | Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|---|---|
| R5-1 ตรวจ hold ครั้งเดียวก่อน accept | ใหม่ | N | C | Verified | `main_go.sh:5` อยู่ก่อน `:6` | จริง · ระหว่าง accept ไฟล์ hold ไม่มีผล |
| R5-2 hold = ยกเลิก ไม่ใช่พัก | ใหม่ | N | C | Verified | `:5` `exit 1` | จริง · ต้องลบก่อน B จบ |
| R5-3 สั่งซ้ำเขียนทับ `accept_first.out` | ใหม่ | N | C | Verified | `:6` ใช้ `>` | จริง · archive ไฟล์ทันทีหลัง main จบ |

  - จำลอง 7 กรณีด้วย python ปลอม [Engineer · Claude ไม่ได้ตรวจซ้ำ] · sha ของสาม script ใน repo เท่ากับบน .19 (ตรวจเอง)
  - **ข้อเสนอ R5-1 (ตรวจ hold ซ้ำหลัง accept):** a ไม่เปลี่ยนความถูกของด่าน · b จริงแต่กระทบเฉพาะการสั่งพักในช่วงสั้น · c ดีกว่า · d ปลอดภัยเท่าเดิม · e ต้องปล่อยตัวเดิมจบแล้วตั้งใหม่ · f เสี่ยงพลาดตอนสลับ · g ไม่แก้ตอนนี้คุ้มกว่า → **ไม่ทำรอบนี้** ตรงกับความเห็น Engineer
  - **R5-2:** a–g ไม่มีสิ่งต้องแก้ ใช้ตามที่เป็น → รับเป็นข้อเท็จจริง
  - **ข้อเสนอ R5-3 (ใส่เวลาในชื่อไฟล์):** a เก็บหลักฐาน · b เกิดเฉพาะเมื่อสั่งซ้ำ · c ดีกว่า · d ไม่เปลี่ยน · e-f เหมือน R5-1 · g คัดลอกไฟล์ก่อนสั่งซ้ำได้ผลเท่ากัน → **ไม่ทำรอบนี้**
  - ข้อปฏิบัติที่เพิ่ม: ข้อความหรือ script ที่เพิ่มหลังได้ PASS = งานใหม่ ต้องส่งตรวจก่อนใช้

- **ด่านก่อน main ผ่านครบ (23 ธ.ค.):** regress rc 0 08:21:40 · rg14 + accept rc 0 09:07:13 UTC `STATE = PASS` (50 โลกมีบรรทัดสดตรง checkpoint) · `main_go.sh` accept ซ้ำ PASS แล้วเริ่ม main 09:07:21 · เขียน `start.1.json` 09:16 = เริ่มคำนวณบนข้อมูลจริง 2016–2020 ครั้งแรก

- **main จบ 09:48:48 UTC rc 0 · accept หลังจบ `STATE = PASS` · `ad4_main_report` rc 0** · archive `probe_frz/arch/ad4_main_01f5fa9.tgz` (`4cd42fe7…`) · ร่าง CLAIM ส่ง Engineer ตรวจแล้ว · ผลจะลง LEDGER หลังตรวจ

- **SE execution-review ของ main = PASS-with-changes [E1 E2] · Claude Verify (skill) 23 ธ.ค.** · ผลใช้ได้ ไม่ต้องรันใหม่

| # | Tag / Material / Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|
| E1 | ใหม่ / Y / B | Verified | `host19_state.py` `main_record_dir` · `host19_main_state.py` "มีแล้ว = ผลยืน", DONE | ถูก: run dir ใหม่เห็น record เดิม คำสั่งในร่างไม่คำนวณใหม่ |
| E2 | ใหม่ / Y / B | Verified | LEDGER บรรทัด 22 "ยังไม่เทสบนไม้ v4: … fine-cadence intra-year [§6-drop]" | ถูก: จะขัดกับแถวที่เติม |
| E3 | ใหม่ / N / C | Verified | `main_report.out` ใน tgz = `can't open file …ad4_main_report.py` | ถูก: Claude เก็บ archive หลังเรียก script ผิดที่ |
| E4 | ใหม่ / N / C | Verified | N4 ด้านเดียว ร่างเขียน "ต่างจาก null" | ถูก |
| E5 | ใหม่ / N / C | Verified | rank 423, B 1,000, p = 423/1001 = 0.4226 | ถูก: null ≥ S1 422 ค่า |
| E6 | ใหม่ / N / C | Verified | `rep_main.py`: นับเฉพาะ u = 1–3 | ถูก |

- **คำนวณซ้ำของ SE:** S1 ตรง 0.013737704918034 [Engineer · Claude จะรันครบ 1,000 การหมุนบน .19] · SE รัน 49 การหมุนบนเครื่องวินหลัง hook ปฏิเสธคำสั่งที่จัดรูปผิด = ผิดกฎสนามรัน SE แจ้งเอง

| ข้อเสนอ | a เป้าหมาย | b หลักฐาน | c มาตรฐาน | d คุณภาพ | e ต้นทุน | f regression | g ทางที่ดีกว่า | ตัดสิน |
|---|---|---|---|---|---|---|---|---|
| E1 แยก reproduce + script คำนวณใหม่ | ตรง | ยืนยัน | ทำซ้ำได้จริง | ปิดช่องว่าง p ครบ 1,000 | รัน ~8 นาที 1 core | ไม่แตะ record และ run dir | วางใน `Research/find/` ไม่ต้องเพิ่ม SCRIPT INDEX | **รับแบบปรับ** |
| E2 แก้ข้อความเดิม | ตรง | ยืนยัน | แหล่งเดียวไม่ขัดกัน | – | ต่ำ | ไม่มี | – | **รับ** |
| E3 archive | ตรง | ยืนยัน | หลักฐานครบ | – | ต่ำ | archive เดิมคงไว้ | เก็บรายงานจริงเป็นไฟล์แยกข้าง archive พร้อม sha | **รับแบบปรับ** |
| E4 E5 E6, `verified-by` | ตรง | ยืนยัน | ถ้อยคำแม่น | – | ต่ำ | ไม่มี | – | **รับ** |
| ไม้ v4 ไม่คุ้มทดสอบ adaptive เพิ่มบนข้อมูลชุดนี้ | ตรง | 7/50 | วัดกำลังก่อนใช้ budget | – | – | – | – | **รับเป็นความเห็น** (Inferred) |

- **คำนวณซ้ำครบ 1,000 การหมุนบน .19 (10:14 UTC):** null ≥ S1 422 · p 0.4226 · ค่าเฉลี่ยและ q95 ของ null ตรงกับ main
- **SE รอบ 2 (ข้อความจริงใน LEDGER · `8f0c091`) = PASS-with-changes [G1] · Claude Verify (skill) 23 ธ.ค.** · SE ระบุว่าเป็นถ้อยคำล้วน ไม่ต้องตรวจซ้ำ

| # | Tag / Material / Class | ผล | หลักฐานที่เปิดเอง | ผลตรวจข้ออ้าง |
|---|---|---|---|---|
| G1 | ใหม่ / Y / B | Verified | STATUS บรรทัด 10 "รอ A/B" · บรรทัด 44 "ต่อไป … main บน .19" | ถูก: ขัดกับแถว pipeline บรรทัด 36 |
| G2 | ใหม่ / N / C | Verified | LEDGER บรรทัด 22 และ 31 | ถูก |

| ข้อเสนอ | a เป้าหมาย | b หลักฐาน | c มาตรฐาน | d คุณภาพ | e ต้นทุน | f regression | g ทางที่ดีกว่า | ตัดสิน |
|---|---|---|---|---|---|---|---|---|
| G1 ขีดฆ่าและต่อข้อความใน STATUS | ตรง | ยืนยัน | แหล่งเดียวไม่ขัดกัน | session ถัดไปไม่อ่านผิด | ต่ำ | ไม่มี | – | **รับ** ใช้ข้อความของ SE |
| G2 ขีดฆ่าสองจุดใน LEDGER | ตรง | ยืนยัน | – | – | ต่ำ | ไม่แตะเลข | – | **รับ** |

- **ปิดขั้น main และ CLAIM ของ AD-4:** CLAIM-0034 อยู่ใน main แล้ว

