# TRELLIS-010 LEDGER — Research Results (single LIVE Source-of-Record)

> **ที่เดียวที่มีเลขผลปัจจุบัน.** STATUS.md = build/stage (ไม่มี result-metric) · reframe doc = doctrine/mechanism (frozen+pointer มานี่) · ARCHIVE_prereframe = narrative ก่อน reframe (frozen)
> **scope:** current-frame = offensive reframe (2026-07-07) + งาน session ถัดมา · pre-reframe → ARCHIVE
> **backfill = transcription-only** (frozen number + commit-hash ที่ commit แล้ว · no re-run/re-derive · verified-by:self) · เลขสด = รันจาก `reproduce:` ของแต่ละ claim
> **maintain:** commit ที่แตะ experiment → update CLAIM block + FRONTIER (DoD · CLAUDE.md) · `python Scripts/ledger_check.py` ต้องผ่าน

---

## CURRENT FRONTIER
Hypothesis-Elimination-Matrix (qualitative · **ไม่มีเลข posterior** · reframe §9:125) — open/eliminated ของ DIRECTION channel:
> cite convention: `[CLAIM-N]`=live/terminal · `[CLAIM-N→M]`=superseded-by-M (fact re-measured แต่ verdict มัก durable) · `[CLAIM-N DEAD]`=dead · `[CLAIM-N·mag=live]`=fact-level live ใน claim ที่ status superseded (แยก observed vs interpretation §9:128)

| Hypothesis (representation/label/pop/optim) | Evidence-so-far | สถานะ |
|---|---|---|
| Representation: **linear-univariate OHLCV** | v0 OOS +0.006R fit-fail [CLAIM-0005→0010] · marginal-MI ~0 [CLAIM-0007→0009] · ทั้งคู่วัดด้วย label 1R/1.5R | **ไม่พบใต้ exit 1R/1.5R เท่านั้น** (เดิมเขียน "eliminated" โดยไม่มีขอบเขต · แก้ 2026-12-23) · ใต้ exit ถึงสิ้นวันมีหลักฐานอ่อน [CLAIM-0024] · บนไม้ v4 ที่ real exit ดูแถวถัดไป |
| Representation: **19-feat OHLC (linear+GBM) ที่ real exit** | aggregate<0 ทุก 9 seed · ไม่มี CI-positive [CLAIM-0010] · ความไวของเกณฑ์ CI (หนึ่ง seed): ที่ edge 0.41 $/ไม้ จับได้ 0–23% [CLAIM-0023] | **ไม่พบ · ยังไม่ปิด** (เดิม "eliminated (seed-robust)" · แก้ 2026-12-23: เกณฑ์ CI ที่ใช้ตัดสินไวไม่พอที่ edge ขนาดเท่า v4 วัดด้วยหนึ่ง seed · การอ่าน 9 seed ยังไม่วัด) · ความสัมพันธ์โดยตรงของตัวแปรกับทิศบนไม้ v4 ยังไม่ทดสอบ (ขนาดที่จับได้ 80% 0.11–0.20 $/ไม้ · เฉพาะ S1 และเป็นค่าดีที่สุด [CLAIM-0023]) · พักไว้เพราะความไวเพียง 10–37% ที่ ρ 0.05 |
| Label: intraday `trade_R` 1R/1.5R | gates วัดผิด exit → re-measured [CLAIM-0007→0009] | **eliminated as measurement** |
| Direction มี skill ที่ **real EA exit** | v4-breakout-dir base−floor +0.582 CI-backed [CLAIM-0010] · **CE-1 12-22 (ความไว · เฉพาะสัญญาณตัวแปรเดี่ยวคงที่ S1): MDE80 ของ pipeline เดิม 0.28–0.51 $/ไม้ · corr ตรง 0.11–0.20 · แบบที่กลับเครื่องหมายหรือทำนายว่า v4 ผิดทิศไวน้อยกว่ามาก [CLAIM-0023]** | **open (edge จริง · ceiling ยังไม่วัด · วัดความไวแล้ว)** |
| Representation: **tick-price** (in-hand เหนือ OHLC-ceiling · DPI) | tickvol 0/7 [CLAIM-0007→0009] · spread dead [CLAIM-0008 DEAD] · TP-1 nested: gated 0/9 + perm 0.805 [CLAIM-0015→0016] · **TP-2 inference-completed 07-14: p(S1·GBM-med9)=0.398 (obs +0.1215 ≈ null-elevation +0.093 — "GBM 9/9 บวก" = mechanical) · p(S2)=0.063 · ไม่มี statistic ถึง α=0.0167** [CLAIM-0016] | **eliminated (scope: 6 features · linear+GBM · real exit · sensitivity floor ราว +0.28 $/ไม้เหนือ null จาก calib draw เดียว ไม่ใช่ MDE80 [แก้คำ 2026-12-23] — event-stream/richer form อยู่แถว nonlinear ที่ยัง open · ไม่ใช่ proven-zero)** |
| Representation: nonlinear/event-stream/multi-scale | GBM บน 19-feat ไม่พบ แต่เกณฑ์ CI (หนึ่ง seed) ไวไม่พอที่ขนาดเท่า v4 [CLAIM-0010 · CLAIM-0023] · ES-1: M1-DC = KILL [CLAIM-0017] · **ES-2 07-16: tick-DC = KILL** (p(S1)=0.857 [observed แย่กว่า null] · p(S2)=0.129 [เลข signal-like สุดของ event program — เหนือ null +0.15 แต่ไม่ถึง α] · baseline-28: tick เพิ่ม ~0 เหนือ M1-DC) [CLAIM-0018] · **NL-1 12-22: ทุกคู่ของตัวแปร OHLC รายชั่วโมง = ไม่พบผลที่เกินตัวแปรเดี่ยวและคงที่ทั้งวัน (p 0.46) · ยังไม่ตอบ: 02–05 ทั้งหมด, 5 คู่ของ posrange/dist, ผลเฉพาะช่วงเวลา (ดู NL-2) [CLAIM-0025]** · **NL-2 12-23: ทุกคู่แยกช่วง 06–11/12–16/17–21 = ไม่พบ (p 0.64) · ปิดเฉพาะช่องใน `supported` · 06–11 แทบทั้งหมดยังไม่ตอบเทียบจุดคุ้มทุน [CLAIM-0029]** · **EV-1 12-23: เหตุการณ์ในราคา 8 ชนิด = พบการย้อนราว 10 นาทีหลังยืนยัน DC (p 0.005 ระดับ card · ไม่ผ่าน BH ของโครงการ) ขนาดราวหนึ่งในห้าของต้นทุน เปิดสวนทุกสัญญาณขาดทุนครบ 9 ปี [post-hoc] [CLAIM-0026]** · **EV-2 12-23: ข้ามเลขกลมครั้งแรกของวัน = หลักฐานอ่อนว่าไปต่อใน 2 ชม. (p 0.041 ระดับ card · ไม่ผ่าน BH ของโครงการ) ขนาดเท่ากับต้นทุนโดยประมาณ แยกจากการข้ามระดับทั่วไปไม่ได้ [CLAIM-0027]** | **in-hand event forms ครบ 4 (OHLC-GBM · tick-fixed-window · M1-DC · tick-DC) — ทดสอบแล้วทั้งหมด (qualitative note ไม่ใช่ falsification) · open รวมส่วนที่ช่องหลักฐานระบุว่ายังไม่ตอบ (GBM บน 19 ตัวแปรที่ขนาดเท่า v4 · ช่องที่ NL-1 และ NL-2 ไวไม่ถึง) และ event-functional นอก in-hand / richer nonlinear / ข้อมูลใหม่** [แก้ 2026-12-23: เดิม "open เฉพาะ" สามอย่างหลัง] |
| Optimization: adaptive/rolling (concept-drift remedy) | Gate-A linear AUC 0.547 ลด static-prior [CLAIM-0007→0009] · **AD-1 STAGE-1 gate = NO-DETECT readout (c̄ 0.072 « t_bar 0.203 · exploratory/foreknowledge-disclosed — ไม่ใช่ confirmatory)** · RFLIP sweep (P&L-free · §9.1 held 5/5): decay-STOP ปลอดภัย periodic ทุก P (≤1.7%) · **rolling-arm false-STOP hole P≈H = 16.7/13.3% @ρ0.10 (measured)** [CLAIM-0019] · **AD-2 rolling-recency main 07-20 = confirmatory KILL (clean freeze-commit): S1 −0.64 · point−null −0.48 · p=0.965 — recent-300 แย่กว่า random-window 96.5% (descriptive controlled) · fold2016 trigger MET+3caveats [CLAIM-0020 L1]** · **AD-3 detector 07-20 = STAGE-A KILL instrument-infeasible (Page-CUSUM corrected: detection 0% ทุก cell ที่ FPR 1.7-6.3% — SNR wall signal 0.20 < noise 0.44 · budget-exempt) [CLAIM-0021 L1] — fold2016 = NOT adjudicated (residual คง)** | **AD-4 main 12-23: refit รายไตรมาส = ไม่พบ · ยังไม่ปิด (p 0.4226 · กำลังตรวจจับต่ำ 7/50 · ขอบบน 26.2%) [CLAIM-0034]** · **open (scoped: smooth-adaptive บน 19-feat = no-local-relationship readout [power-scoped ρ*≈0.10 · H-agnostic — ครอบทุก H · ไม่ใช่ proof-of-absence] · residual มีจริง measured = rolling/detector follow-up card justified [วินตัดสิน priority · caveat: 16.7% ค้ำ residual-existence ไม่ใช่ real-world-applicability — real slope +0.04 flat · era-flip prior n=1] · **AL-1 12-23: การกลับทิศไม่เป็นคาบบนทุกชั่วโมง (ไม่ใช่ไม้ v4) = ไม่พบ p 0.34 · ปิดเฉพาะแบบใน `supported` (ret60 และชุด posrange+ret60+vol30 เป็นหลัก) · posrange ยังไม่ตอบเกือบทั้งหมด · ตัวแปรอื่นไม่ได้วัดความไว [CLAIM-0028]** · ยังไม่เทสบนไม้ v4: aperiodic / P<1 / P≥9 / ρ<0.10 [mechanism: false-STOP conservative] / ~~fine-cadence intra-year [§6-drop]~~ refit ถี่กว่ารายไตรมาส และการเปลี่ยนที่ไม่ตรงกับขอบ refit (รายไตรมาสทดสอบแล้ว 12-23 [CLAIM-0034]) / MONO-rotation-blind [§3.0 declared · self-mitigating unproven] / representation อื่น · ไม่ใช่ proven-zero) · **AD-4 fine-cadence 09-03: certify v1 = KNOWN-DEFECT (Engineer execution-review: null retention 27.8% exact · calib-world ≠ H0 · main stub) → B′ (วินอนุมัติ): ไม่ pin/ไม่จอง/ไม่ charge · design v4 → **v5 null → Alt-G global rotation (payoff-tuple circular-shift s∈{0..m−1} ทุก fold พร้อมกัน · annual arm refit ทุก fold ต่อ draw [Alt-2] · dual statistic S1_rot/S1_evalorig · triple+stress worlds · KS⁺ eligibility · PRIMARY-fixed C1-full · RG1-RG15) หลัง Engineer deep review 23 รอบ (instance ต่างกัน · รอบ 19 (14b) PASS · รอบ 20-23 commit-readiness F1-F13/E1-E15/F-A1-A11/F23-1-8 apply แล้ว · E15 ปิดรอบ 23 (Engineer เห็นตรงกัน → วินสั่ง apply pin block หลังเห็น patch) · Engineer commit-readiness review รอบ 24 = PASS-with-changes → apply F1 deps 7 claim +return_w · F2 ship `pin_ad4.py` · F3 pin block ก่อน `__main__` · F4/F5 record) + Claude-Verify ×31 · **commit spec `8271163` 09-09 (N11 freeze) → ขั้น 2 implement 09-09: `ad4_card.py` v2 + `tp1_card.py` return_w · regress RG1-13/15 PASS · RG7 oracle 3/3 · execution-review PASS-with-changes → apply F1-F12 · RG14 pending (Progress Log 09-09)** · **RG14 raise 09-09 = spec defect §4 (comparator รันจริง = stale-cache path · ผล = ขนาด RG13 class บน geometry จริง ×1.28 sd · ไม่ใช่ falsification §6(xiii)(b)) → v6 re-entry 09-24 (วินสั่ง apply · SPEC_SHA ใหม่ใน commit message/Progress Log) → v6 C′ 09-24: RG12 ties/degeneracy = spec defect ที่สอง (null S1 ใต้ Alt-2 = mixed · RG12 เดิม abort certify ทั้งที่ p valid · Engineer probe) → RG12 collapse-only + N5 mapping + tie-loss NON-OP → C′-r2: collapse equality ตรง รหัส 0-3 · E-12(a)/(b) mechanical → C′-r3: E-12(a) ส่วนเติมเต็ม + charge ต่อตัวตน test → C′-r4: terminal state + data hash → C′-r5: phase-0 ตามเหตุการณ์ · data hash ครบ (ปิดวง card) · operative p / rule R6 ไม่เปลี่ยน** · ~~**pin sealed 09-09 (ผลรันหลัง pin — บันทึกที่นี่ + commit message เท่านั้น ห้ามเขียนกลับ card ตาม §3.5-v4 chunk bullet): `SPEC_SHA = 6b373c55a2c08f0d7973f61e3584f02c1b062251301484044d0b0553d309d9d9` (sha256 LF-normalized card) · `git hash-object card = 4b632f5c17f35392cbe3113e5bd28f52dbf2f7bc` · `card_scan.py --require-pin` → `spec-pin (J): SPEC_SHA == sha256(LF card) · KS_T_UNITS/KS_ACHIEVED/RG14_TAGS == card` · `SCAN PASS (0 hit)` · battery v10 150/150 · `KS_T_UNITS=23 · KS_ACHIEVED=0.0475 · RG14_TAGS=tuple(f"ad4_rg14_w{k}" for k in range(50))`**~~ [superseded 09-24 โดย v6 C′-r5 ด้านล่าง] · **pin ปัจจุบัน = pre-commit reseal (2026-09-24 · card แก้ pointer G1 + SPEC lineage G2 · logic ของ code ไม่เปลี่ยน): `SPEC_SHA = 98f2e73b2202f77d29c102e27103afa57cca9ff39fd837fb11ce0ebddaf82bbb` · `git hash-object card = 8532ce32f33a2eaf126c48ef3839498b5df54b10` · closure `9ed0224ca89c7d90058532f60383629b6db88e171d3d70140361fa1e384f1ace` · receipt: ~~regress + RG14 รันใหม่ (ยังไม่มี)~~ [แก้ 10-20] บน Windows: regress=True (09-24 15:54) · RG14 22/50 (job ถูก kill) → rename เป็น `regress_receipt_local_9ed0224c_rg14-22of50.json` (sha256 `8f4059b5…`) + `rg14/checkpoint_v6_local_9ed0224c_22of50.json` (`11f92be2…`) · ~~RG14 ครบชุด = รันบน .19 (Progress Log 2026-10-20)~~ [แก้ 10-22] บน .19 (S1 `958974d` · venue glibc 2.39 · runner r13): regress=True (2026-10-21 08:30:21 UTC) · rg14=True (14:05:02 UTC) · W=50 w50..w99 ตรงทุกบิตกับ r5 ทั้ง 10 field 50/50 world (ต่างเฉพาะ `closure_sha` 51d55003→9ed0224c · ตัวเลข = ชุด r5 ด้านล่าง ไม่คัดซ้ำ) · 22 world ที่ Windows รันไว้ (w50..w71) int ไม่ตรง 0/22 · max d_ulp 0 · **foreknowledge-disclosed = replication ของผลที่เห็นแล้ว 09-24 · ไม่ใช่ blind test** · ขอบเขตข้าม venue (UCRT↔glibc ตรงกัน) = path regress/RG14 เท่านั้น ไม่ครอบ main/certify · หลักยึด: closure จาก git blob `958974d` = receipt · manifest sha256 `3ee0a971…` · accept (`host19_accept.py`) STATE=PASS · archive byte-exact `Scripts/ad4_cert_out_v2/host19_958974d/` (`SHA256SUMS` 22 ไฟล์) · ยังไม่จอง claim (Progress Log 2026-10-22) · [10-23] R-A บน .19 (S1 `c81b4cf` · runner r14 · closure 9ed0224c · SPEC_SHA 98f2e73b): regress=True · rg14 PASS = **replication #3 (foreknowledge-disclosed · ไม่ใช่ blind test)** · `checkpoint_v6.json` ตรง `host19_958974d` ทุกบิต 11 field × 50/50 world (Engineer ตรวจ 10-23) · pilot `c1full/h0pilot` 0..29 = plumbing/timing (excluded จากทุกสถิติ · card :88) · 197.0 s/draw (สนาม .19 serial c1full/h0) · accept STATE=PASS (code r14 และ r15) · archive byte-exact `Scripts/ad4_cert_out_v2/host19_c81b4cf/` (`SHA256SUMS` 28 ไฟล์) · ยังไม่จอง claim (Progress Log 2026-10-23) · [10-25] R-A บน .19 (S1 `d54e50e` · runner r15 · closure/SPEC_SHA เดิม): regress=True · rg14 PASS = **replication #4 (foreknowledge-disclosed · ไม่ใช่ blind test)** · `rg14/checkpoint_v6.json` sha `9bd34b77…` เท่ากับ `host19_c81b4cf` และ `host19_958974d` ทั้งไฟล์ · pilot `c1full/h0pilot` 0..29 (plumbing/timing · excluded จากทุกสถิติ · card :88) 191.9 s/draw (สนาม .19 serial c1full/h0) · accept STATE=PASS (code r15) · F-7: sha แถว + ไฟล์ chunk เท่ากับ `run_c81b4cf` ทุก byte · fp ต่างเฉพาะ host_sha (scope: 1 คู่ run · c1full/h0pilot · fp เดียวกัน · ไม่ครอบข้าม libc/libm หรือ world อื่น) · archive snapshot byte-exact `Scripts/ad4_cert_out_v2/host19_d54e50e_ra/` (`SHA256SUMS` 30 ไฟล์ · seq 103–106 · certify v2 รันต่อใน run dir เดิม → archive เต็มตอนจบ) · ยังไม่จอง claim (Progress Log 2026-10-25) · [2026-12-22] certify v2 ขั้น A-1 (PRIMARY c1full · 1,150 draws · .19 `run_d54e50e`) รันจบ 2026-10-29 17:14:41 UTC · `cert_plan.py check` PASS · accept STATE=PASS (post-B OK 58 key) = ความครบ/ความถูกต้องของการรันเท่านั้น · ~~**ยังไม่มีผลทางสถิติ** (`cert_report_v2` ยังไม่รัน · eligibility / α* / branch R6 = ยังไม่รู้)~~ [2026-12-22: `cert_report_v2` รันแล้ว → ดูท้ายแถว] · archive snapshot byte-exact `Scripts/ad4_cert_out_v2/host19_d54e50e_a1/` (`SHA256SUMS` 373 ไฟล์ · seq 163) · Rec-4 (card :91/:114) รันซ้ำ 3 draw (c1full h0cal k0 · flip c0 k0 · stable k0) = sha256 ทั้งไฟล์ตรง chunk เดิม 3/3 = ความทำซ้ำได้ของการรันเท่านั้น ไม่ใช่ผล · archive `Scripts/ad4_cert_out_v2/probe_rec4_d54e50e/` · `cert_report_v2` (2026-12-22): null ของ main = c1full · α*_dec 0.0500 · R6 = **ESTIMATION** (max detection 14.0% · charge +1 ⇒ ~~7/40 ณ freeze-commit · ยังไม่ charge~~ **17/40 ณ freeze-commit 2026-12-23** · เลข 7 ถูก card อื่นใช้ไปก่อน) · R6 ไม่ใช่ power (card :131 (vi) · P(ESTIMATION | blind homogeneous) 98.65–99.65%) · archive `Scripts/ad4_cert_out_v2/report_d54e50e/` · **readout ครั้งที่ 2 พร้อม comparators (2026-12-23 · synthetic-certify):** บรรทัดตัดสินของ c1full เท่าครั้งแรกทุกตัวอักษร · อัตราพบรวม 7 ช่อง 21/350 (c1full) 16/350 (c1restr) 14/350 (blk7) · FPR 23/400, 25/400, 25/400 → ไม่เห็นความต่างที่ความละเอียดราว ±3.3 จุด% (กติกาเขียนก่อนเห็นผล · descriptive ไม่เปลี่ยน null/α*/branch · เกณฑ์นี้ไม่ใช้ข้อที่ว่าทั้งสามแบบทดสอบบนโลกชุดเดียวกัน จึงหยาบกว่าที่ข้อมูลให้ได้ · ห้ามย่อว่า "เท่ากัน") · archive `Scripts/ad4_cert_out_v2/report2_d54e50e/` · ~~ยังไม่จอง claim~~ จองแล้ว CLAIM-0034 (Progress Log 2026-12-22, 2026-12-23)** · ~~pin v6 C′-r5 = ปัจจุบัน~~ ประวัติ: **pin v6 C′-r5 (2026-09-24 · ยังไม่ commit · ผลรันหลัง pin — บันทึกที่นี่ + commit message เท่านั้น ตาม §3.5-v4 chunk bullet): `SPEC_SHA = 2c58d3b82a13707e610375687869b3f05b6ed1f8cf9a32e44ed833c6691f42ab` · `git hash-object card = 8285c83265855a47e7e451d7ac71847fe7700c96` · closure `51d55003b8ad86c3e93c417745bea0dfebd9fe466b872fbcfb002543f704e050` · `RG14_TAGS=tuple(f"ad4_rg14_w{k}" for k in range(50, 100))` · `card_scan.py --require-pin` SCAN PASS (0 hit) · battery 150/150 · receipt ~~`Scripts/ad4_cert_out_v2/regress_receipt.json`~~ [แก้ 10-20] `Scripts/ad4_cert_out_v2/regress_receipt_superseded_51d55003.json` regress=True (11:56) · rg14=True (14:38) · RG14 v6 (synthetic STABLE · W=50 · B0=99 · foreknowledge-disclosed = regression + replication · ไม่ใช่ blind test ของ card §6(xiii)(b)): Δsd mean +0.001292 SE 0.000150 upper +0.001594 · Δq95 mean +0.002326 SE 0.000468 upper +0.003266 → ไม่ raise · subset ที่ยังไม่เห็น w58-w99: lower bound Δsd +0.000945 · Δq95 +0.000962 (Engineer run 09-24) · ขนาดผล Alt-2/v5-local (Claude run จาก `rg14/checkpoint_v6.json` ของ SPEC 2c58d3b8 → archive `rg14/checkpoint_v6_r5_2c58d3b8_complete.json`): ratio-of-means sd ×1.2493 · q95 ×1.2992 · median ×1.2441 / ×1.3384 · mean-of-ratios ×1.3612 / ×1.7329 (ดึงสูงโดย q95_v5local ต่ำสุด 0.00033) → **เกินขอบบน band toy §6(xiii)(b) (+21.8% sd / +19.8% q95) ทุก estimator** · band toy ทำซ้ำไม่ได้ + card ไม่ระบุ estimator ของ band · อ่านเป็น NON-OP: null ใต้ Alt-2 กว้างกว่าที่ toy คาด → MDE floor กว้างขึ้น (ผลต่อ detection ยังไม่วัด) · ความกระจายข้าม world (Claude run): q95 ratio < 1 ใน 20% ของ world · sd ratio < 1 ใน 8% · q95 ratio สูงสุด ×10.32 (world ที่ q95_v5local = 0.00033 ดึง mean-of-ratios) · ไม่เลือก estimator เดียว (เลือกหลังเห็นข้อมูล = post-hoc)** · §0 NORMATIVE N1-N13 (+N1a glossary) · RG1-RG15 · เกณฑ์ converge (14b) วินอนุมัติ 09-07 · sha LF-normalized (R1) · rule (k) `ledger_check.py` adopt (วินมอบ technical 09-08) ~~→ Engineer review รอบ 20 → commit spec (รอวิน) → วินรับทราบ Alt-G +8.6 CPU-h (envelope §7.1 = technical decision บันทึกใน card) → commit spec → certify v2 (3,080 draws · 7-10 ชม.)~~ [process chain 09-09 · ทำแล้ว: commit spec `8271163` · สถานะปัจจุบัน = pin v6 C′-r5 ด้านบน]** · outcome pre-approved ทั้ง 2 ทาง [card §6.1/§7.1 · Progress Log 09-03 · ~~ยังไม่มี claim~~ มี claim แล้ว 12-23: CLAIM-0034]** |
| Horizon: ถือข้ามวัน (แนวโน้ม 1–12 เดือน → วันถัดไป) | **TD-1 12-23: พบหลักฐานระดับ card (p 0.015 · ไม่ผ่าน BH ของโครงการ) บน fixing รายวัน 1979–2017 · ผลขึ้นกับการหารความผันผวน (ไม่หาร p 0.16) · กำไรต่อความเสี่ยงดิบ 0.145 เทียบ long 0.121 ก่อนต้นทุน ต่างไม่ชัด · หลังต้นทุนสมมติ 0.03% เหลือ 0.08 [post-hoc] [CLAIM-0030]** | **open (ยังไม่ใช่กำไร · ขอบเขตตาม `supported` · ข้อมูลยืนยันที่ไม่แตะ guard สั้นเกินไป)** |
| Data channel นอกราคาทอง: แนวโน้มดอลลาร์ 1–12 เดือน → ทองวันถัดไป | **FX-1 12-23: พบหลักฐานระดับ card เกินกว่าแนวโน้มทอง (p 0.0095 · ไม่ผ่าน BH ของโครงการ) บนข้อมูลรายวัน 1979–2016 · ค่าประมาณอ่อนลงตามเวลาแต่ความต่างไม่ชัด จึงยังไม่รู้ว่าผลยังมีในปัจจุบัน · แยกไม่ได้ว่าดอลลาร์นำทองหรือไม่ [CLAIM-0031]** | **open (ยังไม่ใช่กำไรปัจจุบัน · ขอบเขตตาม `supported` · ข้อมูลยืนยันที่ไม่แตะ guard สั้นเกินไป)** |
| Data channel นอกราคาทอง: แนวโน้มดอกเบี้ย 10 ปี / Nasdaq / น้ำมัน 1–12 เดือน → ทองวันถัดไป | **MX-1 12-23: ไม่พบส่วนที่เกินกว่าแนวโน้มทองและดอลลาร์ (p 0.51) บนข้อมูลรายวัน 1979–2016 · ตัดออกเฉพาะดอกเบี้ยและหุ้นตั้งแต่ราว 0.6 ต่อปีโดยเฉลี่ยตลอดช่วง · น้ำมันและผลที่เล็กกว่ายังไม่ตอบ [CLAIM-0032]** | **open (ปิดเฉพาะขนาดและรูปแบบนั้น · ยังไม่ทดสอบ: ผลที่กลับทิศระหว่างยุค · ~~ดอกเบี้ยที่แท้จริง~~ [RR-1 12-23: ไม่พบ p 0.62 · ตัดออกเฉพาะตั้งแต่ราว 0.55 ต่อปี · CLAIM-0035] · โลหะเงิน · **COT = ยังไม่ทดสอบ** ข้อมูล 1994–2016 ให้ความไว 0.69 / 0.77 ที่ 0.7 ต่อปี ต่ำกว่าเกณฑ์ 0.80 ที่ตั้งไว้ (card CT-1 §6))** |
| Data channel นอกราคาทอง: EURUSD และ USDJPY 60 นาที / ตั้งแต่ 01:00 → ทิศทองถึงสิ้นวัน | **XA-1 12-23: ไม่พบส่วนที่เกินกว่าตัวแปรทอง 17 ตัว (p 0.073) บน SEARCH 2012–2020 · ตัดออก 8 จาก 12 ช่องที่จุดคุ้มทุน (60 นาทีทุกช่วง และตั้งแต่ 01:00 เฉพาะ 17–21 · มั่นคง 6 ช่องถ้าจุดคุ้มทุนต่ำกว่าที่ประมาณ) · ตั้งแต่ 01:00 ในช่วง 06–16 ไม่มีคำตอบ [CLAIM-0033]** | **open (ปิดเฉพาะ 8 ช่องและขนาดนั้น · ความสัมพันธ์เส้นตรงทิศเดียวกันทั้งช่วง · เมื่อเทรดทุกครั้ง)** |
| ปฏิทิน: วันในสัปดาห์และเดือน (fixing รายวัน 1979–2017) → ทิศทองรายวัน | CA-1 12-23: หยุดที่ด่านความไว (card CA-1 §6) · ไม่ได้คำนวณผลบนข้อมูลจริง · ไม่ใช่หลักฐานว่าไม่มีผล | **ยังไม่ทดสอบ** (เงื่อนไขเปิดใหม่ = card CA-1 §7) |
| Magnitude channel (label-agnostic) | in-sample MI 6/19 (**DIAGNOSTIC/overfit-floor** · de-cluster [5,1,6]) · OOS straddle-net-cost **dead** [CLAIM-0007→0009] · "+0.66 sturdier" เดิม = demoted no-artifact · day-mean not-detected [CLAIM-0013] · at-trigger ผ่าน intraday-features = **structurally blocked** [CLAIM-0014] | **open (เฉพาะ session-open form ที่ยังไม่เทส · prior บาง · priority ต่ำ)** |
| Discovery: additive opp **realizable** ด้วย ex-ante trigger | validation 07-10: ceiling ยืน (+1.5..+4 · n~30) แต่ **0/7 trigger-config FWE** · anchor ลบ [CLAIM-0004] · **DE-1 12-22: ทิศรายชั่วโมงไม่ผูก trigger = หลักฐานอ่อน (posrange 12–16 · p 0.044 ระดับ card · ไม่ผ่าน BH ของโครงการ · corr ใกล้จุดคุ้มทุน) ยังไม่ใช่กำไร [CLAIM-0024]** | **open (ceiling-only — กุญแจ = ex-ante discovery ไม่ใช่ trigger เพิ่ม · ถัดไป = ยืนยัน posrange 12–16 บนข้อมูลที่ไม่เคยเห็น · card DE-2 · walk-forward บน SEARCH เลื่อน เพราะโอกาสผ่านต่ำแม้มีจริง)** |

