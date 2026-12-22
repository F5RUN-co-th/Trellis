"""วินิจฉัย FAIL ของ AL-1 จากผลเดิม w1 (300 โลก): การกระจายของ p ทั้งเส้น · ความซ้ำกันระหว่างแถว · ไม่คำนวณโลกใหม่"""
import glob, numpy as np
Z = [np.load(f) for f in sorted(glob.glob("../w1/*.npz"))]; P = np.concatenate([z["still"] for z in Z]); n = len(P); R = ["none", "up.1", "pos.08", "ret.08", "3x.042", "3x.08"]
print("โลก", n, "· สัดส่วน p <= q (se ที่ค่าจริง = q):")
for q in (.01, .025, .05, .1, .2, .3, .5, .8): print(f"  q {q:<5} se {(q * (1 - q) / n) ** .5:.3f} |", " ".join(f"{a} {b:.3f}" for a, b in zip(R, (P <= q).mean(0))))
print("p เฉลี่ย (ควร ~0.5 · se 0.017):", P.mean(0).round(3))
s = np.sort(P, 0); g = np.arange(1, n + 1)[:, None] / n; print("ระยะห่างสูงสุดเหนือเส้นตรง (เกณฑ์ 5% ด้านเดียว", round(1.224 / n ** .5, 3), "):", (g - s).max(0).round(3))
H = P <= .05; print("สหสัมพันธ์ของการพบ ระหว่างแถว:"); print(np.corrcoef(H.T).round(2)); print("จำนวนครั้งที่พบ:", H.sum(0), "· โลกที่พบอย่างน้อยหนึ่งแถว", H.any(1).sum())
r = np.random.default_rng(0); half = np.array([[int(z["seed"])] * len(z["still"]) for z in Z]).ravel(); print("พบต่อครึ่งชุด:", H[half < 2030].mean(0).round(3), H[half >= 2030].mean(0).round(3))
C = np.linalg.cholesky(np.corrcoef(__import__("numpy").log(P / (1 - P + 1e-3) + 1e-3).T)); from statistics import NormalDist; c = NormalDist().inv_cdf(.05); m = np.array([((r.normal(size=(n, 6)) @ C.T) <= c).mean(0).max() for _ in range(4000)]); print(f"ถ้าอัตราจริง 5% ทุกแถว โอกาสที่มีแถวใดเกิน 0.075 ใน 300 โลก = {(m > .05 + 2 * (.05 * .95 / n) ** .5).mean():.3f} (จำลอง normal ที่สหสัมพันธ์เท่าที่วัด)")
