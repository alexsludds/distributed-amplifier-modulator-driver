"""results/*.npz -> results/summary.png (static) and results/summary.html (interactive)"""
import numpy as np, json, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = os.path.dirname(os.path.abspath(__file__))+"/../results/"; L = lambda n: np.load(R+n+".npz"); db = lambda x: 20*np.log10(abs(x)+1e-12)
s, e = L("sparam"), L("eo"); C = ["#257de0", "#f47230", "#00b894"]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "axes.edgecolor": "#999", "axes.titlesize": 10, "axes.titlelocation": "left"})
def fold(r, key, T2=2):
    t, T = r["t"], r["T"]; k = t > 14*T; ph = ((t-r["delay"]-20e-12+T) / T); n = np.floor(ph/T2); return [(ph[(n == i) & k]-i*T2, r[key][(n == i) & k]) for i in np.unique(n[k])][:-1]
fig, a = plt.subplots(2, 3, figsize=(13, 7)); a = a.ravel()
a[0].plot(s["f"]/1e9, db(s["s21"]), c=C[0], lw=2, label="S21"); a[0].plot(s["f"]/1e9, db(s["s11"]), c=C[1], lw=2, label="S11"); a[0].plot(s["f"]/1e9, db(s["s22"]), c=C[2], lw=2, label="S22"); a[0].set(title="Differential S-parameters (dB)", xlabel="GHz", ylim=(-40, 18)); a[0].legend(frameon=False)
a[1].plot(s["f2"]/1e9, s["mu_dm"], c=C[0], lw=2, label="differential"); a[1].plot(s["f2"]/1e9, s["mu_cm"], c=C[1], lw=2, label="common mode"); a[1].axhline(1, c="#555", lw=1, ls="--"); a[1].set(title="Stability factor µ (> 1 = unconditionally stable)", xlabel="GHz", ylim=(.8, 4)); a[1].legend(frameon=False)
a[2].plot(e["f"]/1e9, db(e["eo"]/e["eo"][0]), c=C[0], lw=2, label="driver + MZM, optical"); a[2].plot(e["f"]/1e9, db(e["v"]/e["v"][0]), c=C[1], lw=2, label="voltage at MZM pad"); a[2].axhline(-3, c="#555", lw=1, ls="--"); a[2].set(title="Electro-optic response (dB, normalized)", xlabel="GHz", ylim=(-10, 3), xlim=(0, 100)); a[2].legend(frameon=False)
for ax, n, t in ((a[3], "nrz64", "64 GBd NRZ, optical power (norm.)"), (a[4], "pam53", "53 GBd PAM4 (106 Gb/s), optical power (norm.)")):
    for x, y in fold(L(n), "P"): ax.plot(x, y, c=C[0], lw=.7, alpha=.35)
    ax.set(title=t, xlabel="symbol periods", xlim=(0, 2), ylim=(0, 1))
r = L("nrz64"); k = (r["t"] > 1e-9) & (r["t"] < 1.6e-9); a[5].fill_between(r["t"][k]*1e9, r["vj_min"][k], r["vj_max"][k], color=C[0], alpha=.35, lw=0); a[5].plot(r["t"][k]*1e9, r["vj_min"][k], c=C[0], lw=1.5); a[5].axhline(0, c="#c33", lw=1.5); a[5].text(1.01, .12, "forward bias below 0 V", color="#555"); a[5].set(title="MZM junction reverse bias, both arms, all positions (V)", xlabel="ns", ylim=(-.5, 5.5))
fig.tight_layout(); fig.savefig(R+"summary.png", dpi=130)
rd = lambda x, n=3: [round(float(v), n) for v in x]; g = s["f"] <= 100e9
eyes = {n: [[rd(x[::2]), rd(y[::2])] for x, y in fold(L(n), "P")] for n in ("nrz64", "pam53")}
D = dict(sp=dict(x=rd(s["f"][g]/1e9, 1), y=[rd(db(s["s21"])[g], 2), rd(np.interp(s["f"][g], e["f"], db(e["eo"]/e["eo"][0])), 2)]), vj=dict(x=rd(r["t"][k]*1e9), y=[rd(r["vj_min"][k], 2), rd(r["vj_max"][k], 2)]), eyes=eyes)
open(R+"summary.html", "w").write(open(os.path.dirname(os.path.abspath(__file__))+"/summary_tpl.html").read().replace("/*DATA*/", json.dumps(D, separators=(",", ":"))))
