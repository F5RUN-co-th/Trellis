"""What Win may choose from when the true monthly cost of the machine is given after the freeze (r29_worth_plan.md 4.3).
usage: cost_note.py <folder of the opening, all three prices> <dollars per month>
Changes no frozen file: worth.final takes the cost from worth.WIN_COST, set here in memory; everything is read from the saved tables."""
import os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path[:0] = [os.path.join(R, "r29"), os.path.join(R, "..", "..", "Scripts")]
import ga1_open as G, worth
out, cost = sys.argv[1], float(sys.argv[2]); assert cost > 0 and worth.WIN_COST is None
names = lambda no: [y[0] for y in G.candidates(out, no)]
a, no = [], []; before = names(a); worth.WIN_COST = cost; after = names(no)
print(f"cost ${cost:g} a month · could be chosen before: {len(before)} · now: {len(after)}")
for n in before: print("stays" if n in after else "OUT", n)
for x in no:
    if x not in a: print("why", x)
assert set(after) <= set(before), "a cost can only take away"
