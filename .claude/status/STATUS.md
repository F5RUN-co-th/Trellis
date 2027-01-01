# Trellis — Implementation Status

**Last updated:** 2027-01-02

> **build/stage เท่านั้น · ไม่มี result-metric** (ผลทั้งหมด → `Plan/TRELLIS-010_LEDGER.md` keyed by Claim-ID) · doctrine/mechanism → `Plan/TRELLIS-010_v3_offensive_reframe.md` · narrative ก่อน reframe → `Plan/TRELLIS-010_ARCHIVE_prereframe.md`
> DoD (CLAUDE.md): commit ที่แตะ experiment → update CLAIM block + FRONTIER · `python Scripts/ledger_check.py` ต้องผ่าน

## Current Stage — TRELLIS-010 v3 Offensive Reframe (research: DIRECTION edge)
- **frame:** หา additive DIRECTION edge (root = engine edge ไม่ใช่ capital) · **เป้าหมายของวิน:** เริ่มทุน $100 → (1) อยู่รอดทุกสภาวะตลาด (2) ทำกำไรได้มากและสม่ำเสมอ รายได้ต่อปีคุ้มค่า VPS และค่าไฟ (3) เข้าเทรดได้ทุกเมื่อที่เห็นโอกาส ไม่มีโอกาสไม่เทรดได้ แต่รอดเพราะแทบไม่เทรดจนรายได้ไม่คุ้ม = ไม่ถึงเป้า · แก้ที่ Root Cause ไม่ใช่ Symptom
- **ค้นก่อนหา บันทึกหลังจบ (วินสั่ง 2026-12-26):** งานวิจัยทุกชนิดต้องอ่านคำถามในสมุดก่อน (`python Scripts/register_find.py --questions` แล้วค้นด้วยคำค้น) · เคยตอบแล้ว = ใช้คำตอบเดิม หรือบอกว่าครั้งนี้ต่างตรงไหน · จบแล้วบันทึกทุกครั้ง รวมที่ไม่พบหรือหยุดกลางทาง · ไม่มี = SE ให้ FAIL
- **ปลายทางของงานวิจัยคือ EA (วินสั่ง 2026-12-26):** งานวิจัยที่เป็นไปได้ต้องแปลงเป็น EA ทองคำที่ทรงพลังและมีคุณภาพ · ทุกใบต้องมีหัวข้อ "ทางไปเป็น EA": คำนวณใน MT5 จากแท่งที่ปิดแล้วได้ไหม เข้า ออก stop อย่างไร ขั้นถัดไปคืออะไร · ตอบไม่ได้ = ไม่เปิดใบ · ใช้กับทุกหัวข้อ ไม่ใช่เฉพาะใบที่กำลังทำ
- **สถานะล่าสุด (2027-01-02):** ใช้งบ 34/40 (card ล่าสุด MA-1 · จดก่อนเปิดผล 12-27 · หน่วยที่ 29 และ 30 = LEDGER §CHARGES) · โหมดต่อเนื่องเปิดอยู่ · การตรวจทั้งหมดครั้งที่ 2 ปิดครบแล้ว · ทองปี 2003–2010 ดึงแล้วยกเว้นบางชั่วโมงของ 2009-09-18 และเหลือยืนยันชั่วโมงว่างวันที่สอง (26 ธ.ค.) · **DE-2, DC-2, EV2N, MS-2 = พัก** (ห้าม freeze ห้าม `test` · ใบใหม่ทุกใบต้องได้ Engineer PASS ก่อน freeze และ `test` · ด่านกระดาษไม่ใช่ข้อห้ามแล้ว วินสั่ง 28 ธ.ค. 2026 · ตัววัดเป้าหมายผ่านแล้ว) · active = ใบ GA-1 (r29) ทดสอบข้อค้างกับทอง 2012–2020 (ยังไม่เปิดผล · กำลังซ้อมครบสามราคาบน code ที่จะตรึง · SE ตรวจทั้ง session สองรอบ เก้าตัวและสิบตัว บันทึก `Plan/TRELLIS-010_tracker/audit_math_1.md` ถึง `audit_math_15.md`) · ลำดับงานและเวลา = `Plan/TRELLIS-010_continuous_tracker.md` · **ลำดับข้อสอบยืนยัน (29 ธ.ค. 2026):** ข้อสอบหลัก 2021–2026 เต็มหกปี → EA → MT5 → demo → ข้อสอบเสริม 2003–2010 ก่อนใช้เงินจริง · วินสั่งเปิดทุกช่วง · ยังไม่มีระบบใดใช้สิทธิ์ข้อสอบ (งานเก่าบางชิ้น เช่น v4 เคยใช้ปี 2021+ แล้ว) · รายละเอียด = `Plan/TRELLIS-010_goal_system.md` §1 และ `Research/need_accuracy/r31_exam_order.md`
- **สถานะก่อนหน้า (09-03 · AD-4 จบแล้ว 12-23 ดูแถว pipeline):** **Card AD-4 fine-cadence — certify v1 = KNOWN-DEFECT (Engineer execution-review R1/R2 + Claude-Verify ×2: F1 null-retention 27.8% · F2 calib-world ≠ H0 · F7 main stub) → วินอนุมัติ B′: บันทึก v1 (card §6.1/§7.1) · ไม่ pin · ไม่จอง claim · ไม่ charge → design v4 (C1 circular-shift null + triple H0-cal/redundancy-probe/H1 + §1 non-redundant) → design v5 + Alt-G/Alt-2 · deep review 23 รอบ (09-08/09) — **สถานะสด = แถว pipeline AD-4 + Blockers ด้านล่าง** [E13 รอบ 21 · ~~รอ Engineer R7~~ stale]** — แผน = `Plan/TRELLIS-010_card_AD4_fine_cadence.md` · script `Scripts/ad4_card.py` (~~`FROZEN_CERT` ว่าง~~ [2026-12-23: เติมแล้วที่ freeze-commit]) · **pre-approved (Win 09-03): outcome v2 ทั้ง ESTIMATION (~~7/40~~ 17/40) / FREE-KILL (exempt) · rule R6 ตัวอักษรเดิม** · ก่อนหน้า: AD-3 = STAGE-A KILL instrument-infeasible L1 budget-exempt [CLAIM-0021] · budget ~~คง **6/40**~~ = ดู LEDGER (เลขล่าสุดของ family v3) · **adaptive frontier ปิด 3 แกน (smooth AD-1 · recency AD-2 · detector AD-3) — แกน 4 fine-cadence ~~รอ A/B~~ รันแล้ว 12-23 · ผลดู CLAIM-0034** · residual คง: fold2016 NOT-adjudicated · P≈3.5 underpowered · MONO · aperiodic
- **หมายเหตุ governance (09-03):** session 07-24/25 จบโดยไม่ต่อท้าย Progress Log/STATUS (ละเมิดกฎปิด session `/trellis-010`) → AD-4 อยู่เป็น untracked file 40 วัน · STATUS นี้เคยค้าง "AD-3" + Blockers ค้าง 07-11 → แก้ 09-03 · **Gate 0 clock-fix = ปิดแล้ว 07-04 (Engineer PASS-conditional · Progress Log)** — ไม่ใช่ blocker ของ tester/demo
- **frontier + open/eliminated hypotheses:** LEDGER `## CURRENT FRONTIER`

