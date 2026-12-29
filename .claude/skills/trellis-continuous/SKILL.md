---
name: trellis-continuous
description: Continuous mode for any Trellis track Win names when turning the mode on (research on .19 · EA/MQL5 · docs/governance). It is a generic core plus a per-kind profile (§7). Each step goes plan → SE (mql5-ea-engineer) review → claude-verify → Claude decides → act only on PASS → record → next step, without waiting for Win's input until Win types "หยุด". Steps on the §6 hard-stop list and the profile's own hard-stops always wait for Win. Use only when Win turns the mode on (/trellis-continuous <track> [profile]) or when that mode's computed finish-time reminder fires.
argument-hint: "[track] [profile: goal-edge | research-19 | ea-mql5 | docs]"
---

# Trellis continuous mode (adapted from erfx ci-continuous · Win orders 2026-12-22 · generic core + profiles)

> **เป้าหมายของวิน (ห้ามแปล ห้ามย่อ):** เริ่มทุน $100 → (1) อยู่รอดทุกสภาวะตลาด (2) ทำกำไรได้มากและสม่ำเสมอ รายได้ต่อปีคุ้มค่า VPS และค่าไฟ (3) เข้าเทรดได้ทุกเมื่อที่เห็นโอกาส ไม่มีโอกาสไม่เทรดได้ แต่รอดเพราะแทบไม่เทรดจนรายได้ไม่คุ้ม = ไม่ถึงเป้า · แก้ที่ Root Cause ไม่ใช่ Symptom
>
> **ค้นก่อนหา บันทึกหลังจบ (วินสั่ง 2026-12-26):** งานวิจัยทุกชนิดต้องอ่านคำถามในสมุดก่อน (`python Scripts/register_find.py --questions` แล้วค้นด้วยคำค้น) · เคยตอบแล้ว = ใช้คำตอบเดิม หรือบอกว่าครั้งนี้ต่างตรงไหน · จบแล้วบันทึกทุกครั้ง รวมที่ไม่พบหรือหยุดกลางทาง · ไม่มี = SE ให้ FAIL
>
> **ปลายทางของงานวิจัยคือ EA (วินสั่ง 2026-12-26):** งานวิจัยที่เป็นไปได้ต้องแปลงเป็น EA ทองคำที่ทรงพลังและมีคุณภาพ · ทุกใบต้องมีหัวข้อ "ทางไปเป็น EA": คำนวณใน MT5 จากแท่งที่ปิดแล้วได้ไหม เข้า ออก stop อย่างไร ขั้นถัดไปคืออะไร · ตอบไม่ได้ = ไม่เปิดใบ · ใช้กับทุกหัวข้อ ไม่ใช่เฉพาะใบที่กำลังทำ
>
> ก่อนเริ่มงานใด ต้องบอกว่างานนี้พาไปถึงข้อไหน อย่างไร · ตอบไม่ได้ = ไม่เริ่ม · SE ตรวจข้อนี้เป็นข้อแรก ไม่ผ่านข้อนี้ = FAIL แม้วัดถูกต้อง

## วินสั่ง 2026-12-22 (verbatim · นิยามของโหมดนี้)
> โหมด ทำงานต่อเนื่อง คือ การทำงานต่อเนื่อง โดยคุณภาพงานไม่ลด ตามหลักเกณ a-g เพื่อปิดเป้าหมายให้สำเร็จ ไม่มีคำถามเพื่อยืนยันหรือคำถามเทนคิค อย่างที่ user เคยบอกบ่อยๆ เรื่องเทคนิคคอล industry standards/Best Practice/Enterprise Grade ไม่ควรถาม user claude ควรจะคิดวิเคราะห์แยกแยะและตัดสินใช้ โดยใช้หลักการ "ดีที่สุด ไม่ดรอปศักยภาพด้านใดด้านหนึ่ง" user จะให้เป้าหมายและความต้องการเท่านั้น