**FROZEN terminal (session 07-08):** direction-at-real-exit [CLAIM-0010] · **[07-10/11] opportunity-validation: ceiling ยืน (+1.5..+4 · n~30) · realizable 0/7 FWE** [CLAIM-0004] + [CLAIM-0013] · **[07-12] at-trigger = structural-wall [CLAIM-0014] + demote "+0.66" (no-artifact) → magnitude arm ปิดโดยพฤตินัย** · **[07-13/14] tick-price arm ปิดใน scope ที่เทส: TP-1 INCONCLUSIVE gate-limited → TP-2 inference-completed = KILL [CLAIM-0016] (budget 2/40 family v3 · null-mean-elevation [run +0.093/+0.104 · calib ≈+0.12] = การค้นพบ methodology ถาวร: nested-lift point-positivity ≠ signal)** · **[07-15] ES-1 DC-multi-scale (M1) ที่ real exit = KILL [CLAIM-0017] (budget 3/40 · prediction held 2-independent+1-implied · null-mean ES เป็นลบ — elevation เป็น per-feature-set ห้ามยืมข้าม card)** · **[07-16] ES-2 tick-DC = KILL [CLAIM-0018] (budget 4/40 · population-overlap Jaccard 1.0000 = near-controlled ยืน · in-hand event forms ครบ 4 — จบ representation program ในมือ)** · **next = Win ตัดสิน** (adaptive · discovery mechanism · monetize-v4 · forward-test · Stage-F-form data ใหม่) · **[07-16/17] Win เลือก adaptive → Card AD-1: design R1-R8 → รัน STAGE-1 (07-16 เห็นผลแล้วถูกถอนตามคำสั่ง Win) → adjudication 10 รอบ → reconstruction + M8-MATCH + RFLIP sweep → record เป็น exploratory NO-DETECT readout [CLAIM-0019 · budget 5/40 family v3 — charge จาก look 07-16 · การถอน record ไม่คืน budget] → **execution-review PASS-with-changes 07-17 → L1** (F-1 stage1 self-guarding + F-2 ρ-residual applied) · rolling-arm hole P≈H measured → detector follow-up justified · next = Win ตัดสิน (**detector card** [M11 · prior อ่อน] · **fine-cadence card** [drift เร็วกว่ารายปี — มุม refit-cadence ~~เดียวที่ยังไม่วัด~~ วัดแล้วรายไตรมาส 12-23 [CLAIM-0034] (signal-residual อื่น aperiodic/P<1/ρ<0.10 = declared ยังไม่วัดเช่นกัน) · กำแพง power ~14 ไม้/เดือน < 19 feat = underdetermined บน rep ปัจจุบัน] · discovery · monetize-v4 · forward-test · Stage-F)** · **[07-20] Win เลือก recency → AD-2 confirmatory KILL [CLAIM-0020] → detector → AD-3 STAGE-A KILL [CLAIM-0021] → fine-cadence → AD-4 designed+certified 07-25 (~~ยังไม่ freeze/ไม่รัน · รอวิน A/B · 09-03~~ → freeze และ main 12-23 = ไม่พบ [CLAIM-0034])** · **หมายเหตุ 09-03: clock-fix Gate 0 = ปิดแล้ว 07-04 (Engineer PASS-conditional) — ข้อความ "ค้างฝั่งวิน clock-fix" ใน Progress Log 07-16 = stale** · **[annotate 2026-12-23]** "จบ representation program ในมือ" เป็นสถานะ ณ 07-16: หลังจากนั้นมี NL-1, NL-2, EV-1, EV-2 · "KILL" ของ AD-2 มี power 33.3–36.7% ที่ P3.0 และ 6.7% ที่ P3.5 [CLAIM-0020]

---

## CARRIED-FORWARD DEPENDENCIES
data-artifact + เลข frozen ที่ current-frame พึ่ง (methodology อยู่ doctrine ไม่ใช่ที่นี่):

- **v4 "Dual Asian-Range Breakout" = 1 proven-behavior candidate** [CLAIM-0012] — canonical `dual_asian_sim.py` (§9:107) · WF-OOS +$876 · holdout EU-corrected **+$511.8 PF1.54** · **สถานะ = candidate ไม่ใช่ proven-edge** (bootstrap P(≤0)≈7.6%)
- **h0 SEARCH dataset 2012-2020** (`Research/h0/*.csv` · +$532.8 field · reconciliation ปิดเป๊ะ) — field-tag ของ direction claims ทั้งหมด
- **walker `brain_v1_run.py`** — canonical exit (trailing 1×R + overnight) · regression 1,487/1,487 exact · imported โดย 22 scripts (disk-count 09-08 · ~~15~~ stale [F3 รอบ 19 — site ที่ rule (k) ไม่ครอบ])
- **BASELINE H0:** ปีแพ้ 7 ปี (2012/14/17/18/19/22/23) รวม −$185.4 · 15.5y +$1,087.6 (WF config · `ea_catchup`) — search-window losers = 5 ปี −$135.2
- **clock:** BT-clock = EET EU-DST · tester 2025/26 เดิม (−169/+330/+318) = artifact (UTC ดิบ) · holdout US-rule +802 = ตาย

---

## SCRIPT INDEX
> **machine-generated skeleton** จาก `ledger_check.py --emit-index` (ASSET=import-scan · EXPERIMENT=`__main__`) · disposition = เติมเอง (ดุลพินิจ) · **ห้าม hand-list role** (DEFECT-10)
> DISP ∈ live→CLAIM-NNNN | superseded→CLAIM-NNNN | legacy→ARCHIVE | reproduce-only(why) | self-test(why)


---

