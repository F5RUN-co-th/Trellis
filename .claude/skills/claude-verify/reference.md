# claude-verify — reference (Trellis)

## Rule map (link, do not copy)
| Topic | Where |
|---|---|
| Format of the Claude Verify output (one row per finding · claim vs line existence · ไม่ได้ตรวจ) | CLAUDE.md §Communication bullet "วินสั่ง Claude Verify" |
| 3-Phase Gate · relay-only after Engineer · Phase-3 gate · Gate state · Material/Non-material · Convergence · Win override format · Track line | CLAUDE.md §Communication Pattern · memory `feedback-analyze-before-act` |
| Working Loop · Root Cause Trace S-n/RC-n · class A/B/C · Rule 14 FRAME | CLAUDE.md §Working Loop · Working Rules 13–14 |
| Negative claims (4 items) · evidence-required | CLAUDE.md Working Rule 7 / 7.1 |
| Authority Map · provenance tag · surface conflicts · glossary-first · no flip-flop · citation from a source just read | CLAUDE.md §Authority Order + Glossary-first |
| No scope creep · no manufactured ambiguity · stale "รอวิน" marker | CLAUDE.md §No Scope Creep · memory `feedback-no-scope-creep` |
| Best, drop no capability · complexity-gate · state the trade-off | CLAUDE.md §หลักดีที่สุด |
| Verify ≠ self-grading · scripts own the numbers · field labels · class-fix (ก)–(ง) | CLAUDE.md §Verify ≠ Self-grading · memory `feedback-verify-independence` · `feedback-measurement-discipline` |
| Honest reporting · distort remediation | CLAUDE.md §Honest Reporting · memory `feedback-honest-reporting` · `feedback-no-appearance-of-done` |
| .19 venue · no signals · guard_19 | CLAUDE.md §สนามรัน |
| Grep/sed memory limits | global `~/.claude/CLAUDE.md` |

## Exact-count recipes (run from the repo root)
- Substring count without truncation: `python -I -B .claude/skills/claude-verify/scripts/exactcount.py <file> "<text>"` prints the count and line numbers. The text must not contain a newline. A non-UTF-8 file fails with rc 3.
- Byte / CR / LF / CRLF counts: `python -I -B .claude/skills/claude-verify/scripts/bytecount.py <file>…` (useful for SPEC_SHA LF-normalized and `.gitattributes -text` checks).
- **MT5 logs are UTF-16LE:** `exactcount` fails with rc 3. Convert first with `iconv -f UTF-16LE -t UTF-8 <log> > <scratchpad>/x.log`, then count. For patterns, use `sort | uniq -c | sort -rn`, not head/tail.
- To see the text around a match, use the Grep tool (`-C`) or Python `str.find` + slice. Do not use `grep -o ".{0,N}"` with a large N (global rule).
- In Git Bash, prefix `MSYS_NO_PATHCONV=1` when an argument starts with `/`.
- A pipe's exit status is the last element's: use `set -o pipefail` or `${PIPESTATUS[0]}`.
- Ledger: `python Scripts/ledger_check.py` (validate only · read the summary line) · card pin: `python Scripts/card_scan.py --require-pin` (exit 2 tool-error / 1 violation / 0 PASS).
- Remote state (.19): query it read-only under the §สนามรัน rules. Never infer it.