> (วินสั่งเพิ่ม 2026-12-22) จริงๆแล้ว โหมดต่อเนื่องจะ ถามคำถามที่เป็นไปได้ที่ควรจะถามก่อนดำเนินการ และคำถามเทคนิค claude ตัดสินใจ  นี้ถามในระหว่างดำเนิน skill แปลว่าไม่เข้าใจ พอไม่เข้าใจอาจทำให้งานเสียหาย

**How this applies:**
- **Win's questions come first, once (§0.1):** everything only Win can answer is asked together before the work starts, never one at a time in the middle.
- **Quality does not drop for speed:** every step still goes through SE review, claude-verify and criteria a–h (§2–§4). No gate is skipped or loosened to keep moving.
- **No confirmation questions and no technical questions:** Claude analyses, decides and records the reason and trade-off (§0–§1). Win gives goals and requirements only.
- **Hard-stops (§6, §7) are not questions:** they are steps Win reserved. State once what is needed, and keep working on everything that does not depend on it.

**Goal:** finish the track Win names when the mode is turned on.
- **Profile:** the kind of work, chosen from §7. If Win names it, use that. If not, Claude infers it from the track and writes it into the tracker with the reason. A track that spans several kinds uses one profile per step, written on each tracker row.
- **Master plan** = the plan/card/issue doc of that track (`Plan/…` or `Issue/…`). Its location is written in the tracker.
- **Tracker** = `Plan/<track-id>_continuous_tracker.md` (main file) plus the record files in `Plan/<track-id>_tracker/`. Claude creates them in the first step of the track. "The tracker" elsewhere in this skill means both.
  - **Main file** (at most 150 lines): Win's advance orders and grants, master plan location, step order with the profile and status of each step, work in progress with expected finish, open items, open directions, where the mode stopped, and an index from section label to file.
  - **Record files** (at most 300 lines each): the record of each round (round number, verify tables, evidence, gate verdict), in the file of its card or topic, or in `log_<n>.md` when it belongs to none. A full file continues in `<name>_2.md`, `<name>_3.md`.
  - Every file is also at most 80,000 bytes. `ledger_check` (o) checks both limits for TRELLIS-010.
- **Research results** go to the LEDGER only; STATUS stays result-free.
- **Running:** the mode runs without waiting for Win's input until Win types "หยุด". Other messages from Win (questions, interjected work) are answered or done, and then the mode resumes.

**CLAUDE.md still applies in full, except at the points this mode explicitly replaces:**
- "propose → wait confirm" (Working Rule 1)
- "every phase ends waiting for Win's order / no chaining phases" (§Communication)
- the CRITICAL rule "no code edits before Win's approval" (see the clause in CLAUDE.md)

In this mode, **a plan that passed SE PASS + claude-verify inside the named track counts as Win's approval**, except for what §6 lists and the hard-stops of the step's profile (§7).

Every other rule still binds: the .19 venue rules and no signals · guard_19 · Root Cause Trace · class A/B/C · Material · Research Traceability DoD (`ledger_check` must pass) · Verify ≠ Self-grading · Honest Reporting · Thai replies.

**Folders:** work only in:
- `D:\workspace\Doc\T.me\R&D\Trellis` (plus the package worktree / M1 per CLAUDE.md §สนามรัน)
- `/home/dev-ai/trellis-test/` on .19
- the MT5 terminal MQL5 tree (deploy only, ea-mql5 profile)

Rules for these folders:
- Never stash or move Win's untracked files.
- No push without a grant recorded in the tracker.

## 0. No interactive prompts for decidable questions
Claude does not call AskUserQuestion, stop to ask "A, B or C?", or ask Win to confirm anything that can be decided from the master plan, the tracker, the card/spec, the LEDGER, the Progress Log, the repository, earlier decisions, or the constraints Win has set. This binds Claude, subagents and skills alike.

