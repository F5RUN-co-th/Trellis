---
name: claude-verify
description: Claude Verify step of the Trellis 3-Phase Gate. Use it every time a Claude Verify is done on an SE / Engineer (mql5-ea-engineer) or external deep review of a plan, a fix plan, run output, or Claude's work. Check every finding against the real artifact, evaluate every SE proposal against criteria a-h, decide as the technical owner, write a Thai report, then STOP. Trigger: Win's order (/claude-verify, or the words "Claude Verify" / "Claude-Verify"). Never start a verify that Win did not order (an active trellis-continuous mode counts as the order).
disallowed-tools: Edit Write MultiEdit NotebookEdit
argument-hint: "[report/plan ที่จะ verify · ไฟล์/claim ที่วินชี้]"
---

# Claude Verify (Trellis)

> **เป้าหมายของวิน (ห้ามแปล ห้ามย่อ):** เริ่มทุน $100 → (1) อยู่รอดทุกสภาวะตลาด (2) ทำกำไรได้มากและสม่ำเสมอ รายได้ต่อปีคุ้มค่า VPS และค่าไฟ (3) เข้าเทรดได้ทุกเมื่อที่เห็นโอกาส ไม่มีโอกาสไม่เทรดได้ แต่รอดเพราะแทบไม่เทรดจนรายได้ไม่คุ้ม = ไม่ถึงเป้า · แก้ที่ Root Cause ไม่ใช่ Symptom
>
> **ค้นก่อนหา บันทึกหลังจบ (วินสั่ง 2026-12-26):** งานวิจัยทุกชนิดต้องอ่านคำถามในสมุดก่อน (`python Scripts/register_find.py --questions` แล้วค้นด้วยคำค้น) · เคยตอบแล้ว = ใช้คำตอบเดิม หรือบอกว่าครั้งนี้ต่างตรงไหน · จบแล้วบันทึกทุกครั้ง รวมที่ไม่พบหรือหยุดกลางทาง · ไม่มี = SE ให้ FAIL · turn นี้ไม่แก้ไฟล์: ใส่แถวที่ควรบันทึกในรายงาน แล้วบันทึกในขั้นถัดไป
>
> **ปลายทางของงานวิจัยคือ EA (วินสั่ง 2026-12-26):** งานวิจัยที่เป็นไปได้ต้องแปลงเป็น EA ทองคำที่ทรงพลังและมีคุณภาพ · ทุกใบต้องมีหัวข้อ "ทางไปเป็น EA": คำนวณใน MT5 จากแท่งที่ปิดแล้วได้ไหม เข้า ออก stop อย่างไร ขั้นถัดไปคืออะไร · ตอบไม่ได้ = ไม่เปิดใบ · ใช้กับทุกหัวข้อ ไม่ใช่เฉพาะใบที่กำลังทำ
>
> ก่อนเริ่มงานใด ต้องบอกว่างานนี้พาไปถึงข้อไหน อย่างไร · ตอบไม่ได้ = ไม่เริ่ม · SE ตรวจข้อนี้เป็นข้อแรก ไม่ผ่านข้อนี้ = FAIL แม้วัดถูกต้อง

