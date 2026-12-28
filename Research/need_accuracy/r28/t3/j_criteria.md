# t3 J power study - criteria, written 28 Dec 2026 before any run of j_sim.py / j_fit.py
Synthetic prices only. Gold is NOT looked at; whether to look is the coordinator's decision.
Rule studied: follow the sign of the last 60 min move, hold 15 min, on what MA-1 actually saves: the union of its window-60 hold-15 trades of states A B C F
(all groups). MA-1 never saved the plain "every decision" rule, so an "all" version (would need prices) is computed only for comparison.
Effect J: outcome += r * state(day) * z(60 min move) * unit, r = correlation of z*state with outcome / (24 h volatility * sqrt 15). State flips each day with chance ln2/H.
2,313 days per world. Worlds 1 2 3 of resp2.py; world 4 (much stronger day-to-day volatility regimes) for false alarms only.
STATISTIC (fixed): x_d = day sum of profit / sqrt(day sum of squared profit). Residual after year dummies + log day volatility + its square.
 T_H = sum over lags 1..250 of rho_H^lag * autocovariance(lag), rho_H = 1 - 2 ln2/H, H = 2 5 10 20 40 60, centred and scaled by world-1 no-signal draws. S = max over H. Detected = S above the 95% point of
 world-1 no-signal draws from seeds not used for testing. On gold the critical value would come from permuting days inside each year; the agreement of the two is checked.
 "plain" = the same with year dummies only.
SECOND STATISTIC (fixed): V = mean over the eight 20% cells (A B C F, high and low, window 60, hold 15) of N * se^2, se rebuilt from the 3-decimal interval as printed. 1 when days are unlinked; rises when a day's trades
 share a slope. Needs only printed output. Critical value = 95% point of world-1 no-signal draws.
SIZE: r_hat = sqrt(max(0, T-kernel estimate of the shared day effect at the H with the largest T)) / unit response of world 1.
CRITERIA
 (a) usable: false alarm <= 7.5% with no signal in worlds 1-4 and under a constant slope of -0.02, -0.05, -0.09.
 (b) "nothing seen" rules out r >= 0.09 at half life H only if detection at r = 0.09 is >= 97.5% in each of worlds 1 2 3.
 (c) size is readable at 0.09 if P(r_hat >= 0.09) <= 10% at r = 0.07 and >= 90% at r = 0.12, each world, for that H.
 (d) any other cause with false alarm > 10% is named as something the statistic cannot tell from J.
 WORTH LOOKING = (a), and (b) for at least H = 5 to 40. (c) and (d) limit what a positive could mean.
Seen beforehand: I have seen the printed gold cells, and dividing one cell's interval by 1/sqrt(N) in my head gave about 1.0. I do not compute V on gold here.