- `ad1_card` :: ASSET(imported 3) :: EXPERIMENT=live→CLAIM-0019
- `ad1_gate_calib` :: ASSET(imported 2) :: EXPERIMENT=live→CLAIM-0019
- `ad2_card` :: ASSET(imported 2) :: EXPERIMENT=live→CLAIM-0020
- `ad3_card` :: EXPERIMENT=live→CLAIM-0021
- `ad4_card` :: ASSET(imported 7) :: EXPERIMENT=live→CLAIM-0034(certify v1 known-defect card §6.1 · B′ 09-03 · design v4 → certify v2 → main 12-23)
- `ad4_freeze` :: ASSET(imported 1) :: EXPERIMENT=self-test(สร้าง FROZEN_CERT ของ AD-4 จาก output ที่ archive แล้ว · ไม่คำนวณสถิติ · `--apply` = commit B เท่านั้น)
- `ad4_main_fixture` :: EXPERIMENT=self-test(mode main ของ AD-4 บน payoff สังเคราะห์ · gate ทุกตัวผ่าน main_check · mode_main ทั้งเส้นโดยแทน compute · ไม่มี S1 บน real · `--probe` = 3 draw code-drift)
- `ad4_main_report` :: ASSET(imported 1) :: EXPERIMENT=self-test(จัดรูปผล main จาก completion record · เปิดเฉพาะ judge = PASS หรือ DISCLOSE ที่มีบันทึกของวิน · ไม่คำนวณสถิติ)
- `ad4_report_aux` :: EXPERIMENT=reproduce-only(readout NON-OPERATIVE ที่ card AD-4 สั่งแต่ cert_report_v2 ไม่พิมพ์ · card :85 :86 :87 :88 :99 · ไม่เข้า branch/charge/verdict · รันบนสำเนาเดียวกับ cert_report_v2 · role เติมมือ: ไฟล์ไม่มี `__main__` จึงไม่มี disk-signal · คง byte ที่ผ่าน review f1a514b6)
- `ad4_report_fixture` :: EXPERIMENT=self-test(fixture chunk สังเคราะห์ของ cert_report_v2 · card AD-4 §7(7) · ครอบ: eligibility KS⁺ (ขอบ = t · pooled ไม่ใช่ครึ่งเดียว) + collapse h0cal/h0val · ลำดับ N5 (pending/contingency/exit 2) · α*_dec (cap/ต่ำกว่า cap/linear) · rank threshold · R6 strict · tie-loss + scope-tag · collision assert · ไม่ครอบ: pooling-invariant · staging · N11 card_sha assert · h0stress · readout NON-OP อื่น · mutation 12/12 · นอก CLOSURE_FILES)
- `ad4_rg14_fixture` :: EXPERIMENT=self-test(rg14 แบบขนานให้ค่าทุก world เท่าแบบทีละงาน · ลูกล้มต้องไม่ผ่านเงียบ · สำเนาลด B0/จำนวน world · synthetic เท่านั้น · 2026-12-22)
- `al1_recency` :: EXPERIMENT=live→CLAIM-0028(card AL-1 · ความสัมพันธ์ที่เพิ่งใช้ได้ยังใช้ได้วันนี้ไหม · 420 ช่อง · 2026-12-23)
- `archive_check` :: EXPERIMENT=self-test(archive gate (ก)–(ง) + โครงสร้าง chunk ของ archive ใต้ Scripts/ad4_cert_out_v2/ · spec host19_supervisor :116 · §13 R15-5 · `--self-test` fixture สังเคราะห์ · tool ของ repo แบบ ledger_check · ไม่ใช่ gate วิจัย · 2026-10-23)
- `asian_bo_sim` :: EXPERIMENT=legacy→ARCHIVE
- `brain_v1_ceiling` :: EXPERIMENT=legacy→ARCHIVE
- `brain_v1_run` :: ASSET(imported 27) :: EXPERIMENT=reproduce-only(canonical-walker · regression 1487/1487)
- `c10_ms_features` :: EXPERIMENT=legacy→ARCHIVE
- `c6_poke_features` :: EXPERIMENT=legacy→ARCHIVE
- `c7_tick_features` :: EXPERIMENT=legacy→ARCHIVE
- `c9_dc_features` :: ASSET(imported 1) :: EXPERIMENT=legacy→ARCHIVE
- `ca1_calendar` :: EXPERIMENT=reproduce-only(card CA-1 · วันในสัปดาห์และเดือน → ทิศทองรายวัน · หยุดก่อน `test` ตามกติกา ความไวอยู่ที่เส้น (3,199/4,000 · วัดซ้ำ 0.802 ± 0.003) · ไม่ได้คำนวณผลบนข้อมูลจริง · ไม่ charge budget)
- `card_scan` :: EXPERIMENT=self-test(doc-integrity tooling · N10/N13/(A)-(I) SSOT ของ PATTERNS · card AD-4 §0 N10/N13 · รันก่อน commit)
- `cert_plan` :: ASSET(imported 1) :: EXPERIMENT=self-test(certify v2 บน .19 · `--variant c1full|c1restr|blk7` (2026-12-22 · ไม่ระบุ = c1full A-1): เลือก chunk ถัดไป (`next`) + ตรวจความครบ (`check`) จาก record ของ RUNDIR ด้วยกติกาของ host19_state · spec host19_supervisor §14 A1-3′ · `--selftest` fixture ผ่าน builder ของ host19_accept · `--mutation` ทุก mutant ที่ลงทะเบียนต้องถูกจับด้วยกรณีที่ประกาศ (2026-10-26) · host19_state ของ RUNDIR โหลดตาม path · นอก HOST_FILES · ไม่ใช่ gate วิจัย · 2026-10-25)
- `cert_shards` :: EXPERIMENT=self-test(แบ่ง comparators ของ certify v2 เป็นหลายชุดขนานจาก seed เดียว · ใช้กติกาเลือก/ตรวจ chunk ของ cert_plan · จำนวน draw และ seed เท่าแบบทีละงาน · `--selftest` · นอก HOST_FILES · ไม่ใช่ gate วิจัย · 2026-12-22)
- `ce1_power_map` :: EXPERIMENT=live→CLAIM-0023(card CE-1 · ความไวของ pipeline ทิศบนโลกที่จัดคู่ payoff ใหม่ · ไม่ทดสอบความสัมพันธ์จริง · 2026-12-22)
- `ct1_positions` :: EXPERIMENT=reproduce-only(card CT-1 · การถือครองทองของนักเก็งกำไร COT → ทิศทองวันถัดไป · หยุดก่อน `test` เพราะความไวไม่ถึงเกณฑ์ · ไม่ได้คำนวณผลบนข้อมูลจริง · ไม่ charge budget)
- `de1_hourly_direction` :: ASSET(imported 5) :: EXPERIMENT=live→CLAIM-0024(card DE-1 · ทิศถึงสิ้นวันจากตัวแปร OHLC ทุกชั่วโมง · ขั้น 0 ความไวและต้นทุน · ขั้น 1 ทดสอบครั้งเดียวหลัง freeze · 2026-12-22)
- `de1_price_world` :: ASSET(imported 5) :: EXPERIMENT=self-test(card DE-1 · สอบเทียบสถิติบนราคา M1 ที่ไม่มีอะไรให้ทำนาย · synthetic · 2026-12-22)
- `diag_analyze` :: EXPERIMENT=legacy→ARCHIVE
- `dir_features` :: ASSET(imported 4)
- `direction_at_real_exit` :: ASSET(imported 10) :: EXPERIMENT=live→CLAIM-0010
- `direction_predictor` :: ASSET(imported 7) :: EXPERIMENT=superseded→CLAIM-0005
- `direction_predictor_v1` :: ASSET(imported 6) :: EXPERIMENT=superseded→CLAIM-0006
- `discovery_probe` :: ASSET(imported 2) :: EXPERIMENT=live→CLAIM-0004
- `dual_asian_sim` :: ASSET(imported 7) :: EXPERIMENT=reproduce-only(v4-canonical numbers §9:107)
- `edge_bar_mc` :: EXPERIMENT=live→CLAIM-0001
- `edge_screen` :: EXPERIMENT=legacy→ARCHIVE
- `edge_screen2` :: EXPERIMENT=legacy→ARCHIVE
- `eng11_rg14_oc` :: EXPERIMENT=reproduce-only(pin RG14 paired-W OC · card AD-4 §4 RG14 · synthetic toy-moment MC)
- `eng11_sigma` :: EXPERIMENT=reproduce-only(SUPERSEDED READING · 810-row ramp ×1.08-1.14 ⟪RETIRED⟫ รอบ 11 · เก็บเพื่อ reproduce เลขที่ถอนใน changelog เท่านั้น · operative = r13_sigma)
- `eng16_ks` :: EXPERIMENT=reproduce-only(pin KS⁺ t=0.0575 · card AD-4 §0 N2 · discrete-Uniform MC B=200k)
- `entry_features` :: EXPERIMENT=legacy→ARCHIVE
- `entry_platform` :: ASSET(imported 8) :: EXPERIMENT=legacy→ARCHIVE
- `es1_card` :: ASSET(imported 1) :: EXPERIMENT=live→CLAIM-0017
- `es2_card` :: EXPERIMENT=live→CLAIM-0018
- `es2_tick_dc_features` :: EXPERIMENT=live→CLAIM-0018
- `ev1_events` :: ASSET(imported 1) :: EXPERIMENT=live→CLAIM-0026(card EV-1 · รูปแบบเหตุการณ์ในราคาทายทิศได้ไหม · 14 ช่อง · 2026-12-23)
- `ev1_ticks` :: EXPERIMENT=live→CLAIM-0026(card EV-1 · spread ของ tick แรกในนาทีเข้า)
- `ev2_first` :: EXPERIMENT=live→CLAIM-0027(card EV-2 · ข้ามเลขกลมครั้งแรกของวันแล้วไปต่อไหม · 2 ช่อง · 2026-12-23)
- `exhaustion_fade` :: EXPERIMENT=live→CLAIM-0003
- `fade_dataset` :: EXPERIMENT=live→CLAIM-0003
- `fx1_dollar_lead` :: ASSET(imported 2) :: EXPERIMENT=live→CLAIM-0031(card FX-1 · แนวโน้มดอลลาร์ทายทิศทองวันถัดไปเกินกว่าแนวโน้มทอง · 2026-12-23)
- `gate1_mi_ceiling` :: ASSET(imported 1) :: EXPERIMENT=live→CLAIM-0007
- `gate2_population` :: EXPERIMENT=live→CLAIM-0007
- `gate_c_wf` :: ASSET(imported 5) :: EXPERIMENT=live→CLAIM-0007
- `gate_magnitude_oos` :: EXPERIMENT=live→CLAIM-0007
- `gate_spread_mi` :: EXPERIMENT=live→CLAIM-0008
- `grid_sim` :: ASSET(imported 3)
- `h0_card1_rv` :: EXPERIMENT=legacy→ARCHIVE
- `h0_card2_trend` :: EXPERIMENT=legacy→ARCHIVE
- `h0_card35_batch` :: EXPERIMENT=legacy→ARCHIVE
- `h0_card6_tick` :: EXPERIMENT=legacy→ARCHIVE
- `h0_card_c10_ms` :: EXPERIMENT=legacy→ARCHIVE
- `h0_card_c6_poke` :: EXPERIMENT=legacy→ARCHIVE
- `h0_card_c9_dc` :: EXPERIMENT=legacy→ARCHIVE
- `h0_cardkit` :: ASSET(imported 6) :: EXPERIMENT=reproduce-only(h0-dataset kit · carried +532.8)
- `h0_features` :: EXPERIMENT=reproduce-only(h0-dataset builder · carried +532.8)
- `h0_join_pnl` :: EXPERIMENT=reproduce-only(h0 PnL-join · carried)
- `holdout_exness` :: EXPERIMENT=reproduce-only(v4 holdout +511.8 clock-corrected)
- `host19_accept` :: ASSET(imported 3) :: EXPERIMENT=self-test(จัดสถานะ run regress/RG14 บน .19 ตามตาราง state Progress Log 2026-10-20 · `--selftest` positive control + mutation ต่อ predicate · เจ้าของ verdict ของ series + report 22-world · classifier/judge = host19_state (2026-10-21) · ไม่ใช่ gate วิจัย)
- `host19_main_enum` :: ASSET(imported 1) :: EXPERIMENT=self-test(ไล่ทุกลำดับเหตุการณ์ของ main บน code จริงของ host19_main_state แล้วตรวจ invariant I1–I11 + FileStore · `--mutation` ทุก mutant ต้องถูกจับ + ตัวควบคุม · card AD-4 :144 · CLAUDE.md class-fix (จ) · ไม่ใช่ gate วิจัย · 2026-12-22)
- `host19_main_real` :: EXPERIMENT=self-test(กติกาของ main ผ่าน classify_attempt/may_spawn/judge จริงบน LOG/record บนดิสก์ · R1–R5 · `--mutation` 17 + ตัวควบคุม · card AD-4 :144)
- `host19_main_state` :: EXPERIMENT=self-test(โมดูลกติกาสถานะของ main · predicate · ไม่มี __main__ · host19_main_enum โหลดตาม path จึงไม่ถูกนับเป็น import · โหลดโดย host19_state.main_rules)
- `host19_preflight` :: EXPERIMENT=self-test(ตัวตน input/env สำหรับ .19 · manifest จาก git blob ของ treeish + tar · reference จาก header_fields() · assert venue ที่วัดได้ · `venue --out` · Progress Log 2026-10-20/21)
- `host19_run` :: ASSET(imported 1) :: EXPERIMENT=self-test(supervisor ทางเข้าเดียวของ preflight/regress/RG14 บน .19 · แทน `host19_run.sh` a47b192c (superseded · ไม่อยู่ใน manifest) · smoke2 บน .19 = gate · Progress Log 2026-10-21)
- `host19_state` :: ASSET(imported 10)
- `host19_watch` :: EXPERIMENT=self-test(ตีความ status check อ่านอย่างเดียวของ certify v2 A-1 บน .19 (stdin = output ssh + `ssh_rc=`) → OK/ALERT · spec host19_supervisor §14 A1-9 · `--selftest` case ต่อเกณฑ์ + ขอบ + negative control + main() + บรรทัด flip · `--mutation` ทุก mutant ใน MUTANTS ต้องถูก selftest จับ (CRASHED ไม่นับ) + control · จำนวน case/mutant = ผลสดของสองคำสั่งนี้ (ไม่คัดลอก · #11 F8) · คำสั่งเต็ม `python -I -B -X utf8 Scripts/host19_watch.py --selftest` (ไม่มี `-X utf8` บน console cp874 = UnicodeEncodeError exit 1 · #13 G3) · `A1_TOTAL` โหลดจาก cert_plan ตาม path (`spec_from_file_location` · rule g/k ของ ledger_check นับเฉพาะ import → dependency นี้ไม่ถูกนับเป็น imported ของ cert_plan · class เดียวกับ cert_plan → host19_state) · ไม่แตะ .19 · นอก HOST_FILES · ไม่ใช่ gate วิจัย · 2026-10-28)
- `ks_oc` :: EXPERIMENT=reproduce-only(SUPERSEDED READING · KS⁺ threshold table float-convention 4.86% · authority = eng16_ks (integer-lattice + OC) · F-A8 รอบ 22)
- `layer0_meanrev_pregate` :: EXPERIMENT=legacy→ARCHIVE
- `layer1_null_test` :: EXPERIMENT=legacy→ARCHIVE
- `layer2_real_data` :: EXPERIMENT=legacy→ARCHIVE
- `layer2b_bar_null` :: EXPERIMENT=legacy→ARCHIVE
- `ledger_check` :: EXPERIMENT=self-test(traceability tooling · --self-test fixtures+golden)
- `magnitude_at_trigger` :: EXPERIMENT=live→CLAIM-0014
- `mr_sim` :: EXPERIMENT=legacy→ARCHIVE
- `mut_battery` :: EXPERIMENT=self-test(mutation battery ของ card_scan · tempdir mirror · exit 1 ถ้า MISSED)
- `ms1_states` :: EXPERIMENT=wip (card MS-1 DRAFT)
- `mx1_macro_trend` :: ASSET(imported 1) :: EXPERIMENT=live→CLAIM-0032(card MX-1 · แนวโน้มดอกเบี้ย/หุ้น/น้ำมัน → ทิศทองวันถัดไป)
- `rr1_real_era` :: EXPERIMENT=live→CLAIM-0035(card RR-1 · ดอกเบี้ยที่แท้จริง → ทิศทองวันถัดไป)
- `nl1_pairs` :: ASSET(imported 3) :: EXPERIMENT=live→CLAIM-0025(card NL-1 · ทุกคู่ของตัวแปร DE-1 ทายทิศถึงสิ้นวันไหม · 2026-12-22)
- `nl2_windows` :: ASSET(imported 1) :: EXPERIMENT=live→CLAIM-0029(card NL-2 · คู่ของตัวแปรเฉพาะช่วงของวัน · 459 ช่อง · 2026-12-23)
- `opportunity_unit` :: EXPERIMENT=live→CLAIM-0001
- `opportunity_unit_v2` :: EXPERIMENT=superseded→CLAIM-0002
- `opportunity_unit_v3` :: ASSET(imported 1) :: EXPERIMENT=superseded→CLAIM-0002
- `opportunity_unit_v4` :: ASSET(imported 8) :: EXPERIMENT=live→CLAIM-0002
- `opportunity_validation` :: ASSET(imported 4) :: EXPERIMENT=live→CLAIM-0013
- `pin_ad4` :: EXPERIMENT=self-test(seal/check ของ pin block ad4_card.py · card AD-4 §7(11)(12)(12b) · commit spec · F2 รอบ 24)
- `r13_sigma` :: EXPERIMENT=reproduce-only(σ-generator readout sd(log σ)/ramp-share · card AD-4 §7(5) · synthetic)
- `review_gate` :: UNCONSUMED :: EXPERIMENT=tooling→(ตรวจบันทึก review ก่อนเรียก test ของ card ฝั่งหา · ไม่ใช่ผลวิจัย · 2026-12-23)
- `stage0_join` :: ASSET(imported 2) :: EXPERIMENT=reproduce-only(stage0-join · carried h0)
- `stage0_verify_import` :: EXPERIMENT=legacy→ARCHIVE
- `stageb_pipeline` :: EXPERIMENT=legacy→ARCHIVE
- `td1_daily_trend` :: ASSET(imported 2) :: EXPERIMENT=live→CLAIM-0030(card TD-1 · แนวโน้ม 1–12 เดือนทายทิศวันถัดไป · ถือข้ามวัน · fixing รายวัน 1979–2017 · 2026-12-23)
- `test_b_direction_decomp` :: ASSET(imported 1) :: EXPERIMENT=live→CLAIM-0009
- `tp1_card` :: ASSET(imported 7) :: EXPERIMENT=superseded→CLAIM-0015
- `tp1_tick_features` :: ASSET(imported 1) :: EXPERIMENT=superseded→CLAIM-0015
- `tp2_inference` :: ASSET(imported 2) :: EXPERIMENT=live→CLAIM-0016
- `walk_forward` :: EXPERIMENT=reproduce-only(v4 anchored-WF +876)
- `xa1_fx` :: EXPERIMENT=live→CLAIM-0033(card XA-1 · ค่าเงินระหว่างวัน → ทิศทองถึงสิ้นวัน)

## CLAIMS

### CLAIM-0001
- **observed:** measurement foundation `edge_bar_mc.py` (ruin/edge-bar system-of-record · 3-metric: Orient $1.25 / **Stress ~5.6-7× v4** / Decision=eval_ruin) · `opportunity_unit.py` Oracle set: v4-blind lift **−2.2pp captured 47%**
- **supported:** ใต้ account-scale risk-unit + $100 ruin-target — **edge ต้องแรง ~7× v4 ให้ $100 รอด**
- **not-yet-supported:** ว่ามี construction ใดถึง ~7× ได้จริง
- **evidence-level:** L1
- **dependencies:** brain_v1_run walker · eval_ruin · account-scale risk-unit
- **invalidated-by:** ruin-model ผิด · risk-unit redefinition (เคยพลิก 4 ครั้ง §9:106)
- **kind:** experiment
- **status:** terminal
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[none] · seed-robust[NA] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 1 รอบ · Claude over-claim 2 headline (3.5×/35%) → แก้เป็น ~7×/47%
- **scope-of-death:** NA (positive-measurement)
- **reproduce:** python Scripts/edge_bar_mc.py ; python Scripts/opportunity_unit.py

### CLAIM-0002
- **observed:** Opportunity-Unit v4 FROZEN protocol (`opportunity_unit_v4.py` estimand-first) · L1: opportunity real **B(1R)=59%** · discovery ทิศถูก residual **~1.6R** ผิด 0.18R · **DIRECTION=คอขวด** ยืนยัน · naive-trigger floor **DirAcc 52.7%** (>coin CI-sig ที่ τ≥1.5)
- **supported:** ใต้ estimand ที่ freeze (PROTOCOL freeze ไม่ freeze RESULT) + H×stop sensitivity robust
- **not-yet-supported:** learned predictor ชนะ floor 52.7% (= CLAIM-0005/0010)
- **evidence-level:** L1
- **dependencies:** opportunity_unit_v4 estimand · brain_v1_run · day-clustered CI · circular-shift+dir-randomize null
- **invalidated-by:** estimand redefinition · trigger state-vs-event flip (เคยทำ DirAcc 62%↔85%)
- **kind:** experiment
- **status:** terminal (v2/v3 superseded-by-CLAIM-0002)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[permutation] · seed-robust[NA] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 6 รอบ · ข้อสรุปพลิก 4 ครั้งเพราะ measurement-definition (conditioning/risk-unit/state-event/outcome-cond)
- **scope-of-death:** NA
- **reproduce:** python Scripts/opportunity_unit_v4.py

### CLAIM-0003
- **observed:** fade ตายทั้ง 2 construction บน v4-entry — mirror **WR 12%** · exhaustion-fade **−0.6/ไม้ WR40%** robust (20+ DoF · 9/9 ปี · 2R ไม่พลิก)
- **supported:** ใต้ v4 entry distribution — "behavior-space ไม่มี additive headroom" = ยืน pooled-ceiling
- **not-yet-supported:** "fade ตายทั้งแนว" (scope = overshoot-of-level ≠ exhaustion proxy บน OHLCV)
- **evidence-level:** L1
- **dependencies:** fade_dataset · v4-entry population · brain_v1_run exit
- **invalidated-by:** exhaustion proxy อื่น (order-flow) · entry population ที่ไม่ใช่ v4
- **kind:** experiment
- **status:** FALSIFIED
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[mirror] · seed-robust[NA] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 1 รอบ · Claude แก้ too-clean bug
- **scope-of-death:** overshoot-of-level fade บน OHLCV ใต้ v4-entry (ไม่ใช่ fade ทั้งแนว · ไม่ใช่ order-flow exhaustion)
- **reproduce:** python Scripts/exhaustion_fade.py

### CLAIM-0004
- **observed:** Discovery NOT falsified — missed ∧ oracle-opportunity **+1.745 (n=31 WR54.8%)** (conditioning-error fix จาก −2.88 · ไม่ใช่ sign-flip) · decomposition: dir ตรง **+17.98/WR100%** ผิด **−13.48/WR12%** · **[07-10 validation `opportunity_validation.py` · pre-registered]** 3-population decomposition บนวัน v4-missed (826 วัน): **(a) anchor outcome-blind ลบทุก config** (both/W60 −1.482 n=759 · ช่วง −0.30..−2.75) · **(b) realizable = 0/7 trigger-config PASS** (FWE Bonferroni m=7 จ่ายเต็ม · ไม่มี config ถึง CI95-low>0) · **(c) ceiling oracle-conditioned ยืน** (pd +1.555 n=30 ≈ เดิม +1.745 · don/W120 +4.064 · both/W60 +3.662 · n~30-32 = full population ของวัน missed∧opp ทั้ง field)
- **supported:** additive opportunity **มีจริงในฐานะ oracle-CEILING เท่านั้น** (~+1.5..+4/ไม้ บน ~30 วัน/9 ปี) · **ไม่ realizable ด้วย ex-ante trigger-grid 7 config** (don/pd/both × W · FWE-paid) · base-rate วัน missed = ลบ · ยืนยัน PnL = Opportunity × DIRECTION: กุญแจ = discovery/direction ex-ante ไม่ใช่ trigger เพิ่ม
- **not-yet-supported:** realizable ด้วย mechanism นอก grid นี้ (representation/data ใหม่) · "Discovery ตายทั้งแนว" (scope = trigger-grid Momentum บน OHLC)
- **evidence-level:** L0 (validation รันแล้ว · promotion รอ Engineer adversarial round)
- **dependencies:** oracle=labeling-instrument (ไม่ใช่ target) · opportunity_unit_v4 (Q3 trigger frozen estimand) · discovery_probe · brain_v1_run
- **invalidated-by:** ex-ante rule ใดพิสูจน์ realizable CI-separated บน missed population · oracle-guardrail ละเมิด (hindsight-leak)
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[circular-shift พร้อม · ไม่ถึงคิว (0/7 ตกก่อน) + boot-CI] · seed-robust[N single-seed 20260710] · leak-guard[Y ex-ante trigger · Engineer verified no-leak + exit-mirror exact] · verified-by[Engineer]
- **correction-lineage:** corrections 1 รอบ · Engineer จับ Claude วัดผิด population (all-missed 94% chop) เกือบสรุป ceiling→StageF · 07-10 validation: design ผ่าน Engineer 2 รอบ (D1-D6+A-1 FWE) ก่อนรัน · execution-review 07-11 Engineer PASS (Q-A ยืนทุกแกน)
- **scope-of-death:** realizable-additive ด้วย trigger-grid don/pd/both × W{30,60,120} บน SEARCH (ไม่ใช่ ceiling · ไม่ใช่ mechanism อื่น)
- **annotation 2026-12-22 (card DE-1 §6 · `de1_hourly_direction.py` claim4):** ไม้ของวันที่จบก่อนเวลาปิดถูกตัดทิ้งโดยไม่นับ · นับครบแล้ว n เพิ่ม 38–66 ต่อ config (both/W60 759 → 824) · ค่าเฉลี่ยทุก config สูงขึ้น 0.055–0.237 $/ไม้ (both/W60 −1.482 → −1.290) · ไม่มี CI ใดเปลี่ยนข้าง จึงยังเป็น 0/7 · เลขเดิมคงไว้ · ผลดิบ Research/find/de1_claim4_recount.txt
- **reproduce:** python Scripts/opportunity_validation.py ; python Scripts/discovery_probe.py

### CLAIM-0005
- **observed:** Direction Predictor v0 honest NEGATIVE — OOS **−0.093R** ≈ follow-trigger −0.094 ≈ perm-null −0.095 · features lift **+0.006R (~0 UNDERFIT)** · oracle-if-dir-known **+0.775R** · payoff-dir SIGN-FLIP train −0.125→OOS +0.018
- **supported:** ใต้ **linear/univariate OHLCV + 1R/1.5R exit** — ไม่มี OOS cost-clearing directional edge · fit ไม่ได้แม้ in-sample
- **not-yet-supported:** "ทำนายทิศไม่ได้" ทั่วไป (info-theory ceiling ยังไม่พิสูจน์ · nonlinear/representation/adaptive ยังไม่เทส) · "non-stationarity = root cause" (over-claim ที่ downgrade แล้ว)
- **evidence-level:** L1
- **dependencies:** direction_predictor objective=E[signed-R] · feature as-of ≤ bar · train12-17/OOS18-20 · label=trade_R
- **invalidated-by:** nonlinear/tick-representation ให้ OOS edge · exit-policy อื่น
- **kind:** experiment
- **status:** superseded→CLAIM-0010 (label trade_R ≠ real exit · re-measured)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[permutation] · seed-robust[N] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 1 รอบ · downgrade over-claim (bottleneck/non-stationary-root/GBM/0-19-dead → DIAGNOSTIC ไม่ใช่ verdict · §9:119)
- **scope-of-death:** linear/univariate OHLCV representation + intraday 1R/1.5R exit (ไม่ใช่ทุก representation/exit)
- **reproduce:** python Scripts/direction_predictor.py

### CLAIM-0006
- **observed:** Direction Predictor v1 (sign-stability gate + family-expand) — INCONCLUSIVE · **holdout-leak `direction_predictor_v1.py:122`** (เลือก stable feature จาก OOS corr แล้ว eval บน OOS เดียวกัน) · exit=`trade_R` ไม่ใช่ real-walk
- **supported:** ไม่มี claim ยืน (leaky · superseded)
- **not-yet-supported:** ผล v1 ใดๆ (leak ทำให้ optimistic)
- **evidence-level:** L0
- **dependencies:** direction_predictor_v1 build (infra ให้ 4 gate) · fit_signedR · sign-stability gate
- **invalidated-by:** leak fix แล้วผลเปลี่ยน (คาด) · real-exit label (CLAIM-0010)
- **kind:** experiment
- **status:** superseded→CLAIM-0010
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[permutation] · seed-robust[N] · leak-guard[N] · verified-by[self]
- **correction-lineage:** corrections 0 รอบ · flagged leak `v1:122` ยังไม่ fix (superseded ก่อนถึงคิว)
- **scope-of-death:** v1 sign-stability approach บน intraday trade_R (leaky · ไม่นับเป็นหลักฐาน)
- **reproduce:** python Scripts/direction_predictor_v1.py

### CLAIM-0007
- **observed:** in-hand direction-channel LEARNED features ไม่เพิ่ม OOS direction skill ใต้ label `trade_R` — OHLC sign-MI **1/19** · tickvol **0/7** · Gate-A linear domain-classifier AUC **0.547** · magnitude predictable **+0.66** (label-agnostic) **[⚠ DEMOTED 07-12: '+0.66' ไม่มี artifact ต้นทาง — รันครบ 4 source (gate1/gate_magnitude/gate_c/gate2 · script unchanged ตั้งแต่ 13cefaf + deterministic): ค่าจริง = in-sample MAGNITUDE-MI 6/19 FWE-sig (DIAGNOSTIC/overfit-floor · de-cluster [5,1,6]/19) · OOS straddle-net-cost ตาย (ทุก bucket ลบ CI-excl-0 · Spearman +0.0253)]** · MDE CI-half **~0.043R** vs ruin-safe **0.37-0.46R**
- **supported:** ใต้ intraday 1R/1.5R `trade_R` label + tested representation — learned features ไม่ add · Gate-A ลด static-model prior (**ไม่ eliminate**)
- **not-yet-supported:** "direction ตายทุก channel" (label ผิด → CLAIM-0009) · "static-GBM ไม่ transfer" (linear เท่านั้น) · tick-price (ยังไม่เทส)
- **evidence-level:** L1
- **dependencies:** gate1/gate2/gate_c/gate_magnitude · direction_predictor_v1 build · label=trade_R intraday
- **invalidated-by:** re-measure ที่ real exit (เกิดแล้ว CLAIM-0009/0010) · tick-price representation ให้ MI
- **kind:** experiment
- **status:** superseded→CLAIM-0009 (label re-measured at real exit)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[permutation] · seed-robust[N] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 2 รอบ · Engineer catch (พลาดร่วม ~16 รอบ): วัดบน trade_R ≠ real EA exit · 07-12: demote "+0.66" (no-artifact transcription จาก session 07-08 — Claude รันครบ 4 source + Engineer verify อิสระ เลขตรงกัน · แทนด้วยค่าจริง script-owned ใน observed annotation)
- **scope-of-death:** learned OHLC/tickvol features ใต้ intraday 1R/1.5R trade_R label (ไม่ใช่ real-exit · ไม่ใช่ tick-price)
- **reproduce:** python Scripts/gate1_mi_ceiling.py ; python Scripts/gate_magnitude_oos.py

### CLAIM-0008
- **observed:** spread channel DEAD — de-cluster **[0,0,0]** · OOS **+0.004R** CI คร่อม 0
- **supported:** ใต้ label trade_R + spread-as-feature — ไม่มี directional signal
- **not-yet-supported:** spread ใต้ real-exit label (ไม่ได้ re-measure · low-priority · dead ทั้ง de-cluster)
- **evidence-level:** L1
- **dependencies:** gate_spread_mi · direction_predictor build · spread channel
- **invalidated-by:** spread ที่ real-exit ให้ signal (ไม่คาด · de-cluster ตายสนิท)
- **kind:** experiment
- **status:** DEAD-do-not-rerun
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[day-block] · seed-robust[N] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 0 รอบ · committed 69fe5c1
- **scope-of-death:** spread-as-direction-feature ใต้ trade_R (de-cluster + OOS ตายทั้งคู่)
- **reproduce:** python Scripts/gate_spread_mi.py

### CLAIM-0009
- **observed:** Test B 3-leg decomposition (floor/current/ceiling บน v4-entries · import walk() ตรง) = **direction load-bearing ที่ real EA exit** · mirror-symmetry property-test ผ่าน · field 2012-2020 SEARCH +532.8
- **supported:** direction มี skill ที่ exit จริงของ engine (trailing 1×R + overnight) — "direction ตาย" ของ gates = artifact ของ label trade_R ผิด
- **not-yet-supported:** ว่า LEARNED features จับ skill นั้นได้ (= CLAIM-0010) · magnitude vs direction attribution เต็ม
- **evidence-level:** L1
- **dependencies:** test_b_direction_decomp · brain_v1_run walk() canonical exit · day-clustered CI
- **invalidated-by:** walk() exit ไม่ใช่ canonical · mirror-symmetry แตก
- **kind:** experiment
- **status:** terminal
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[mirror] · seed-robust[NA] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 5 รอบ (Engineer design review · lookahead/glossary) · commit 7bf95b7
- **scope-of-death:** NA (positive · load-bearing established)
- **reproduce:** python Scripts/test_b_direction_decomp.py

### CLAIM-0010
- **observed:** direction-at-real-exit TERMINAL (seed-robust · deterministic) — v4 breakout-dir base−floor **+0.582$/ไม้ · lower-bound>0 ทุก 9 seed (min +0.133)** · 19-feat learned (linear+GBM-fair) aggregate **<0 ทุก seed (−0.39..−0.02) · ไม่มี seed CI-excl-0-positive** · oracle **+4.98** headroom **+4.6**
- **supported:** (a) **v4 breakout-direction = edge จริง CI-backed** ที่ real exit (b) **19 OHLC features ไม่มีหลักฐาน additive direction signal** ที่ real exit (seed-robust linear+GBM)
- **not-yet-supported:** **ceiling ยังไม่วัด** (direction ยังไม่ solved · headroom +4.6 เหลือ) · **ไม่ใช่ "proven-zero"** (inconclusive-to-null ไม่ใช่ harmful) · gate descriptors (abstain 17-66%) seed-fragile ไม่ freeze
- **evidence-level:** L1
- **dependencies:** direction_at_real_exit · dir_features · brain_v1_run canonical exit · per-fold train-only sign-gate · WF+embargo · per-call-site crc32-seeded rng · GBM sweep
- **invalidated-by:** richer representation/tick-price ให้ additive CI-positive · ceiling measurement > current
- **kind:** experiment
- **status:** terminal
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[permutation] · seed-robust[Y] · leak-guard[Y] · verified-by[adversarial]
- **correction-lineage:** corrections 6 รอบ (Engineer · Claude verified ทุกครั้ง) · a26a93e fallback-artifact · b42278f perm-null+stump · 9e846b4 N=1+circular-ceiling · 8f6b8e6 baseline-no-CI · rng-defect→crc32 · single-draw→multi-seed · meta-pattern: ลบ affirmative→ใส่นุ่มแทน · frozen f31fd60 · 07-10 no-behavior-change lint (unused import FEATS + dead unpack→`_` · Engineer verified 0 refs/ตัวเลขไม่เปลี่ยน — ไม่ใช่ correction ของผล)
- **scope-of-death:** 19-feat OHLC (linear+GBM) additive-direction ที่ real exit บน SEARCH 2012-2020 (ไม่ใช่ ceiling · ไม่ใช่ tick-price · ไม่ใช่ proven-zero)
- **reproduce:** python Scripts/direction_at_real_exit.py

### CLAIM-0011
- **observed:** Research Traceability System — `ledger_check.py` (validate + --emit-index · ast import-scan robust · check-list = docstring SSOT · **+(k) imported-N == disk 2026-09-08 [AD-4 F4 รอบ 15 · วินมอบ technical] · self-test count = `--self-test` output (ห้าม pin เลข · F-A5 รอบ 22)**) · self-test + golden ALL PASS (count = --self-test output) · LEDGER/ARCHIVE/STATUS-trim/DoD
- **supported:** ปิด owner-problem 4 ข้อ (experiment-visibility/lineage/result-single-SoR/owner-audit) ด้วย mechanical enforcement 2 axis (ASSET import-scan · EXPERIMENT __main__)
- **not-yet-supported:** disposition correctness (validator existence-only · semantic mis-tag ต้อง human-review) — residual limit
- **evidence-level:** L1
- **dependencies:** ledger_check --self-test · ast · Plan/TRELLIS-010_LEDGER.md
- **invalidated-by:** scan-logic common-mode bug (golden-fixture pin) · new exotic import/main syntax
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[none] · seed-robust[NA] · leak-guard[NA] · verified-by[Engineer]
- **correction-lineage:** corrections 12 รอบ (v1→v-final-6 · DEFECT-8/9/10 + BLOCKER · Engineer FAIL 10 → PASS · closure 07-10: F1 substring→startswith + check(i) arrow-target + F2 count-derive + fixture(ix) regression-guard — Engineer PASS-with-changes · 07-10b: check(j) status-token invariant + leading_token single-parser refactor (h)/(i) — Engineer PASS-with-changes CRITICAL-1 .get + MAJOR-1 good_claim) · Claude verify import-scan 3-way agree
- **scope-of-death:** NA (tooling · existence-check ไม่ตัดสิน semantics = known limit)
- **reproduce:** python Scripts/ledger_check.py --self-test

### CLAIM-0012
- **observed:** v4 "Dual Asian-Range Breakout" carried candidate — canonical `dual_asian_sim.py` · anchored-WF OOS 2015-26 **+$785.6 PF1.11** → weekend-HALT fix **+$876 P(≤0)7.6%** · holdout Exness EU-corrected **+$511.8 PF1.54 maxDD320**
- **supported:** candidate มีหลักฐานเบื้องต้น + ระบบทดสอบครบ (mirror-no-new-param · 15.5y)
- **not-yet-supported:** **"proven edge"** — Engineer NO-GO · bootstrap CI95 กว้าง · กำไรกระจุก 2023-26 · dual ไม่มี OOS เหลือ · real-tick CONFIRM ยังไม่ผ่าน (~~clock-fix รอ Gate 0~~ → แก้ 09-03: Gate 0 ปิดแล้ว 07-04 clock ปิดเด็ดขาด [Progress Log 07-04 · Engineer PASS-conditional] · ที่ยังไม่ผ่าน = proven-edge bar เอง: 2026 real-tick n=11 ติดลบ explained cost-residual C2 · ยังไม่มี demo/forward)
- **evidence-level:** L2
- **dependencies:** dual_asian_sim canonical · walk_forward · holdout_exness · clock EU-DST
- **invalidated-by:** real-tick tester ติดลบ · holdout เดือนใดพลิก · WF selection ไม่เสถียร
- **kind:** experiment
- **status:** live (candidate · carried-forward)
- **fairness:** field-tag[SIM-SEARCH,holdout] · pipeline-owned[Y] · null-control[none] · seed-robust[NA] · leak-guard[Y] · verified-by[Engineer]
- **correction-lineage:** corrections 1 รอบ · holdout +802 (US-rule ผิด) → +511.8 (EU ground-truth) · ห้ามเลือกกฎจาก P&L
- **scope-of-death:** NA (candidate ยังไม่ falsified · ยังไม่ proven)
- **reproduce:** python Scripts/dual_asian_sim.py

### CLAIM-0013
- **observed:** magnitude rank บน realizable population (both/W60 trades วัน v4-missed · **proxy = day-mean GBM-straddle forecast เฉลี่ยบน v1-events** · TEST_YEARS 2015-20 · n=512): **Spearman(pred, |pnl|) = −0.012 CI[−0.088,+0.086]** · top-half−bottom-half (signed pnl) **−0.629 CI[−2.720,+1.311]**
- **supported:** **ตรวจไม่พบ** ranking ใต้ proxy ทื่อ 3 ชั้น (day-mean · cross-event กับ trigger จริง · TEST_YEARS-only) — **ไม่พอสรุปว่า magnitude ไม่ transfer** (not-detected ≠ falsified · power problem ไม่ใช่ signal absence — Engineer execution-review)
- **not-yet-supported:** **event-specific/at-trigger magnitude forecast** — ผ่าน v1 intraday-features = **structurally blocked** (CLAIM-0014 · trades ตัดสิน session-open) · ต้อง session-open features ถ้าจะเทส · "magnitude ตายทั้งแนว" · in-population เดิมของ CLAIM-0007 ไม่ถูกแตะ · exit/representation อื่นยังไม่เทส
- **evidence-level:** L0
- **dependencies:** opportunity_validation · direction_predictor_v1 build · gate_c_wf gbm/TEST_YEARS · population (b) ของ CLAIM-0004 validation
- **invalidated-by:** at-trigger magnitude forecast rank ได้ CI-separated (จะ supersede not-detected นี้) · join-coverage bias พิสูจน์ได้
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y] · null-control[bootstrap-CI เท่านั้น] · seed-robust[N] · leak-guard[Y expanding-WF] · verified-by[Engineer]
- **correction-lineage:** corrections 1 รอบ · design ผ่าน Engineer 2 รอบก่อนรัน (INT-2) · execution-review 07-11: Engineer downgrade "FAIL/ไม่ transfer" → "not-detected-under-blunt-proxy" (Claude over-claim · แก้แล้ว)
- **scope-of-death:** NA (not-detected · ไม่ใช่ falsification — ดู supported)
- **reproduce:** python Scripts/opportunity_validation.py

### CLAIM-0014
- **observed:** at-trigger magnitude บน realizable population = **โครงสร้างเทสไม่ได้ด้วย v1 features**: trades 759 → i≥240 eligible **1** (dropped 758 · hour-dist {1:87, 2:597, 3:65, 4:5, ...}) → join ∧ TEST_YEARS = **0** · fail-loud STOP ตาม pre-registration · discriminator: trade เดียวที่ k≥240 **join พบจริง** (2014-05-23/276 → True) = join-key ถูก ไม่ใช่ bug · k median=72 max=276
- **supported:** first-event ของ both/W60 บนวัน missed = **ตัดสินตอนเปิด session/ข้ามคืน** (ชม.1-3 = 749/758) ↔ v1 features ต้องการประวัติ 240 session-bars → **disjoint 98.7% เชิงโครงสร้าง** · CLAIM-0013 วัดได้เพราะ day-mean เฉลี่ยบน bars (i≥240) ที่ disjoint กับ trade bars — ไม่ใช่แค่ diluted
- **not-yet-supported:** at-trigger magnitude ด้วย **session-open features** (prior-day/overnight/first-N-bars · ไม่พึ่งประวัติ 4 ชม.) — ยังออกแบบ/เทสได้ถ้าคุ้ม (prior หลัง demote +0.66 = บางมาก · priority ต่ำ)
- **evidence-level:** L1 (discriminator reproduce อิสระ 2 ฝ่าย: Engineer + Claude เลขตรงกันทุกตัว)
- **dependencies:** magnitude_at_trigger · opportunity_validation population · direction_predictor_v1 build (meta+i) · gate_c_wf gbm/TEST_YEARS
- **invalidated-by:** session-open feature set ทำ at-trigger test ได้จริง (จะ supersede "untestable")
- **kind:** experiment
- **status:** terminal (structural-wall · ไม่ใช่ผลวัด — การวัดทำไม่ได้ใน config นี้)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y fail-loud guard] · null-control[NA ไม่ถึงการวัด] · seed-robust[NA] · leak-guard[Y] · verified-by[Engineer+Claude discriminator ตรงกัน]
- **correction-lineage:** corrections 0 รอบ · design ผ่าน Engineer 3 รอบก่อนรัน (TRAP-1/2/5 · MISS-1/2 · SEED-1) · wall review: Engineer แยกสมมติฐาน structural-vs-join-bug ด้วย evidence
- **scope-of-death:** at-trigger magnitude **เฉพาะผ่าน v1 intraday-history features** บน first-event population นี้ (ไม่ใช่ session-open features · ไม่ใช่ population อื่น)
- **reproduce:** python Scripts/magnitude_at_trigger.py