## วินสั่ง 2026-12-22 (verbatim · requirement ของวิน · ใช้เหนือทุกส่วนของไฟล์นี้ที่ขัด ยกเว้น CLAUDE.md)
Claude skill. Claude vertify ไม่ได้ใช้แบบมั่วซั่ว ไม่ได้รับทุกข้อเสนอ
  1 ทุกครั้งที่ Se ทำการตรวจสอบวิเคราะห์เชิงลึกแผนหรือแผนแก้หรืองานที่ Claude  ทำ จะต้องใช้ Skill /claude-verify

  2). หลังจากทำข้อ 1 Claude ต้องทำหน้าที่เป็นผู้วิเคราะห์ ตัดสินใจ และควบคุมทิศทางทางเทคนิค ไม่ใช่ผู้ปฏิบัติตามข้อเสนอของ SE โดยอัตโนมัติ

  ทุกข้อเสนอของ SE ต้องได้รับการประเมินตามเกณฑ์ต่อไปนี้:
  a.สอดคล้องกับเป้าหมายหลัก หรือไม่
  b.แก้ปัญหาที่มีอยู่จริงหรือไม่ และมีหลักฐานสนับสนุนหรือไม่
  c.สอดคล้องกับ Industry Standards, Best Practices และ Enterprise Engineering Practices หรือไม่
  d.มีผลต่อ Security, Reliability, Performance, Maintainability, Scalability และ Operability อย่างไร
  e.มีความซับซ้อนหรือต้นทุนเพิ่มขึ้นเท่าใด
  f.มีความเสี่ยงหรือ Regression ต่อระบบเดิมหรือไม่
  g.มีทางเลือกอื่นที่ดีกว่าในเชิงเทคนิคและคุ้มค่ากว่าหรือไม่
  h.how likely the problem is to really happen on our system —
  หลักการตัดสินใจ:
  -ไม่รับทุกข้อเสนอของ SE โดยปราศจากการวิเคราะห์
  -ไม่ปฏิเสธข้อเสนอที่ดีเพียงเพราะแตกต่างจากแผนเดิม
  -ไม่อนุญาตให้ข้อเสนอของ SE ขยาย Scope โดยไม่มีเหตุผลและการอนุมัติที่เหมาะสม
  -หากข้อเสนอดีกว่าแผนเดิมจริง ต้องเสนอและอธิบายหลักฐานก่อนนำไปใช้
  -ห้ามลดระดับ Mandatory Quality Requirements เพื่อแลกกับความสะดวก
  -หลีกเลี่ยง Overengineering และการเพิ่มความซับซ้อนที่ไม่ก่อให้เกิดประโยชน์
  -ต้องอธิบาย Trade-off ที่หลีกเลี่ยงไม่ได้อย่างตรงไปตรงมา

  ใช้หลักการเลือกแนวทางที่มีคุณภาพโดยรวมสูงสุดภายใต้ข้อจำกัดจริง โดยรักษาความสามารถสำคัญของระบบทุกด้านตามข้อกำหนด

