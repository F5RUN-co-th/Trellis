# power of a posrange rule on DE-1 events. The real relation is destroyed (long/short swapped at random per day); a known corr is injected.
import sys
import numpy as np
sys.path.insert(0, "/home/dev-ai/trellis-test/probe_de1/repo_e6af5d1/Scripts")
import de1_hourly_direction as H
F = ["/home/dev-ai/trellis-test/probe_de1/step0_e6af5d1/s%d.npz" % i for i in range(3)]
D, X, E, Y = H.prepare(F); P = D["P"] / D["R"][:, None, None]; z = X[..., H.NAMES.index("posrange")]; k = len(H.OPEN); P = P[:, k:]; y0 = P[..., 0] - P[..., 1]; g = np.random.default_rng(20261223); R = 2000
print("days", len(P), "R mean $", round(float(D["R"].mean()), 2))
for name, a, b in (("12-16", 12, 16), ("06-21", 6, 21)):
    q = slice(a - 6, b - 5); p = P[:, q]; x = z[:, q]; ok = np.isfinite(p).all(2) & (x != 0); y = np.where(ok, y0[:, q], 0); sd = np.sqrt((y[ok] ** 2).mean()); sx = np.sqrt((x[ok] ** 2).mean())
    for rule, cut in (("all", 0.0), ("10%", 1.645)):
        sel = ok & (np.abs(x) >= cut); s = np.sign(x); n = sel.sum(); cost = np.where(sel, np.nan_to_num(p.mean(2)), 0).sum(1); half = np.where(sel, s * y / 2, 0).sum(1); gain = np.where(sel, np.abs(x), 0).sum(1) / sx * sd / 2; w = sel.sum(1); act = w > 0
        out = []
        for rho in (0, .02, .03, .042, .059, .08):
            f = g.integers(0, 2, (R, len(p))) * 2. - 1; d = (cost + f * half + rho * gain)[:, act]; t = d.mean(1) / (d.std(1, ddof=1) / np.sqrt(act.sum())); out.append(f"{rho}: net {(cost.sum()+rho*gain.sum())/n:+.4f}R power {(t > 1.645).mean():.2f}")
        print(name, rule, f"trades {n} days {act.sum()} share {n/ok.sum():.3f} |", " · ".join(out))
