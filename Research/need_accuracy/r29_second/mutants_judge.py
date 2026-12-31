"""judge_s broken on purpose, one fault at a time; every fault must be noticed by test_judge_s
usage: mutants_judge.py"""
import sys, types
import test_judge_s as T
T.QUIET = T.STOP = True      # a broken copy ends at the first check that fails
src = open("judge_s.py", encoding="utf8").read()
MUT = {
    "nothing broken": ("", ""),
    "worst of the held trade forgotten": ("hold = worst + f[:, 7]", "hold = 0 * worst + f[:, 7]"),
    "margin forgotten": ("hold = worst + f[:, 7] / LEVER * (f[:, 8] / .01)", "hold = worst + 0."),
    "trades held before the start counted": ("int(np.searchsorted(e, minute(y, mo)))", "int(np.argmax(np.r_[x, 1 << 60] > minute(y, mo)))"),
    "trade entered exactly at the start left out": ("int(np.searchsorted(e, minute(y, mo)))", 'int(np.searchsorted(e, minute(y, mo), side="right"))'),
    "starts without a full walk in the count": ("            if full <= minute(end):", "            if True:"),
    "run out on the last day counted": ("gone < full", "gone <= full"),
    "exactly zero is not run out": ("np.flatnonzero(free <= 0)", "np.flatnonzero(free < 0)"),
    "year without trades is a good year": ("bool((y == k).any()) and round(years[k], 9) > 0", "round(years[k], 9) >= 0"),
    "best year not taken out": ("round(sum(years.values()) - max(years.values()), 9)", "round(sum(years.values()), 9)"),
    "volatility with the entry bar": ("cs[i] - cs[i - DAY]", "cs[np.minimum(i + 1, n - 1)] - cs[i + 1 - DAY]"),
    "trend with the day of the entry": ("s.trend[61:] = np.where(sd > 0, (c[60:] - c[:-60]) / (sd * math.sqrt(60)), np.nan)", "s.trend[60:-1] = np.where(sd > 0, (c[60:] - c[:-60]) / (sd * math.sqrt(60)), np.nan)"),
    "on the cut = upper group": ("np.where(v <= a, 0, np.where(v <= b, 1, 2))", "np.where(v < a, 0, np.where(v < b, 1, 2))"),
    "spread divided by n": ("ddof=1", "ddof=0"),
    "first hour not left out": ("r = bounds(g, a39, a28, day, SHARE, D.first_hour(e))", "r = bounds(g, a39, a28, day, SHARE)"),
    "first hour taken from the exit": ("SHARE, D.first_hour(e))", "SHARE, D.first_hour(x))"),
    "error rate not divided by six": ("SHARE, POWER, START, LEVER, EPS = 1440, 0.01 / 6,", "SHARE, POWER, START, LEVER, EPS = 1440, 0.01,"),
    "grouped by the day of the entry": ("day = (e if solo and not OPT[\"soloday\"] else x) // DAY", "day = e // DAY"),
    "entering before closing": ("f = lambda h: np.round(closed - np.cumsum(np.bincount(i, h, len(m)) - np.bincount(j, h, len(m))), 9)",
                                "f = lambda h: np.round(np.minimum(closed - np.cumsum(np.bincount(i, h, len(m)) - np.bincount(j, h, len(m))), np.r_[START, closed[:-1]] - np.cumsum(np.bincount(i, h, len(m))) + np.r_[0., np.cumsum(np.bincount(j, h, len(m)))[:-1]]), 9)"),
    "blocks of 26 forgotten in the rule's draw": ("for b in (1, 4, 26)]\n    return DRAWS[n]", "for b in (1, 4)]\n    return DRAWS[n]"),
    "trade outside the opportunity counted": ("(e[np.minimum(k, len(e) - 1)] < z)", "(e[np.minimum(k, len(e) - 1)] < z + 1e9)"),
    "trade counted once per opportunity": ("used = np.unique(k[k >= 0])\n        w = weekly", "used = k[k >= 0]\n        w = weekly"),
    "31 opportunities asked": ("entered >= 30 and", "entered >= 31 and"),
    "missing reason ignored": ("if unsaid or entered and hi <= 0:", "if entered and hi <= 0:"),
    "trades of C while held counted": ("return (k < 0) | (last[:, 0] < sh[:, 0]) & (last[:, 1] <= sh[:, 0])", "return np.ones(len(sh), bool)"),
    "stopped in the bar of C still counted": ("(last[:, 0] < sh[:, 0]) & (last[:, 1] <= sh[:, 0])", "(last[:, 1] <= sh[:, 0])"),
    "closed in the bar of C not counted": ("(last[:, 1] <= sh[:, 0])", "(last[:, 1] < sh[:, 0])"),
    "not seen: reason at a left out": ("np.searchsorted(said, a, side=\"left\"), inside(said)", "np.searchsorted(said, a, side=\"right\"), np.searchsorted(said, z) > np.searchsorted(said, a, side=\"right\")"),
    "not seen: reason at z used": ("inside(said), inside(sig)", "np.searchsorted(said, z, side=\"right\") > np.searchsorted(said, a), inside(sig)"),
    "not seen: reason before a used": ("np.searchsorted(said, a, side=\"left\"), inside(said)", "np.maximum(np.searchsorted(said, a) - 1, 0), np.searchsorted(said, z) > 0"),
    "not seen: last reason used": ("first, spoken, signal = np.searchsorted(said, a, side=\"left\")", "first, spoken, signal = np.searchsorted(said, z) - 1"),
    "not seen: raw signal at a left out": ("inside(said), inside(sig)", "inside(said), np.searchsorted(sig, z) > np.searchsorted(sig, a, side=\"right\")"),
    "not seen: raw signal at z used": ("inside(said), inside(sig)", "inside(said), np.searchsorted(sig, z, side=\"right\") > np.searchsorted(sig, a)"),
    "not seen: raw signals ignored": ("NOPROOF if signal[i] else silent", "silent"),
    "not seen: held trade ignored": ("inside(tr[:, 0]) | (latest[before] > a)", "inside(tr[:, 0])"),
    "not seen: closed at a still held": ("(latest[before] > a)", "(latest[before] >= a)"),
    "not seen: entry inside ignored": ("inside(tr[:, 0]) | (latest[before] > a)", "(latest[np.searchsorted(tr[:, 0], a, side=\"right\")] > a)"),
    "not seen: entry at z counted": ("~(inside(tr[:, 0]) |", "~((np.searchsorted(tr[:, 0], z, side=\"right\") > np.searchsorted(tr[:, 0], a)) |"),
    "not seen: entry at a stopped in its bar ignored": ("~(inside(tr[:, 0]) |", "~((np.searchsorted(tr[:, 0], z) > np.searchsorted(tr[:, 0], a, side=\"right\")) |"),
    "not seen: no proof counted as seen": ("in (NOSIGNAL, NOPROOF, None)", "in (NOSIGNAL, None)"),
    "not seen: no signal counted as seen": ("in (NOSIGNAL, NOPROOF, None)", "in (NOPROOF, None)"),
    "not seen: other reasons counted as not seen": ("if r[2] in (NOSIGNAL, NOPROOF, None)", ""),
    "not seen: order of the input kept": ("q = np.array(sorted((int(o[0]), int(o[1])) for o in opp)", "q = np.array([(int(o[0]), int(o[1])) for o in opp]"),
    "with and against swapped": ('(("with_", 1), ("against", -1))', '(("with_", -1), ("against", 1))'),
    "with and against not used in the answer": ('for q in (r, y["with_"], y["against"]))', "for q in (r,))"),
    "opportunities past the forced close tried": ("k = a + 60 <= M.next_ny(a)", "k = a + 60 <= M.next_ny(a) + 1e9"),
    "skip of the other prices not looked at": ('        if r["skip"] == FAIL:', '        if p == "base" and r["skip"] == FAIL:'),
    "money that ran out not looked at": ('("money", r["short"] > 0), ', ""),
    "days of the other prices not looked at": ('        if r["days"] < 30:\n            choose', '        if p == "base" and r["days"] < 30:\n            choose'),
    "label same ignored": ("r[\"real\"] = SAME if same else REAL", "r[\"real\"] = REAL"),
    "late entry ignored": ('r["lo39"] > 0 and late is not None and late > 0', 'r["lo39"] > 0'),
    "one trade without bounds": ('("gross", "net", "low")}, real=UNKNOWN)', '("gross", "net", "low", "lo39", "hi28", "find")}, real=UNKNOWN)'),
    "one trade with a mean": ('("gross", "net", "low")}, real=UNKNOWN)', '()}, real=UNKNOWN)'),
    "broke looked at only until the money ran out": ('(closed if OPT["brokefull"] else closed[:stop])', "closed[:stop]"),
    "only the first reasons": ('why = choose | full if OPT["why"] else choose or full', "why = choose or full"),
    "income border of a month": ("income[0] > cost * 12", "income[0] > cost"),
}
missed = []
for name, (a, b) in MUT.items():
    assert not a or src.count(a) == 1, (name, src.count(a))
    m = types.ModuleType("m"); m.__file__ = "judge_s.py"
    exec(compile(src.replace(a, b) if a else src, "mutant", "exec"), m.__dict__)
    try: bad, _ = T.tests(m)
    except T.Failed as e: bad = [str(e)]
    except Exception as e: bad = [f"stopped: {type(e).__name__}: {str(e)[:60]}"]
    print(f"{name}: {len(bad)} failed", bad[:3], flush=True)
    if bool(bad) != bool(a): missed.append(name)
print("faults", len(MUT) - 1, "missed", missed); sys.exit(int(len(missed) > 0))
