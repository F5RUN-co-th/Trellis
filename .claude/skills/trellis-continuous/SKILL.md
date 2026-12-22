---
name: trellis-continuous
description: Continuous mode for one Trellis research track that Win names when turning the mode on (default: AD-4 certify v2 → R6 verdict). Each step goes plan → SE (mql5-ea-engineer) review → claude-verify → Claude decides → act only on PASS → record → next step, without waiting for Win's input until Win types "หยุด". Steps on the §6 hard-stop list always wait for Win. Use only when Win turns the mode on (/trellis-continuous <track>) or when that mode's heartbeat fires.
argument-hint: "[track · เช่น AD-4 certify v2 → R6 verdict]"
---

# Trellis continuous mode (adapted from erfx ci-continuous · Win orders 2026-12-22)

**Goal:** finish the track Win names when the mode is turned on. The default is `AD-4 certify v2 → R6 verdict`.
- **Master plan** = the track's plan or card doc. For AD-4 that is `Plan/TRELLIS-010_card_AD4_fine_cadence.md` + `Plan/TRELLIS-010_host19_supervisor.md`.
- **Tracker** = `Plan/TRELLIS-010_continuous_tracker.md`. Claude creates it in the first step: step order, status, evidence, and each step's gate verdict.
- **Results** go to the LEDGER only; STATUS stays result-free.
- **Running:** the mode runs without waiting for Win's input until Win types "หยุด". Other messages from Win (questions, interjected work) are answered or done, and then the mode resumes.

**CLAUDE.md still applies in full, except at the points this mode explicitly replaces:**
- "propose → wait confirm" (Working Rule 1)
- "every phase ends waiting for Win's order / no chaining phases" (§Communication)
- the CRITICAL rule "no code edits before Win's approval" (see the clause in CLAUDE.md)

In this mode, **a plan that passed SE PASS + claude-verify inside the named track counts as Win's approval**, except for what §6 lists.

Every other rule still binds: the .19 venue rules and no signals · guard_19 · Root Cause Trace · class A/B/C · Material · Research Traceability DoD (`ledger_check` must pass) · Verify ≠ Self-grading · Honest Reporting · Thai replies.

**Folders:** work only in `D:\workspace\Doc\T.me\R&D\Trellis` (plus the package worktree / M1 per CLAUDE.md §สนามรัน) and `/home/dev-ai/trellis-test/` on .19.
- Never stash or move Win's untracked files.
- No push without a grant recorded in the tracker.

