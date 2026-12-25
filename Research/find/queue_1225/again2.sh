# second-day answers, starts 00:05 UTC on 2026-12-26 (server allows one queue; again.sh keeps its own lock)
D=$(cd "$(dirname "$0")" && pwd)
while [ "$(date -u +%Y%m%d%H%M)" -lt 202612260005 ]; do sleep 60; done
echo "--- round 2 $(date -u +%FT%TZ)" >> "$D/again.done"
sh "$D/again.sh" >> "$D/again.log" 2>&1
echo "round 2 end rc=$? $(date -u +%FT%TZ)" >> "$D/again.done"