## Research pipeline (✅ = จบ · ▶ = active — **status word อยู่ LEDGER ที่เดียว** · ดูสด = `/ledger status`)
| ขั้น | pipeline | Claim |
|---|---|---|
| Measurement foundation (edge-bar/opportunity) | ✅ | CLAIM-0001 |
| Opportunity-Unit v4 FROZEN protocol | ✅ | CLAIM-0002 |
| fade (behavior-space) | ✅ | CLAIM-0003 |
| Discovery (additive opportunity) | ▶ | CLAIM-0004 |
| Direction Predictor v0 (linear) | ✅ | CLAIM-0005 |
| Direction Predictor v1 (leaky) | ✅ | CLAIM-0006 |
| in-hand direction gates (trade_R label) | ✅ | CLAIM-0007 |
| spread channel | ✅ | CLAIM-0008 |
| Test B (direction load-bearing at real exit) | ✅ | CLAIM-0009 |
| **direction-at-real-exit** | ✅ | CLAIM-0010 |
| v4 Dual-Asian (ผลเก่าไว้เทียบเท่านั้น) | — | CLAIM-0012 |
| opportunity validation + magnitude arm (3-population · day-mean · at-trigger wall · demote +0.66) | ✅ | CLAIM-0004 · CLAIM-0013 · CLAIM-0014 |
| TP-1 tick-price nested-incremental (card 1/40 family v3 · Engineer execution-review + integrity hardening) | ✅ | CLAIM-0015 |
| TP-2 inference completion (card 2/40 · calibration-checked residual-perm · KILL · execution-review PASS) | ✅ | CLAIM-0016 |
| ES-1 event-stream DC multi-scale (card 3/40 · calib S1+S2 · KILL · execution-review PASS) | ✅ | CLAIM-0017 |
| ES-2 tick-DC event-stream (card 4/40 · overlap-audit 100% · calib · KILL · execution-review PASS) | ✅ | CLAIM-0018 |
| AD-1 adaptive/rolling (card 5/40 · STAGE-1 NO-DETECT readout · RFLIP sweep · foreknowledge-disclosed · execution-review PASS) | ✅ | CLAIM-0019 |
| AD-2 rolling-recency (card 6/40 · confirmatory KILL · clean freeze-commit · certify N=200 · estimation-first · execution-review PASS) | ✅ | CLAIM-0020 |
| AD-3 regime-detector (STAGE-A KILL instrument-infeasible · SNR wall · budget-exempt · R4 corrected) | ✅ | CLAIM-0021 |
| AD-4 fine-cadence quarterly expanding refit (design R1-R6 · certify v1 known-defect · **B′ → design v5 + Alt-G global rotation (§0 NORMATIVE N1-N13 · payoff-tuple rotation ทุก fold · dual statistic · KS⁺) · deep review 23 รอบ · Alt-2 refit ทุก fold · รอบ 23 apply แล้ว (pin block `ad4_card.py` = docstring v5 + SPEC_SHA/KS_T_UNITS/KS_ACHIEVED/RG14_TAGS · E15 ปิด (Engineer เห็นตรงกัน · วินสั่ง apply หลังเห็น patch) · (K) fail-closed · N10 docstring · tooling v15/v10) · Engineer commit-readiness review รอบ 24 = PASS-with-changes → apply แล้ว (deps +return_w · `pin_ad4.py` · pin block ก่อน `__main__`) · **commit spec `8271163` 09-09 (N11 freeze) → ขั้น 2 implement เสร็จ (`ad4_card.py` v2 + `tp1_card.py` return_w · regress RG1-13/15 PASS · RG7 oracle 3/3 · Engineer execution-review PASS-with-changes → apply F1-F12 แล้ว · RG14 W=50 กำลังรัน)** · **RG14 raise (09-09) → Engineer: spec defect §4 RG14 (comparator = stale-cache path ไม่ใช่ v5-local) → v6 re-entry 09-24 (วินสั่ง apply · SPEC_SHA ใหม่)** · **v6 C′ 09-24: RG12 ties/degeneracy = spec defect ที่สอง (collapse-only · N5 mapping)** · ~~ค้าง: regress v6 + RG14 (tags w50..w99) → Engineer (ขอบเขตที่เปลี่ยน)~~ [09-24: ~~regress + RG14 PASS · receipt ครบ~~ [แก้ 10-20] PASS 14:38 = closure 51d55003 (superseded) · closure ปัจจุบัน 9ed0224c: regress PASS บน Windows · RG14 22/50 (ถูก kill) · Engineer deep review = PASS-with-changes → doc sync] · ~~ค้าง: **RG14 ครบชุดบน .19 (venue = วินสั่ง · Progress Log 2026-10-20)**~~ [แก้ 10-22: B ทำแล้ว — S1 commit `958974d` → `run_958974d/` → preflight → regress → rg14 → accept บน .19 · ผล = LEDGER FRONTIER · archive `Scripts/ad4_cert_out_v2/host19_958974d/` · Progress Log 2026-10-22] [10-21: runner `host19_run.py` + `host19_state.py` แทน `host19_run.sh` · smoke2 บน .19 ผ่าน (Progress Log 2026-10-21) [แก้ 10-21: ผ่านเฉพาะเคสที่รัน · Engineer review พบ F1–F13 → r13] · r13: selftest 74/74 · F1 mutation 0/4→4/4 · smoke3 + chain `run_smoke3f` (checkpoint w50–w52 = A2) [แก้ 10-21: smoke3 L2 ไม่ได้ทดสอบ · OLD artifact ไม่เหลือ · รายการไม่ได้ทดสอบฉบับครบ = spec §11b] · ~~ค้าง: Engineer ตรวจ code r13 + output → วินสั่ง B~~ Engineer review r13 = PASS (class C ทั้งหมด · Progress Log 2026-10-21) · ~~ค้าง: วินสั่ง B~~ วินสั่ง B 10-21] → **commit v6 (~~E-24 card :91: card + `ad4_card.py` + `tp1_card.py` + tooling + `ad4_cert_out_v2/` commit เดียว~~ [แก้ 10-20] E-24 บังคับเฉพาะ card + `SPEC_SHA` ใน `ad4_card.py` commit เดียว · ผล RG14 ตามใน commit ถัดไปได้ · ~~รอวินสั่ง~~ [แก้ 10-22] ทำแล้ว: S1 `958974d` (ก่อนรัน) + result commit ผล B)** → ขั้น 3 pilot (รอวินสั่ง · [10-22] ต้องมาก่อน: โหมด pilot ใน `host19_run.py` (CMDS มีแค่ preflight/regress/rg14) + receipt ใน run dir ใหม่ — รัน regress+rg14 ใหม่ หรือ design โอน receipt = design ขั้น 3 ยังไม่เปิด · B ไม่ปลดล็อก pilot) → certify v2**) [2026-12-23: pilot · certify v2 · comparators จบ · freeze-commit ทำแล้ว · main บน .19 จบ ผ่าน accept และ execution-review] | ✅ | CLAIM-0034 |
| CE-1 ความไวของการวัดทิศบนไม้ v4 (ไม่ใช้งบ) | ✅ | CLAIM-0023 |
| DE-1 ทิศรายชั่วโมงจากตัวแปร OHLC (card 7/40) | ✅ | CLAIM-0024 |
| NL-1 คู่ของตัวแปรรายชั่วโมง (card 8/40) | ✅ | CLAIM-0025 |
| EV-1 ทิศหลังเหตุการณ์ในราคา (card 9/40) | ✅ | CLAIM-0026 |
| EV-2 ราคาข้ามเลขกลม (card 10/40) | ✅ | CLAIM-0027 |
| AL-1 การกลับทิศที่ไม่เป็นคาบ (card 11/40) | ✅ | CLAIM-0028 |
| NL-2 คู่ของตัวแปรแยกช่วงวัน (card 12/40) | ✅ | CLAIM-0029 |
| TD-1 แนวโน้มทองรายวัน (card 13/40) | ✅ | CLAIM-0030 |
| FX-1 แนวโน้มดอลลาร์รายวัน (card 14/40) | ✅ | CLAIM-0031 |
| MX-1 พันธบัตร หุ้น น้ำมันรายวัน (card 15/40) | ✅ | CLAIM-0032 |
| XA-1 ค่าเงินรายชั่วโมงและตั้งแต่ต้นวัน (card 16/40) | ✅ | CLAIM-0033 |
| RR-1 ดอกเบี้ยที่แท้จริงของสหรัฐรายวัน (card 18/40) | ✅ | CLAIM-0035 |
| MS-1 ทิศตามสภาพตลาด (card 19/40) | ✅ | CLAIM-0036 |
| JT-1 ตัวแปรรายชั่วโมงหลายตัวรวมกัน (card 20/40) | ✅ | CLAIM-0037 |
| GT-1 สามตัวแปรพร้อมกัน (card 21/40) | ✅ | CLAIM-0038 |
| SV-1 โลหะเงินรายชั่วโมงและตั้งแต่ต้นวัน (card 22/40) | ✅ | CLAIM-0039 |
| LG-1 โลหะเงินระดับไม่กี่นาที (card 23/40) | ✅ | CLAIM-0040 |
| FL-1 ค่าเงินระดับไม่กี่นาที (card 24/40) | ✅ | CLAIM-0041 |
| TK-1 ค่าเงินและเงินช่วงตลาดโตเกียว (card 25/40) | ✅ | CLAIM-0042 |
| TM-1 ช่วงเปลี่ยนเดือน (card 26/40) | ✅ | CLAIM-0043 |
| SD-1 ผลตอบแทน 1 และ 5 วันล่าสุด (card 27/40) | ✅ | CLAIM-0044 |
| BD-1 หลังวันที่ตลาดเคลื่อนแรง (card 28/40) | ✅ | CLAIM-0045 |
| DB-1 เข้าสวนหลังทองวิ่งแรงทางเดียว (card 31/40) | ✅ พักระบบ | CLAIM-0046 |
| IN-1 อินดิเคเตอร์มาตรฐานและรูปแท่ง (card 32/40) | ✅ พัก | CLAIM-0047 |
| IN-2 รวมอินดิเคเตอร์กับสภาพตลาด (card 33/40) | ✅ ปิด | CLAIM-0048 |
| MA-1 คณิตศาสตร์ของราคา (card 34/40) | ✅ ปิด | CLAIM-0049 |