## 0. No interactive prompts for decidable questions
Claude does not call AskUserQuestion, stop to ask "A, B or C?", or ask Win to confirm anything that can be decided from the master plan, the tracker, the card/spec, the LEDGER, the Progress Log, the repository, earlier decisions, or the constraints Win has set. This binds Claude, subagents and skills alike.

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
- The brief to SE follows Working Rule 10.1 (Claude's work only · no leading framing · challenge the premise).
- Any SE that touches .19 gets the erfx and no-signal limits as the first item of its brief.

## 3. Claude decides — SE advises
Every SE proposal is weighed on criteria a–g (the head of `.claude/skills/claude-verify/SKILL.md`) with the decision principles there.
- **Every finding or proposal Claude disagrees with, does not take, or takes in another form goes back to SE** with Claude's reasons and evidence. It goes in the next SE message, or at once if no SE round follows.
- SE's answer is checked with `claude-verify`.
- The item stays open in the tracker until that answer is verified. Claude never closes a disagreement on its own say.

## 4. Gate
- **SE PASS** with reasons and evidence that passed claude-verify → go on.
- **PASS-with-changes whose every required change is a non-material doc edit** → apply the edits, run claude-verify on the applied text, then go on with no new SE round.
- **Anything else** (a Material change, a code or design change, FAIL) → revise with the accepted findings and go back to §2. Do not implement.
  - Material → SE reviews only the changed scope and its impact (CLAUDE.md Gate state).
- **Convergence:** if every new finding in a round is class C, or lies in a mechanism an earlier round added, close the round and declare the residual in the tracker.
- A step is not done while an item Claude disagreed with is still open.

## 5. The loop
1. **Read** the master plan + tracker + STATUS + the latest Progress Log, fresh from disk. Take the next step in the tracker's order and read the code/spec it touches.
2. **Plan** the step in depth. Follow the plan; do not re-analyse what it already settles.
   - For a bug or defect, include S-n → RC-n before the fix.
   - Include every mechanism's anchor and downside.
   - Include the commands to run, with their preconditions (host · closure · run dir · ETA).
3. **SE review** → §2 → §3 → §4.
4. **Implement** (after PASS):
   - Self-check first: `--selftest` / `--mutation` of the scripts touched · `ledger_check` · `card_scan` where the card is involved.
   - Workloads run on .19 through `Scripts/host19_run.py` only (preflight · regress · rg14 · pilot · cert_v2). Light tasks run directly with `nice -n 19 … -I -B`.
   - **Rerun rule:** rerun regress/RG14 when the closure changes (`CLOSURE_FILES` in `ad4_card.py` / a new `closure_sha`). Otherwise run the changed file's own harness and cite the last green receipt.
   - Archive with `archive_check` + the gate in spec :116.
   - Commit code as commit A, whose tree equals the tested tree.
5. **Step done → SE review of the work just done.**
   - **Not PASS** → back to 2–4.
   - **PASS** → update the master plan, tracker, STATUS, Progress Log and LEDGER (result + CLAIM block only when the claim procedure allows) in a separate docs commit after commit A, with `ledger_check` PASS. Then start the next step.
   - A step that did not pass is recorded as not passed, never as done.
6. **Next step** → back to 1. While a long job runs (.19 · SE), work on the next independent step.

## 6. Hard stops — wait for Win even in this mode
Stop, state exactly what is needed once, and keep working on every step that does not depend on it, when:
- **A requirement decision** is needed that the documents and Win's messages do not answer. Quote the gap. Never stop for a technical choice.
- **Research-integrity gates** (their pre-registered text in the card requires Win's order):
  - running `cert_report_v2` or any other readout that reveals p / eligibility / branch (unblinding · SUP:245 "ไม่รันโดยไม่มีคำสั่งวิน")
  - the freeze-commit, which accepts the budget charge (CARD:78)
  - the main / P&L-touch run
  - lockbox 2024–26 / guard 2021–23
  - CLAIM reservation
  - any change to the card while the N11 freeze is open
- **Actions only Win can take:** MT5 Strategy Tester GUI · permission / credential / host admin · push without a recorded grant.
- **Safety:**
  - a guard_19 deny
  - an action that needs a signal on .19 or touches erfx
  - a non-zero exit or STOP from a runner/driver (D-6: no automatic retry)
  - a CLAUDE.md hard limit would be crossed
  - an edit to CLAUDE.md itself (quote the text word for word for Win)

## Waiting
- **Wake-ups:** one session-only `CronCreate` heartbeat per job (.19 run or SE) running a read-only status check. For A-1-style runs this is `Scripts/host19_watch.py` with the full command in SUP §14 A1-9. A turn the heartbeat starts may carry out the next step only if every condition of that step holds and it is not on the §6 list.
- **Polling:** no long poll loop locally (CLAUDE.md §สนามรัน).
- **Failed reads:** a failed read (ssh/parse) counts as a failure, never as a value. 5 failures in a row → stop and report.
- **End state:** every turn ends in exactly one state: a heartbeat armed, waiting on Win (§6), or a stop Win ordered.
- **Cron limits:** the cron lives only as long as the session ("dies when Claude exits"). The mode does not carry over to a new session: it starts off until Win types `/trellis-continuous` again. The tracker records where it stopped.

## Each report to Win
Short, in Thai. The first line is the track line (`top-level track → interrupt → sub-loop → เหลืออะไร`). Then: the step · what was done · the evidence (raw output) · what runs now · the next step · Thailand time (from Windows `SE Asia Standard Time`) plus UTC for .19 events.
