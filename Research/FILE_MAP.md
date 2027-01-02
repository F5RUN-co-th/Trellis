# แผนที่ไฟล์ของโปรเจกต์

สร้างด้วย `python Scripts/file_map.py` จากไฟล์ใน git และไฟล์ใหม่ที่ยังไม่ `git add` · ห้ามแก้ด้วยมือ · ผลวิจัยอยู่ที่ LEDGER และสมุดเท่านั้น หน้านี้บอกแค่ที่อยู่

- ชื่อกลุ่ม = คำแรกของชื่อไฟล์หรือชื่อโฟลเดอร์ เช่น `db1_gaps.py` อยู่กลุ่ม `db1`
- แถวสมุด = เลขบรรทัดใน `RESEARCH_REGISTER.md` ที่เอ่ยชื่อไฟล์ ชื่อใบ หรือเลข CLAIM ของกลุ่ม · ว่าง = ไม่มีแถวใดเอ่ยถึง
- CLAIM = เลขผลใน `TRELLIS-010_LEDGER.md` · ผ่านหรือไม่ดูที่ LEDGER เท่านั้น · CLAIM ที่หาไฟล์ไม่เจอ: ไม่มี

## งานวิจัยและเครื่องมือ 155 กลุ่ม

| กลุ่ม | เรื่อง (หัวเรื่องจากไฟล์) | ใบวิจัย | ไฟล์อยู่ที่ (จำนวน) | CLAIM | แถวสมุด |
|---|---|---|---|---|---|
| ad1 | TRELLIS-010 — Card AD-1: Adaptive/Rolling Direction Fit (design v9) | `Plan/TRELLIS-010_card_AD1_adaptive_rolling.md` | `Scripts/ad1*` (2)<br>`Scripts/ad1_src/` (6) | 0019 | 41, 150 |
| ad2 | Card AD-2 — Rolling-Recency Unconditional (adaptive frontier closure) · design v6 | `Plan/TRELLIS-010_card_AD2_flip_detector.md` | `Scripts/ad2*` (1)<br>`Scripts/ad2_cert_out/` (4) | 0020 | 42, 151 |
| ad3 | Card AD-3 — Online Regime-Flip Detector (adaptive residual สุดท้าย) · design v2 | `Plan/TRELLIS-010_card_AD3_regime_detector.md` | `Scripts/ad3*` (1) | 0021 | 43, 152 |
| ad4 | Card AD-4 — Fine-Cadence Refit (adaptive residual: refit-cadence axis) · design v3 → certify v1 = KNOWN-DEFECT (09-03) → design v4 → v5 → Alt-G/Alt-2… | `Plan/TRELLIS-010_card_AD4_fine_cadence.md` | `Research/find/ad4*` (1)<br>`Scripts/ad4*` (7)<br>`Scripts/ad4_cert_out/` (8)<br>`Scripts/ad4_cert_out_v2/` (1368) | 0034 | 44, 153 |
| al1 | AL-1 — ความสัมพันธ์ที่เพิ่งใช้ได้ ยังใช้ได้วันนี้ไหม (FROZEN 2026-12-23 · code = Scripts/al1_recency.py) | `Plan/TRELLIS-010_card_AL1_recency.md` | `Research/find/al1*` (4)<br>`Scripts/al1*` (1) | 0028 | 45, 289 |
| bd1 | Card BD-1 — หลังวันที่ตลาดเคลื่อนแรงผิดปกติ → ทิศทองวันถัดๆ ไป (DRAFT 3) | `Plan/TRELLIS-010_card_BD1_big_day.md` | `Research/find/bd1*` (14)<br>`Scripts/bd1*` (1) | 0045 | 74, 176 |
| ca1 | CA-1 — ทองขึ้นหรือลงผิดปกติในบางวันของสัปดาห์หรือบางเดือนไหม (หยุดตามกติกาโดยไม่ทดสอบ 2026-12-23: ความไวใกล้เส้น 0.80 · ไม่มีคำตอบ · ไม่ใช้ budget) | `Plan/TRELLIS-010_card_CA1_calendar.md` | `Scripts/ca1*` (1) |  | 76 |
| ce1 | CE-1 — ขนาด edge ด้านทิศที่เล็กที่สุดที่ไม้ชุดเดิมจับได้ (FROZEN ก่อนรัน · 2026-12-22) | `Plan/TRELLIS-010_card_CE1_direction_ceiling.md` | `Research/find/ce1*` (1)<br>`Research/find/ce1_85bc03b/` (7)<br>`Scripts/ce1*` (1) | 0023 | 37, 38, 39, 40, 164 |
| ct1 | CT-1 — การถือครองทองของนักเก็งกำไร (COT) ทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มของทองและดอลลาร์ไหม (หยุดตามกติกาโดยไม่ทดสอบ 2026-12-23: ความไว 0.69 / 0.7… | `Plan/TRELLIS-010_card_CT1_positions.md` | `Scripts/ct1*` (1) |  | 77 |
| db1 | DB-1 — เข้าสวนหลังทองวิ่งแรงทางเดียว (FREEZE · 2026-12-26 · เปิดผลแล้ว) | `Plan/TRELLIS-010_card_DB1_drift_fade.md` | `Research/find/db1*` (2)<br>`Research/need_accuracy/db1*` (32)<br>`Scripts/db1*` (2) | 0046 | 183, 184, 185, 186, 188, 189, 192, 193, 194, 195, 208, 210, 211, 218 |
| de1 | DE-1 — ทิศจนถึงสิ้นวันจากตัวแปร OHLC ณ ทุกชั่วโมง (FROZEN · 2026-12-22 · code = DRAFT 4 ddd3308) | `Plan/TRELLIS-010_card_DE1_hourly_direction.md` | `Research/find/de1*` (6)<br>`Scripts/de1*` (2) | 0024 | 46, 47, 48, 49, 50, 89, 124, 171, 172, 174, 178, 294 |
| de2 | DE-2 — ยืนยัน posrange ช่วง 12–16 บนข้อมูลที่ไม่เคยเห็น (สมมติฐานตรึง 2026-12-22 · ยังไม่กำหนดข้อมูล) | `Plan/TRELLIS-010_card_DE2_posrange_confirm.md` | `Research/find/de2*` (6) |  | 124 |
| ev1 | EV-1 — รูปแบบเหตุการณ์ในราคาทายทิศได้ไหม (FROZEN 2026-12-23 · code = Scripts/ev1_events.py) | `Plan/TRELLIS-010_card_EV1_events.md` | `Research/find/ev1*` (9)<br>`Scripts/ev1*` (2) | 0026 | 28, 58, 59, 60, 61, 62, 63, 64, 65, 66, 85, 122, 173, 183 |
| ev2 | EV-2 — ข้ามเลขกลมครั้งแรกของวัน แล้วไปต่อไหม (FROZEN 2026-12-23 · สมมติฐานลงทะเบียนก่อนเปิดผล test ของ EV-1) | `Plan/TRELLIS-010_card_EV2_first_crossing.md` | `Research/find/ev2*` (2)<br>`Scripts/ev2*` (1) | 0027 | 58, 123, 171 |
| fd1 | Card FD-1 — ผลตอบแทนล่าสุดของทองเอง → ทิศทองในวันแรกหลังสัญญาณ | `Plan/TRELLIS-010_card_FD1_first_day.md` | `Research/find/fd1*` (4) |  | 73 |
| fl1 | FL-1 — ค่าเงินขยับห่างจากทองในไม่กี่นาทีล่าสุด แล้วทองตามใน 15–60 นาทีไหม (DRAFT 1 · 2026-12-24 · code Scripts/fl1_fx_lead.py) | `Plan/TRELLIS-010_card_FL1_fx_lead.md` | `Research/find/fl1*` (16)<br>`Scripts/fl1*` (1) | 0041 | 78, 79, 80, 83, 171, 250, 297, 314 |
| fx1 | FX-1 — แนวโน้มของดอลลาร์ทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มของทองเองไหม (FROZEN 2026-12-23) | `Plan/TRELLIS-010_card_FX1_dollar_lead.md` | `Research/find/fx1*` (3)<br>`Scripts/fx1*` (1) | 0031 | 69, 176 |
| ga1 | GA-1 — ทดสอบข้อค้างในสมุดทุกแถวที่ทดสอบได้กับทองจริงในครั้งเดียว (2026-12-28) | `Plan/TRELLIS-010_card_GA1_all_open_rows.md` | `Scripts/ga1*` (1) |  | 42, 46, 56, 58, 60, 61, 62, 64, 65, 68, 69, 70, 72, 74, 77, 79, 90, 122, 123, 124, 172, 175, 189, 236, 240, 241, 250, 265, 266, 297, 306, 316, 317, 319, 323, 328, 340, 341, 344, 345, 349 |
| gt1 | GT-1 — ทิศทองจนถึงสิ้นวันขึ้นกับตัวแปรสามตัวพร้อมกันไหม (DRAFT 3) | `Plan/TRELLIS-010_card_GT1_triples.md` | `Research/find/gt1*` (8)<br>`Scripts/gt1*` (1) | 0038 | 55, 171 |
| in1 | IN-1 — อินดิเคเตอร์มาตรฐานบอกทิศทองได้พอไหม (2026-12-26) | `Plan/TRELLIS-010_card_IN1_indicators.md` | `Research/find/in1*` (2)<br>`Research/need_accuracy/in1*` (5)<br>`Scripts/in1*` (3) | 0047 | 229, 230, 231, 232, 235, 236, 237, 238, 240, 266, 292, 307, 315, 316, 317, 322, 324, 328, 331 |
| in2 | IN-2 — รวมอินดิเคเตอร์หลายตัวข้ามกรอบเวลากับสภาพตลาด บอกทิศทองถึงเส้นรอดไหม (2026-12-26) | `Plan/TRELLIS-010_card_IN2_combo.md` | `Research/find/in2*` (4)<br>`Research/need_accuracy/in2*` (1)<br>`Scripts/in2*` (1) | 0048 | 51, 52, 53, 55, 209, 232, 233, 236, 238, 265, 266, 268, 292, 322 |
| jt1 | JT-1 — ตัวแปรรายชั่วโมงหลายตัวรวมกันบอกทิศทองจนถึงสิ้นวันได้ไหม (DRAFT 5) | `Plan/TRELLIS-010_card_JT1_joint.md` | `Research/find/jt1*` (8)<br>`Scripts/jt1*` (1) | 0037 | 53, 171, 178 |
| lg1 | LG-1 — เงินขยับห่างจากทองในไม่กี่นาทีล่าสุด แล้วทองตามใน 15–60 นาทีไหม (DRAFT 2 · 2026-12-24 · code Scripts/lg1_lead.py) | `Plan/TRELLIS-010_card_LG1_silver_lead.md` | `Research/find/lg1*` (13)<br>`Scripts/lg1*` (1) | 0040 | 81, 82 |
| ma1 | MA-1 — คณิตศาสตร์ของราคา: สภาพของการวิ่ง อดีตที่คล้ายกัน เรียนหลายตลาด และสูตรกลายพันธุ์ บอกทิศทองถึงเส้นรอดไหม (2026-12-27) | `Plan/TRELLIS-010_card_MA1_math.md` | `Research/find/ma1*` (6)<br>`Research/need_accuracy/ma1*` (1)<br>`Research/need_accuracy/ma1_gate/` (9) | 0049 | 19, 35, 48, 51, 52, 55, 56, 103, 104, 209, 238, 240, 241, 251, 253, 254, 256, 257, 266, 292, 307, 315, 317, 318, 319, 322, 323, 326, 328, 330 |
| ms1 | MS-1 — ทิศที่ตัวแปรรายชั่วโมงบอก ขึ้นกับสภาพตลาดหลายวันไหม (DRAFT 4 · 2026-12-23) | `Plan/TRELLIS-010_card_MS1_market_state.md` | `Research/find/ms1*` (13)<br>`Scripts/ms1*` (1) | 0036 | 56, 57, 171, 178 |
| ms2 | MS-2 — โมเมนตัมระหว่างวันของทองอ่อนลงเมื่อความผันผวน 20 วันสูง (ทดสอบบนข้อมูลที่ไม่เคยใช้กับตัวแปรรายชั่วโมง) | `Plan/TRELLIS-010_card_MS2_vol_momentum.md` | `Research/find/ms2*` (7) |  | 57 |
| mx1 | MX-1 — แนวโน้มของดอกเบี้ย หุ้น หรือน้ำมันทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มของทองและดอลลาร์ไหม (FROZEN 2026-12-23) | `Plan/TRELLIS-010_card_MX1_macro_trend.md` | `Research/find/mx1*` (2)<br>`Scripts/mx1*` (1) | 0032 | 70, 90 |
| nl1 | NL-1 — ทิศจนถึงสิ้นวันขึ้นกับตัวแปรสองตัวพร้อมกันไหม (FROZEN · 2026-12-22 · code b7d25cd) | `Plan/TRELLIS-010_card_NL1_pairs.md` | `Research/find/nl1*` (4)<br>`Scripts/nl1*` (1) | 0025 | 51, 171, 178 |
| nl2 | NL-2 — คู่ของตัวแปรทายทิศได้เฉพาะบางช่วงของวันไหม (FROZEN 2026-12-23) | `Plan/TRELLIS-010_card_NL2_windows.md` | `Research/find/nl2*` (6)<br>`Scripts/nl2*` (1) | 0029 | 52, 171, 178 |
| nm1 | NM-1 — อดีตที่คล้ายกัน · เรียนหลายตลาด · สูตรกลายพันธุ์ บอกทิศทองถึงเส้นรอดไหม (2026-12-27) | `Plan/TRELLIS-010_card_NM1_newmath.md` |  |  |  |
| pm1 | PM-1 — ราคาวิ่งมาอย่างไร บอกได้ไหมว่าจะไปต่อหรือกลับ ถึงเส้นรอดไหม (2026-12-27) | `Plan/TRELLIS-010_card_PM1_path.md` | `Research/need_accuracy/pm1*` (1) |  |  |
| rr1 | RR-1 — ดอกเบี้ยที่แท้จริงต่ำ บอกว่าทองจะขึ้นวันถัดไปไหม (DRAFT 5 · 2026-12-23) | `Plan/TRELLIS-010_card_RR1_real_era.md` | `Research/find/rr1*` (15)<br>`Scripts/rr1*` (1) | 0035 | 71 |
| sd1 | SD-1 — ผลตอบแทน 1 หรือ 5 วันล่าสุดของทอง ดอลลาร์ ดอกเบี้ย หุ้น หรือน้ำมัน ทายทิศทองช่วง fixing วัน i+1 ถึง i+2 (เว้นหนึ่งวัน) ได้ไหม (ฉบับ freeze · 20… | `Plan/TRELLIS-010_card_SD1_short_daily.md` | `Research/find/sd1*` (19)<br>`Scripts/sd1*` (1) | 0044 | 72, 176 |
| sv1 | SV-1 — โลหะเงินบอกทิศทองในชั่วโมงถัดไปถึงสิ้นวัน เพิ่มจากส่วนเชิงเส้นของตัวแปรทองไหม (DRAFT 3 · 2026-12-23) | `Plan/TRELLIS-010_card_SV1_intraday_silver.md` | `Research/find/sv1*` (12)<br>`Scripts/sv1*` (1) | 0039 | 81, 84, 178 |
| td1 | TD-1 — แนวโน้ม 1–12 เดือนทายทิศของทองวันถัดไปได้ไหม (FROZEN 2026-12-23) | `Plan/TRELLIS-010_card_TD1_daily_trend.md` | `Research/find/td1*` (1)<br>`Scripts/td1*` (1) | 0030 | 68, 176 |
| tk1 | TK-1 — ช่วงตลาดโตเกียว ค่าเงินหรือเงินขยับห่างจากทอง แล้วทองตามใน 60 หรือ 240 นาทีไหม (DRAFT 3 · 2026-12-24 · code Scripts/tk1_tokyo.py) | `Plan/TRELLIS-010_card_TK1_tokyo.md` | `Research/find/tk1*` (16)<br>`Scripts/tk1*` (1) | 0042 | 83, 174, 292 |
| tm1 | TM-1 — ทองขึ้นหรือลงผิดปกติในช่วงเปลี่ยนเดือนไหม (DRAFT 3 · 2026-12-24 · code Scripts/tm1_turn_of_month.py) | `Plan/TRELLIS-010_card_TM1_turn_of_month.md` | `Research/find/tm1*` (10)<br>`Scripts/tm1*` (1) | 0043 | 75 |
| xa1 | XA-1 — ค่าเงินบอกทิศทองในชั่วโมงถัดไปถึงสิ้นวัน เพิ่มจากส่วนเชิงเส้นของตัวแปรทองไหม (2026-12-23) | `Plan/TRELLIS-010_card_XA1_intraday_fx.md` | `Research/find/xa1*` (11)<br>`Scripts/xa1*` (1) | 0033 | 78, 178 |
| archive | archive_check — archive gate (ก)–(ง) + ตรวจโครงสร้าง chunk ของ archive ใต้ Scripts/ad4_cert_out_v2/ (spec Plan/TRELLIS-010_host19_supervisor.md |  | `Scripts/archive*` (1) |  |  |
| asian | asian_bo_sim.py — Asian-High Breakout (long-only trend continuation) · M1 execution |  | `Scripts/asian*` (1) |  |  |
| ask | ask_minutes — tick EET (ms, bid, ask) → ต่อนาที: ask open, ask high, bid open, bid high · เทียบ bid กับไฟล์ M1 เดิม · SEARCH 2012–2020 เท่านั้น |  | `Research/find/ask*` (2)<br>`Scripts/ask*` (2) |  | 159 |
| askstop | askstop_cards — ผลของ stop ฝั่ง SHORT ที่แก้แล้วต่อใบที่ใช้ผลของ DE-1 (post-hoc บน SEARCH · ไม่คิดงบ · ไม่ตัดสินใหม่) |  | `Research/find/askstop*` (13) |  | 143 |
| audit2 | audit2b step 1: rebuild the 17 gold features, 11 prior-day features and long/short outcome from raw M1. Imports nothing from the project. |  | `Research/find/audit2*` (18) |  |  |
| audit3 | ผลดิบที่เก็บเพิ่มจากการตรวจทั้ง session (25 ธ.ค. 2026) |  | `Research/find/audit3_raw/` (122) |  | 16, 17, 117, 118, 120 |
| brain | brain_v1_ceiling.py — TRELLIS-010D · WS-1 ขั้น D-0 (overlay regressions) + D-0.5 |  | `Scripts/brain*` (2) |  |  |
| c6 | c6_poke_features.py — TRELLIS-010 Stage C · Card C6 infra: pre-break poke/sweep |  | `Scripts/c6*` (1) |  |  |
| c7 | c7_tick_features.py — TRELLIS-010 Stage C · Card C7 infra v2 (แก้ตาม Engineer |  | `Scripts/c7*` (1) |  |  |
| c9 | c9_dc_features.py — TRELLIS-010 Stage C · Card C9 infra: Directional-Change state |  | `Scripts/c9*` (1) |  |  |
| c10 | c10_ms_features.py — TRELLIS-010D · WS-2: Market-Structure state (HH/HL/LH/LL จาก |  | `Scripts/c10*` (1) |  |  |
| capital | capital_all — ทุนที่ต้องมีจึงรอด (0.01 lot · โอกาสล้างใน 5 ปีไม่เกิน 2%) ของผลเก่าทุกช่องที่มีเลขพอ สรุปต่อเรื่อง · ไม่เปิดราคา อ่านเฉพาะผลที่บันทึกแล… |  | `Research/need_accuracy/capital*` (2) |  | 238 |
| card | card_scan.py v15 — (K) fail-closed + N10 docstring ad4_card + freeze-guard (รอบ 23) · v14 (J)v2 ast+value · (K) record-sha · require≥1 4 key · pointer… |  | `Scripts/card*` (2) |  |  |
| causes | รายการเหตุ: เปิดกับทองปี 2012–2020 ไปแล้วกี่ครั้ง (28 ธ.ค. 2026) |  | `Research/need_accuracy/causes*` (1) |  | 276 |
| cert | cert_plan — ตัวเลือก chunk ถัดไป + ตรวจความครบของ certify v2 ขั้น A-1 (PRIMARY c1full) และ comparators (c1restr · blk7 · freeze-commit plan §1 C1) บน… |  | `Scripts/cert*` (2) |  |  |
| claim | ไม่มีหัวเรื่องในไฟล์ |  | `Research/need_accuracy/claim*` (2) |  |  |
| clock2003 | ไม่มีหัวเรื่องในไฟล์ |  | `Research/find/clock2003*` (2) |  | 188 |
| clock2003b | ไม่มีหัวเรื่องในไฟล์ |  | `Research/find/clock2003b*` (2) |  | 188 |
| closed | ไม่มีหัวเรื่องในไฟล์ |  | `Research/find/closed*` (1) |  |  |
| daily | daily_hac — ตรวจความทนทานของ CLAIM-0030 (TD-1), 0031 (FX-1), 0032 (MX-1) เมื่อตัวหารของ t รวมสหสัมพันธ์ของคะแนน 5 วัน (Bartlett) ทั้งค่าจริงและ null ·… |  | `Research/find/daily*` (2) |  |  |
| deploy | ไม่มีหัวเรื่องในไฟล์ |  | `Scripts/deploy*` (1) |  |  |
| diag | diag_analyze.py — วิเคราะห์ per-basket diagnostic CSV จาก TrellisDiag.mqh (TRELLIS-DIAG) |  | `Scripts/diag*` (1) |  | 140 |
| dir | dir_features.py — TRELLIS-010 · shared as-of feature builder (single source · CLAUDE rule 3) |  | `Scripts/dir*` (1) |  |  |
| direction | direction_at_real_exit.py — TRELLIS-010 · DIRECTION prediction ที่ EXIT จริงของ engine (walk-exit) |  | `Scripts/direction*` (3) | 0005, 0006, 0010 | 15, 33, 34, 37, 111, 139, 166, 171 |
| discovery | discovery_probe.py — TRELLIS-010 v3 Step 2 · DISCOVERY probe v0 |  | `Scripts/discovery*` (1) | 0004 | 17, 118, 119 |
| dual | dual_asian_sim.py — CANONICAL sim ของ Trellis v4.00 (ตรง Trellis.mq5 ทุกเงื่อนไข) |  | `Scripts/dual*` (1) | 0012 | 14, 110 |
| edge | edge_bar_mc.py — TRELLIS-010 v3 Step 1 · system-of-record ของ ruin / edge-bar |  | `Scripts/edge*` (3) | 0001 | 19, 67, 103, 104, 117, 143, 144, 154 |
| eng11 | ENG11 (synthetic · toy-moment MC · no real data · no P&L): |  | `Scripts/eng11*` (2) |  |  |
| eng16 | KS+ eligibility instrument ตาม card AD-4 §0 N2 — authority เดียวของ t / achieved false-flag / OC (script-owned) |  | `Scripts/eng16*` (1) |  |  |
| entry | entry_features.py — Phase B ขั้น B: feature discrimination ที่ 1,576 entries จริง |  | `Scripts/entry*` (2) |  |  |
| es1 | es1_card.py — TRELLIS-010 · Card ES-1: intraday event-stream (DC multi-scale) direction-at-real-exit |  | `Scripts/es1*` (1) | 0017 | 39, 165 |
| es2 | es2_card.py — TRELLIS-010 · Card ES-2: tick-DC event-stream direction-at-real-exit |  | `Scripts/es2*` (2) | 0018 | 40 |
| exhaustion | exhaustion_fade.py — TRELLIS-010 v3 Step 2 · exhaustion-entry FADE (mechanism-fade v0) |  | `Scripts/exhaustion*` (1) | 0003 | 18, 121 |
| exness | exness_spread.py — spread ทองรายชั่วโมงและราคาล่าสุดหนึ่งค่าจากไฟล์ history ของ MT5 (Exness XAUUSDm ปี 2026) สำหรับใบ DB-1 |  | `Research/need_accuracy/exness*` (2) |  | 211, 292 |
| exportm1 | ไม่มีหัวเรื่องในไฟล์ |  | `Scripts/ExportM1*` (1) |  |  |
| fade | fade_dataset.py — TRELLIS-010 v3 Step 2 · EdgeDistribution + mirror-fade kill-test |  | `Scripts/fade*` (1) | 0003 | 18, 121 |
| fair | รื้อคำตัดสินที่อาจไม่ยุติธรรม (เริ่ม 27 ธ.ค. 2026 23:57 · วินสั่ง) |  | `Research/need_accuracy/fair*` (1) |  | 269 |
| file | Which files belong to which piece of research: writes Research/FILE_MAP.md from the files of the repo (new ones too, ignored ones not). |  | `Scripts/file*` (1) |  |  |
| ga2 | D4: สัญญาณเตือนไวแค่ไหน (ตัวเลขสุ่ม ไม่ใช่ทองจริง) |  | `Research/ga2/` (92) |  | 43, 152, 350, 351 |
| gate | ด่านกระดาษ §4: C แบบถือสั้น (สวนการเคลื่อนตั้งแต่เปิดวัน ช่วง 02–05 server) |  | `Research/need_accuracy/gate*` (14)<br>`Scripts/gate*` (3) | 0007, 0008 | 33, 34, 35, 36, 87, 174, 183, 189, 190, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 209, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 224, 225, 226, 227, 228 |
| gate1 | gate1_mi_ceiling.py — TRELLIS-010 v3 · Gate B step-1 = MI-CEILING (v2 · Engineer-FAIL-fixed) |  | `Scripts/gate1*` (1) | 0007 | 33, 34, 35, 87 |
| gate2 | gate2_population.py — TRELLIS-010 v3 · (2) POPULATION constraint test |  | `Scripts/gate2*` (1) | 0007 | 33, 34, 35, 87 |
| goal | goal_measure.py — ตัววัดเป้าหมายของวิน รับไม้จากกติกาใดก็ได้ |  | `Scripts/goal*` (1) |  | 168 |
| grid | TRELLIS — grid_sim: basket engine (reusable) สำหรับ Stage 0 sim |  | `Scripts/grid*` (1) |  |  |
| h0 | h0_card1_rv.py — TRELLIS-010 Stage H0 · Hypothesis Card #1 (test budget 1/40) |  | `Scripts/h0*` (10) |  |  |
| hold | ไม่มีหัวเรื่องในไฟล์ |  | `Research/need_accuracy/hold*` (2) |  |  |
| holdout | holdout_exness.py — TRELLIS-010 Stage 0 (E): re-derive FULL HOLDOUT บน Exness feed |  | `Scripts/holdout*` (1) | 0012 | 14, 110 |
| host19 | host19_accept — จัดสถานะของ series บน .19 (regress/RG14 + post-B pilot/cert_v2) ตามตาราง state ที่ลงทะเบียนไว้ (Progress Log 2026-10-20 · spec §13) |  | `Scripts/host19*` (9)<br>`Scripts/host19_ref/` (2) |  |  |
| jm1 | jm1_feasible — ก่อนเขียน card: ถ้าสัญญาณอ่อนกระจายอยู่ในตัวแปรรายชั่วโมงหลายตัว ตัวทำนายรวมแบบเดินหน้า (ridge · ใช้เฉพาะวันก่อนหน้า) จับได้ดีกว่าการทด… |  | `Research/find/jm1*` (1) |  | 54 |
| jm2 | jm2_feasible — ต่อจาก jm1_feasible: ทดสอบทุกตัวแปรร่วมกันทั้งช่วง (ไม่เดินหน้า) จับสัญญาณอ่อนที่กระจายได้ดีกว่าการทดสอบทีละตัวแปรไหม |  | `Research/find/jm2*` (2) |  |  |
| jt2 | jt2_feasible — ก่อนเขียน card JT-1: ทดสอบผลคูณทุกคู่ของตัวแปรร่วมกัน (153 คู่ รวมกำลังสอง) หลังหักตัวแปรเดี่ยว 17 ตัว ไวและรั่วเท่าไร |  | `Research/find/jt2*` (2) |  |  |
| ks | SUPERSEDED READING [E1 รอบ 21] — KS+ threshold/OC ด้วย float path (F_emp − x) · ให้ P(KS+ > t) = 4.856% ≠ integer-lattice 4.74% |  | `Scripts/ks*` (1) |  |  |
| layer0 | TRELLIS Stage 0 — Layer 0: Model-free Mean-Reversion Pre-Gate |  | `Scripts/layer0*` (1) |  |  |
| layer1 | TRELLIS Stage 0 — Layer 1: Null-data 3-way Calibration |  | `Scripts/layer1*` (1) |  |  |
| layer2 | TRELLIS Stage 0 — Layer 2: Random-entry Baseline vs Pullback (real Gold) |  | `Scripts/layer2*` (1) |  | 106, 157 |
| layer2b | TRELLIS Stage 0 — Layer 2b: Null-test ของ run_grid_bars (วัด V-shape artifact) |  | `Scripts/layer2b*` (1) |  | 162 |
| ledger | ledger_check.py — TRELLIS-010 Research-Traceability validator + index emitter |  | `Scripts/ledger*` (1) | 0011 | 167 |
| m4 | ตรวจซ้ำแยกจาก m4_news_spread: นาฬิกาจาก zoneinfo · ตารางแบบ dict · ไม่พิมพ์ทิศ |  | `Research/find/m4*` (2)<br>`Research/need_accuracy/m4*` (2) |  | 262, 263 |
| magnitude | magnitude_at_trigger.py — TRELLIS-010 · CLAIM-0014: at-trigger magnitude rank บน realizable population |  | `Scripts/magnitude*` (1) | 0014 | 88, 149 |
| mr | mr_sim.py — Phase B ขั้น C: bar-level sim ของ |  | `Scripts/mr*` (1) |  | 102 |
| mut | mutation battery v10 (รอบ 23: +(K) ลบ :149/:148/ซ่อน dir · +--require-pin ×2 · counter 23) (รอบ 22: mirror +ad4_cert_out · (K) token drift · (J) dry-r… |  | `Scripts/mut*` (1) |  |  |
| n1 | n1_alone.py — นับว่าทองวิ่งแรงขณะที่ค่าเงินไม่ขยับผิดปกติกี่ครั้ง (นิยาม: Research/need_accuracy/gate_n1_alone.md) · ไม่พิมพ์และไม่เก็บทิศหลังเข้า · ไ… |  | `Research/need_accuracy/n1*` (4) |  | 189, 191 |
| need | ความแม่นขั้นต่ำที่ทำให้ทุน $100 รอด (โอกาสล้างใน 5 ปี < 2%) ไม้สมมติ 1:1 ไม่ขึ้นต่อกัน lot 0.01 · ไม่ใช้ราคาจริง |  | `Research/need_accuracy/need*` (2) |  | 170, 171 |
| of1 | แผน OF-1: แรงซื้อขายจริงบอกทิศทองได้นานพอไหม (หาหลักฐานบนกระดาษ) |  | `Research/need_accuracy/of1*` (6) |  | 177 |
| open | แถวในสมุดที่ยังไม่จบ ติดอะไรอยู่ (28 ธ.ค. 2026) |  | `Research/need_accuracy/open*` (1) |  |  |
| openrows | openrows — พิมพ์ทุกแถวของ CURRENT FRONTIER, not-yet-supported ของทุก CLAIM และทุกแถวใน §ข ของ tracker · ไม่กรองด้วยคำ เพราะคำว่า |  | `Research/find/openrows*` (1) |  |  |
| opportunity | opportunity_unit.py — TRELLIS-010 v3 Step 1 · Canonical Opportunity Unit |  | `Scripts/opportunity*` (5) | 0001, 0002, 0004, 0013 | 16, 17, 87, 118, 119, 120, 143, 144, 149 |
| p200k | ไม่มีหัวเรื่องในไฟล์ |  | `Research/find/p200k*` (1) |  |  |
| paper | ไม่มีหัวเรื่องในไฟล์ |  | `Research/need_accuracy/paper*` (2) |  | 172, 173, 174, 176 |
| pin | pin_ad4.py — seal/check tool ของ pin block ใน Scripts/ad4_card.py (card AD-4 §7(11)(12)(12b) · §0 N2 · N11 freeze) |  | `Scripts/pin*` (1) |  |  |
| proof | ไม่มีหัวเรื่องในไฟล์ |  | `Research/find/proof*` (1) |  |  |
| queue | ตรวจผล 0023 เทียบ csv เดิม s0-s5 (17840 โลก) · exit 0 = ผ่าน |  | `Research/find/queue_1225/` (29) |  |  |
| r3 | วัดเหตุการณ์ "ทองวิ่งแรงทางเดียว" แบบไม่ดูทิศ (ตรึงก่อนเปิดราคา · 26 ธ.ค. 2026 · ฉบับหลัง Engineer ตรวจ) |  | `Research/need_accuracy/r3*` (15) |  | 178, 179, 180, 181, 182, 183, 266 |
| r5 | แผนรอบหาเหตุใหม่ที่ 5 (เริ่ม 26 ธ.ค. 2026 18:08 · ตรึงก่อนค้น) |  | `Research/need_accuracy/r5*` (4) |  | 208 |
| r6 | แผนรอบหาเหตุใหม่ที่ 6 (เริ่ม 26 ธ.ค. 2026 20:05 · ตรึงก่อนค้น) |  | `Research/need_accuracy/r6*` (1) |  |  |
| r7 | แผนรอบหาเหตุใหม่ที่ 7 (เริ่ม 26 ธ.ค. 2026 20:23 · ตรึงก่อนค้น · เกณฑ์แก้ 20:27 ตาม Engineer ก่อนเห็นผลของผู้ค้น ฑ6.95) |  | `Research/need_accuracy/r7*` (3) |  | 305 |
| r8 | แผนรอบหาเหตุใหม่ที่ 8 (26 ธ.ค. 2026 20:46 · ตรึงก่อนค้น · เหตุและทิศแก้ 20:50 ตาม Engineer ฑ6.98 ระหว่างที่ผู้ค้นเริ่มแล้ว ผู้ค้นต้องรายงานว่าเห็นอะไร… |  | `Research/need_accuracy/r8*` (5) |  | 223, 224, 225 |
| r9 | แผนรอบหาเหตุใหม่ที่ 9 (26 ธ.ค. 2026 · ตรึงก่อนค้น · Engineer PASS-with-changes แก้ T1–T5 แล้ว ฑ6.112) |  | `Research/find/r9*` (2)<br>`Research/need_accuracy/r9*` (7) |  | 232, 234, 257 |
| r10 | ต่อยอดอินดิเคเตอร์: วิธีออก เวลาถือ และค่าตั้ง (26 ธ.ค. 2026 22:58 · ตรึงเกณฑ์ก่อนคำนวณ) |  | `Research/need_accuracy/r10*` (8) |  | 235, 236, 237, 238, 239 |
| r11 | คณิตศาสตร์ของราคา: เงื่อนไขของกำไร และแนวทางใหม่ (27 ธ.ค. 2026 01:12 · ร่าง 6: กติกาตรงทีละสภาพ และต้นไม้ที่รวมทุกสภาพ) |  | `Research/need_accuracy/r11*` (5) |  | 240 |
| r12 | คณิตศาสตร์ที่ยังไม่เคยลอง: อดีตที่คล้ายกัน · เรียนหลายตลาด · สูตรกลายพันธุ์ (27 ธ.ค. 2026 · ร่าง 4 · กติกา §3–§5 ตรึงแล้ว) |  | `Research/need_accuracy/r12*` (7) |  | 241 |
| r13 | r13_open — ใบ MA-1: เปิดผลครั้งเดียวของ 108 ช่อง = r11_cells 100 ช่อง (สภาพของการวิ่ง 96 + ต้นไม้ 4) และ r12_cells 8 ช่อง (ขึ้นต้น |  | `Research/need_accuracy/r13*` (2)<br>`Scripts/r13*` (1) | 0049 | 19, 35, 48, 56, 103, 104, 238, 240, 241, 253, 254 |
| r14 | คณิตศาสตร์ รอบต่อยอดใหม่: เรียนกฎของราคาจากหลายสิบตลาด แล้วใช้กับทอง (27 ธ.ค. 2026 · ร่าง 9 · Engineer PASS code และเกณฑ์ ฑ6.190) |  | `Research/find/r14*` (2)<br>`Research/need_accuracy/r14*` (15) | 0050 | 242, 251, 252, 256 |
| r15 | r15_paths — คิดบนกระดาษ ไม่อ่านราคา: ต1 v4 + รอย่อ ต้องลดความแกว่งเท่าไร · ต2 รวมสัญญาณอิสระต้องกี่ตัว ที่ทุน $100 ล้างไม่เกิน 2% ใน 5 ปี |  | `Research/need_accuracy/r15*` (2) |  | 125, 257 |
| r16 | r16_combine — ต้องมีข้อมูลนอกรูปราคาแรงเท่าไร จึงรวมกันแล้วถึง r 0.040 (คิดจากเลขที่บันทึกแล้ว ไม่เปิดราคา) |  | `Research/need_accuracy/r16*` (2) |  | 250 |
| r17 | r17 — กติกาวันโกโทบิของเยนแรงพอให้ทองถึงเส้นของทุน $100 ไหม |  | `Research/need_accuracy/r17*` (10) |  | 246 |
| r18 | r18_gap — ช่องว่างราคาตอนเปิดของทองเซี่ยงไฮ้กลับตัวใน 5 นาที (r −0.128 จากบล็อก) ถ้าเกิดกับทองโลกเต็มแรง ถึงเส้นของทุน $100 ไหม |  | `Research/need_accuracy/r18*` (2) |  | 245 |
| r19 | r19_control — ถ้าคุมไม้ด้วยกติกาตามทุนแบบหนึ่ง (เข้า ถือต่อ กลับฝั่ง ออก ตามสัญญาณและทุน · ไม่ใช่กติกาที่ดีที่สุดเท่าที่เป็นไปได้) แรงของสัญญาณที่ทุน… |  | `Research/need_accuracy/r19*` (8) |  | 264, 265, 266, 267 |
| r20 | r20_label — สอนโมเดลด้วยเฉลยที่สั้นลงและจุดเรียนที่ถี่ขึ้น ได้แรงต่อไม้เพิ่มไหม เมื่อจำนวนปีของข้อมูลเท่าเดิม |  | `Research/need_accuracy/r20*` (7) |  | 268 |
| r21 | สอนโมเดลด้วยเฉลยสั้นและจุดเรียนถี่: ใช้ได้กับทองจริงไหม (28 ธ.ค. 2026 · ร่าง 2 · ไม่เปิด) |  | `Research/need_accuracy/r21*` (1) |  | 268 |
| r22 | เลือกไม้เข้มตอนทุนน้อย แล้วเข้าถี่ขึ้นเมื่อทุนโต: ได้ทั้งรอดและกำไรไหม (28 ธ.ค. 2026 · ร่าง 3) |  | `Research/need_accuracy/r22*` (3) |  | 242 |
| r23 | r23_hold60 — ราคาอยู่สูงในกรอบวัน 12–16 ถ้าถือ 60 นาทีแทนถึงสิ้นวัน ต้องได้ผลกี่ส่วนในชั่วโมงแรกจึงถึงเส้น · คิดบนกระดาษ ไม่เปิดราคา |  | `Research/find/r23*` (2) |  | 47 |
| r24 | สายหา รอบ 10: แรงที่รู้เวลาและทิศล่วงหน้า (28 ธ.ค. 2026 · จดก่อนค้น) |  | `Research/need_accuracy/r24*` (1) |  | 270, 271, 272, 273, 274, 275 |
| r25 | สายหา รอบ 11: เริ่มจากเส้นที่ต้องถึง แล้วหาหลักฐานบนทองที่ถึงเส้น (28 ธ.ค. 2026 · จดก่อนค้น) |  | `Research/need_accuracy/r25*` (1) |  | 276, 277, 278 |
| r26 | แนวคิดจากทีม SE [M12] และผลด่านไม่ดูทิศ (28 ธ.ค. 2026) |  | `Research/need_accuracy/r26*` (26)<br>`Research/need_accuracy/r26_ruin/` (10) |  | 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 332, 333 |
| r27 | แผน [M13]: คณิตศาสตร์ รอบวิเคราะห์เชิงลึกแยกสี่มุม (วินสั่ง 28 ธ.ค. 2026 · ครั้งที่หก) |  | `Research/need_accuracy/r27*` (7)<br>`Research/need_accuracy/r27_s2/` (10)<br>`Research/need_accuracy/r27_s3/` (22) |  | 295, 296, 299, 301, 302, 303, 304 |
| r28 | t3 J power study - criteria, written 28 Dec 2026 before any run of j_sim.py / j_fit.py |  | `Research/need_accuracy/r28*` (1)<br>`Research/need_accuracy/r28/` (113) |  | 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 323, 324, 325, 326, 327, 328, 329, 330, 333 |
| r29 | สิ่งที่แจ้งวินก่อนเปิดทอง GA-1 (คู่กับตารางกำไรเล็กสุดที่จับได้) |  | `Research/need_accuracy/r29*` (8)<br>`Research/need_accuracy/r29/` (45)<br>`Research/need_accuracy/r29_second/` (98)<br>`Research/need_accuracy/r29_sources/` (8) |  | 69, 77, 79, 168, 293, 336, 337, 338, 343, 344, 345, 346, 347, 348, 349 |
| r30 | แผนออกแบบระบบที่แข็งแกร่งกว่า B (r30) |  | `Research/need_accuracy/r30*` (1) |  | 340, 341 |
| r31 | ข้อมูลนอกทองที่สูตรของ GA-1 ใช้: มีปีข้อสอบไหม และ EA อ่านสดได้ไหม (1 ม.ค. 2027 · เงื่อนไขข้อ 10 ของ card GA-1 §3) |  | `Research/need_accuracy/r31*` (2) |  | 169, 188, 339 |
| recount | นับช่องที่ |  | `Research/need_accuracy/recount*` (2) |  | 229, 233, 241, 253 |
| register | register_find.py — ค้นสมุดงานวิจัยก่อนเริ่มงาน และตรวจว่าสมุดครบ |  | `Scripts/register*` (1) |  |  |
| review | review_gate — ตรวจบันทึกการ review ก่อนเปิดผล (test) ของ card ฝั่งหา · บันทึกไม่ครบหรือไม่ตรงกับ code บนดิสก์ = ไม่เรียก test |  | `Scripts/review*` (1) |  |  |
| scan | ไม่มีหัวเรื่องในไฟล์ |  | `Research/need_accuracy/scan*` (2) |  | 46, 78, 81, 83, 171, 176 |
| se | สรุปผลโลกจำลองผสมและโอกาสผ่านของกติกา r21 ร่าง 2 จากผลดิบของ Engineer · usage: sum22.py <ไฟล์ผลดิบ ...> |  | `Research/find/se_r20/` (12)<br>`Research/need_accuracy/se*` (8) |  | 236, 238, 243, 268 |
| stage0 | stage0_join.py — TRELLIS-010 Stage 0.1: Sim<->Tester decomposition (rerunnable) |  | `Scripts/stage0*` (3) |  |  |
| stageb | stageb_pipeline.py — TRELLIS-010 Stage B: Knowledge-Harvest Pipeline |  | `Scripts/stageb*` (1) |  |  |
| step5 | step5_sim.py — โอกาสที่ระบบซึ่งผ่านขั้น 4 จะผ่านขั้น 5 (Plan/TRELLIS-010_goal_system.md §1) |  | `Scripts/step5*` (1) |  |  |
| test | test_b_direction_decomp.py — TRELLIS-010 v3 · Test B: DIRECTION decomposition ที่ EXIT จริงของ engine |  | `Scripts/test*` (1) | 0009 | 15, 33, 35, 111 |
| thin | thin_bars.py — ตัดแท่ง M1 แบบสุ่มให้จำนวนนาทีรายชั่วโมงเท่าอีกช่วงหนึ่ง (ชุดแท่งบางของขั้น 5 · Plan/TRELLIS-010_goal_system.md §1) |  | `Scripts/thin*` (1) |  | 187 |
| tp1 | tp1_card.py — TRELLIS-010 · Card TP-1: tick-price direction-at-real-exit (NESTED INCREMENTAL) |  | `Scripts/tp1*` (2) | 0015 | 38, 165 |
| tp2 | tp2_inference.py — TRELLIS-010 · Card TP-2: weak-signal inference completion (tick-price arm) |  | `Scripts/tp2*` (1) | 0016 | 38, 165 |
| tracker | tracker_split — แบ่ง Plan/TRELLIS-010_continuous_tracker.md เป็นไฟล์หลัก + Plan/TRELLIS-010_tracker/ โดยย้ายข้อความเดิมทุก byte |  | `Research/find/tracker*` (1) |  |  |
| v4 | ไม่มีหัวเรื่องในไฟล์ |  | `Research/need_accuracy/v4*` (2) |  | 23, 25, 26, 28, 29, 31, 32, 127, 129, 130, 132, 133, 134, 135, 137, 155 |
| verifybtclock | ไม่มีหัวเรื่องในไฟล์ |  | `Scripts/VerifyBTClock*` (1) |  |  |
| walk | walk_forward.py — Anchored walk-forward ของ Trellis v4 (Engineer A-fix-1) |  | `Scripts/walk*` (1) | 0012 | 14, 110 |
| windows | ไม่มีหัวเรื่องในไฟล์ |  | `Research/need_accuracy/windows*` (1) |  |  |

## โฟลเดอร์อื่น

| ที่อยู่ | จำนวน | ชื่อไฟล์ (ไม่เกิน 25) |
|---|---|---|
| `(ชั้นบนสุด)` | 5 | .gitattributes, .gitignore, .rgignore, CLAUDE.md, README.md |
| `.claude/` | 1 | settings.json |
| `.claude/agents/` | 1 | mql5-ea-engineer.md |
| `.claude/commands/` | 4 | compile.md, ledger.md, mql5-ea-engineer.md, trellis-010.md |
| `.claude/hooks/` | 6 | guard_19.py, pre-commit, pre-merge-commit, register_commit.py, register_guard.py, rule_context.py |
| `.claude/patterns/` | 3 | INDICATOR_PATTERN.md, RISK_PATTERN.md, TRADE_PATTERN.md |
| `.claude/skills/` | 5 | SKILL.md, SKILL.md, bytecount.py, exactcount.py, reference.md |
| `.claude/status/` | 1 | STATUS.md |
| `.vscode/` | 2 | settings.json, tasks.json |
| `Experts/` | 2 | .gitkeep, Trellis.mq5 |
| `Include/` | 4 | .gitkeep, TrellisDiag.mqh, TrellisQuant.mqh, TrellisRisk.mqh |
| `Issue/` | 8 | .gitkeep, HEADLESS_TESTER_PROMPT_FOR_CHATGPT.md, ISSUE_2026-07-03_eod_overnight_data_holes.md, ISSUE_2026-07-08_v4exit_walk_duplicate.md, ISSUE_2026-10-26_host19_erfx_guard.md, ISSUE_2026-12-25_goal_profit_gate.md, ISSUE_2026-12-25_short_stop_annotations.md, ISSUE_2026-12-25_short_stop_ask.md |
| `Plan/` | 20 | TRELLIS-001_design_doctrine.md, TRELLIS-002_expectancy_sim_plan.md, TRELLIS-003_EA_implementation_plan.md, TRELLIS-004_quant_edge_upgrade.md, TRELLIS-005_adaptive_win_engine.md, TRELLIS-006_positive_skew_breakout.md, TRELLIS-007_smart_exit_grid.md, TRELLIS-009_dual_asian_breakout.md, TRELLIS-010_AD4_freeze_commit_plan.md, TRELLIS-010_ARCHIVE_prereframe.md, TRELLIS-010_LEDGER.md, TRELLIS-010_brain_research_workflow.md, TRELLIS-010_continuous_tracker.md, TRELLIS-010_file_layout_plan.md, TRELLIS-010_goal_plan.md, TRELLIS-010_goal_system.md, TRELLIS-010_host19_supervisor.md, TRELLIS-010_process_fix.md, TRELLIS-010_stage_d_implementation.md, TRELLIS-010_v3_offensive_reframe.md |
| `Plan/TRELLIS-010_tracker/` | 75 |  |
| `Plan/done/` | 1 | _TEMP_TRACEABILITY_PLAN.md |
| `Plan/reviews/` | 16 | BD-1.json, DB-1.json, FL-1.json, GT-1.json, IN-1.json, IN-2.json, JT-1.json, LG-1.json, MA-1.json, MS-1.json, RR-1.json, SD-1.json, SV-1.json, TK-1.json, TM-1.json, XA-1.json |
| `Research/` | 11 | .gitkeep, GRID_MARTINGALE_INDUSTRY_RESEARCH.md, RESEARCH_REGISTER.md, RESEARCH_REGISTER_web.md, STAGE_B_HARVEST.md, layer0_meanrev_result.json, layer0_selftest.json, layer1_null_result.json, layer2_quick.json, layer2_result.json, layer2b_bar_null.json |
| `Research/ad4_frozen_cert/` | 39 |  |
| `Research/ea_compare/` | 3 | compare.py, plan.md, test_compare.py |
| `Research/h0/` | 21 | es2_tickdc_2012_2020.buildlog.txt, es2_tickdc_2012_2020.csv, es2_tickdc_2012_2020.sha256, h0_day_facts_2012_2020.csv, h0_dcfeat_2012_2020.csv, h0_dcfeat_2012_2020.sha256, h0_features_2012_2020.csv, h0_features_2012_2020.sha256, h0_msfeat_2012_2020.csv, h0_msfeat_2012_2020.sha256, h0_pokefeat_2012_2020.csv, h0_pokefeat_2012_2020.sha256, h0_tickfeat_2012_2020.csv, h0_tickfeat_2012_2020.sha256, tp1_tickfeat_2012_2020.buildlog.txt, tp1_tickfeat_2012_2020.csv, tp1_tickfeat_2012_2020.sha256, w3_run_trades.csv, w3_run_trades.sha256, w7_run_trades.csv, w7_run_trades.sha256 |
| `Research/scan_2026-12-25/` | 4 | gmcheck.py, gmfix.py, gmoc.py, hypo.py |
| `Research/stageb/` | 44 |  |