## Tooling / Governance
- **Research Traceability System** [CLAIM-0011] — `Scripts/ledger_check.py` (validate + `--emit-index` + `--self-test`)
- run: `python Scripts/ledger_check.py` (validate) · `--emit-index` (regen SCRIPT INDEX skeleton) · `--self-test`
- **2026-09-03 (Win สั่ง):** นำวินัยจาก erfx.be เข้า Trellis — CLAUDE.md (phase STOP/relay-only · Phase-3 gate · provenance · surface-conflict · stale-marker · blocker-stop · FRAME) + Engineer agent **Review Protocol บังคับ + review-only (ถอด Write/Edit)** + hook signals · ต้นทาง → memory `reference-erfx-discipline-source`

## Blockers / รอ Win
- **AD-4 = B′ (ตัดสินแล้ว 09-03) · design v5 + Alt-G global rotation + Alt-2 refit ทุก fold หลัง deep review 23 รอบ (09-09)** — **commit spec `8271163` (09-09 · N11 freeze) → ขั้น 2 implement เสร็จ 09-09 (uncommitted: `Scripts/ad4_card.py` v2 · `Scripts/tp1_card.py` return_w) · regress RG1-RG13/RG15 PASS · RG7 oracle 3/3 · execution-review PASS-with-changes apply แล้ว (F1-F12)** — **RG14 raise 09-09 = spec defect (Engineer + Claude-Verify) → v6 re-entry 09-24 (card §4 RG14/§6(xiii)(b)/§7(3)(8)(12b) · SPEC_SHA ใหม่ · pilot ใหม่ตาม card :88)** — **RG14 v6b ล้มที่ w53 (เกณฑ์ n_distinct ที่ยืมจาก RG12) → Engineer probe: RG12 ties/degeneracy = spec defect ที่สอง → v6 C′ 09-24 (วินสั่ง apply · RG12 collapse-only · N5 mapping · tie-loss NON-OP · influence nan-aware · operative p ไม่เปลี่ยน) → C′-r2 09-24 (Engineer ×2 PASS-with-changes → วินสั่ง: collapse equality ตรง รหัส 0-3 · E-12(a) phase/ชนิด · E-12(b) slot ตามรหัส + แยก variant) → C′-r3 09-24 (การ์ด: E-12(a) ส่วนเติมเต็ม + stop rule · charge ต่อตัวตน test ที่ marker · ข้อผูกพัน 4a) → C′-r4 09-24 (terminal state + data hash · residual = ข้อผูกพันขั้น 4a) → C′-r5 09-24 (phase-0 ตามเหตุการณ์ · data hash ครบ · ปิดวง card) → ~~regress + RG14 PASS · receipt ครบ (Progress Log 09-24 14:38)~~ [แก้ 10-20] = closure 51d55003 · ของ 9ed0224c: regress PASS (Windows) · RG14 22/50 · [แก้ 10-22] B บน .19 ทำแล้ว (S1 `958974d` · Progress Log 2026-10-22)** — ค้าง: ~~**RG14 ครบชุดบน .19 → commit v6 (รอวินสั่ง)**~~ [แก้ 10-22: ลำดับจริง = S1 commit → RG14 บน .19 → result commit · ทำแล้ว] → ขั้น 3 pilot (~~รอวินสั่ง · ต้องมีโหมด pilot ใน runner + receipt ใน run dir ใหม่ก่อน = design ยังไม่เปิด~~ [แก้ 10-22] runner r14 (pilot/cert_v2 · spec §13) implement + Engineer PASS · ต่อ: S1 r14 → run dir ใหม่ R-A (preflight → regress → rg14) → pilot · certify v2 = serial · Progress Log 2026-10-22) [~~regress v6 (RG1-RG15 · receipt) → Engineer เฉพาะขอบเขตที่เปลี่ยน~~ 09-24 เสร็จ] → certify v2 → Claude-Verify → **วินรับทราบ Alt-G +8.6 CPU-h (A-1) / +23.2 เต็ม · OC bracket 1.35-14.9% · envelope §7.1 = technical decision บันทึกแล้ว (Rec-8 คง · influence-concentration adopt) · class-fix เข้า CLAUDE.md = วินอนุมัติ 09-06 (fold 4 ประโยค · uncommitted) · **rule (k) `ledger_check.py` = วินมอบ technical 09-08 → Claude adopt → apply แล้ว (self-test ALL PASS (count = `--self-test` output) · proof-of-fire) · ไม่มีของวินค้าง**** → ~~commit spec (ก่อนรัน v2 · same-commit sync LEDGER/Progress Log) · ขั้น 2 แก้ script scope 16 ข้อ (ขอวินตาม CRITICAL)~~ [เสร็จแล้ว: commit spec `8271163` 09-09 · ขั้น 2 implement 09-09] · ขั้น 3 certify v2 3,080 draws ~~≈ 7-10 ชม.~~ (Alt-G +33% fits · A-1 staging PRIMARY ก่อน ~~≈3-4 ชม. (34.8 CPU-h) + RG14 2.7 CPU-h (W=50)~~ · synthetic exempt) [แก้ 10-23 · Engineer F1: ค่าประมาณของเครื่องวิน 10 core · certify v2 = serial บน .19 → เวลาที่วัด = `Plan/TRELLIS-010_host19_supervisor.md` §13 X1 · R-A r14 เสร็จ → runner r15 (F5 retry CUT) ก่อน cert_v2 · Progress Log 2026-10-23] [2026-12-22: A-1 (PRIMARY c1full) รันจบ · accept STATE=PASS · `check` ซ้ำ PASS · archive A1-5 `host19_d54e50e_a1/` · Rec-4 รันซ้ำ 3 draw ตรง 3/3 (archive `probe_rec4_d54e50e/`) · `cert_report_v2` รันแล้ว = ESTIMATION · ค้าง: ~~วินตัดสิน comparators~~ comparators = Claude ตัดสินให้รันก่อน commit A (แผน freeze-commit §1) · ~~freeze-commit รอวินสั่ง~~ [2026-12-23: วินสั่งล่วงหน้าแล้ว 2026-12-22 · comparators จบ · freeze-commit ทำแล้ว · ~~ต่อไป preflight → regress → rg14 → main บน .19~~ main จบ · CLAIM-0034 · ไม่มีงานค้างของ AD-4] · ลำดับงานสด = `Plan/TRELLIS-010_continuous_tracker.md` · Progress Log 2026-12-22] · ขั้น 4a/4b ตาม rule R6
- **Stage E demo v4** — plan §E: 2 บัญชี demo แยก · HourShift=-1 · verify Friday close · ไม่มี blocker เชิง clock (Gate 0 ปิด 07-04) · residual ที่รู้: C1 overnight-hold asymmetric · C2 sim-optimism haircut ~1.2/ไม้ high-vol · **[2026-10-28 วินตัดสิน] เลื่อน demo/forward ไปหลังงานวิจัยทั้งหมดเสร็จ — ไม่ทำขนาน**
- **Stage-F decision** (ของ Win — memory 07-12 "ครอบคลุมก่อน") — options สด → LEDGER FRONTIER
- **doc stale ที่แก้แล้ว 09-03:** STATUS สถานะ/Blockers · LEDGER CLAIM-0012 วงเล็บ "clock-fix รอ Gate 0" · Progress Log entry AD-4

## EA / Modules (pre-reframe TRELLIS-003 build — frozen · ดู ARCHIVE)
- reframe เปลี่ยน focus เป็น research · EA-build roadmap/modules/locked-decisions/blockers เดิม → `ARCHIVE_prereframe.md`