### CLAIM-0015
- **observed:** Card TP-1 tick-price nested-incremental ที่ real exit (n=1486 · 6 bid tick features event-time N=3000 · baseline 24 = 19-FEATS + 4 M1-shadows + log_winsec · pre-registered ก่อนรัน) — **LINEAR GATED (primary): agg [−0.7303, +0.0821]$/ไม้ · CI-lower [−1.2278, −0.1358] · 0/9 seed CI-positive** · **perm-null B=1000 (รันจริง): observed −0.2352 · p=0.8052** (null mean −0.1172 · p95 +0.0761) · **FORCED-IN (gate-bypass tick): agg [−0.5480, +0.4190] · 1/9 seed CI-lower>0 (+0.0280 — ⚠ single-seed บางเฉียบเหนือ 0 · verdict INCONCLUSIVE ยืนบนเส้นนี้ตาม asymmetric rule ที่ pre-register)** · **GBM nested (A/B same-hyperparams): agg point บวกทุก seed [+0.0069, +0.1916] แต่ 0/9 CI-positive [⚠ ANNOTATED 07-14 (Engineer required-edit · TP-2 calibration): H0 แท้ผลิต pattern point-positive นี้เองผ่าน null-mean elevation (TP-2 run วัดจริง +0.093/+0.104 · calib-demo ≈+0.12) — "GBM 9/9 บวก" = mechanical ไม่ใช่ weak-signal · หลักฐาน = CLAIM-0016]** · gates: G1-SOFT reconstruction 100.0000% ทุกปี (~3.15M bars · bad=0 · buildlog artifact) · G1-HARD PASS · G3 future-mask+shadow-sentinel 54 entries (power พิสูจน์ด้วย negative-control 2 planted bugs ยิงจริง) · NaN-drop 0 · tickfeat SHA 94c8e68cf8ec6649
- **supported:** ใต้ 6 features + nested protocol นี้ — **ไม่พบ additive tick-price signal ผ่าน gated pipeline** (0/9 + perm-p 0.81) · verdict ตาม pre-registered asymmetric rule = **INCONCLUSIVE (gate-limited)** — forced-in มี 1/9 seed CI-positive → **ห้ามเรียก KILL / ห้าม eliminate frontier** (univariate sign-gate อาจกด conditional signal — เงื่อนไขที่ประกาศก่อนรัน)
- **not-yet-supported:** "tick-price มี additive signal" (ไม่มีหลักฐาน CI-backed) · "tick-price ตาย" (gate-limited + GBM point-positive ทุก seed แต่ไม่ CI) · features/window/gate form อื่น · **prediction-score:** ทำนาย clean-null → ได้ INCONCLUSIVE — sub-outcome เป็น fact: aggregate −0.2352 ∈ [−0.30,+0.10] ✓ · gated 0/9 ✓ · perm>0.05 ✓ · GBM ทาย ≤0 ✗ (point บวกทุก seed) · **2/4 metric เบนเข้า weak-signal (GBM 9/9 point-positive + forced-in 1/9)** — ไม่นับเป็น "ถูก 3/4" (Engineer M-4: เกณฑ์ผิดที่ pre-register โดน forced-in ชนตามตัวอักษร)
- **evidence-level:** L1 (Engineer execution-review 07-14: reproduce ทุก inferential number + feature spot-check โค้ดอิสระ — precedent CLAIM-0014)
- **dependencies:** tp1_tick_features (frozen SHA) · tp1_card (fit_predict+return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict]) · direction_at_real_exit (build_rows/sign_gate/protocol) · brain_v1_run walker · dir_features · ticks eet 2012-2020
- **invalidated-by:** gate form ที่เห็น conditional signal (multivariate/nested-gate) ให้ผลชัดทางใดทางหนึ่ง · feature set richer · execution-review พบ defect
- **kind:** experiment
- **status:** superseded→CLAIM-0016 (inference-completed · facts carried — ไม่ใช่ re-measured)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y verdict จาก script] · null-control[permutation B=1000 pipeline-run · review-verify = code-audit + B=40 sanity (p 0.854 สอดคล้อง 0.805) ไม่ใช่ full re-run — ประกาศตรง] · seed-robust[Y 9-seed ทั้ง 3 branch] · leak-guard[Y G1 HARD/SOFT(assert≥99.9) + G3 future-mask+shadow-sentinel + negative-control พิสูจน์ guard power + strict boundary t(j)+60s] · verified-by[Engineer execution-review + apply-plan review 07-14]
- **correction-lineage:** corrections 2 รอบ · design ผ่าน Engineer 3 รอบก่อนรัน (R1 B1-B3/M1-M6 · R2 P1-P6 · R3 Issue1-6 — spec v2 ใน docstring tp1_card) · Claude จับ Engineer ผิด 1 (M4b Exness ticks ไม่มีจริง) · Engineer จับ Claude 2 (corr-gate → nested · perm ไม่เคยรันใน template) · G1-HARD checker bug (partial-first-minute 1,467) จับโดย fail-loud เอง แก้ก่อนมี output · **รอบ 2 (07-14 execution-review M-1..M-4 + apply-plan F-1..F-5):** integrity hardening (buildlog artifact + SOFT assert + shadow-sentinel non-mutating + negative-control) — no-behavior-change พิสูจน์ด้วย CSV SHA เท่าเดิม · prediction-score แก้จาก "3/4" เป็น framing ตรง (M-4)
- **scope-of-death:** NA ในตัว claim นี้ (INCONCLUSIVE ถูก supersede — elimination verdict อยู่ CLAIM-0016)
- **reproduce:** python Scripts/tp1_tick_features.py ; python Scripts/tp1_card.py

### CLAIM-0016
- **observed:** TP-2 inference completion (pre-registered spec v2 · Engineer 3 รอบ · `tp2_inference.py`) — **observed script-owned: S1 GBM-median9 = +0.1215** (per-seed ตรง provisional ทุกตัว — ไม่มี threading deviation) · **S2 forced-median9 = −0.0742** · **p(S1 · primary C-a GBM-projection residual-perm · B=1000) = 0.3976** (null mean **+0.0929**) · p(S1 · OLS residual-perm cross-check) = 0.4496 (null mean +0.1039) · **p(S2 · OLS residual-perm) = 0.0629** (null mean −0.2758 · observed สูงกว่า null +0.20 แต่ไม่ถึง α) · α=0.0167 (Bonferroni m=3: {S1, S2, GATED-linear p 0.8052 จาก TP-1}) · ไม่ trigger B-escalation · **calibration ก่อนรัน (20 H0-true draws · reproduce ได้ `tp2_inference.py calib`): NullA-OLS 1/20@0.05 median 0.625 · NullB-GBMproj 1/20@0.05 median 0.505 — both calibrate · C-a = theoretical model-match hedge** · ⭐ **null-mean elevation = mechanical property ของ nested-lift statistic (run นี้วัดจริง +0.093/+0.104 · calibration-demo context ≈+0.12 — แยกสนามวัดตาม Engineer MINOR-2)**
- **supported:** **KILL ตาม pre-registration** — ไม่มี statistic ถึง α ใต้ null ที่ calibration-checked → frontier tick-price **eliminated ใน scope ที่เทส** · **"GBM point-positive 9/9" ของ CLAIM-0015 = mechanical null-elevation ไม่ใช่ weak-signal** (observed +0.1215 ≈ null mean +0.093 · p 0.40) · methodology ถาวร: nested-lift point-positivity ≠ signal
- **not-yet-supported:** tick-price representation อื่น (event-stream/multi-scale/richer features — อยู่ frontier แถว nonlinear ที่ยัง open) · population อื่น · **ไม่ใช่ proven-zero** (sensitivity floor ≈ +0.28/ไม้เหนือ null — order-of-magnitude จาก calib draw เดียว ไม่ใช่ power analysis · Engineer MINOR-1) · prediction ผม 2/3: p(S1) ∈ [0.3,0.7] ✓ (0.3976) · ไม่มี p<α ✓ · **p(S2)>0.5 ✗ (จริง 0.0629 — forced-in observed ดีกว่า null ของมัน +0.20 = เลขที่ signal-like สุดของทั้ง arm แต่ไม่ถึง α · บันทึกตรงไม่ฝัง)**
- **evidence-level:** L1 (Engineer execution-review 07-14: observed reproduce bit-exact ทุก seed · nulls B=50 sanity ตรง tail/mean · code-path audit ครบ — บาร์เดียวกับ CLAIM-0014/0015)
- **dependencies:** tp1_card machinery (build_rows/sign_gate/fit_predict/PAY-cache) (return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict]) · tp1_tickfeat frozen SHA 94c8e68c · direction_at_real_exit · brain_v1_run walker · calibration demo in-script
- **invalidated-by:** richer/event-stream representation ให้ผล CI-positive ที่ยัน calibrated-null ได้ · พบ mis-calibration ของ null ภายหลัง (เกิน resolution 20 draws) · execution-review พบ defect
- **kind:** experiment
- **status:** terminal (inference-completed · ปิด INCONCLUSIVE limbo ของ CLAIM-0015)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y observed+p+verdict emit จาก script ทั้งหมด] · null-control[residual-permutation ×3 · B=1000 · calibration-checked 20 H0-true draws · plain-perm ถูกตัด (ไม่เคย calibrate กับ GBM statistic)] · seed-robust[Y statistic = median ข้าม 9 model-seeds] · leak-guard[Y inherits TP-1 gates · perm train-side เท่านั้น · selection-contamination declared (S1 ถูกเลือกหลังเห็น TP-1)] · verified-by[Engineer execution-review 07-14 — reproduce อิสระ (observed bit-exact · null sanity B=50 · p-formula back-check 63/1001) + ยืนยัน no-p-hacking (primary Ca ให้ p ต่ำกว่า = conservative ต่อ KILL · Bonferroni ทิศ conservative)]
- **correction-lineage:** corrections 0 รอบหลังรัน · design 3 รอบก่อนรัน: R1 B1 "plain-perm anti-conservative" → Claude หักล้างทิศด้วย H0-true demo (3/3 draws) · R2 จับ demo Claude circular + cross-fold bug (I-4) + runtime ผิด 10× (จริง 1.62s/eval) + บังคับ calibration · R3 audit demo = FAIR + 5 changes (script-owned observed · ตัด plain-perm · diagnostic line · CLAIM-0015 annotation · C-a=hedge language) · Claude disclose M5: tp1_card ประกาศ GBM-perm แต่ไม่เคยรัน → docstring แก้ + process-check "ทุก pre-registered test ต้อง emit หรือ mark deferred"
- **scope-of-death:** tick-price **6 features (imb/path_eff/srun/mvol/dur_cv/lvl_act · bid-only · event-time N=3000) ผ่าน linear+GBM ที่ real walk-exit บน SEARCH 2012-2020 · MDE ≈ +0.28** [annotate 2026-12-23: ค่านี้คือ sensitivity floor ตาม `not-yet-supported` ไม่ใช่ MDE80] — ไม่ใช่ tick-price ทั้งแนว · ไม่ใช่ event-stream · ไม่ใช่ proven-zero
- **reproduce:** python Scripts/tp2_inference.py ; python Scripts/tp2_inference.py calib

### CLAIM-0017
- **observed:** Card ES-1 event-stream DC multi-scale ที่ real exit (pre-registered spec v4 · Engineer 4 รอบ · `es1_card.py` · n=1486 · 8 DC encodings δ∈{0.1,0.25,0.5}×aw บน M1 session closes 01:00→close(j) · baseline 20 = 19-feat + rjR) — **observed script-owned: S1 linear-forced-median9 = −0.1427 · S2 GBM-nested-median9 = −0.1269** · **p(S1 · OLS residual-perm B=1000) = 0.4446** (null mean −0.1603 · null-p95 +0.0665) · **p(S2 · GBM-proj residual-perm B=1000) = 0.4635** (null mean −0.1362 · null-p95 +0.0822) · α=0.025 (m=2) · ไม่ trigger escalation · **calibration ก่อนรัน (15 H0-true draws · reproduce ได้ `es1_card.py calib`): S1 0/15@0.05 median 0.510 · S2 1/15@0.05 median 0.500 — both calibrate** · gates: UNDEF==0 assert ✓ · slice-discipline 54 entries (M2: guard เชิงโครงสร้าง — **no-lookahead power = smoke NEG-CTRL planted span+20 ยิงจริง**) ✓ · R-match ผูก walker ทุกไม้ ✓ · DIAG (descriptive-only): drop-δ0.25 ทำ S1 ดีขึ้น +0.163 (scale กลาง = noise ต่อ linear) · GATED −0.1796 · leave-max-out = **z-profile report เท่านั้น ไม่ recompute** (|z|max 9.46sd · 13 วัน>4sd · ตัด row เปลี่ยน fold-structure — M3)
- **supported:** **KILL ตาม pre-registration** — observed ทั้งสองนั่งบน null-mean ของตัวเองพอดี (S1 −0.143 vs −0.160 · S2 −0.127 vs −0.136) → DC multi-scale บน M1 closes **ไม่ add direction info เหนือ baseline ที่ real exit** · root-cause explanation: dc_align redundant กับ momentum block (linear-R² 0.04-0.19 · GBM-OOF 0.21-0.64) + os/dur/asym ไม่มี information เกิน composition — ไม่ใช่แค่ p≥α · **null-mean ES เป็นลบ (ต่างจาก TP-2 ที่บวก) = elevation เป็น per-feature-set** (methodology ถาวรต่อยอด CLAIM-0016)
- **not-yet-supported:** event-stream form อื่น (tick-DC · event-functional อื่น · richer nonlinear — frontier แถว nonlinear ยัง open เฉพาะ form เหล่านั้น) · "event-stream ตายทั้งแนว" · proven-zero (**sensitivity-floor ≈ +0.07/+0.08 $/ไม้** — not-detected ≠ falsified ตาม CLAIM-0013) · **prediction held: 2-independent + 1-implied** (KILL ✓ · p∈[0.2,0.9] ทั้งคู่ ✓ [0.4446/0.4635] · "ไม่มี p<0.10" = implied โดย band-edge — Engineer M-1: เกณฑ์ nested ห้ามนับ "3/3")
- **evidence-level:** L1 (Engineer execution-review 07-15: observed bit-exact ทุก seed + feature spot-check โค้ดอิสระ deviation 0.00e+00 + dissect mirror exact + null sanity B=50 — precedent CLAIM-0014/0015/0016)
- **dependencies:** es1_card (dissect mirror c9_dc_features:51-82) · tp2_inference machinery (TP2 class/null_run/proj) · tp1_card folds/fit_predict (return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict]) · direction_at_real_exit build_rows · brain_v1_run walker · h0_tickfeat rjR (frozen SHA)
- **invalidated-by:** event-form อื่นให้ผล CI-backed · calibration พบ mis-calibration ภายหลัง · execution-review พบ defect
- **kind:** experiment
- **status:** terminal (KILL scoped · ไม่มี middle branch ตาม pre-registration)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y observed+p+verdict+MDE emit จาก script] · null-control[residual-perm ×2 · B=1000 · calibration-checked 15 draws ทั้งสอง statistic ของ card เอง] · seed-robust[Y median-9] · leak-guard[Y UNDEF-assert + slice-discipline + smoke NEG-CTRL power-proven + R-match] · verified-by[Engineer execution-review 07-15 — reproduce อิสระครบ (observed bit-exact · features 0-deviation · null B=50 sanity · calib audit) ไม่พบ result-affecting defect]
- **correction-lineage:** corrections 2 รอบ (1: drop-one diag mask-width crash — แก้หลัง observed ออกแล้ว ไม่ปนเปื้อน · + 4 bug ก่อนรัน: dead hook/GATED seed/MDE emit/tickfeat header · 2: execution-review M1-M3 — prediction "3/3"→"2-independent+1-implied" [nested criteria] + relabel guard เป็น slice-discipline + leave-max-out = z-report) · design 4 รอบก่อนรัน (R2 Claude หักล้าง δ-set ของ R1 ด้วย ES-window จริง · R3 two-field adjudication + Engineer จับ "ceiling" ผิดทิศ · R4 P1-P4) · selection-contamination declared (asym@0.1/dur@0.25 = occupancy-guided)
- **scope-of-death:** **8 DC encodings (δ∈{0.1,0.25,0.5}×aw · M1 closes · classic dissection) ผ่าน linear+GBM ที่ real walk-exit บน SEARCH 2012-2020 · sensitivity-floor ≈ +0.07/+0.08** — ไม่ใช่ event-stream ทั้งแนว · ไม่ใช่ tick-DC · ไม่ใช่ proven-zero **[⚠ ANNOTATED 07-16 (ES-2 R2 discovery · Engineer-verified 20k walks · violations=0): dc_asym = degenerate-by-construction — alternation ของ classic dissection ⇒ |up−dn|≤1 ⇒ asym=±1/n_dc (≈±0.03 ที่ n_dc 35) → มิติ event-imbalance = effectively untested ใน card นี้ (scope-hole ที่ "8 encodings" ครอบไม่ถึง) · verdict KILL ไม่กระทบ (degenerate เท่ากันทั้ง observed/null = แฟร์) · tshare ของ ES-2 [CLAIM-0018] = การเทสมิตินั้นครั้งแรก]**
- **reproduce:** python Scripts/es1_card.py ; python Scripts/es1_card.py calib