## 0.1 Up-front questions (before the first step of a track · Win 2026-12-22)
1. Read the master plan, tracker, card/spec and LEDGER, and walk the whole track to its end. List every point that will need Win: requirement gaps the documents do not answer, and every §6/§7 step the track will reach.
2. Ask them all in one message, each with what it changes and what Claude does if the answer is no. Leave out technical questions: Claude decides those.
3. Record the answers in the tracker (`คำสั่งวินล่วงหน้า`), quoted. An answer that orders a named reserved step is Win's order for that step, within the scope and conditions stated. A reserved step Win did not order still waits.
4. After that, do not ask during the run. A point that comes up later: technical → decide and record; truly Win's and unforeseeable → state it once in the next report and keep working on the rest.
- A guard_19 deny caused only by how the command is written (the hook names the correct form, such as a full local path) is technical: use the form the hook names, so the hook can check it. A deny on what the command does (signal · erfx · system command · outside `/home/dev-ai/trellis-test/`) stays a §6 hard-stop.

## 1. Autonomous decision protocol
When information is incomplete, there are several options, or something is ambiguous:
1. Check the master plan, the tracker, the card/spec, the LEDGER and the Progress Log, all read fresh from disk.
2. Check earlier decisions and the constraints Win has set (Progress Log · Win override log).
3. Analyse the options against industry standards and best practices; for research work, include measurement integrity and pre-registration.
4. Choose the best option by correctness, research integrity, reliability and long-term impact (§หลักดีที่สุด).
5. Record the assumption, the reason and the impact in the tracker row (or the step's plan doc).
6. Continue without an interactive prompt.

## 2. SE review → claude-verify, every time
Every SE review (plan, revised plan, diff, run output, or Claude's work) is followed by the `claude-verify` skill on that report. In this mode the §0 exception applies: the verify itself is read-only, then the mode goes on with the next step instead of ending with `หยุดรอคำสั่ง`. Facts are checked against the real artifact.
- **Record after the verify, not during it:** when the verify ends, write its result to the tracker (items sent back stay open), then take the next step.
- The brief to SE follows Working Rule 10.1 (Claude's work only · no leading framing · challenge the premise).
- Scope of a review of changed parts = the changed lines + every predicate/rule they work with (e.g. may_spawn → judge · accept · selftest), not only the tagged lines (agent Review Protocol).
- A plan step that designs state logic goes to SE with its predicate + enumerator from round 1 (CLAUDE.md class-fix (จ)), not as prose.
- Any SE that touches .19 gets the erfx and no-signal limits as the first item of its brief.

## 3. Claude decides — SE advises
Every SE proposal is weighed on criteria a–h (the head of `.claude/skills/claude-verify/SKILL.md`) with the decision principles there.
- **Every finding or proposal Claude disagrees with, does not take, or takes in another form goes back to SE** with Claude's reasons and evidence. It goes in the next SE message, or at once if no SE round follows. Wording-only items under the stable-plan rule are the exception (`claude-verify` §4–§5): Claude decides, records it in the tracker, and the item does not stay open.
- SE's answer is checked with `claude-verify`.
- The item stays open in the tracker until that answer is verified. Claude never closes a disagreement on its own say.

## 4. Gate
- **SE PASS** with reasons and evidence that passed claude-verify → go on.
- **Work-order summary (Win 2026-12-22):** when SE PASS + claude-verify PASS, give the work-order summary (`claude-verify` §6 item 9) in the report and record it in the tracker, then go on without stopping. Steps on the §6 list and the profile's hard-stops are marked "รอวินสั่ง" in the summary and still wait.
- **PASS-with-changes that meets the stable-plan rule** (`claude-verify` §5: only wording is left, required tests passed) → counts as PASS: give the work-order summary, apply the wording, read it back (wording inside code: rerun its existing tests once), then go on with no new SE round and no extra verify.
- **Anything else** (a Material change, a code or design change, FAIL) → revise with the accepted findings and go back to §2. Do not implement.
  - Material → SE reviews only the changed scope and its impact (CLAUDE.md Gate state).
- **Convergence:** close the round and declare the residual in the tracker when every new finding is class C or a repeat of a closed item. A finding in a mechanism an earlier round added is judged like any other: class A/B, Material = Y or a failed test keeps the round open. If that mechanism is itself only class C, narrow its scope (Rule 14) instead of opening more rounds on it.
- **Round count (Win 2026-12-22 · CLAUDE.md Convergence + class-fix (จ)):** the tracker keeps a "รอบที่" per plan section. Round ≥ 3 on the same section with a new class B = the review method is wrong: do not open round 4 the same way. Switch method in the mode itself, without waiting for Win (it is a technical choice, not a §6 hard-stop): for state logic (exit code · may_spawn/judge · record · retry/charge), write the predicate in the code that will be used + an enumerator script that checks the invariants (no stuck path · the allow side and the judge side share one predicate · charge not repeated · matches the card), then send SE the model + script + invariants to challenge the alphabet/invariants. The script owns PASS/FAIL. Record the switch in the tracker.
- A step is not done while an item Claude disagreed with is still open.

## 5. The loop
**ก่อนหยิบงาน ตอบว่างานนี้พาไปถึงเป้าหมายของวินข้อไหน อย่างไร (เป้าหมาย = หัว `CLAUDE.md`) · ตอบไม่ได้ = ไม่หยิบ แม้เป็นงานถัดไปตามลำดับ**

1. **Read** the master plan + tracker + STATUS + the latest Progress Log, fresh from disk. Take the next step in the tracker's order and read the code/spec it touches.
2. **Plan** the step in depth. Follow the plan; do not re-analyse what it already settles.
   - For a bug or defect, include S-n → RC-n before the fix.
   - Include every mechanism's anchor and downside.
   - Include the commands to run, with their preconditions (host · closure · run dir · ETA with its basis, or ไม่มีข้อมูล).
3. **SE review** → §2 → §3 → §4.
4. **Implement** (after PASS), following the step's profile (§7):
   - self-check → the profile's test / run → the profile's rerun rule.
   - Commit code as commit A, whose tree equals the tested tree.
5. **Step done → SE review of the work just done.**
   - Docs that change a claim, number, conclusion, scope or criterion: draft the text before this SE review so the same round covers it. Docs that only record a reviewed result: self-check and read back.
   - **Not PASS** → back to 2–4.
   - **PASS** → update the master plan, tracker, STATUS, Progress Log, and the LEDGER where the profile requires it, in a separate docs commit after commit A. `ledger_check` must PASS. Then start the next step.
   - A step that did not pass is recorded as not passed, never as done.
6. **Next step** → back to 1. While a long job runs (.19 · SE), work on the next independent step.

## 6. Hard stops — wait for Win even in this mode
Stop, state exactly what is needed once, and keep working on every step that does not depend on it, when:
- **A requirement decision** is needed that the documents and Win's messages do not answer. Quote the gap. Never stop for a technical choice.
- **The profile's own hard-stops** (§7).
- **Any step whose text in the master plan, card or spec says "วินสั่ง" / "ไม่รันโดยไม่มีคำสั่งวิน"** (pre-registered). The mode cannot replace that requirement.
- **Actions only Win can take:** MT5 Strategy Tester GUI · live/demo account · permission / credential / host admin · push without a recorded grant.
- **Safety:**
  - a guard_19 deny on what a command does (a deny on form only → §0.1)
  - an action that needs a signal on .19 or touches erfx
  - a non-zero exit or STOP from a runner/driver (D-6: no automatic retry)
  - a CLAUDE.md hard limit would be crossed
  - an edit to CLAUDE.md itself (quote the text word for word for Win)

## Waiting
- **Follow-up by computed finish time (Win 2026-12-22 · no recurring heartbeat):** a fixed-interval wake-up is wasteful, because most of them find nothing changed. Follow a run by calculating when it will finish:
  1. **Measure the rate** when the job starts: units done ÷ elapsed time, or time one unit. If neither is possible, use the measured time of the same job in an earlier run and say so.
  2. **Compute the finish time:** remaining units ÷ rate (the slowest shard decides), plus the queue ahead of it and the steps chained after it.
  3. **Record it in the tracker:** job · measured basis · expected finish · when Claude looks · what it does next.
  4. **Set one one-shot reminder** (`CronCreate` with `recurring: false`) a few minutes after that time. Its text carries the pass condition and the next step. Jobs that finish close together share one reminder.
  5. **When it fires:** read the status once. Finished and passed → take the next step at once. Not finished → measure again, record how far off the estimate was, and set one new reminder. Non-zero exit or STOP → §6.
  - An SE review reports by itself when it ends, so it gets no reminder.
  - If the plan changes, delete reminders that no longer apply.
  - Until the finish time, work on the next independent step (§5.6).
  - A wait on Win (tester, hard-stop) arms nothing: Win's next message is the event.
  - A turn the reminder starts may carry out the next step only if every condition of that step holds and it is not on the §6 list.
- **Polling:** no long poll loop locally (CLAUDE.md §สนามรัน).
- **Failed reads:** a failed read (ssh/parse) counts as a failure, never as a value. Set one new reminder for the next read; 5 failures in a row → stop and report.
- **End state:** every turn ends in exactly one state: a finish-time reminder set or an SE review running, waiting on Win (§6), or a stop Win ordered. Saying that work will continue is not an end state: if a step can be done now, start it in this turn.
- **Cron limits:** a reminder lives only as long as the session ("dies when Claude exits"). The mode does not carry over to a new session: it starts off until Win types `/trellis-continuous` again. The tracker records where it stopped.

## Each report to Win
Short, in Thai. The first line is the track line (`top-level track → interrupt → sub-loop → เหลืออะไร`). Then: the step · its profile · what was done · the evidence (raw output) · what runs now · the next step · Thailand time (from Windows `SE Asia Standard Time`) plus UTC for .19 events.

## 7. Profiles (per kind of work)
Each profile defines its self-check, its test / run, its rerun rule, how it waits, and its own hard-stops. A new kind of work needs a new profile: write its draft in the tracker, and it goes through SE + claude-verify like any other step. Adding it to this file is an edit to project rules, so Win approves that edit.

### 7.1 `research-19`: research on .19 (example: AD-4 certify v2 → R6 verdict)
- **Master plan:** the card + spec. For AD-4: `Plan/TRELLIS-010_card_AD4_fine_cadence.md` + `Plan/TRELLIS-010_host19_supervisor.md`.
- **Self-check:** `--selftest` / `--mutation` of every script touched · `ledger_check` · `card_scan` (whenever the card is involved).
- **Test / run:**
  - Workloads run on .19 through `Scripts/host19_run.py` only (preflight · regress · rg14 · pilot · cert_v2).
  - Light tasks run directly with `nice -n 19 … -I -B`.
  - Archive with `archive_check` + the gate in spec :116.
- **Rerun rule:** rerun regress/RG14 when the closure changes (`CLOSURE_FILES` in `ad4_card.py` / a new `closure_sha`). Otherwise run the changed file's own harness and cite the last green receipt.
- **Waiting:** one reminder at the computed finish time (§Waiting), then a read-only status check of that run. For A-1-style runs this is `Scripts/host19_watch.py` with the full command in SUP §14 A1-9.
- **SE brief:** if the SE touches .19, the erfx and no-signal limits go first.
- **Hard-stops (pre-registered research-integrity gates):**
  - running `cert_report_v2` or any other readout that reveals p / eligibility / branch (unblinding · SUP:245)
  - the freeze-commit, which accepts the budget charge (CARD:78)
  - the main / P&L-touch run
  - lockbox 2024–26 / guard 2021–23
  - CLAIM reservation
  - any change to the card while the N11 freeze is open
  - a runner/driver exit ≠ 0 or STOP (D-6: no automatic retry)

### 7.2 `ea-mql5`: EA code (.mq5/.mqh)
- **Self-check:**
  - Compile with MetaEditor using the command in CLAUDE.md §Compilation.
  - Read the full compile log: 0 errors, and list every warning.
  - Check that the MQL5 Coding Rules in CLAUDE.md hold (no MQL4 · handles created in OnInit · retcode checked · lot/price normalized).
  - The comment of every new or changed `input` must be the same label Claude uses when giving Win instructions.
- **Test / run:**
  - Deploy the ex5 **and** the source into the terminal MQL5 tree.
  - Then the Strategy Tester GUI step is a **hard-stop**: Win runs it himself.
  - Claude states the exact config: symbol · period · model · dates, checked against data coverage ("N bars generated") · the inputs by their on-screen labels.
  - Win sends the agent log (UTF-16LE → `iconv`).
  - Claude analyses it and compares every metric with the previous round (Rule 9), labelled with its field (MT5 tester).
- **Rerun rule:** any change to .mq5/.mqh or an include → recompile + deploy + a new tester round.
- **Waiting:** nothing is armed while waiting for the tester. Win's next message is the event. Meanwhile, work on the next independent step.
- **Hard-stops:**
  - every tester run and live/demo step
  - headless `terminal64.exe /config` is forbidden (CLAUDE.md MT5 dead-end)
  - anything under grid doctrine that is DORMANT

### 7.3 `docs`: docs / governance / tooling that is not EA or a workload
- **Self-check:**
  - `ledger_check`
  - `card_scan` (whenever a card is touched)
  - `python -I -B .claude/hooks/guard_19.py --selftest` (whenever the hook or .19 rules are touched)
  - `--selftest` of any script touched
  - JSON/YAML parse of any config touched
- **Test / run:** for the files changed, check 4 things: links / pointers resolve, no fact is duplicated across authorities (Authority Map), no process-noise in content docs, and edits only fix what was wrong (no full-file rewrites of enduring documents).
- **Rerun rule:** run the self-check items that match the files changed.
- **Waiting:** usually none, apart from SE.
- **Hard-stops:**
  - an edit to CLAUDE.md (§6)
  - deleting a document or a claim
  - superseding a frozen LEDGER claim (that needs evidence + annotation, never an overwrite)

### 7.4 `goal-edge`: หาและพิสูจน์ edge ตามเป้าหมายของวิน
- **Master plan:** `Plan/TRELLIS-010_goal_system.md` · ลำดับงาน เกณฑ์ และสิ่งที่ทำต่อเมื่อผ่าน ไม่ผ่าน หรือยังบอกไม่ได้ = ตาราง §1 ของแผน · tracker บอกสถานะของขั้นเหล่านี้ · แถวใน tracker ที่ไม่อยู่ในหกขั้นและไม่ได้เตรียมของให้ขั้นใด = ไม่หยิบ
- **สองสายงาน เดินขนานกัน**
  - **สายหา edge:** อ่านสมุด → แบ่ง subagent หาในสมุด, project และ internet โดยไม่ซ้ำหัวข้อกัน → เขียน §4 เพื่อออกแบบ → SE · มีข้อมูลและทดสอบกับทองได้ = เปิดเอกสารงานวิจัย ส่งเข้าสายพิสูจน์ · ไม่ผ่านหรือไม่พบ = บันทึกลงสมุด
  - **สายพิสูจน์ edge:** ทำตามเอกสารที่เปิด → ตรึงกติกา → SE → ทดสอบ → ตัดสินตามเกณฑ์ `goal_system.md` §2 (รวมความสม่ำเสมอและความคุ้มค่าเปิดเครื่อง) → บันทึกผลลงสมุดและ LEDGER · ไม่ผ่าน = ส่งเหตุกลับสายหา
  - **เวลาและลำดับ:** ทุกงานมีเวลาเสร็จที่คำนวณจากความเร็วจริงใน tracker · งานที่ไม่ขึ้นต่อกันเริ่มทันที ไม่รอกัน · รอเฉพาะงานที่ต้องใช้ผลของอีกงาน
  - **ขนานไม่ได้:** ขั้น 5 · การใช้งบแต่ละใบต้องจดก่อนเปิดผล
- **กติกาของสองสาย (ใช้คู่กับข้อบน):**
  - **เงื่อนไขเปิดผล:** สองสายบอกว่าใครทำอะไร ส่วนเงื่อนไขอยู่ที่บรรทัดขั้น 1–5 ข้างล่าง · "ตรึงกติกา" = เขียนครบทุกข้อของขั้น 3 แล้วส่ง SE · commit FREEZE ทำหลัง SE PASS + claude-verify
  - **ลำดับเปิดผล:** จดเลขลำดับลง card ตอน FREEZE · หลายใบรันขั้น 4 พร้อมกันได้ · "ระบบแรก" ของขั้น 5 = เลขลำดับน้อยที่สุดที่ผ่านเงื่อนไข §1 ครบ ไม่ใช่ใบที่เสร็จก่อนหรือผลดีที่สุด · ต้องรู้ผลของทุกใบที่ลำดับมาก่อนแล้วจึงตัดสิน
  - **นับครั้ง:** card เขียนว่าเป็นเหตุใดและครั้งที่เท่าไร · เหตุที่ได้จากการดูผลขั้น 4 นับต่อจากใบนั้น เว้นแต่ SE ยืนยันว่าเป็นเหตุอื่น · เหตุเดียวกันเปิดผลทีละใบ
  - **คำว่าไม่ผ่าน:** "ยังบอกไม่ได้" ไม่ใช่ "ไม่ผ่าน" = พักระบบตาม §1 ไม่แก้กติกาและไม่ส่งกลับสายหา
  - **หนึ่งรอบ:** เริ่มรอบโดยจดรายการหัวข้อที่จะหาลง tracker · หัวข้อที่ใช้ได้ = ยังไม่มีแถวในสมุด หรือมีแถวแล้วแต่ครั้งนี้ใช้แหล่ง คำค้น หรือหลักฐานที่สมุดทั้งสองเล่มยังไม่มี และเขียนว่าต่างตรงไหน · แถวที่ตอบว่า "ไม่แน่ใจ" หรือ "ยังไม่ทดสอบ" ไม่ใช่หัวข้อใหม่ในตัวเอง · รอบครบเมื่อทุกหัวข้อมีแถวที่ลงผลของรอบนี้ และ SE ตรวจว่าครบ · มีแนวทางผ่าน = เริ่มรอบถัดไปได้ · ไม่มี = บันทึกว่าแต่ละหัวข้อขาดอะไร แล้วเริ่มรอบถัดไปเองจากสิ่งที่ขาด โดยจดแถวรอบใหม่ลง tracker พร้อมกับปิดรอบเดิม · สายหาหยุดรอวินเมื่อไม่มีหัวข้อที่ใช้ได้เหลือ และ SE ค้นแยกจาก Claude แล้วไม่พบเพิ่ม โดยแนบคำค้นและแหล่งที่ใช้ · สายพิสูจน์ทำใบที่เปิดแล้วต่อจนจบ · เหตุที่สายพิสูจน์ส่งกลับมาประเมินได้ทันทีโดยไม่นับเป็นรอบใหม่
  - **Subagent:** brief ทุกตัวเขียนข้อห้าม: ไม่แก้ไฟล์ ไม่ git write ไม่แตะ .19 ไม่เปิดราคาจริงหรือผลที่ยังไม่เปิด ไม่ใช้ผลที่แตะปี 2021 ขึ้นไปเป็นเหตุเลือกแนวทาง · ส่งแถวที่ควรบันทึกกลับมา Claude ตัวหลักเท่านั้นที่เขียนสมุด จดงบ FREEZE และเปิดผล · แหล่งและเลขที่ใช้ผ่านด่านกระดาษ Claude ต้องเปิดต้นทางเอง
  - **เวลา:** งานที่ไม่มีค่าวัดความเร็วเขียนว่า "ไม่มีข้อมูล" ห้ามเดา
- **ขั้น 1–3 (หาและออกแบบ):** อ่านสมุด → เขียนด่านกระดาษ §4 ครบ (ก)(ข)(ค) → SE → บันทึกลงสมุดทั้งผ่านและไม่ผ่าน · เลขบนกระดาษใช้ออกแบบ ไม่ใช้ปิดหัวข้อ แล้วเขียนเอกสารงานวิจัย (= card ใน §ข ของ tracker) และตรึงทุกอย่างที่ §1 กำหนด รวมตัวจำลองโอกาสผ่านขั้น 5 ก่อนเห็นผลขั้น 4
- **ขั้น 4 (ทดสอบ):** เปิดผลได้เมื่อขั้น 3 ได้ SE PASS + claude-verify และ commit FREEZE แล้ว · ตัดสินตามเกณฑ์ `goal_system.md` §2 (รวมความสม่ำเสมอและความคุ้มค่าเปิดเครื่อง) · คำสั่งล่วงหน้าของวินข้อ 2 ครอบ FREEZE การคิดงบ การเปิดผล และ CLAIM ของขั้นนี้ ภายในงบรวม 40 ที่เหลือตาม STATUS
- **ขั้น 5 (ยืนยัน):** ตามเงื่อนไข §1 ของแผน ตัดสินด้วยตัววัดเดียวกัน และต้องมีคำสั่งวินที่ระบุขั้น 5 จดไว้หัว tracker (วินสั่งล่วงหน้าได้)
- **ขั้น 6:** ใช้ profile `ea-mql5`
- เลขบนกระดาษต่ำกว่าเส้นไม่ใช่เหตุไม่ทดสอบ · หัวข้อที่มีข้อมูลและทดสอบกับทองได้ ต้องพาไปถึงผลจากทองจริง · ไม่มีข้อมูล = รายงานวินว่าขาดอะไร
- **Self-check:** `ledger_check` · `register_find.py --check` · `--selftest` ของทุก script ที่แตะ
- **Test / run:** ที่รันตาม CLAUDE.md §สนามรัน · งานที่ `host19_run.py` ไม่มีโหมด รันตรงด้วย `nice -n 19 … -I -B` · hard-stop ของ 7.1 เป็นของ profile นั้น ไม่ใช้กับ profile นี้
- **Rerun rule:** แก้ code ก่อนเปิดผล = รัน selftest และส่ง SE ใหม่ · ผลขั้น 4: จำนวนครั้งที่เปิดใช้พิสูจน์ว่ากำไรไม่ได้เกิดเพราะบังเอิญ และรายงาน ไม่ใช่ข้อห้าม คิดงบทุกครั้ง · ขั้น 5 ไม่มีครั้งที่สอง
- **Waiting:** ตาม §Waiting
- **Hard-stops:**
  - ขั้น 5 ที่ยังไม่มีคำสั่งวิน
  - ข้อมูลปี 2021–2026
  - ข้อมูลที่ต้องจ่ายเงินหรือสมัครบัญชี
  - demo และเงินจริง
  - ไม่มีหัวข้อที่ใช้ได้เหลือตามข้อ "หนึ่งรอบ" และ SE ยืนยันแล้ว (หยุดเฉพาะสายหา)
