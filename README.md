# Trellis — วิจัยหา edge ด้านทิศทางของทอง (XAUUSD) เพื่อทำ EA บน MT5

> โปรเจกต์แยกจาก Gloo โดยสิ้นเชิง

## เริ่มอ่านที่ไหน
- สถานะปัจจุบัน → [`.claude/status/STATUS.md`](.claude/status/STATUS.md)
- หาไฟล์ของงานวิจัยแต่ละใบ → [`Research/FILE_MAP.md`](Research/FILE_MAP.md)
- คำถามที่เคยถามและคำตอบ → [`Research/RESEARCH_REGISTER.md`](Research/RESEARCH_REGISTER.md)
- ผลวิจัย → [`Plan/TRELLIS-010_LEDGER.md`](Plan/TRELLIS-010_LEDGER.md)
- กฎการทำงาน → [`CLAUDE.md`](CLAUDE.md)

# แผนเดิมแบบ grid (เลิกใช้แล้ว เก็บไว้เป็นประวัติ)

## Roadmap
| Stage | ชื่อ | สถานะ |
|-------|------|--------|
| 0 | Expectancy proof (tick-data sim, Gold) | ⏳ กำลังจะเริ่ม |
| 1 | EA architecture (class/module design) | ⬜ |
| 2 | MQL5 skeleton + grid engine | ⬜ |
| 3 | Backtest (99% tick, realistic spread/slippage) | ⬜ |
| 4 | Parameter robustness (ไม่ใช่ optimization เปล่า) | ⬜ |

## Core Concept (ฉบับย่อ)
1. **Entry** — pullback signal (EMA trend filter + RSI + Bollinger), ไม่สุ่มกลางตลาด
2. **Grid** — ATR-based spacing (ปรับตาม volatility) ไม่ใช่ fixed pip
3. **Lot scaling** — controlled (ไม่ใช่ martingale โหด) + normalize ด้วย volume step
4. **Exit** — basket TP (ปิดทั้งชุดเมื่อ floating profit ถึงเป้า)
5. **Risk** — **basket hard-stop + daily DD + equity stop** (❌ ไม่มี hedge recovery — เป็น workaround)

## เอกสารสำคัญ
- [`CLAUDE.md`](CLAUDE.md) — instructions + grid doctrine สำหรับ Claude
- [`Plan/TRELLIS-001_design_doctrine.md`](Plan/TRELLIS-001_design_doctrine.md) — design + การวิเคราะห์ข้อเสนอ ChatGPT + ข้อตัดสินใจ
- MQL5 reference: reuse จาก [`../Gloo/Docs`](../Gloo/Docs)

## Build
`Ctrl+Shift+B` ใน VS Code → compile `Experts/Trellis.mq5` (เมื่อมีไฟล์แล้ว)