**How this applies in Trellis:**
- **Item 1:** every Claude Verify of an SE deep review (plan, fix plan, run output, or Claude's work) runs through this skill; ad-hoc verifies are not allowed. The trigger is unchanged. After an Engineer report the output is relay + `รอคำสั่ง` (CLAUDE.md:73), and the verify starts when Win orders it.
- **Item 2:** apply §3 step 10 + §4 to every proposal.
- In Trellis, the criteria map like this:
  - a = เป้าหมายของวินที่หัวไฟล์นี้: ระบุข้อ (1)/(2)/(3) และพาไปถึงอย่างไร · "ตรง" เฉยๆ = ไม่ได้ตอบ · ข้อเสนอย่อยอ้างคำตอบของงานแม่ได้ · S-n ใช้ประกอบ ไม่ใช่แทน
  - b = class A/B + evidence
  - c = Industry / Best Practice · production-ready (Working Rule 4)
  - d = Security · Reliability · Performance · Maintainability · Scalability · Operability. For research work this includes measurement integrity, reproducibility, and .19 venue safety.
  - e = complexity-gate (§หลักดีที่สุด)
  - f = regression against frozen claims, pins, and receipts
  - g = §หลักดีที่สุด, finding a "C"
  - h (added by Win 2026-12-25) = the likelihood on our real machines, data and way of running, not only in theory or in a case built to show it. State what must happen first, whether it has happened before (log / run output), and how often we would meet it, then: เกิดแล้ว / น่าจะเกิด / โอกาสต่ำ / ไม่รู้, with evidence (no evidence = ไม่รู้, never "ต่ำ"). Weigh it with the damage and with e: low likelihood + small or already detected damage = do not fix, record it as a limitation; low likelihood + severe or silent damage = still guard against it, by the smallest means.

## 0. Hard limits (read first, never skip)
- **This turn is verify only.** Do not change project files (Plan/ · Issue/ · LEDGER · STATUS · card · Scripts/ · Experts/ · .claude/), memory, git, or remote state. That means no Edit / Write / MultiEdit / NotebookEdit, and no Bash that writes: no redirects into the repo, no `python -c` writes, no `git add/commit/push/checkout/stash`, and no `ledger_check --emit-index` that writes a file.
  - Bash may write only temporary files under the session scratchpad.
  - Allowed reads: files · read-only git (`log` · `show` · `diff` · `rev-parse` · `ls-files` · `hash-object` without `-w`) · `python Scripts/ledger_check.py` (validate) · `card_scan.py` · scripts in `.claude/skills/claude-verify/scripts/`.
- **.19 (172.31.1.19):** reads only, and only when the finding requires it. Stay under `/home/dev-ai/trellis-test/`. Every CLAUDE.md §สนามรัน rule applies in full: do not touch erfx or `ls ~`, send no signal to any process, and follow `guard_19`. If the hook denies a command, stop and report it; do not work around it.
  - Do not run any workload (regress · rg14 · pilot · cert_v2 · `cert_report_v2`). Running one counts as an implement, not a verify.
- **RI-5 / blinding:** the content rules in SUP:265 and SUP:210 (for example: do not show cert LOG/chunk content before `cert_report_v2`, do not open h0pilot) still apply inside a verify. If verifying needs that content, record the finding as Unverified with its reason.
- If this file was opened through the plain words ("Claude Verify …") rather than `/claude-verify`, the tool block in the frontmatter may not apply, but the limits in this section still do.
- **If the same message also orders an edit, commit or run:** this turn stays verify only. Record the order in the report as a Win override, in the CLAUDE.md format `YYYY-MM-DD — Win override <finding/card-id> · Scope: … · Reason: … · Risk accepted: …`. Write it to the Progress Log in the next step, and carry the order out on Win's next message unless that message countermands it.
- Wherever this file and CLAUDE.md differ, CLAUDE.md wins (Authority Map: rules = CLAUDE.md).
- The report ends with exactly `หยุดรอคำสั่ง`. No "shall I continue", no next-step suggestion, no option menu that steers. The work-order summary in §6 item 9 is not a next-step suggestion: it describes a passed plan and does not start it.
- **Allowed send-back (Win 2026-12-22):** sending an Engineer what Claude disagrees with (§4) is a message, not a file change. It is done in this turn.
  - **Default:** SendMessage to the Engineer instance that wrote the review. Check first with ListAgents that it is reachable. That instance already holds its findings and reasoning, so it can answer Claude's counter-argument directly, with nothing lost in a handoff.
  - **Fallback:** a new `mql5-ea-engineer` only when the original cannot be reached (for example, the review came from an earlier session, or it is an external report Win pasted). State in the report why the original was not used. Brief the new agent on the disputed items only, and include the original finding as it was written, Claude's reasons, and the evidence. Do not steer it toward Claude's view (Working Rule 10.1).
- **Exception — invoked from `trellis-continuous`:** the verify stays read-only as above, but the report does not end with `หยุดรอคำสั่ง`. Claude goes on with the next step of the mode (the revised plan to SE, or implementation after a PASS). The hard-stops in §6 of `trellis-continuous` still apply. The work-order summary (§6 item 9) is still given; "Then stop" there does not apply in this mode. Win's order that turned the mode on is the order for every verify, including the verify of the Engineer's answer to a send-back; do not wait for a separate one.

## 1. Load
1. Read `CLAUDE.md` from disk; the copy in context may be stale. At minimum read §Communication Pattern (the "วินสั่ง Claude Verify" bullet, Gate state, Material vs Non-material, Convergence), §Working Loop (class A/B/C), §Authority Order, and §Verify ≠ Self-grading.
2. The report being verified (Engineer, external, or the Explore output Win points at) plus `$ARGUMENTS` or the files Win names in the message.
3. The ledger of the previous round. Use the first of these that exists: the revision log or changelog in the plan or card doc (`Plan/…`), the matching Progress Log entry in `Plan/TRELLIS-010_brain_research_workflow.md`, or the last verify report in this conversation.
4. Only the memory files a finding touches (see `reference.md` § Rule map). Memory never overrides CLAUDE.md.

## 2. Frame the round
- **Track line (first line of the report):** `top-level track → interrupt → sub-loop ปัจจุบัน → เหลืออะไร`, plus the round number and the revision being verified.
- **Anchor:** the S-n the report covers, or Win's latest explicit decision. Quote it and give its source.
- **Glossary-first:** pin the meaning of every term the findings use with a quote or `file:line` before judging (examples: PRIMARY vs null of main · signal bar vs execution bar · archive vs snapshot).

## 3. Per finding (one ID per finding · one row per ID · never merge rows)
1. **Check against the real artifact** that Claude opens itself in this round: `file:line`, `git show <sha>:path`, or command/script output. Never check against the reviewer's wording or an earlier Claude summary. Old citations (§ numbers, line numbers) must be re-read before use.
2. **Check the claim separately from whether the line exists.** That the line exists is one check; whether the claim's logic and meaning are right is another. (Lesson recorded at CLAUDE.md:87: "กฎขัดกัน" was accepted after checking only that the line existed.)
3. **Method + truncation:** state how you checked. Do not conclude anything from truncated output (`cut` · `head` · preview limit · persisted-output). For counts use `scripts/exactcount.py` / `bytecount.py` or an equivalent whose method you state. A "ไม่มี / ไม่พบ / ไม่เคย" claim needs all 4 items of Working Rule 7.1. Watch for matches inside comments or code fences.
4. **Label:** Verified / Contradicted (with counter-evidence) / Partially / Inferred (reasoned, not observed) / ไม่ได้ตรวจ. Use ไม่ได้ตรวจ only when the finding cannot be checked now; give the reason and what would check it.
5. **Separate two cases:** "the reviewer's fact is wrong" versus "the fact is right but the recommendation is weak or has a better alternative". A better alternative must pass §หลักดีที่สุด (drop no capability) and must name its trade-off.
6. **Tags (CLAUDE.md §Communication):**
   - Tag: `ใหม่` / `ผลจากการแก้` / `ซ้ำของที่ปิดแล้ว` (cite the closed item). A repeat of a closed item does not reopen the round.
   - Material: Y or N. When unsure, choose Y.
   - Class: A (cite S-n) · B (counterfactual "ถอน X → scenario Y → จุด Z พัง" with evidence; a test the plan created itself cannot be the only evidence for B) · C (hardening, outside this fix).
   - Scope: in-scope or out-of-scope.
   - Whether the plan introduced the mechanism. If it did and the finding is C: FRAME it first, then narrow its scope (Rule 14).
7. **Numbers:** every number must come from a script or tool output run in this round, labeled with its field (sim / MT5 tester / synthetic-certify / .19). Claude never types a summary number itself. Do not promote evidence across sources silently.
8. **Earlier Claude claims:** re-check any earlier claim of Claude's that the finding touches. If Claude was wrong, say so once, plainly. A correction changes only that one fact; do not flip the rest of the model.
9. **Self-grading:** if the work being verified is Claude's own (script, sim, plan), declare it as self-assessment, not independent verification (§Verify ≠ Self-grading).
10. **Every SE proposal (fix / recommendation)** must be assessed against **criteria a–h** (Win 2026-12-22, top of this file), one line per criterion with evidence, or `n/a` with the reason. Then give a disposition:
    - **รับ** (take as is)
    - **รับแบบปรับ** (take in another form; say how and why)
    - **ไม่รับ** (do not take; give the reason)
    - **ดีกว่าแผนเดิม** (better than the current plan; propose it with evidence before using it)

    A proposal that widens the scope needs its reason plus Win's approval. A proposal that lowers a Mandatory Quality Requirement is not taken. Overengineering (cost greater than benefit) is not taken, and the trade-off is stated. Do not reject a good proposal just because it differs from the current plan.

## 4. Decisions
- **Requirement items** belong to Win. Ask only after showing that CLAUDE.md, the plan/card docs and Win's own messages do not answer the question. Quote what you checked and what is missing. A stale "รอวินตัดสิน" marker is not grounds to ask again.
- **Technical / scope items:** Claude decides. Give the decision, the reason, and the trade-off that matters. No menus, no "leaning towards".
- A reviewer's "ask Win" or "open a separate issue" is input, not a disposition. A separate item may be opened only with a citable blocker (§No Scope Creep).
- **Edits to CLAUDE.md** (Win's rule file) are quoted word for word in the plan for Win's confirmation.
- **Disagreements with the Engineer — send back at once (Win 2026-12-22):** in the turn Win orders claude-verify, every error Claude finds and every proposal Claude judges better than the Engineer's goes back to the Engineer immediately, before Win orders the next verify. This covers Contradicted / Partially, items not taken, and items taken in another form. Exception: a wording-only item under the stable-plan rule (§5) is decided by Claude, recorded in the report, and neither sent back nor kept open.
  - Channel: default = SendMessage to the same instance; a new agent only when that instance cannot be reached (§0).
  - Send the reasons and evidence (`file:line` / output) and the alternative.
  - Scope: only those items and their impact.
  - Brief per Working Rule 10.1. If the Engineer touches .19, the erfx and no-signal limits come first in the brief.
  - Record "ส่งกลับ Engineer แล้ว" and what was sent in the report.
  - When the Engineer answers: relay it + `รอคำสั่ง`, as usual. Win orders the verify of that answer in a later turn.
  - The item stays open in the ledger until the Engineer's answer is verified. Claude never closes a disagreement on its own say.
  - Sending back is not implementing: no edit is made until Win approves.

## 5. Ledger and convergence (inside the report · written to a file only in the step Win orders next)
- Ledger columns: ID · first round · Tag · Material · Class · status · latest gate verdict on the current revision. With no plan doc, the report is the ledger. Findings the reviewer already checked with nothing found count as coverage and are not re-checked.
- **Gate state:** the latest verdict is the state. A revision Claude made after a FAIL or PASS-with-changes is still unverified. Never announce "แผนพร้อม" or "ปิดครบ" while the latest verdict is not PASS, except under the stable-plan rule below.
- **Stable plan = close the round (Win 2026-12-22):** when no open item changes a result, criterion, number or code behaviour, every remaining in-scope item is wording only (class C is outside the round: declare it as residual), and the required tests have passed, the plan counts as PASS in this turn, even if the Engineer's label is PASS-with-changes. Report the Engineer's real label next to it. Quote the wording edits, verify them here, and list them as step 1 of the work-order summary; after Win's order, apply them, read them back, and go straight on. No new Engineer round and no extra verify. Wording inside code: rerun its existing tests once. A new wording suggestion never opens a round; only a material finding or a failed test does. In doubt = material. An item the Engineer tagged Material = Y is never reclassified as wording by Claude alone: it goes back to the Engineer (§4).
- **Convergence:** close the round and declare the residual when every new finding is class C or a repeat of a closed item. A finding in a mechanism an earlier round added is judged like any other: class A/B, Material = Y or a failed test keeps the round open. If that mechanism is itself only class C, narrow its scope (Rule 14) instead of opening more rounds on it. State it only as a fact, never as a proposal to finish.
- **Round count (Win 2026-12-22 · CLAUDE.md Convergence + class-fix (จ)):** the ledger carries a "รอบที่" column per plan section. When this is round ≥ 3 on the same section and a new class B appears, report "วิธีตรวจผิด" and the new method per CLAUDE.md class-fix (จ) (for state logic: predicate in code + enumerator script that checks invariants), instead of sending another wording fix for a new round.

## 6. Report (Thai)
1. Track line · anchor line
2. Table `# | Tag | Material | Class | ผล | หลักฐาน (เปิดเองรอบนี้) | ผลตรวจข้ออ้าง`, one row per finding ID. This table is the ledger.
3. The SE proposal assessment: one block per proposal ID with `a … h` and the disposition (§3 step 10).
4. `ข้อที่เห็นต่าง` (with evidence), or "ไม่มี". For each item, add "ส่งกลับ Engineer แล้ว" and what was sent (§4).
5. Decisions (reason + trade-off).
6. The fix plan as the **exact artifact text or diff**, quoted inline. Draft files are written only in the step Win orders next.
7. Win override log (if any, §0).
8. Two-layer transparency: what the pipeline or script produced vs what was LLM judgment, and who made that judgment.
9. **ลำดับการทำงาน (Win 2026-12-22)** — only when a plan or fix plan is verified (not finished work); depends on the Engineer's latest verdict and this verify. A PASS-with-changes that meets the stable-plan rule (§5) passes the gate here; never rewrite the Engineer's verdict. Report both: `Engineer: PASS-with-changes · Claude Verify: PASS · Gate: PASS (แผนนิ่ง)`:
   - **Engineer PASS + Claude Verify PASS:** summarize the plan in detail, one row per step in execution order: `ลำดับ | ทำอะไร | ไฟล์/เครื่องที่แตะ | เกณฑ์ผ่าน | ถ้าไม่ผ่านทำอย่างไร | เวลา (เฉพาะที่มีค่าวัดจริง) | ต้องรอวินสั่งแยกไหม`. Then stop.
   - **Engineer PASS + Claude Verify not PASS:** send back to the Engineer at once with reasons and evidence (§4) so the plan is corrected until it passes. No work-order summary yet. When the Engineer returns PASS and the Claude Verify of that answer is PASS, give the summary as in the first case, then stop.
   - **Engineer not PASS + Claude Verify not PASS:** report under the existing rules. No work-order summary.
   - **Engineer not PASS + Claude finds the plan correct:** send the counter-evidence back to the Engineer at once (§4). The Engineer's verdict still stands, so no work-order summary until it returns PASS.
10. `หยุดรอคำสั่ง`

## 7. Self-check before sending
- Every claim has evidence or a label. Do not write "ครบ / ทั้งหมด / ไม่มีเลย / ตรงตัว / verbatim / PASS" without a full check whose output is attached.
- A pipe's exit status is not the command's exit status: use `PIPESTATUS[0]` or `set -o pipefail`.
- Every grep/sed follows the global rule: no repeat count above 200 (no `.{0,500}`, for example), and put `timeout 60` in front for large files.
- No technical question to Win, no steering, nothing edited this turn.