### CLAIM-0018
- **observed:** Card ES-2 tick-DC event-stream ที่ real exit (pre-registered spec v2 · Engineer 3 รอบ · extractor `es2_tick_dc_features.py` + card `es2_card.py` · n=1486 · 8 encodings: al/os ×{0.1,0.25,0.5}aw + **tshare@0.1** [แทน asym ที่ degenerate — first test ของมิติ event-imbalance] + dur_wall@0.25 · บน bid ticks [01:00, B) · baseline-20) — **observed script-owned: S1 linear-forced-median9 = −0.3888 · S2 GBM-nested-median9 = +0.0002** · **p(S1 · OLS residual-perm B=1000) = 0.8571** (null mean −0.2315 · p95 −0.0067 — observed **แย่กว่า null**) · **p(S2 · GBM-proj residual-perm B=1000) = 0.1289** (null mean −0.1493 · p95 +0.0726 — observed เหนือ null +0.15 · **เลข signal-like สุดของ event program แต่ไม่ถึง α**) · α=0.025 (m=2) · **[P1] population-overlap vs CLAIM-0017: 100% · Jaccard 1.0000 — near-controlled comparison ยืนด้วย membership asserted** · calibration ก่อนรัน (15 draws · reproduce `es2_card.py calib`): S1 0/15@0.05 median 0.610 · S2 0/15 median 0.730 · gates: G1-SOFT 100.0000% ทั้ง 9 ปี · UNDEF==0 · NEG-CTRL boundary-read ยิงจริง (n_ticks 15,725→15,810) · SHA ac7ccab5 frozen+buildlog · DIAG (descriptive): nested over baseline-28 (+M1-DC): S1 −0.1616 S2 −0.0269 (**tick เพิ่ม ~0 เหนือ M1-DC**) · drop-δ0.25 ทำ S1 ดีขึ้น +0.2257 (mid-scale = noise ต่อ linear — pattern เดียวกับ ES-1) · GATED −0.2817 · os z-profile 5.87sd/5 วัน (report-only) · หมายเหตุ: numpy corrcoef RuntimeWarning ใน sign_gate bootstrap = **execution-review-verified benign** (2 events ใน 108,644 บรรทัด · ช่วง KA-cache ตอนต้น · degenerate resample → feature นับ unstable = ทิศ conservative · KA baseline-only cached เหมือนกันทุก replicate = แฟร์ทั้ง observed/null · S2 ไม่ใช้ gate)
- **supported:** **KILL ตาม pre-registration** — S1 แย่กว่า null ของตัวเอง (tick-DC เป็นภาระต่อ linear) · S2 เหนือ null แต่ p 0.13 ไม่ถึง α · root-cause: cross-corr tick↔M1 ต่ำที่ 0.1aw (0.12 = ใหม่จริง) แต่ **ความใหม่นั้นไม่มี direction information** (baseline-28 diag: increment เหนือ M1-DC ≈ 0) → **in-hand event forms ครบ 4 (OHLC-GBM · tick-fixed-window · M1-DC · tick-DC) ทดสอบแล้วทั้งหมด — จบ representation program ในมือ** (qualitative note ไม่ใช่ falsification ของ event-stream ทั้งแนว)
- **not-yet-supported:** event-functional นอก in-hand (Hawkes/volume-clock/order-flow events) · richer nonlinear · ข้อมูลใหม่ (Stage-F-form) · **ไม่ใช่ proven-zero** (S2 sensitivity-floor ≈ +0.0726 — not-detected ≠ falsified) · **prediction: held 1-independent + band 1/2** (Engineer MINOR-1: "no p<0.10" ⇒ KILL โดยตรรกะ — นับแยกไม่ได้ [pattern นับ nested ซ้ำครั้งที่ 3 — TP-1/ES-1/ES-2 · เข้า memory แล้ว] · band: S1 ✓ · **S2 ✗ 0.1289 ต่ำกว่าขอบ — declared ไม่กลบ**)
- **evidence-level:** L1 (Engineer execution-review 07-16: observed bit-exact ทุก seed · feature spot-check โค้ดอิสระ dev 4.99e-07 · null sanity B=40 · baseline-28 non-contamination พิสูจน์ 2 ทาง · warning benign-confirmed — precedent CLAIM-0015/16/17)
- **dependencies:** es2_tick_dc_features (frozen SHA ac7ccab5) · es2_card (ES2⊂ES1⊂TP2 machinery) → tp1_card fit_predict+return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict] · es1_card (dissect/load_es/M1-DC สำหรับ baseline-28 diag) · tp1_tick_features manifest · brain_v1_run walker · h0_tickfeat rjR
- **invalidated-by:** event-functional นอก in-hand ให้ผล CI-backed · calibration mis-specification ภายหลัง · execution-review พบ defect
- **kind:** experiment
- **status:** terminal (KILL scoped · ไม่มี middle branch)
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y observed+p+verdict+MDE+overlap emit จาก script] · null-control[residual-perm ×2 · B=1000 · calibration 15 draws per-feature-set ของ card เอง] · seed-robust[Y median-9] · leak-guard[Y G1-SOFT 100% + UNDEF assert + slice-discipline + NEG-CTRL boundary-read power-proven + strict `<B`] · verified-by[Engineer execution-review 07-16 — reproduce ครบ (observed bit-exact · features อิสระ 4.99e-07 · null sanity · non-contamination 2 ทาง · warning benign)]
- **correction-lineage:** corrections 1 รอบ (execution-review MINOR-1: prediction "held 2/3" → "1-independent + band 1/2" — นับ nested implied ซ้ำครั้งที่ 3 ของ pattern เดิม · แก้ + memory updated) · design 3 รอบก่อนรัน (R1 B-1/B-2/M-1..4 · R2: Claude ค้นพบ asym-degeneracy + Engineer ตัด staged-gate ของ Claude [interaction blind-spot] · R3 P1-P4 implement-time) · dumps ก่อน freeze ครบ (occupancy/cross-corr/tshare — P&L-free) · selection-contamination declared (tshare@0.1/dur@0.25/δ set = occupancy-guided) · "near-controlled" claim ยืนด้วย overlap-audit (ไม่ใช่ assume)
- **scope-of-death:** **8 tick-DC encodings (δ∈{0.1,0.25,0.5}×aw · bid-only · classic dissection · tshare/dur wall-time) ผ่าน linear+GBM ที่ real walk-exit บน SEARCH 2012-2020 · sensitivity-floor ≈ −0.01/+0.07** — ไม่ใช่ event-stream ทั้งแนว · ไม่ใช่ proven-zero
- **reproduce:** python Scripts/es2_tick_dc_features.py ; python Scripts/es2_card.py ; python Scripts/es2_card.py calib

### CLAIM-0019
- **observed:** Card AD-1 STAGE-1 relationship-drift gate ที่ real exit (spec v8→work-order ratified 07-17 · design R1-R8 + adjudication 10 รอบ · `ad1_gate_calib.py` [canonical A · thresholds derive→assert==FROZEN 0.2033/0.1289/0.1394/0.0182 — M10 routing ใช้ derived] + `ad1_card.py` [canonical B · rebuild-from-session-record · **M8 acceptance: reproduce == run เดิม 07-16 MATCH ทุกค่า**] · n=1486 · 19-feat) — **c̄=+0.0717 · slope(lag1-5)=+0.0416 → NO-DETECT → STOP (binding gate — STAGE-2 ไม่รัน)** · cross-check real-perm q97.5=0.1874 vs synthetic 0.2033 = dev −7.8% OK · calib reproduce ตรงบันทึก: S1 0/15 med 0.640 nm −0.0007 · S2 1/15 med 0.640 nm −0.0012 · b=40 (R-ACF cap-limited) · machinery: fit_signedR/fit_predict rw=None/ones bit-exact 0.0 · S1/S2 rw=ones inert 0.0×9 seed · **STEP-3 RFLIP sweep (P&L-free · §9.1 pre-registered probe-informed · held 5/5 เกณฑ์ orthogonal): decay-arm false-STOP ≤1.7% ทุก P∈{2..8} blocks (bridge R4-M1 ขยายครอบ periodic — measured) · rolling-arm false-STOP hole P≈H (3/3.5): 16.7%/13.3% @ρ0.10 · 8.3%/8.3% @ρ0.15 · position = NO-DETECT class ทั้งหมด**
- **supported:** **exploratory NO-DETECT readout** — per-year feature→signed-R concordance ต่ำกว่า noise-floor ของ real data เอง (0.072 « 0.187) → smooth-adaptive (exp-decay H=480 · rolling K=300 · year-cadence) ไม่มี local relationship ให้ exploit บน 19-feat ที่ real exit · decay-primary STOP ปลอดภัยต่อ periodic-flip ทุก P ที่วัด
- **not-yet-supported:** **DISCLOSURE (บังคับอ่านคู่ verdict):** (i) STAGE-1 เคยรัน 07-16 ผู้เขียนเห็นผล · งานถูกถอนตามคำสั่ง Win — reconstruction 07-17 reproduce MATCH (ii) prediction 07-16 = **VOID ทั้ง 3 เกณฑ์** (foreknowledge + ไม่มี committed timestamp — ไม่ score) → claim นี้ = readout **ไม่ใช่ confirmatory** (iii) "reproduce-only" ในที่นี้ = deterministic re-run ของ look ที่ charge แล้ว **ไม่ใช่** LEDGER-disposition budget-exempt [C1] (iv) STAGE-2 ไม่รัน (binding gate + instrument-mismatch ต่อ residual) (v) **frontier ไม่ปิด** — residual measured: rolling-arm hole P≈H → detector/rolling follow-up card justified [M11 · +1 ⇒ 6/40 ถ้ารัน · วินตัดสิน priority] · declared นอก sweep: aperiodic · P<1 · P≥9 · phase/duty · representation อื่น · **ρ<0.10 (retention-hole region — นอก §9.1)** — mechanism: signal อ่อนลง → Δ ทั้งสอง arm เล็กลงสู่ noise-floor → false-STOP คาด ≤ ที่วัด (rolling-hole non-monotonic peak ~ρ0.10: 16.7% > 8.3%@ρ0.15 — range ที่ pre-register bracket worst case · วัดจริง = scope detector follow-up [M11]) · card-level residual นอกกรอบ sweep: fine-cadence [§6-drop] · MONO-rotation-blind [§3.0 declared] — 7-angle เต็ม = FRONTIER row adaptive · ไม่ใช่ proven-zero
- **evidence-level:** L1 (Engineer execution-review PASS-with-changes 07-17 — reproduce อิสระ 6/6 กลุ่มเลข · F-1 [stage1 derive→assert ในตัว — `Calib.from_arrays` กัน duplicate load · 3 จุด 177/188/190 · stage1 re-run เลขตรงเดิมทุกค่า] + F-2 [ρ-residual declare] applied · หมายเหตุ: L1 attest reproducibility+recording-integrity+disclosure — ไม่ใช่ confirmatory inference · S2-calib = เลขเดียวที่ reviewer ไม่ได้ re-run อิสระ (GBM-slow · trust ผ่าน S1-exact + regress GBM bit-exact))
- **dependencies:** ad1_gate_calib · ad1_card · Scripts/ad1_src/* (reconstruction source 6 ไฟล์) · fit_signedR+rw · tp1_card fit_predict+rw+return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict] · direction_at_real_exit build_rows · brain_v1_run walker
- **invalidated-by:** freeze-commit (STEP 5) ไม่เกิด · detector card พิสูจน์ exploitable drift จริง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH] · pipeline-owned[Y ทุกเลข emit จาก script] · null-control[real-perm cross-check 200 + calib 15 draws/statistic + RFLIP ε per-arm (ε_d 0.0211 · ε_r 0.0488)] · seed-robust[NA — gate deterministic] · leak-guard[Y thresholds FROZEN ก่อน P&L + §9.1 ก่อน sweep + fold 2015 ตัด + M8 acceptance] · verified-by[engineer execution-review PASS-with-changes 07-17 (reproduce อิสระ: stage1/regress/rflip/thresholds/calib-S1 · ยกเว้น calib-S2) + Claude-Verify code-level 3 จุดขยาย]
- **correction-lineage:** design R1-R8 (R5/R6 FAIL จับ over-claim/retro-label ของ Claude) + adjudication 10 รอบหลังถอน (S3 reject · VOID · budget 5/40 · C-exploit reshape · M7 probe พลิก mechanistic note: residual อยู่ P≈H rolling ไม่ใช่ P≫H) — ทั้งหมด = card doc Changelog
- **scope-of-death:** NA (exploratory STOP-readout — ไม่ใช่ falsification · frontier ไม่ปิด)
- **reproduce:** python Scripts/ad1_gate_calib.py ; python Scripts/ad1_card.py regress ; python Scripts/ad1_card.py calib ; python Scripts/ad1_card.py stage1 ; python Scripts/ad1_gate_calib.py rflip

### CLAIM-0020
- **observed:** Card AD-2 rolling-recency unconditional — **FREEZE record (pre-registered · main ยังไม่รัน — ห้ามอ่านเป็นผล):** spec v6 (design R1 FAIL → R7 · 7 รอบ review) · primary S1 = payoff(rolling-K300 true-subset linear) − payoff(expanding) $/ไม้ folds 2016-2020 (m=1 · index-subsetting — standardization บน subset) · **certification (P&L-free · N=200/variant · `ad2_cert_out/*.csv` re-derive ได้จาก seeds): null variant = scattered (เลือกด้วย power-at-decision) · α\*_decision = min(q05 0.060, 0.05) = 0.05 [cap กัน liberalize — uncapped FPR จริง 7.0%] · FPR@decision 4.0%(<)/4.5%(≤) · power bracket [33.3, 36.7]%@RFLIP-3.0 · 6.7%@RFLIP-3.5 (headline conservative 33.3% · B0=99 boundary — B=1000 coincide)** · readout O3 estimation-first: point anchor null-mean ≈ −0.010 (ไม่ใช่ 0 — G1 กัน CLAIM-0016 re-commit) + MDE floor = null-q95 (ไม่ใช่ SESOI — ห้าม equivalence-claim)
- **supported:** **KILL — confirmatory (clean freeze-commit 999ebd9 10:38 ก่อน run 11:21 · git-verified):** main 07-20 — **S1 point = −0.6395 $/ไม้ · null-mean (run-time H0 center) = −0.1559 · point−null-mean = −0.4835 · MDE floor (null-q95) = +0.2560 · p = 0.9650 (B=1000 · escalation ไม่ trig — นอก band ถูกต้อง)** → recency (rolling-K300) ไม่กู้ lift บน real payoff ภายใน declared power · per-fold descriptive: 2016 +0.3057 · 2017 −0.1325 · 2018 −0.5036 · 2019 −0.7278 · 2020 −2.1271 (monotonic) · DIAG K600 −0.1611 · **adaptive frontier: smooth [AD-1 exploratory NO-DETECT] + recency [AD-2 confirmatory KILL] = ปิดทั้งคู่บน 19-feat ภายใน power ที่ประกาศ — ไม่ใช่ proof-of-absence**
- **not-yet-supported:** **PREDICTION SCORING (R8 — ห้าม over-claim ทั้งสองทิศ):** KILL = **confirmatory-held** (p=0.965 ≥ α*_dec 0.05 · pre-registered decision) · point-anchor = **descriptive-MISSED** — point −0.64 ≪ null-mean −0.156 (คาด ≈) · **§8 misspec 2 จุด (บทเรียน methodology ถาวร):** (a) anchor pin เลข synthetic −0.01 ข้ามสนามมาใช้กับ real (−0.156) = **cross-field number ละเมิด "ติดป้ายสนามวัด"** — ที่ถูกต้อง anchor เชิงสัญลักษณ์ "≈ run-time null-mean" (b) **nesting invalid** — p≥α* bound แค่ upper tail · point≈null-mean → p≈0.5 ไม่ใช่ 0.965 (ความพลาดร่วม Engineer-G4 + Claude accept) — คู่บทเรียน CLAIM-0016 · **anti-recency = descriptive controlled เท่านั้น:** recent-300 แย่กว่า random-window n=300 เท่ากัน 96.5% (sample-size controlled) — inferential ได้แค่ "recent < random" ไม่ใช่ "expanding คือทางถูก" (p ไม่ได้ทดสอบ vs expanding) · opposite-tail ไม่ register — two-sided = fork ห้าม [G3] · **fold2016 trigger MET (+0.3057 > pooled q95 +0.2560) + 3 caveats บังคับ:** bar หลวม (per-fold point vs pooled-q95 — variance คนละระดับ) · positive เดียวใน 5 folds · = **detector follow-up eligible ให้วินจัดลำดับ ไม่ใช่ signal detected** · declared residuals: P≈3.5 underpowered (6.7%) · y-model-risk conservative · fine-cadence/MONO/aperiodic = FRONTIER
- **evidence-level:** L1 (Engineer execution-review R8 07-20 PASS-with-changes [record wording — applied] — reproduce point/per-fold/K600 exact + integrity git-verified · Claude-Verify reproduce อิสระตรงทุกตัว · หมายเหตุ: **AD-2 L1 = confirmatory** [clean pre-registration] แข็งกว่า AD-1 L1 [exploratory])
- **dependencies:** ad2_card · ad1_card (AD1 loader/folds/caches) · ad1_gate_calib (K_ROLL/Calib) · tp1_card fit_predict+rw+return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict] · direction_at_real_exit · brain_v1_run walker
- **invalidated-by:** detector follow-up (ถ้าวินเปิด) พิสูจน์ regime-conditional lift จริง · defect ใหม่ใน machinery ที่กระทบ p/point
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ · null-mean anchor = run-time real-field] · pipeline-owned[Y ทุกเลข emit จาก ad2_card] · null-control[certified N=200 scattered FPR@dec 4.0-4.5% + B=1000] · seed-robust[PERM_ROOT 20260721 declared] · leak-guard[Y freeze-commit 999ebd9 ก่อน main (git-verified 10:38→11:21) + FROZEN_CERT hard-gate + M10 re-derive assert + machinery-2 synthetic-only] · verified-by[engineer execution-review R8 PASS-with-changes (reproduce exact) + Claude-Verify independent reproduce]
- **correction-lineage:** R1 FAIL detector v1 (5 blocking) → swap rolling-primary [R2/R3 — จับ mask≠subset FB-1] → calib จับ scattered-null 13.3%@n30 → certify N=200 refute alarm (4.5%) [R4/R5 — cap α* กัน liberalize FPR 7%] → O3 estimation-first + G1-G4 [R6/R7 — comparator bracket · Phipson-Smyth convention] → R8 post-run: prediction-scoring แยกส่วน + จับ §8 misspec (cross-field anchor + one-sided nesting) — ทั้งหมด = card doc Changelog
- **scope-of-death:** recency hard-window (K=300 + K=600 DIAG) บน 19-feat ที่ real exit · SEARCH 2012-2020 · power 33.3-36.7%@P3.0 / 6.7%@P3.5 — นอกนั้น = declared residuals (ไม่ใช่ falsification ของ adaptive ทั้ง axis)
- **budget:** **6/40 family v3** (charge ที่ main 07-20)
- **reproduce:** python Scripts/ad2_card.py regress ; python Scripts/ad2_card.py certify ; python Scripts/ad2_card.py cert_report ; python Scripts/ad2_card.py main

### CLAIM-0021
- **observed:** Card AD-3 online regime-flip detector — **STAGE-A KILL: instrument-infeasible (free-KILL gate pre-registered §3.3 · real d ไม่เคยเข้า detector)** · detcal corrected (Page-CUSUM allowance k∈{0,0.1,0.2,0.3,0.4} × W∈{100,150} · h = q95 per-fold max-CUSUM บน **NOISE binding-null** · N=120/archetype · synthetic-y บน real X · seed root 20260722): **FPR@h ทุก cell 1.7-6.3% (คุมได้) · detection SINGLE-FLIP @ρ0.10 = 0.0% ทั้ง 10 cells** — ไม่มี cell ผ่าน convention bar (det ≥80% ∧ FPR ≤5% — external ประกาศก่อนรัน)
- **supported:** **instrument-infeasibility (scoped):** online CUSUM-on-lagged-window-cosine @ρ0.10 · W viable {100,150} (W≥300 → windows/fold 2-4 = CUSUM degenerate) บน 19-feat — **root = SNR wall**: per-window signal-norm ρ√nsig = 0.20 < noise-norm √(NF/W) ≈ 0.44 @W=100 (cosine-noise sd≈0.23 ของ AD-1 — คำเตือน FB-1 "lethality sub-year W" ยืนด้วยเลข) · ไม่มี W ที่ SNR พอ ∧ windows พอ พร้อมกัน
- **not-yet-supported:** **fold2016 anomaly = NOT adjudicated** — ไม่มี instrument feasible มาตัดสิน contiguity-vs-regime · **ห้ามอ่านเป็น "no regime structure"** (นั่นคือ outcome ของ STAGE-B ที่ไม่เคยเกิด) → คงเป็น declared residual · richer detector families (Markov-switching/LR-changepoint) = declared residual — ชน SNR wall เดียวกันที่ ρ0.10/W เดียวกัน (complexity-gate ไม่ให้ escalate) · **เลขรอบแรก (NOISE FPR 55.8/84.2% · det 20.8/32.5%) = confounded artifact ของ D1 zero-allowance + D2 STABLE-calibration — superseded ห้าม cite** (บันทึกใน lineage)
- **evidence-level:** L1 (Engineer R4: ตั้งสมมติฐาน "premature" แล้ววัดหักล้างตัวเองด้วย corrected probe · Claude-Verify reproduce ตารางเต็ม 10 cells อิสระตรงเป๊ะ · official rerun N=120 deterministic)
- **dependencies:** ad3_card · ad1_card/ad2_card loaders (→ tp1_card fit_predict+return_w [AD-4 ขั้น 2 · backward-compatible kwarg · ไม่ retro-touch verdict]) · ad1_gate_calib · synth worlds (STABLE/NOISE/SINGLE-FLIP/RFLIP)
- **invalidated-by:** instrument ตระกูลใหม่ที่ทะลุ SNR wall ได้จริง (ต้องเปิด card ใหม่ + justification ว่าต่างเชิง information)
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SYNTHETIC-on-real-X · P&L-free — real d ไม่ถูกแตะ] · pipeline-owned[Y ทุกเลข emit จาก ad3_card detcal] · null-control[binding-null NOISE calibration + dual-archetype FPR] · seed-robust[20260722 declared] · leak-guard[Y no-real-d-before-freeze บังคับใน script + free-KILL ก่อน charge] · verified-by[engineer R4 corrected-probe + Claude-Verify full-grid reproduce]
- **correction-lineage:** design R1 (FB-1..4: cross-scale cite · self-grading bar · reconcile AD-2 · segment-floor) + R2/R3 (convention-norm bar 80%/5% · asymmetric tolerance · non-vacuous contiguity · floor=100 [fold2016 measured 166] · zero-dominated null characterization · FPR unit pin) → detcal v2-spec = KILL แต่ confounded (D1-D4) → **R4 self-refutation: corrected detector ยิ่ง infeasible ชัด (det 0% ที่ FPR คุมได้)** — ทั้งหมด = card doc Changelog
- **scope-of-death:** detector-conditional axis เฉพาะ CUSUM-lagged-cosine @ρ0.10 · W∈{100,150} · 19-feat · SEARCH 2012-2020 — ไม่ใช่ falsification ของ regime-existence
- **budget:** **exempt — 6/40 คงเดิม** (STAGE-A P&L-free ทั้งหมด · ไม่มี real-payoff look — precedent RFLIP sweep [CLAIM-0019])
- **reproduce:** python Scripts/ad3_card.py regress ; python Scripts/ad3_card.py detcal

### CLAIM-0023
- **observed:** Card CE-1 — ความไวของการทดสอบทิศบนไม้ v4 ชุดเดิม (19 ตัวแปรของ CLAIM-0010 · pipeline และหลักฐานบวกตาม CI ใช้ไม้ OOS 977 ไม้ 2015–2020 · corr ตรงใช้ทั้ง 1,486 ไม้ 2012–2020) วัดบน 17,840 โลกที่จัดคู่ payoff จริงใหม่ · ขนาด edge ที่จับได้ 80% (MDE80 · $/ไม้ · S1 = สัญญาณตัวแปรเดี่ยวทำนายฝั่ง long/short 18 แบบ · ดีสุด/กลาง/แย่สุด): pipeline เดิม 0.28/0.37/0.51 · หลักฐานบวกตาม CI (หนึ่ง seed) 0.72/1.11/1.31 · corr ตรง 0.11/0.12/0.20 · เทียบกำไร v4 +0.385 $/ไม้ · S5 (ตัวแปรเดี่ยวทำนายว่า v4 ผิดทิศ 18 แบบ): pipeline 0.37/0.51/0.69 ใหญ่กว่า v4 15/18 · corr ตรง 0.11/0.24/2.25 ใหญ่กว่า v4 4/18 (clv5 dist_pdh dist_pdl dnwick) คร่อม 3/18 · S2 (ผลรวมเชิงเส้น): pipeline 0.35/0.48/0.56 · corr ตรง 0.18/0.22/0.25 · S3 (ผลคูณ): pipeline 0.37/0.56/0.62 · corr ตรง 0.15/0.21/1.67 · S4 (กลับเครื่องหมายตั้งแต่ 2018): pipeline จับไม่ได้ในช่วงที่ลอง · corr ตรง 0.87/1.03/1.19 · หลักฐานบวกตาม CI ใหญ่กว่า v4 ทั้ง 66 แบบ · false alarm: pipeline 0.056 · corr ตรง 0.067 (เพดาน 0.069) · T_lin และ T_gbm ติดลบทั้งคู่ 96% ของโลกที่ไม่มีสัญญาณ และ 0–43% ที่ edge 0.41 $/ไม้ (S1)
- **supported:** ผลตาม card = B: ไม้ชุดเดิมอาจตอบได้ด้วยการทดสอบความสัมพันธ์โดยตรงสำหรับสัญญาณแบบ S1 เท่านั้น (ความไวของ corr ตรงเป็นค่าดีที่สุด เพราะใช้การแปลงแบบเดียวกับวิธีฝัง · ไม่ครอบ S3–S5) · เงื่อนไข "หลักฐานบวกตาม CI" ของ CLAIM-0010 (วัดด้วยหนึ่ง seed) แทบไม่เห็น edge ขนาดเท่า v4: ที่ 0.41 $/ไม้ จับได้ 0–23% ใน S1 · lift ติดลบเป็นผลปกติของ pipeline เมื่อไม่มีสัญญาณ จึงไม่ใช่หลักฐานว่าตัวแปรทำให้ทิศแย่ลง · **"pipeline จับได้" = lift สูงกว่าโลกที่ไม่มีสัญญาณ ไม่ใช่ lift > 0** (เกณฑ์ของทั้งสองโมเดลติดลบเล็กน้อย · ที่ 0.41 $/ไม้ ใน S1 lift เฉลี่ยของ T_lin +0.15 และ T_gbm −0.03) จึงห้ามอ่าน 0.28–0.51 เป็นขนาด edge ที่ pipeline ทำกำไรเพิ่มได้
- **not-yet-supported:** มีหรือไม่มี edge จริง · เพดานของ edge (ต้องมีขั้นที่สอง pre-register แยก) · ความไวของการอ่าน 9 seed ตาม CLAIM-0010 · ความสัมพันธ์จริงของ 18 ตัวแปรกับทิศบนไม้ v4 (ยังไม่ทดสอบ) · **[เพิ่ม 2026-12-23]** ค่าแย่สุดของ corr ตรงใน S1 (0.20 · `pos_x_slope`) มาจาก 30 โลกต่อขนาด จึงคลาดเคลื่อนมาก: ที่ 0.13 $/ไม้ (ρ 0.1) ใบนี้จับได้ 16/30 แต่โลกใหม่ 1,500 โลกจับได้ 0.859 และ MDE80 ของทั้ง 18 ตัวอยู่ที่ 0.11–0.16 [Engineer · Claude ไม่ได้ตรวจ]
- **evidence-level:** L1 (Engineer คำนวณซ้ำจาก csv ด้วย code แยก 12-22: MDE80 ตรง 198/198 ช่อง · ผล B คงเดิมเมื่อสลับครึ่งหรือลดจำนวนโลกตั้งเกณฑ์ · Claude-Verify รัน reproduce ซ้ำตรงทุกบรรทัด · ไม่ได้สร้างโลกจำลองใหม่ ขั้นฝังสัญญาณพึ่ง selftest)
- **dependencies:** direction_at_real_exit (build_rows · pipeline) · direction_predictor · brain_v1_run
- **invalidated-by:** ข้อผิดในวิธีฝังสัญญาณหรือการจัดคู่ payoff ที่เปลี่ยน MDE ข้ามเส้น +0.385
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · payoff จริงจัดคู่ใหม่] · pipeline-owned[Y] · null-control[1,000 โลกตั้งเกณฑ์ + 1,000 โลกตรวจ] · seed-robust[N · seed ผูกกับชื่อโลก รันครั้งเดียว] · leak-guard[Y · frozen `85bc03b` ก่อนรัน · ไม่คำนวณความสัมพันธ์จริง] · verified-by[Engineer execution-review + Claude-Verify]
- **correction-lineage:** DRAFT 0–1 (ขอบบนของ edge) = SE FAIL → เปลี่ยนเป็นวัดความไว · SE PASS ก่อนรัน · คำทำนาย §7: B จริง A ไม่จริง และ S4 แย่กว่า S2 = ถูก · T_lin ไวกว่า T_gbm: S1 ถูก (17/18) · S2 และ S3 ไม่ชัด (Engineer นับจาก csv · card ไม่ได้กำหนดวิธีวัด)
- **scope-of-death:** n/a (วัดความไวของเครื่องมือ ไม่ใช่ claim ลบ) · ใช้ได้กับ pipeline, 19 ตัวแปร, entry ของ v4 และรูปแบบ S1–S5 เท่านั้น
- **budget:** exempt — 6/40 คงเดิม (ไม่ทดสอบสมมติฐานบนความสัมพันธ์จริง)
- **reproduce:** python Scripts/ce1_power_map.py --report 0.385 Research/find/ce1_85bc03b/s0.csv Research/find/ce1_85bc03b/s1.csv Research/find/ce1_85bc03b/s2.csv Research/find/ce1_85bc03b/s3.csv Research/find/ce1_85bc03b/s4.csv Research/find/ce1_85bc03b/s5.csv (output เดิม Research/find/ce1_run_85bc03b.out)

### CLAIM-0024
- **observed:** Card DE-1 — ทิศจนถึงสิ้นวันจากตัวแปร OHLC ทีละตัว ทุกชั่วโมง 02:00–21:00 (2,313 วัน · 44,494 เหตุการณ์ · exit และต้นทุนของ `trig_trade`): **max|t| = 3.33 · p = 0.0437 (79 ช่อง · สลับเครื่องหมายทั้งวัน 4,000 ครั้ง) → ผ่านเกณฑ์ของ card แบบเฉียด · ไม่ผ่าน multiple-testing ของโครงการ** (BH family 40 ใบ: อันดับ 1 ต้อง ≤ 0.00125 · ถ้านับ 7 ใบ ≤ 0.007) · คำนวณซ้ำด้วยการสลับ 200,000 ครั้ง p = 0.0497 (se 0.0005 · Claude คำนวณแยกได้ 0.0496) · ชุดละ 4,000 ครั้งด้วย seed อื่นผ่าน 0.05 ราว 56–62% · false alarm ในโลกสังเคราะห์ 0.058 · ช่องที่ p family ≤ 0.05: posrange 12–16 (corr +0.059 · t +3.33 · เครื่องหมายตรง 8/9 ปี) และ posrange ทั้งวัน (+0.042 · t +3.32 · 8/9 ปี · ซ้อนกับช่องแรก) · ถัดไป ไม่ผ่าน: open_ret 02–05 (−0.060 · p 0.059 · 9/9 ปี) · ret60 06–11 (+0.028 · p 0.097) · corr คุ้มทุน (เทรดทุกครั้ง / 10% ที่มั่นใจสุด · จากขั้น 0): ทั้งวัน 0.049/0.019 · 12–16 0.048/0.019 → posrange ทั้งวันไม่ถึงเส้นทุกครั้ง · 12–16 เกินเล็กน้อย · ทั้งสองเกินเส้น 10%
- **supported:** บน SEARCH 2012–2020 ใต้ exit นี้ มีหลักฐานอ่อน (ระดับ card นี้ใบเดียว) ว่าเมื่อราคาอยู่สูงในกรอบของวัน (เทียบ 250 วันก่อนหน้า) ฝั่ง long ถึงสิ้นวันดีกว่า short และกลับกัน ในช่วง 06–16 (ช่องที่ผ่านคือ 12–16) · ไม่เห็นในช่วง 17–21 (corr +0.003) · ไม่ผ่าน BH ของโครงการ
- **not-yet-supported:** **ยังไม่ใช่ edge และยังไม่ใช่กำไร** · กำไรหลังต้นทุนของกติกาใดๆ (ยังไม่รัน) · ขนาด corr จริง (ช่องที่ชนะจาก 79 ช่องมีแนวโน้มสูงเกินจริง) · ว่าเพิ่มจาก v4 หรือเป็นการวิ่งต่อแบบเดียวกัน · แนวโน้มที่สั้นกว่า 250 วัน (หักค่าเฉลี่ยย้อนหลัง 250 วันแล้ว t ยัง 3.17 · ตัดวันปิดเร็ว 147 วัน 3.44 [Engineer · ใกล้ที่สุดที่ทำซ้ำได้: ไม่มีแท่งตั้งแต่ 23:00 (ศุกร์ 20:00) 150 วัน 3.44 (Claude) · นิยามอื่น 67 / 74 วัน 3.39 / 3.34 · ชุด short+hole 145 วัน 3.27 · ตัวกรองที่ตัดทุกวันศุกร์ (เหลือ 1,749 วัน) 2.73 · 2026-12-23]) · corr ของกลุ่ม 10% (เส้น 0.019 เป็นค่าคำนวณแบบเส้นตรง ยังไม่ได้วัด) · ความเสถียร: posrange 12–16 แรงสุดปี 2013 (t 2.84) และ 2014 (2.15) ปีอื่นไม่เกิน 1.5 · 2019 ติดลบ · ไม่รวม 2013–2014 เหลือ 1.83 · ตัด 23 วันที่ส่วนร่วมใหญ่สุดเหลือ 1.90 (ค่าหลังตัดวันใหญ่ลดได้เองส่วนหนึ่งเมื่อผลรายวันหางหนา) · ผลนอก SEARCH
- **evidence-level:** L1 (Engineer คำนวณซ้ำอิสระ 12-22: 79 ช่องต่างไม่เกิน t 0.005 · สร้าง payoff, R, posrange ใหม่จาก M1 500 วันตรงกันทุกค่า · Claude-Verify คำนวณ p และรายปีแยก · L1 = ทำซ้ำได้ ไม่ใช่ว่าความสัมพันธ์มีจริง)
- **dependencies:** de1_hourly_direction · dir_features · opportunity_validation (`trig_trade` · build_days) · opportunity_unit_v4 · brain_v1_run
- **invalidated-by:** ข้อผิดในการสร้างเหตุการณ์หรือ null ที่ทำให้ p > 0.05 · walk-forward หักต้นทุนไม่ได้กำไร = ใช้เทรดไม่ได้ (ไม่ล้างความสัมพันธ์)
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกราคาสังเคราะห์ 400 โลก false alarm 0.058] · seed-robust[seed เดียว ประกาศก่อน] · leak-guard[Y · FROZEN `2b6667c` ก่อน `test` · ลายนิ้วมือ code + npz บังคับใน script] · verified-by[Engineer execution-review + Claude-Verify]
- **correction-lineage:** DRAFT 0–3 แก้เกณฑ์กลับทิศ · null แบบเลื่อนวันเอียง → สลับเครื่องหมาย · ช่วง 02–05 เพิ่มก่อน freeze (ข้อยกเว้นใน card §8) · คำทำนายก่อนรัน p > 0.05 = ผิด
- **scope-of-death:** n/a (ไม่ใช่ claim ลบ) · ช่องอื่นที่ไม่ผ่าน: อ่านด้วย corr ที่จับได้รายช่องใน card §9 เท่านั้น
- **follow-up:** สมมติฐานเดียวตรึงใน `Plan/TRELLIS-010_card_DE2_posrange_confirm.md` · ยังไม่รัน
- **budget:** **7/40 family v3** (charge ที่ `test` 2026-12-22)
- **reproduce:** python Scripts/de1_hourly_direction.py test s0.npz s1.npz s2.npz (npz จาก `build <out> <shard> 3` ที่ sha256 ตรงกับ card §9 · ใช้สำเนาในโฟลเดอร์ใหม่ เพราะ script หยุดเมื่อมีไฟล์ผลแล้ว · ผลดิบ Research/find/de1_test_result_2b6667c.txt)

### CLAIM-0025
- **observed:** Card NL-1 — ทิศจนถึงสิ้นวันจากตัวแปร OHLC ทีละคู่ (ผลคูณของคะแนนสองตัว หักผลเชิงเส้นของตัวแปรเดี่ยวแล้ว · เหตุการณ์ y exit ต้นทุน ชุดเดียวกับ CLAIM-0024): **max|t| = 2.89 · p = 0.4646 (219 ช่อง · สลับเครื่องหมายทั้งวัน 4,000 ครั้ง) → ไม่พบ** · สลับ 200,000 ครั้ง p = 0.4655 · corr ที่จับได้ 80%: 06–21 กลาง 0.026 (0.023–0.072) · 02–05 กลาง 0.086 (0.052–0.101) · |corr| ที่วัดได้สูงสุด 0.025 (06–21 · posrange×dist_pdl เครื่องหมายลบ) และ 0.054 (02–05 · ret5d×open_ret) · ไม่มีช่องใดถึงค่าที่จับได้ของตัวเอง
- **supported:** ใต้ exit นี้ ไม่พบผลของคู่**ส่วนที่เกินผลเชิงเส้นของตัวแปรเดี่ยว** ที่ทิศและขนาดคงที่ตลอด 06–21 และทุกปี ขนาดตั้งแต่ corr 0.05 กับคะแนนหลังหัก (คุ้มทุนเมื่อเทรดทุกครั้ง) ใน 148 จาก 153 คู่ · ค่าที่จับได้ของ 148 คู่นี้ 0.023–0.046 (138 คู่ไวถึง 0.03) · พลาดได้ราวหนึ่งในห้าที่ค่าที่จับได้ของช่องนั้น
- **not-yet-supported:** ผลที่มีเฉพาะบางช่วงของวัน (ช่วง 06–21 ทดสอบรวมเป็นก้อนเดียว · Engineer ใส่ corr 0.05 เฉพาะ 12–16 พบ 0.36) · ผลคูณดิบที่ยังรวมผลของตัวแปรเดี่ยว (ไม่หักล้าง posrange ของ CLAIM-0024) · ช่วง 02–05 ทั้ง 66 คู่ และ 5 คู่ของ posrange, dist_pdh, dist_pdl (posrange×dist_pdh · posrange×dist_pdl · dist_pdh×dist_pdh · dist_pdh×dist_pdl · dist_pdl×dist_pdl) = ยังไม่ตอบที่ 0.05 · ผลที่คุ้มทุนเฉพาะกลุ่ม 10% (corr 0.02) = ไม่มีช่องใดไวถึง · รูปแบบที่ใช้สามตัวขึ้นไป ไม่เรียงตามผลคูณ หรือกลับเครื่องหมายระหว่างปี · **[เพิ่ม 2026-12-23]** ถ้า posrange และ ret60 ทำนายที่ corr 0.05 และส่วนที่เหลือจากการหักด้วยประวัติทั้งหมดสวนทิศกับผลจริง ความไวลดจาก 0.80 เหลือ 0.79 ในช่องกลาง และ 0.67 ในช่องแย่สุด [Engineer · Claude ไม่ได้ตรวจ · post-hoc]
- **evidence-level:** L1 (Engineer คำนวณซ้ำอิสระ 12-22: 219 ช่องตรงกัน p 0.4649 · Claude-Verify ตรวจกับผลดิบ)
- **dependencies:** nl1_pairs · de1_hourly_direction (ข้อมูลและ null) · CLAIM-0024 (ข้อมูลชุดเดียวกัน ไม่อิสระต่อกัน)
- **invalidated-by:** ข้อผิดในการหักตัวแปรเดี่ยวหรือ null ที่กด t ของคู่จริง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกราคาสังเคราะห์ 400 โลก false alarm 0.043 · พบ 0.81–0.90 ที่ corr จับได้] · seed-robust[p 4,000 และ 200,000 ครั้งตรงกัน] · leak-guard[Y · FROZEN `5e044d2` ก่อน `test` · แบบกำหนดก่อนรู้ผล DE-1] · verified-by[Engineer execution-review + Claude-Verify]
- **correction-lineage:** DRAFT 0 LightGBM (มองไม่เห็นที่ขนาดคุ้มทุน) → ทุกคู่โดยตรง → หักตัวแปรเดี่ยว · คำทำนายก่อนรัน p > 0.05 = ถูก
- **scope-of-death:** ผลของคู่ส่วนที่เกินผลเชิงเส้นของตัวแปรเดี่ยว · ทิศและขนาดคงที่ตลอด 06–21 และทุกปี · corr กับคะแนนหลังหัก ≥ 0.05 · 148 คู่ · ใต้ exit ถึงสิ้นวัน บน SEARCH · ไม่ใช่ falsification ของ nonlinear ทั้งแนว
- **budget:** **8/40 family v3** (charge ที่ `test` 2026-12-22)
- **reproduce:** python Scripts/nl1_pairs.py test s0.npz s1.npz s2.npz (npz ชุดเดียวกับ CLAIM-0024 · ใช้สำเนาในโฟลเดอร์ใหม่ · ผลดิบ Research/find/nl1_test_result_5e044d2.txt · p 200,000 ครั้ง: Research/find/nl1_p200k.py และ p200k.out)

### CLAIM-0026
- **observed:** Card EV-1 — ทิศหลังเหตุการณ์ในราคา 8 ชนิด และช่วงวันสหรัฐ F (72,133 เหตุการณ์รวมระดับเปรียบเทียบ · 2,313 วัน · เข้าที่ open ของแท่งถัดไปด้วย spread ของ tick แรก): **max|t| = 3.54 · p = 0.0051 (14 ช่อง · สลับเครื่องหมายทั้งวัน 200,000 ครั้ง) → ผ่านเกณฑ์ของ card · ไม่ผ่าน multiple-testing ของโครงการ** (BH family 40 ใบ: อันดับ 1 ต้อง ≤ 0.00125) · ช่องเดียวที่ผ่าน: **D/2ชม = หลังแท่งยืนยัน DC (δ = 0.5 × กรอบ 01:00–08:00) ราคาย้อนสวน** · เฉลี่ย 0.0037 R/ไม้ก่อนต้นทุนเมื่อเปิดทุกสัญญาณ · **การย้อนอยู่ในราว 10 นาทีแรก:** เข้าช้า 1 / 3 / 10 แท่ง เหลือ 0.0028 / 0.0021 / 0.0011 R (t −2.69 / −1.97 / −1.00) · นาทีแรก 0.0012 R หลังนาทีที่ 10 ไม่พบ [post-hoc · ราคากลาง] · เครื่องหมายตรง 9/9 ปี · t หลังหัก posrange และ ret60 −3.66 · ถัดไป ไม่ผ่าน: D/วัน (p 0.051 ทิศเดียวกัน) · A/วัน (p 0.057 ไปต่อ · หลังหักตัวแปรเดิม t +1.26) · A − ระดับหลอก 5$: t +3.63 (2 ชม.) และ +2.93 (วัน) นอก family และ A ไม่ผ่าน จึงไม่ใช่หลักฐานยืนยัน · **หลังต้นทุน เทรดสวนสัญญาณ D/2ชม = −0.0151 R/ไม้ ติดลบครบ 9 ปี** [post-hoc]
- **supported:** บน SEARCH มีหลักฐานระดับ card ว่าราคาย้อนช่วงสั้นหลังการยืนยัน DC · เมื่อเปิดสวนทุกสัญญาณ ขนาดราวหนึ่งในห้าของต้นทุน (0.019 R) จึงขาดทุน · ต่อช่วง DC ราว 2 เท่า (ประมาณจากราคาสังเคราะห์) ยังต่ำกว่าต้นทุน · ตัดแท่งที่ spread ตอนเข้าเกิน 1.5 เท่าของมัธยฐานปีออกแล้ว t ยัง −3.37 [post-hoc] · ช่องอื่นไม่ผ่านเกณฑ์ · ขอบเขตขนาดที่ตัดได้เป็นไปตาม card §3 (A เฉพาะค่าเฉลี่ยเมื่อเปิดทุกการข้าม · D/วัน ใช้ราว 2 เท่า · พลาดได้ราวหนึ่งในห้า A/2ชม หนึ่งในสี่)
- **not-yet-supported:** การย้อนนี้มีในข้อมูลที่ไม่เคยเห็น · สาเหตุ: การย้อนจบในราว 10 นาที จึงอาจเป็นผลของ quote ระยะสั้นแทนการย้อนของราคาจริง ยังแยกไม่ได้ · กติกาแบบถือทีละไม้ (ยังไม่ทดสอบ) · ผลหลังข้ามเลขกลมครั้งแรกของวันที่เล็กกว่าราว 0.08 R (ช่อง A หักล้างกันเอง → card EV-2) · ผลขนาดต่ำกว่าค่าที่จับได้ของ Bpd C Gfix Gset และ Bas/E ถึงสิ้นวัน (0.028–0.065 R ซึ่งใหญ่กว่าต้นทุน)
- **evidence-level:** L1
- **dependencies:** ev1_events · ev1_ticks · de1_hourly_direction (exit และ null) · CLAIM-0024 (ข้อมูลช่วงเดียวกัน ไม่อิสระต่อกัน)
- **invalidated-by:** ข้อผิดในการเข้าไม้ spread หรือ null ที่ทำให้ D/2ชม เอนเอียง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกราคาสังเคราะห์ 1,200 โลก false alarm 0.053 / 0.057 / 0.047 · การตรวจสูตรความไว FAIL 1 ใน 42 ค่า ตัดสินด้วยข้อยกเว้นที่เขียนหลังเห็นผล (card §3)] · seed-robust[seed เดียว 200,000 ครั้ง] · leak-guard[Y · FROZEN `d0fcc6a` ก่อน `test`] · verified-by[Claude-Verify · Engineer คำนวณ D/2ชม ซ้ำจาก M1 และ tick ด้วย code แยก (ใช้ตัวโหลดราคา ค่า slippage และอีก 13 ช่องร่วมกัน): ตรงทุกไม้ · t −3.54 · p 0.0048]
- **correction-lineage:** spread เฉลี่ย → tick แรก · คำทำนายก่อนรัน p > 0.05 = ผิด
- **scope-of-death:** เปิดสวนทุกสัญญาณ D/2ชม ซ้อนกันด้วย exit และต้นทุนนี้ บน SEARCH · ไม่ใช่ falsification ของ DC หรือการย้อนของราคาในฐานะตัวแปรร่วม
- **budget:** **9/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/ev1_events.py test ev1_a92.npz (สร้างตาม card §3 ขั้น 3 · ใช้สำเนาในโฟลเดอร์ใหม่ · ผลดิบ Research/find/ev1_test_result.txt · post-hoc: Research/find/ev1_d2_check.py · ev1_d2_delay.py และ .out ของทั้งสอง)

### CLAIM-0027
- **observed:** Card EV-2 — ทิศหลัง close M1 ข้ามหลัก 10$ ครั้งแรกของวันต่อระดับ (2,528 ไม้ · 1,668 จาก 2,313 วัน · เข้าที่ open ของแท่งถัดไปด้วย spread ของ tick แรก): **max|t| = 2.25 · p = 0.0414 (2 ช่อง · สลับเครื่องหมายทั้งวัน 200,000 ครั้ง) → ผ่านเกณฑ์ของ card · ไม่ผ่าน multiple-testing ของโครงการ** (BH family 40 ใบ: อันดับ 1 ต้อง ≤ 0.00125) · ช่องที่ผ่าน: **2 ชม. = ไปต่อตามทิศที่ข้าม** เฉลี่ย +0.0178 R/ไม้ก่อนต้นทุน · เครื่องหมายตรง 8/9 ปี · **หลังต้นทุน −0.0011 R/ไม้** · ถึงสิ้นวัน +0.0183 R t +1.44 p 0.24 ไม่ผ่าน (5/9 ปี · หลังต้นทุน +0.0040 R) · **เทียบระดับหลอก 5$: A − A5 t +1.46 (2 ชม.) / −1.33 (วัน)** · ระดับหลอกเอง +0.0090 R t +1.12 / +0.0297 R t +2.23 · t หลังหัก posrange และ ret60 −0.26 / −0.76 (โดยนิยามขึ้นเกือบเสมอ ไม่ใช้ตัดสิน) · **ผลขึ้นกับวันจำนวนน้อย:** ตัด 20 วันที่ใหญ่สุดไม่ว่าทิศใด (1.2% ของวันที่มีไม้) t ของ 2 ชม. เหลือ 0.87 [post-hoc] · เข้าช้า 1 / 3 / 10 แท่ง เหลือ +0.0175 / +0.0162 / +0.0136 R [post-hoc · Engineer]
- **supported:** บน SEARCH มีหลักฐานระดับ card ที่อ่อนว่าราคาไปต่อใน 2 ชม. หลังข้ามระดับ 10$ ครั้งแรกของวัน · เมื่อเปิดทุกสัญญาณ ขนาดใกล้เคียงต้นทุน จึงไม่พบกำไรสุทธิ (−0.0011 R/ไม้ · ช่วง 95% −0.017 ถึง +0.016 สุ่มวัน [post-hoc]) · ผลพึ่งวันใหญ่ไม่กี่วัน: ตัด 5 / 20 วันใหญ่สุด t เหลือ 1.37 / 0.87 [post-hoc] · ต้นทุนรวม (spread ของ Dukascopy + slippage ที่สมมติ) ต่ำลงราว 6% ก็เท่าทุน จึงห้ามใช้ตัดสินบน Exness
- **not-yet-supported:** ว่าเลขกลมเป็นเหตุ (แยกจากการข้ามระดับทั่วไปไม่ได้ · ตัวแยกนี้พบได้ 64% / 47% เมื่อผลมีจริงที่ขนาดขอบเขต และราวหนึ่งในสามที่ขนาดที่เห็น [Engineer · Claude ไม่ได้ตรวจ] จึงไม่ใช่หลักฐานปฏิเสธ) · ว่าผลนี้ต่างจาก posrange ของ CLAIM-0024 · ผลในข้อมูลที่ไม่เคยเห็น · ช่องสิ้นวันต่ำกว่า 0.034 R (ขนาดในราคา · จุดคุ้มทุน 0.011) = ยังไม่ตอบ · กติกาแบบถือทีละไม้
- **evidence-level:** L1
- **dependencies:** ev2_first · ev1_events · de1_hourly_direction (exit และ null) · CLAIM-0026 (ข้อมูลและตัวสร้างเหตุการณ์ชุดเดียวกัน · รู้ผลก่อนรัน · ไม่อิสระต่อกัน)
- **invalidated-by:** ข้อผิดในการเข้าไม้ spread หรือ null ที่ทำให้ช่อง 2 ชม. เอนเอียง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกราคาสังเคราะห์ 900 โลก false alarm 0.033 / 0.060 / 0.047] · seed-robust[seed เดียว 200,000 ครั้ง] · leak-guard[Y · สมมติฐานลงทะเบียน `d0fcc6a` ก่อนเปิดผล EV-1 · FROZEN `abb2b47` ก่อน `test` · รู้ผล EV-1 แล้วตอน freeze: โอกาสผ่านโดยไม่มีผลเพิ่ม ~~ราว 18%~~ ราว 30% แทน 5% [แก้ 2026-12-23: 18% นับเฉพาะช่อง A 2 ชม. · รู้ทั้งสองช่องแล้ว = 0.28–0.33 · Claude และ Engineer คำนวณแยกกัน]] · verified-by[Claude-Verify · Engineer คำนวณซ้ำจาก M1 และ tick ด้วย code แยก (ใช้ตัวโหลดราคาและค่า slippage ร่วมกัน): ตรงทุกไม้ · t 2.247 · p 0.0405]
- **correction-lineage:** แยกจากช่อง A ของ EV-1 ซึ่งข้ามขึ้นและลงหักล้างกัน · คำทำนายก่อนรัน p > 0.05 = ผิด
- **scope-of-death:** ไม่มีการตัดออกจากช่อง 2 ชม. · ช่องสิ้นวัน: ผลที่ไหลสม่ำเสมอ 2 ชม. **ตามทิศที่ข้าม** ขนาดในราคา ≥ 0.034 R (ราว 0.046 R/ไม้) เมื่อเปิดทุกสัญญาณ บน SEARCH (พลาดได้ราวหนึ่งในห้า) · ไม่ได้วัดผลย้อน
- **budget:** **10/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/ev2_first.py test real.npz (สร้างด้วย `build` จาก ticks_a92.csv ของ EV-1 · npz sha256 `36084f53…` · ใช้สำเนาในโฟลเดอร์ใหม่ · ผลดิบ Research/find/ev2_test_result_abb2b47.txt)

### CLAIM-0028
- **observed:** Card AL-1 — ความสัมพันธ์ตัวแปร OHLC กับทิศจนถึงสิ้นวันเปลี่ยนตามเวลาแบบคงอยู่ข้ามวันไหม หลังหักส่วนที่คงที่ตลอดช่วง (เหตุการณ์ y exit ต้นทุน ชุดเดียวกับ CLAIM-0024 · หน้าต่าง 5/20/60/120/250 วัน · 25 ช่องรวม + 395 รายช่อง): **p = 0.3437 (สลับเครื่องหมายทั้งวัน 20,000 ครั้ง · ด้านเดียว บวก = คงอยู่) → ไม่พบ** · p กลุ่มรวม 0.22 · กลุ่มรายช่อง 0.76 · t สูงสุดรายช่อง +2.28 (20 วัน · ทั้งวัน · ntrig30) · กลุ่มรวม +1.84 (20 วัน · 17–21)
- **supported:** ใต้ exit นี้ ไม่พบความสัมพันธ์ที่กลับเครื่องหมายแบบสุ่มและคงอยู่ข้ามวัน สำหรับสัญญาณที่มีตลอด 06–21 ด้วยเครื่องหมายเดียวกันในแต่ละวัน: ret60 กลับเฉลี่ยทุก 60/250 วันที่ corr ≥ 0.05 และทุก 20 วันที่ 0.08 · posrange+ret60+vol30 พร้อมกัน (แต่ละตัวกลับแยกกัน) ทุก 60/250 วันที่ ≥ 0.05 และทุก 20 วันที่ 0.08 · posrange ทุก 250 วันที่ 0.08 · พลาดได้ถึงราวหนึ่งในห้า (ret60 ทุก 60 วันที่ 0.05 พบ 0.84 · se 0.04)
- **not-yet-supported:** posrange เปลี่ยนตามยุคหรือไม่ (ที่ corr 0.05 พบได้ 0.13–0.56 · ห้ามใช้ผลนี้อ้างว่าไม่เปลี่ยน · ที่ corr 0.08 กลับทุก 20 วันพบ 0.49 และทุก 60 วัน 0.80 ใกล้เส้น = ยังไม่ตอบเช่นกัน) · การกลับทุก 20 วันที่ corr 0.05 · ตัวแปรอื่นที่ไม่ได้ใส่ในการวัดความไว · ผลที่มีเฉพาะบางช่วงของวัน · การเปลี่ยนตามสภาพตลาดแทนเวลา · การปรับตามเวลาบนไม้ v4 (AD-1/2/4) · **ค่าติดลบในกลุ่มรวม (12–16: 20 วัน t −3.30 · 60 วัน −2.37 · 120 วัน −2.41 · ทั้งวัน 60 วัน −2.91)** = ไม่นับ เพราะการทดสอบเป็นด้านเดียว · การหักส่วนคงที่ทำให้ t เอียงลบเอง (ราว −0.25 ที่ 20 วัน ถึง −0.95 ที่ 250 วัน) · ค่าต่ำสุด −3.30 ใน 25 ช่องรวม p 0.058 · ด้านลบทั้ง card p 0.11 (Engineer 2,500 ครั้ง · Claude 347 ครั้ง ได้ 0.060) → ยังไม่ใช่หลักฐานว่าความสัมพันธ์กลับทาง · ทดสอบได้เฉพาะบนข้อมูลที่ไม่เคยเห็น [post-hoc]
- **evidence-level:** L1
- **dependencies:** al1_recency · al1_size · al1_power · de1_hourly_direction (ข้อมูลและ null) · CLAIM-0024 (ข้อมูลชุดเดียวกัน ไม่อิสระต่อกัน)
- **invalidated-by:** ข้อผิดในการหักส่วนที่คงที่หรือ null ที่กด t ของความสัมพันธ์ที่คงอยู่จริง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกราคาสังเคราะห์ 1,800 โลก false alarm 0.046–0.054 (4 จาก 6 แถว · อีกสองแถว 300 โลก 0.067 / 0.060) · ด่านแรก 300 โลก FAIL (0.077 > 0.075) ตัดสินใหม่ด้วยกติกาที่เขียนก่อนเปิดโลกชุดใหม่ (card §3)] · seed-robust[seed เดียว 20,000 ครั้ง] · leak-guard[Y · FROZEN `964327c` ก่อน `test` · รู้ผล DE-1 และ NL-1 ก่อนออกแบบ] · verified-by[Claude-Verify · Engineer คำนวณซ้ำด้วย code แยก (ใช้คะแนน `D.trail` ร่วมกัน): t 62 ค่าตรง · p 0.326 ที่ 2,500 ครั้ง]
- **correction-lineage:** DRAFT 0 รวมความสัมพันธ์คงที่ในสถิติ → หักออกก่อน · คำทำนายก่อนรัน p > 0.05 = ถูก
- **scope-of-death:** เฉพาะแบบใน `supported` ใต้ exit ถึงสิ้นวัน บน SEARCH · ไม่ใช่ falsification ของการปรับตามเวลาทั้งแนว
- **budget:** **11/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/al1_recency.py test s0.npz s1.npz s2.npz (npz ชุดเดียวกับ CLAIM-0024 · ใช้สำเนาในโฟลเดอร์ใหม่ · ผลดิบ Research/find/al1_test_result_964327c.txt)

### CLAIM-0029
- **observed:** Card NL-2 — ทิศจนถึงสิ้นวันจากตัวแปร OHLC ทีละคู่ แยกสามช่วงของวัน (ผลคูณของคะแนนสองตัว หักผลเชิงเส้นของตัวแปรเดี่ยวด้วยสัมประสิทธิ์ของช่วงนั้นเอง · เหตุการณ์ y exit ต้นทุน ชุดเดียวกับ CLAIM-0024): **max|t| = 2.95 · p = 0.64433 (153 คู่ × 3 ช่วง = 459 ช่อง · สลับเครื่องหมายทั้งวัน 200,000 ครั้ง) → ไม่พบ** · ช่องที่ |t| สูงสุด 12–16 ret60×vol30 corr −0.0279 (เครื่องหมายตรงกัน 9/9 ปี · p_family 0.64) · corr ที่จับได้ 80%: 06–11 กลาง 0.042 (0.038–0.091) · 12–16 กลาง 0.047 (0.042–0.093) · 17–21 กลาง 0.051 (0.044–0.087)
- **supported:** ใต้ exit นี้ ไม่พบผลของคู่**ส่วนที่เกินผลเชิงเส้นของตัวแปรเดี่ยว**ที่ทิศและขนาดคงที่ภายในช่วงและทุกปี ขนาดตั้งแต่ corr ที่จับได้ของช่องนั้น (คอลัมน์ "จับได้" ในผลดิบ): 17–21 ครบ 153 คู่ (0.044–0.087) · 12–16 107 คู่ (0.042–0.048) · 06–11 3 คู่ (0.038–0.039) = 263 ช่องที่ค่าที่จับได้ ≤ จุดคุ้มทุนเมื่อเทรดทุกครั้ง (0.088 / 0.048 / 0.039) · พลาดได้ราวหนึ่งในห้าต่อช่อง
- **not-yet-supported:** อีก 196 ช่องเทียบจุดคุ้มทุน: 06–11 150 คู่ และ 12–16 46 คู่ (รวมคู่ของ posrange/dist_pdh/dist_pdl กันเอง) · **คำว่า "ไม่คุ้มทุน" ใน 12–16 ไม่มั่นคง:** ถ้าจุดคุ้มทุนจริงอยู่ที่ขอบล่างของช่วงความเชื่อมั่น (0.029 / 0.040 / 0.082) ช่องที่ไวถึงเหลือ 0 / 0 / 150 · ผลที่คุ้มทุนเฉพาะกลุ่ม 10% (0.015 / 0.019 / 0.034) = ไม่มีช่องใดไวถึง · ช่วง 02–05 (ไม่อยู่ในใบนี้) · ผลเดี่ยว รวม posrange 12–16 ของ CLAIM-0024 (ถูกหักออกก่อน จึงไม่ถูกหักล้าง) · รูปแบบที่ใช้สามตัวขึ้นไป ไม่เรียงตามผลคูณ หรือกลับเครื่องหมายระหว่างปี · ret60×vol30 ใน 12–16 เป็นช่องที่เลือกหลังเห็นผล ไม่ใช่หลักฐาน [post-hoc] · **[เพิ่ม 2026-12-23]** ความไวที่ระบุ ถ้าทองทำนายตัวเองที่ corr 0.05 และการหักด้วยประวัติทั้งหมดเหลือส่วนที่สวนทิศกับผลจริง: ลดจาก 0.80 เป็น 0.77 ในช่องกลาง และ 0.79 เป็น 0.66 ในช่องแย่สุด (1,500 ครั้ง · `Research/find/nl2_leak.py` · Engineer ด้วย code แยก 150 ครั้ง: 0.77 → 0.73 และ 0.83 → 0.70) [post-hoc] · **[เพิ่ม 2026-12-23]** จำนวน 263 ช่องขึ้นกับการสุ่มเกณฑ์: อีก 10 seed ได้ 251–265 (17–21: 152–153 · 12–16: 97–109 · 06–11: 2–3) ช่องที่อยู่ใกล้เส้นคุ้มทุนใน 12–16 จึงนับว่าปิดหรือไม่ปิดได้ทั้งสองทาง
- **evidence-level:** L1 (Engineer คำนวณซ้ำด้วย code แยก 12-23: 459 ช่อง t ต่างไม่เกิน 0.005 · p 0.638 ที่ 20,000 ครั้ง)
- **dependencies:** nl2_windows · nl1_pairs · de1_hourly_direction (ข้อมูลและ null) · CLAIM-0024 และ CLAIM-0025 (ข้อมูลชุดเดียวกัน ไม่อิสระต่อกัน)
- **invalidated-by:** ข้อผิดในการหักตัวแปรเดี่ยวหรือ null ที่กด t ของคู่จริง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกราคาสังเคราะห์ 400 โลก false alarm 0.050 · พบ 0.79–0.81 ที่ corr จับได้ (200 โลกต่อแถว)] · seed-robust[seed เดียว 200,000 ครั้ง] · leak-guard[Y · FROZEN `712da0e` ก่อน `test` · รู้ผล DE-1 และ NL-1 ก่อนออกแบบ จึงใช้ทุกคู่และทุกช่วง · เรียก `test` สองครั้ง: ครั้งแรก exit 2 ที่ตัวกันบรรทัด freeze (`:91`) ก่อนคำนวณสถิติใด ครั้งที่สองจึงเปิดผล] · verified-by[Engineer execution-review + Claude-Verify · npz ชุดเดียวกัน จึงไม่ตรวจการสร้าง x และ y จาก M1]
- **correction-lineage:** จุดคุ้มทุนค่าเดียวของ NL-1 → แยกตามช่วง · คำทำนายก่อนรัน p > 0.05 = ถูก
- **scope-of-death:** เฉพาะ 263 ช่องและขนาดใน `supported` ใต้ exit ถึงสิ้นวัน บน SEARCH · ไม่ใช่ falsification ของ nonlinear ทั้งแนว
- **budget:** **12/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/nl2_windows.py test s0.npz s1.npz s2.npz (npz ชุดเดียวกับ CLAIM-0024 · ใช้สำเนาในโฟลเดอร์ใหม่ · ผลดิบ Research/find/nl2_test_result_712da0e.txt)

### CLAIM-0030
- **observed:** Card TD-1 — แนวโน้ม 1/3/12 เดือน (ค่าเฉลี่ยเครื่องหมายของราคาเทียบ 20/60/250 วันก่อน) กับผลตอบแทนของทองวันถัดไป (เว้นหนึ่งวัน · หารความผันผวน 60 วัน · หักค่าเฉลี่ยทั้งสองฝั่ง) บน LBMA fixing รายวัน 1979-01-02 ถึง 2017-05-26: **t = +2.133 · p = 0.0148 (ด้านเดียว · สลับเครื่องหมาย 20,000 ครั้ง) → พบระดับ card · ไม่ผ่านกติกา BH ของโครงการ (อันดับ 1 ต้อง ≤ 0.00125)** · รายหน้าต่าง 20/60/250 วัน t +1.83 / +1.24 / +1.80 · ราย 5 ปี t ระหว่าง −1.03 ถึง +1.35 ไม่มีช่วงใดถึง 1.65 · **กำไรดิบ (ไม่หารความผันผวน):** ตามแนวโน้ม +2.06% ต่อปีที่ความเสี่ยง 14.2% เทียบถือ long ตลอด +2.35% ที่ 19.5% · กำไรต่อความเสี่ยง 0.145 เทียบ 0.121 ก่อนต้นทุน ต่างกันไม่ชัด (ส่วนที่เหลือหลังหักส่วนที่เคลื่อนตาม long t 0.74 · ผลต่างที่ความเสี่ยงเท่ากัน t 0.12) · หลังต้นทุนสมมติ 0.03% / 0.10% ต่อการเปลี่ยนสถานะเต็ม +1.16% / −0.92% (ต่อความเสี่ยง 0.08 / −0.06) [Engineer + Claude-Verify · post-hoc]
- **supported:** โดยเฉลี่ยใน 1979–2017 ทิศของวันถัดไปสัมพันธ์กับแนวโน้ม 1–12 เดือน เกินกว่าแนวโน้มเฉลี่ยคงที่ทั้งช่วง **เมื่อวัดผลเป็นหน่วยของความผันผวน** · หลักฐานระดับ card เท่านั้น
- **not-yet-supported:** กำไรที่เทรดได้ · **ผลเมื่อไม่หารความผันผวน (t 0.87 · p 0.16)** · ผลอยู่ในช่วงผันผวนต่ำ และติดลบในกลุ่มผันผวนสูงสุด (t รายกลุ่ม ต่ำ→สูง +2.85 / +1.87 / +0.62 / −0.33 / −1.45 · ผลเปลี่ยนตามอันดับความผันผวน p 0.003 [Claude-Verify · post-hoc]) · ผลในทุกยุคหรือปัจจุบัน (2000–2004, 2005–2009 และ 2015–2017 ติดลบ · ราวครึ่งหนึ่งของผลมาจากความต่างระหว่างช่วง 5 ปี · ไม่มี 2001–2011 t เหลือ 1.00 · แต่ไม่พบว่าผลเปลี่ยนตามเวลาแบบเส้นตรง p 0.61 [Claude-Verify · post-hoc]) [Engineer + Claude-Verify · post-hoc · ห้ามใช้เป็นหลักฐานของกติกาเฉพาะช่วงผันผวนต่ำ] · ขนาดจริง (ค่าที่วัดเมื่อพบสูงเกินจริงราว ~~1.3–1.7 เท่า~~ 2.0 / 1.5 เท่าถ้าจริง 0.2 / 0.3 ต่อปี [แก้ 2026-12-23: เลขเดิมผิด · คำนวณแยกโดย Claude และ Engineer · t และ p ไม่เปลี่ยน]) · การยืนยันบนข้อมูลที่ไม่เคยเห็น: ทุกช่วงก่อน 2017-05-26 ใช้ไม่ได้ และ มิ.ย. 2017–2020 สั้นเกินไป · ราคาที่ broker ให้ (fixing ไม่มี spread) · การกลับทิศ
- **evidence-level:** L1 (Engineer คำนวณซ้ำด้วย code แยก 12-23: t ตรง 2.133 · p 0.0147 ที่ 6,000 ครั้ง)
- **dependencies:** td1_daily_trend · ราคา fixing `XUDLGPD` ของธนาคารกลางอังกฤษ (sha256 `1befacbf…` · ไม่ขึ้นกับ M1 ของโครงการ)
- **invalidated-by:** ราคา fixing ผิดเมื่อเทียบแหล่งที่สอง · null ที่ทำลายสิ่งอื่นนอกจากลำดับของทิศ
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM fixing รายวัน 1979–2017 · ครอบบางส่วนของ SEARCH และ 2003–2010 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกจำลอง 2,007 โลก false alarm 0.047 · ความไว 0.30 / 0.48 / 0.70 / 0.84 ที่ 0.2 / 0.3 / 0.4 / 0.5 ต่อปี] · seed-robust[seed เดียว 20,000 ครั้ง] · leak-guard[Y · FROZEN `293b755` ก่อน `test` · รู้ผลงานวิจัย time-series momentum และยุคขาขึ้นของทองก่อนออกแบบ] · verified-by[Engineer execution-review + Claude-Verify · ไฟล์ราคาเดียวกัน ยังไม่เทียบแหล่งที่สอง]
- **correction-lineage:** ด่าน power รอบแรก 600 ครั้งหยุดที่แถวไม่ใส่สัญญาณ (0.073 > 0.068) → 3,000 ครั้ง (0.055) · คำทำนายก่อนรัน "p ≤ 0.05 ราวครึ่งหนึ่ง" = พบ
- **scope-of-death:** ไม่มี (ผลเป็นพบระดับ card)
- **budget:** **13/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/td1_daily_trend.py test fix.csv out.txt (fix.csv = XUDLGPD 1970-01-01 ถึง 2020-12-31 จากฐานข้อมูลธนาคารกลางอังกฤษ · ผลดิบ Research/find/td1_test_result_293b755.txt)

### CLAIM-0031
- **observed:** Card FX-1 — แนวโน้ม 1/3/12 เดือนของตะกร้าดอลลาร์ (ปอนด์ เยน ฟรังก์สวิส ยูโร/ECU เท่ากัน) กับผลตอบแทนทองวันถัดไป (เว้นหนึ่งวัน · หารความผันผวน 60 วัน) หลังหักแนวโน้มทองเองสามหน้าต่าง บนข้อมูลรายวัน 1979-01-02 ถึง 2016-12-30: **t = +2.288 · p = 0.0095 (ด้านเดียว ดอลลาร์อ่อน → ทองขึ้น · สลับเครื่องหมายสองตลาดพร้อมกัน 20,000 ครั้ง) → พบระดับ card · ไม่ผ่านกติกา BH ของโครงการ (อันดับ 1 ต้อง ≤ 0.00125)** · ไม่หารความผันผวน t +1.88 · รายหน้าต่าง 20/60/250 วัน +0.51 / +2.46 / +2.06 · กำไรต่อความเสี่ยงต่อปี (ดิบ · ต้นทุนสมมติ 0 / 0.03% / 0.10%): ตามดอลลาร์ 0.32 / 0.26 / 0.14 · ตามแนวโน้มทอง 0.15 / 0.09 / −0.06 · ถือ long 0.11 [บรรยาย]
- **supported:** โดยเฉลี่ยใน 1979–2016 แนวโน้มดอลลาร์มีข้อมูลเรื่องทิศทองวันถัดไปเพิ่มจากส่วนเชิงเส้นของแนวโน้มทอง · หลักฐานระดับ card เท่านั้น
- **not-yet-supported:** **ผลในปัจจุบัน:** ค่าประมาณอ่อนลงตามเวลา (กำไรต่อความเสี่ยงต่อปี ก่อนปี 1998 0.67 ± 0.24 · ตั้งแต่ปี 1998 0.12 ± 0.23) **แต่ความต่างไม่ชัด:** แนวโน้มเชิงเส้นตามเวลา p 0.10 (Claude-Verify 0.15) · จุดแบ่งใดก็ได้ p 0.54 → เข้ากันได้ทั้งกับผลคงที่และผลที่หมดไป [Engineer · post-hoc] · **ดอลลาร์นำทอง:** ดอลลาร์มีแนวโน้มของตัวเอง (t 3.13) และส่วนที่ผ่านการเคลื่อนของดอลลาร์ในวันที่ถือราว 0.34 (ช่วง 5–95% 0.12–0.83) → แยกไม่ได้ว่าดอลลาร์นำทองหรือไม่ [post-hoc] · กำไรที่เทรดได้ (ราคา fixing ไม่มี spread · ต้นทุนเป็นค่าสมมติ · ส่วนเกินเหนือ long หลังหัก beta ก่อนต้นทุน t 2.01 แบบดิบ / 2.90 แบบหารความผันผวน [Engineer · post-hoc]) · ขนาดจริง (ค่าที่วัดเมื่อพบสูงเกินจริง) · การยืนยันบนข้อมูลที่ไม่เคยเห็น · การนำกันภายในวัน · **[เพิ่ม 2026-12-23] อัตราพบผิด 5% ในทุกกรณี:** การหักแนวโน้มทองถือว่าผลของทองต่อตัวเองคงที่ตลอดช่วง ถ้าผลนั้นเปลี่ยนทิศตรงกับช่วงที่ทองผูกกับดอลลาร์แน่น อัตราพบผิดเป็น 0.08–0.10 ที่ 0.3–1.0 ต่อปี (รูปแบบอื่นที่ลอง ≤ 0.067) · เมื่อหักแบบเปลี่ยนตามเวลา 5 แบบ t = 1.93–2.39, p = 0.008–0.019 [Engineer และ Claude-Verify ด้วย code แยก `Research/find/fx1_varying.py` · post-hoc · ไม่ใช่การทดสอบใหม่]
- **evidence-level:** L1 (Engineer คำนวณซ้ำด้วย code แยก 12-23: t ตรง 2.288 · p 0.0097 ที่ 15,509 ครั้ง)
- **dependencies:** fx1_dollar_lead · td1_daily_trend · CLAIM-0030 (วันและราคาทองชุดเดียวกัน ไม่อิสระต่อกัน) · `XUDLGPD` และ `XUDL{USS,JYD,SFD,ERD}` ของธนาคารกลางอังกฤษ
- **invalidated-by:** ค่าเงินหรือราคา fixing ผิดเมื่อเทียบแหล่งที่สอง · เวลาวัดค่าเงินช้ากว่า fixing ของวันถัดไป
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM รายวัน 1979–2016 · ครอบบางส่วนของ SEARCH และ 2003–2010 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกจำลอง 1,008 โลก false alarm 0.041 · ทองมีแนวโน้มเอง 0.047 · ความไว 0.27 / 0.48 / 0.71 / 0.85 ที่ 0.2 / 0.3 / 0.4 / 0.5 ต่อปี] · seed-robust[seed เดียว 20,000 ครั้ง] · leak-guard[Y · FROZEN `9e854cc` ก่อน `test` · รู้ผล TD-1 ก่อนออกแบบ] · verified-by[Engineer execution-review + Claude-Verify · ไฟล์ข้อมูลเดียวกัน ยังไม่เทียบแหล่งที่สอง]
- **correction-lineage:** คำทำนายก่อนรัน p > 0.05 = ผิด
- **scope-of-death:** ไม่มี (ผลเป็นพบระดับ card)
- **budget:** **14/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/fx1_dollar_lead.py test <dir> out.txt (ชื่อไฟล์และ sha256 ใน card §6 · ผลดิบ Research/find/fx1_test_result_9e854cc.txt · บรรยายหลังเห็นผล Research/find/fx1_own.py)

### CLAIM-0032
- **observed:** Card MX-1 — แนวโน้ม 1/3/12 เดือนของผลตอบแทนพันธบัตรสหรัฐ 10 ปี, Nasdaq และน้ำมัน WTI (น้ำมันตั้งแต่ 1986) กับผลตอบแทนทองวันถัดไป (เว้นหนึ่งวัน · หารความผันผวน 60 วัน) หลังหักแนวโน้มทองสามหน้าต่างและแนวโน้มดอลลาร์ บนข้อมูลรายวัน 1979-01-02 ถึง 2016-12-30: **max|t| = 1.252 · p = 0.511 (สองด้าน · สูงสุดจากสามตลาด · สลับเครื่องหมายทุกตลาดพร้อมกัน 20,000 ครั้ง) → ไม่พบ** · รายตลาด t: ดอกเบี้ย −1.25 · หุ้น +0.29 · น้ำมัน +1.21
- **supported:** ใต้นิยามนี้ ไม่พบว่าแนวโน้มของสามตลาดบอกทิศทองวันถัดไปเพิ่มจากแนวโน้มทองและดอลลาร์ · ตัดออกเฉพาะผลที่ให้กำไรต่อความเสี่ยงตั้งแต่ราว 0.6 ต่อปี (ก่อนต้นทุน · โดยเฉลี่ยตลอดช่วง) ของดอกเบี้ยและหุ้น ซึ่งใบนี้จะพบ 81% และ 85%
- **not-yet-supported:** ผลที่เล็กกว่านั้น (ที่ 0.3 พบเพียง 21–25%) · **น้ำมันทุกขนาดที่วัด** (สูงสุด 0.74 ที่ 0.6) · ผลที่กลับทิศระหว่างยุค · ผลเฉพาะหน้าต่างเดียวหรือช่วงเวลาเดียว: ค่ารายช่องที่ใหญ่สุดในผลดิบสูงกว่าที่ null มักให้ (p 0.036 จาก 32 ช่อง · ผลรวมราย 5 ปี p 0.012 · Claude-Verify 0.034 / 0.011) และมาจาก 2015–16 เป็นหลัก (ไม่นับช่วงนี้ p 0.35 / 0.33) · วัดหลังเห็นผล ใช้เป็นสมมติฐานได้เท่านั้น ไม่ใช่หลักฐาน [post-hoc] · ความสัมพันธ์วันเดียวกันหรือภายในวัน · ดอกเบี้ยที่แท้จริง · COT · โลหะเงิน
- **evidence-level:** L1 (Engineer คำนวณซ้ำด้วย code แยก 12-23: t ตรงทั้งสามตลาด · p 0.513 ที่ 3,825 ครั้ง)
- **dependencies:** mx1_macro_trend · fx1_dollar_lead · td1_daily_trend · CLAIM-0030 · CLAIM-0031 (วันและราคาทองชุดเดียวกัน ไม่อิสระต่อกัน) · FRED `DGS10`, `NASDAQCOM`, `DCOILWTICO`
- **invalidated-by:** ข้อมูลผิดเมื่อเทียบแหล่งที่สอง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM รายวัน 1979–2016 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกจำลอง 1,008 โลกต่อแบบ false alarm 0.047 · ทองมีแนวโน้มเอง 0.045 · ดอกเบี้ยและหุ้นมีแนวโน้มเอง 0.054 · ความไวที่ 0.3 / 0.4 / 0.5 / 0.6 ต่อปี: ดอกเบี้ย 0.25 / 0.44 / 0.64 / 0.81 · หุ้น 0.24 / 0.46 / 0.65 / 0.85 · น้ำมัน 0.21 / 0.38 / 0.56 / 0.74] · seed-robust[seed เดียว 20,000 ครั้ง] · leak-guard[Y · FROZEN `fdd42d2` ก่อน `test` · รู้ผล TD-1 และ FX-1 ก่อนออกแบบ] · verified-by[Engineer execution-review + Claude-Verify · ไฟล์ข้อมูลเดียวกัน ยังไม่เทียบแหล่งที่สอง]
- **correction-lineage:** คำทำนายก่อนรัน p > 0.05 = ถูก
- **scope-of-death:** เฉพาะดอกเบี้ยและหุ้น · ส่วนที่เกินกว่าแนวโน้มทองและดอลลาร์ · แนวโน้มสามหน้าต่างเฉลี่ย · เว้นหนึ่งวันแล้วถือหนึ่งวัน · ตั้งแต่ราว 0.6 ต่อปีโดยเฉลี่ย 1979–2016
- **budget:** **15/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/mx1_macro_trend.py test <dir> out.txt (ชื่อไฟล์และ sha256 ใน card §6 · ผลดิบ Research/find/mx1_test_result_fdd42d2.txt · p ของค่ารายช่อง Research/find/mx1_cells.py รันจากราก repo ที่มีข้อมูลใน ../data)


### CLAIM-0033
- **observed:** Card XA-1 — ผลตอบแทน EURUSD และ USDJPY ใน 60 นาทีล่าสุด และตั้งแต่ 01:00 เวลา server กับทิศทองจากชั่วโมงนั้นถึงสิ้นวัน หลังหักส่วนเชิงเส้นของตัวแปรทอง 17 ตัว (เหตุการณ์ ต้นทุน และ exit ชุดเดียวกับ CLAIM-0024 · ชั่วโมง 06–21): **max|t| = 2.700 · p = 0.07290 (สองด้าน · สูงสุดจาก 12 ช่อง · สลับเครื่องหมายผลทั้งวัน 200,000 ครั้ง) → ไม่พบ** · ช่องที่ |t| สูงสุด: USDJPY ตั้งแต่ 01:00 ช่วง 06–11 corr −0.0561 · t −2.70 · p ปรับแล้ว 0.0729 · เครื่องหมายตรง 7/9 ปี · รองลงมา ช่วง 12–16 ตัวแปรเดียวกัน corr −0.0484 · t −2.36 · p ปรับแล้ว 0.1773 · 6/9 ปี · ช่อง 60 นาทีทั้งหกช่อง |corr| ไม่เกิน 0.0195 และ p ปรับแล้วไม่ต่ำกว่า 0.3978
- **supported:** ใต้นิยามและ exit นี้ ไม่พบว่าค่าเงินสองคู่นี้บอกทิศทองเพิ่มจากส่วนเชิงเส้นของตัวแปรทอง 17 ตัว · ตัดออกที่ขนาดจุดคุ้มทุนเมื่อเทรดทุกครั้ง (corr 0.039 / 0.048 / 0.088 สำหรับ 06–11 / 12–16 / 17–21) เฉพาะ 8 ช่องที่จับได้ ≥ 80%: ทั้งสองคู่เงิน 60 นาทีทุกช่วง (0.897–1.000) และตั้งแต่ 01:00 เฉพาะ 17–21 (0.972–0.993)
- **not-yet-supported:** **ตั้งแต่ 01:00 ในช่วง 06–11 และ 12–16 ทั้งสองคู่เงิน (4 ช่อง) = ไม่มีคำตอบ** เพราะจับขนาดคุ้มทุนได้เพียง 0.173–0.383 · ช่องของ USDJPY ในกลุ่มนี้มี |corr| เท่ากับหรือเกินจุดคุ้มทุนแต่ไม่ผ่านเกณฑ์ · เมื่อหักผลตอบแทนทองตั้งแต่ 01:00 เพิ่มเป็นตัวที่ 18 ผลไม่หายไป (t −3.20 และ −2.71 · max|t| 3.204 · p 0.015 · `Research/find/xa1_post.py` และ `xa1_post_result.txt` · Engineer ได้เท่ากันด้วย code แยก) · วิธีนี้เลือกหลังเห็นผลและไม่ผ่าน BH ของโครงการ จึงใช้เป็นสมมติฐานได้เท่านั้น ไม่ใช่หลักฐานว่าพบ [post-hoc] · p ขึ้นกับวิธีหักและวิธีสลับ: ไม่หักทองเลย 0.020 · สลับทั้งสัปดาห์ 0.074 · ทั้งเดือน 0.165 [Engineer · Claude ไม่ได้ตรวจ · post-hoc] · **จุดคุ้มทุนเป็นค่าประมาณ:** ถ้าจริงอยู่ที่ขอบล่าง (0.029 / 0.040 / 0.082) สองช่อง 60 นาทีของ 06–11 จับได้เพียง 0.694 / 0.578 เหลือตัดออกได้ 6 ช่อง · ผลที่เล็กกว่าจุดคุ้มทุน · การเลือกเทรดเฉพาะครั้งที่คะแนนสูง · ผลที่กลับทิศระหว่างปี · ความสัมพันธ์ไม่เชิงเส้น · การนำเพียงไม่กี่นาที · คู่เงินอื่น โลหะเงิน
- **evidence-level:** L1 (Engineer คำนวณใหม่ตั้งแต่ไฟล์ค่าเงินดิบด้วย code แยก 12-23: t และ corr ตรง 12 จาก 12 ช่อง · ไม่ได้สร้างโลกจำลองใหม่)
- **dependencies:** xa1_fx · de1_hourly_direction (ข้อมูลและ null) · CLAIM-0024 CLAIM-0025 CLAIM-0029 (ข้อมูลทองชุดเดียวกัน ไม่อิสระต่อกัน) · FXCM รายนาที 2012–2020
- **invalidated-by:** ข้อผิดในการจับคู่เวลาค่าเงินกับทอง หรือในการหักส่วนของทอง ที่กด t ของค่าเงิน
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH 2012-2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกจำลอง 1,008 โลก false alarm 0.0486 · ทองทำนายตัวเองได้ 0.0556 · ใส่สัญญาณที่ขนาดจับได้ พบ 0.799–0.825 · ตัวแปรจริงที่สลับผลทั้งวันและทองทำนายตัวเอง 0.0493] · seed-robust[อีกสอง seed ชุดละ 200,000 ครั้ง p 0.0724 (Claude) และ 0.0725 (Engineer)] · leak-guard[Y · FROZEN `7116893` ก่อน `test` · ผ่าน `review_gate.py` · รู้ผล FX-1 และใบรายชั่วโมงก่อนออกแบบ] · verified-by[Engineer execution-review + Claude-Verify · ราคา FXCM ไม่ได้เทียบแหล่งที่สองตลอดช่วง]
- **correction-lineage:** สอบเทียบครั้งแรกใช้ไม่ได้ (หักทองไม่หมด) → หักด้วย 250 วัน · โลกจำลองแก้สองครั้ง · ด่านรายสัปดาห์ (ก2) ตกแล้วชี้ขาดด้วยการเทียบสองแหล่ง ทั้งหมดก่อนเปิดผล (card §7) · คำทำนายก่อนรัน p > 0.05 = ถูก
- **scope-of-death:** เฉพาะ 8 ช่องและขนาดใน `supported` · ความสัมพันธ์เส้นตรงทิศเดียวกันทั้งช่วงข้อมูล · เทรดทุกครั้ง · ใต้ exit ถึงสิ้นวัน บน SEARCH · ไม่ใช่หลักฐานว่าค่าเงินไม่นำทอง
- **budget:** **16/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/review_gate.py run Plan/reviews/XA-1.json Scripts/xa1_fx.py test fx.npz out.txt s0.npz s1.npz s2.npz (npz ทองชุดเดียวกับ CLAIM-0024 · ผลดิบ Research/find/xa1_test_result_7116893.txt sha256 `8c85f493…`)

### CLAIM-0034
- **observed:** Card AD-4 — refit รายไตรมาสเทียบรายปี ของ pipeline ที่ freeze บนไม้ v4 จริงปี 2016–2020 (610 แถวของ Q2–Q4): **S1 = +0.0137 $/ไม้ · ค่าเฉลี่ยของ null −0.0067 · ต่างกัน +0.0205 · p = 0.4226 (ด้านเดียว · null 422 จาก 1,000 ค่า ≥ S1 · ไม่เพิ่มจำนวนรอบ) · α*_dec = 0.0500 → ไม่พบ** · `rg12_collapse` = 0 · ไม่มีค่าซ้ำกับ obs (`n_ties` 0) · null q95 +0.2105 = ขนาดที่ต้องเกินจึงจะพบ ไม่ใช่เกณฑ์ความสำคัญ · ค่ารายปีและรายไตรมาสอยู่ในผลดิบ เป็น descriptive ห้ามใช้แทน p หลัก
- **supported:** ใต้ card นี้ ไม่พบว่าการ refit ทุกไตรมาสให้ payoff สูงกว่า null · scope จาก card :28 ตรงตัว: "ไม่พบ non-redundant intra-year prefix content ที่แปลงเป็น payoff ได้ — ที่ ρ ≤ 0.20 archetype flip · **ภายใต้ flip ที่ align กับ refit boundary พอดี** [F-A11] · **ภายใต้ตาราง refit equal-trade-count ที่กำหนดจาก n ของทั้งปีทดสอบ (schedule-level lookahead — ไม่ deployable ตามที่วัด · harmless ต่อ certify เพราะ H1 ใช้ qy เดียวกัน)** [F-A10] · ภายใต้ null ที่มี leak asymmetry ตาม §3.3-v4 [F-A3] · residual shift-invariance ตามผล stress world"
- **not-yet-supported:** **กำลังตรวจจับต่ำ: ช่องที่แข็งสุดตอน certify พบ 7/50 (ขอบบน 26.2%)** → ผลนี้ปิด card ไม่ใช่ปิดสมมติฐาน adaptive · ห้ามอ่านว่าไม่มีผลหรือผลเท่ากับศูนย์ · S1 ที่เป็นบวกคู่กับ p ≥ α*_dec ไม่ใช่หลักฐาน · ไม่มีตัวเลขรายเดือน (card §8) · การเปลี่ยนที่ไม่ตรงกับขอบ refit, refit ถี่กว่ารายไตรมาส และตาราง refit ที่ใช้จริงได้ ยังไม่ทดสอบ · content-budget จาก card :28 ตรงตัว: "power-scoped: ทดสอบเฉพาะ archetype boundary-aligned sign-flip · non-redundant training content สูงสุดที่ instrument เคยได้รับ = **union ของ post-flip rows ใน training head = 2q = [76,86,80,78,80] แถว** (flip@Q2 · Q3-head ⊂ Q4-head → ~~114-129~~ = ผลบวกของเซตซ้อน = ขนาด prefix = volume ไม่ใช่ content [D3-3]) จาก training 712-1442 แถว → content ratio ≈ ⅔ × volume ratio (§2 measured Q4 volume 8.4-14.3%) ≈ **5.6-9.5%** (ตัวส่วน = training ของ Q4 = base+3q · ⅔×volume ratio) · **หารด้วย training ของ segment ที่ content อยู่จริง (base+2q · fold 2016 = 674+76 = 750) ปลายบน = 76/750 = 10.1% [F16 รอบ 7 · pin ทั้งสองส่วน]** ที่ ρ ≤ 0.20 · มาจาก **3/7 cells (flip@Q2)** · **2/7 (flip@Q3) ให้ q = [38,43,40,39,40] แถวเฉพาะ head ของ Q4** · **2/7 (flip@Q4) ให้ 0 แถว = mixed-sign structural** · ทุก cell มี 1 segment negative drag · **FPR ใกล้ nominal ≠ หลักฐานว่า rotation-null ถูกต้อง [RC-1]** · residual channel (ii)+(xiv′)+eval-row SNR ตาม stress (3 ช่อง non-separable · per-year ramp contrast ×1.73-1.75 (endpoint · scanner emit) · cross-fold heteroskedasticity ×1.6 (ไม่ใช่ dependence) · **residual: cross-year prefix↔prefix variance-clustering ยังไม่ถูก probe — index gap = n_te − 3q + 1 = 41-46 แถว · φ^gap ≈ 0.25-0.29 ที่คู่ติดขอบ (4 คู่ · fold 2020 ไม่มีปีถัดไป) = σ rank-coupling Spearman(σ) ≈ 0.24-0.28 · magnitude Spearman(|y|) ≈ 0.10-0.15 · **label-level corr/Spearman(y) = 0.000 ± 0.007** (MC synthetic) → กลไก = variance-clustering **ไม่ใช่ mean/linear dependence** (เกณฑ์เดียวกับที่ตัดสิน L_year [F1 รอบ 15 · ~~"label-level 0.12-0.14"~~ = |y|-level]) · ≈0 ที่ mid-prefix (~~0.006-0.009~~ closed-form จุดเดียว [F4 รอบ 14]) · ค่า = `card_scan.py` emit จาก q/n_te/φ ที่ parse จาก card [F5 รอบ 13]** · resolution ±3.7pp · โซน 3.0-3.7pp inconclusive) [RC-3 · รอบ 11] · ~~residual channel (iii) cross-fold label reuse (measured Rec-9)~~ **channel (iii) = 0 ภายใต้ Alt-G global rotation [รอบ 7]** · **ผลบวก (SIGNAL-CANDIDATE) ไม่แยกจาก volume effect บวกบน Q2/Q3 โดยไม่ดู redundancy probe [F10 รอบ 7 · §6(xvi)]**"
- **evidence-level:** L1 (Engineer execution-review 12-23: คำนวณซ้ำด้วย code แยก S1 ตรง · Claude รัน code นั้นครบ 1,000 การหมุนบน .19: null 422 จาก 1,000 ค่า ≥ S1 · p 0.4226 · ค่าเฉลี่ยและ q95 ของ null ตรงกับ main)
- **dependencies:** ad4_card · ad4_main_report · cert_report_v2 (synthetic-certify `run_d54e50e`) · CLAIM-0010 CLAIM-0019 CLAIM-0020 (ไม้และข้อมูลชุดเดียวกัน ไม่อิสระต่อกัน)
- **invalidated-by:** ข้อผิดใน payoff, การหมุนของ null หรือการสอบเทียบ (FPR 23/400) ที่กด S1 เทียบกับ null
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM-SEARCH ไม้ v4 2016–2020 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[certify v2 synthetic: FPR 23/400 (CI 3.9–8.5%)] · seed-robust[ลำดับสุ่มเดียวที่ freeze · 1,000 การหมุน] · leak-guard[Y · freeze `575a1e9` ก่อนแตะข้อมูลจริง · preflight, regress, rg14, accept ผ่านก่อน main · กติกาอ่านผลเขียนก่อนใน freeze plan §5] · verified-by[Engineer execution-review + Claude-Verify · ใช้ `load_ctx` และ `build_rows` (19 ตัวแปรและรายการไม้) ร่วมกับโครงการ ข้อผิดในสองส่วนนี้จับไม่ได้]
- **correction-lineage:** certify v1 known-defect → v2 · **Claude เปิด `completion.json` ก่อนรัน accept หลัง main จบ** (ผิดลำดับ · accept ที่รันตามมา `STATE = PASS` · กติกาอ่านผลและ code ล็อกแล้วก่อนหน้า ไม่มีการแก้หลังเห็นผล) · คำทำนายก่อนรัน p ≥ α*_dec = ถูก
- **scope-of-death:** เฉพาะ card AD-4 ตาม `supported` · ไม่ใช่สมมติฐาน adaptive
- **budget:** **17/40 family v3** (charge ที่ freeze-commit 2026-12-23)
- **reproduce:** คำนวณใหม่: `python Research/find/ad4_main_recompute.py <สำเนา repo ที่ freeze> 1000 5` (นอก runner · ~15 นาที 1 core บน .19 · ผล `Scripts/ad4_cert_out_v2/host19_main_01f5fa9/recompute.out` sha256 `91276b6a…`) · อ่านผลเดิม: `python Scripts/ad4_main_report.py <run_dir>` จาก clone ของ repo (ไม่คำนวณใหม่) · สั่ง `host19_run.py … main` ซ้ำไม่คำนวณใหม่ เพราะ record ของตัวตนนี้มีผลแล้ว · ผลดิบ `Scripts/ad4_cert_out_v2/host19_main_01f5fa9/`: archive `ad4_main_01f5fa9.tgz` sha256 `4cd42fe7…` (ไฟล์ `main_report.out` ข้างในเป็นครั้งที่เรียก script ผิดที่) · รายงานจริง `main_report.out` sha256 `c90778bd…`

### CLAIM-0035
- **observed:** Card RR-1 — ดอกเบี้ยที่แท้จริงของสหรัฐ (`DGS10` − เงินเฟ้อ 12 เดือนที่ประกาศแล้ว) ต่ำหรือสูงกว่าค่าเฉลี่ย 1,250 วันทำการก่อนหน้า กับผลตอบแทนทองวันถัดไป (เว้นหนึ่งวัน · หารความผันผวน 60 วัน) หลังหักแนวโน้มทองสามหน้าต่างและแนวโน้มดอลลาร์ที่ความชันแยก 8 ช่วงเวลา บนข้อมูลรายวัน 1979-01-02 ถึง 2016-12-30: **t = −0.254 · p = 0.6194 (ด้านเดียว ต่ำ = ทองขึ้น · สลับเครื่องหมาย 20,000 ครั้ง) → ไม่พบ**
- **supported:** ใต้นิยามนี้ ไม่พบว่าดอกเบี้ยที่แท้จริงต่ำบอกว่าทองจะขึ้นวันถัดไปเกินกว่าแนวโน้มทองและดอลลาร์ · ตัดออกเฉพาะผลที่ให้กำไรต่อความเสี่ยงตั้งแต่ราว 0.55 ต่อปี (ก่อนต้นทุน · โดยเฉลี่ยตลอดช่วง) ซึ่งใบนี้จะพบ 83%
- **not-yet-supported:** ผลที่เล็กกว่านั้น (ที่ 0.5 พบ 77% · ที่ 0.3 พบ 41%) · ผลที่กลับทิศระหว่างยุค · ทิศตรงข้าม (ไม่ได้ทดสอบ) · ขนาดของการเปลี่ยนดอกเบี้ยที่แท้จริง (ใช้เฉพาะสูงหรือต่ำกว่าฐาน) · ฐานเทียบความยาวอื่น · เงินเฟ้อที่คาด (`DFII10` เริ่ม 2003) · ผลที่ช้ากว่าหนึ่งวัน · ความสัมพันธ์ภายในวัน · กรณีผลของทองหรือดอลลาร์เองเปลี่ยนเร็วกว่าราว 5 ปีแล้วบังผลของสัญญาณ
- **evidence-level:** L1 (Engineer คำนวณซ้ำด้วย code แยก 12-23: t −0.2535 · p 0.616 ที่ 8,000 ครั้ง · Claude รัน code นั้นด้วยเลขสุ่มอีกชุด: p 0.610 ที่ 8,000 ครั้ง · `Research/find/rr1_recompute.py`)
- **dependencies:** rr1_real_era · mx1_macro_trend · fx1_dollar_lead · td1_daily_trend · CLAIM-0030 · CLAIM-0031 · CLAIM-0032 (วันและราคาทองชุดเดียวกัน ไม่อิสระต่อกัน) · FRED `DGS10`, `CPIAUCNS` · `XUDLGPD` และ `XUDL{USS,JYD,SFD,ERD}` ของธนาคารกลางอังกฤษ · ต้องมี `NASDAQCOM` และ `DCOILWTICO` เพื่อให้ code โหลดได้ แม้สถิติไม่ใช้
- **invalidated-by:** ข้อมูลผิดเมื่อเทียบแหล่งที่สอง
- **kind:** experiment
- **status:** live
- **fairness:** field-tag[SIM รายวัน 1979–2016 · lockbox/guard ไม่แตะ] · pipeline-owned[Y] · null-control[โลกจำลอง 1,008 โลกต่อแบบ พบผิด 0.028 · ทองมีแนวโน้มเอง 0.038 · ดอกเบี้ยและหุ้นมีแนวโน้มเอง 0.046 · ความไวบนแนวโน้มจริงที่ 0.3 / 0.4 / 0.5 / 0.55 / 0.6 ต่อปี: 0.41 / 0.59 / 0.77 / 0.83 / 0.89] · seed-robust[seed เดียว 20,000 ครั้ง] · leak-guard[Y · FROZEN `6558104` ก่อน `test` · รู้ผล TD-1, FX-1 และ MX-1 ก่อนออกแบบ] · verified-by[Engineer execution-review + Claude-Verify · ไฟล์ข้อมูลเดียวกัน ยังไม่เทียบแหล่งที่สอง]
- **correction-lineage:** คำทำนายก่อนรัน p > 0.05 = ถูก
- **scope-of-death:** เฉพาะดอกเบี้ยที่แท้จริงแบบเงินเฟ้อย้อนหลัง สูงหรือต่ำกว่าฐาน 5 ปี · ทิศ ต่ำ = ทองขึ้น · ส่วนที่เกินกว่าแนวโน้มทองและดอลลาร์ · เว้นหนึ่งวันแล้วถือหนึ่งวัน · ตั้งแต่ราว 0.55 ต่อปีโดยเฉลี่ย 1979–2016
- **budget:** **18/40 family v3** (charge ที่ `test` 2026-12-23)
- **reproduce:** python Scripts/rr1_real_era.py test <dir> out.txt (ไฟล์ข้อมูล = ของ MX-1 โดยใช้ `DGS10` ตั้งแต่ 1962 sha256 `813057d7…` และ `CPIAUCNS` `11fb026a…` · ผลดิบ Research/find/rr1_test_result_6558104.txt sha256 `4a5ac354…`)

## CHARGES ที่ยังไม่มี CLAIM
(ไม่มี)
