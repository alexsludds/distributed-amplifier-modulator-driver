"""Transistor-level OMA - TDECQ of the optical 106 GBd PAM4 signal.
usage: omt.py scan "[[taps], ...]" | corners  (taps_omt_pam106.json -> results/omt_pam106.json and eye waveforms)"""
import sys; A = sys.argv[1:]; sys.argv = ["x", "none"]
from tx import *
from tdecq import tdecq, pattern, rx
B = 106.25e9; T = 1/B; LV = pattern(symbols(4, 420)); KEEP = ("omt", "tdecq", "oma_dB", "ceq_dB")
def q(c, **k):
    r = drive(B, shape(LV, c), "mzm", **k); g = np.arange(0, len(LV)*T, T/32); p = np.interp(g+20e-12, r["t"], r["y"]); n = len(g); pad = np.r_[p, np.full(n, p[-1])]      # zero-padded linear filtering
    fr = np.fft.rfftfreq(2*n, g[1]); y = np.fft.irfft(np.fft.rfft(pad-p[0])*rx(fr, B), 2*n)[:n]+p[0]; s = np.arange(len(LV)); k0 = np.arange(20, len(LV)-26); smp = lambda d: np.interp((s+d)*T, g, y)
    d0 = max(np.arange(0, 16, 1/16), key=lambda d: (smp(d)[k0]*LV[k0]).mean()); ph = d0+np.arange(-.375, .376, .125); m = tdecq(smp, LV, k0, ph); m["c121"] = {a: v for a, v in tdecq(smp, LV, k0, ph, "2022").items() if a in KEEP}; m["ffe15"] = {a: v for a, v in tdecq(smp, LV, k0, ph, "ffe15").items() if a in KEEP}
    e = sum(m["w"][i]*np.interp(g-(i-3)*T, g, y) for i in range(15))-m["B"]/2*LV[np.clip(np.round(g/T-m["d"]).astype(int)-1, 0, len(LV)-1)]       # after FFE and DFE; feedback switches 0.5 UI from the sampling point
    return m, dict(t=r["t"], y=r["y"], T=T, lv=LV, g=g, rx=y, eq=e, d=m["d"]), r["J"]
f = lambda m: f"C121 {m['c121']['tdecq']:.2f} FFE15 {m['ffe15']['tdecq']:.2f} b {m['b']:.2f} Ceq {m['ceq_dB']:.2f} | OMA-TDECQ {m['omt']:.2f} OMA {m['oma_dB']:.2f} TDECQ {m['tdecq']:.2f} ER {m['er']:.2f}"
if __name__ == "__main__" and A and A[0] == "scan":
    C = [norm(c) for c in eval(A[1])]
    with ThreadPoolExecutor(5) as ex: [print(f(m), c.round(3), flush=True) for c, (m, _, _) in zip(C, ex.map(q, C))]
if __name__ == "__main__" and A and A[0] == "refine":       # local search on the transistor-level link, starting from the scan's best taps
    rng = np.random.default_rng(int(A[2]) if len(A) > 2 else 0); c = norm(eval(A[1])); b = None
    with ThreadPoolExecutor(5) as ex:
        for g, sg in enumerate((.02, .012)):
            C = ([c] if b is None else [])+[norm(c+sg*rng.standard_normal(NT)*(1, 1, 0, 1, 1)) for _ in range(9+(b is not None))]; M = [m for m, _, _ in ex.map(q, C)]; i = int(np.argmax([m["omt"] for m in M]))
            if b is None or M[i]["omt"] > b["omt"]: b, c = M[i], C[i]
            print(g, f(b), c.round(3), "spread of round", np.round(sorted(m["omt"] for m in M), 2), flush=True)
    c = np.round(c, 3); c[PRE] = 1-abs(np.delete(c, PRE)).sum(); json.dump(dict(taps=c.tolist(), omt=b["omt"]), open(f"{RES}/taps_omt_pam106.json", "w"), indent=1)
if __name__ == "__main__" and A and A[0] == "corners":
    c = json.load(open(f"{RES}/taps_omt_pam106.json"))["taps"]; J = dict(typ={}, slow=CORN["slow"], fast=CORN["fast"], lobw=dict(bwtx=.8*BW(B)), old=None); old = json.load(open(f"{RES}/taps_mzm_pam106.json"))["taps"]
    with ThreadPoolExecutor(5) as ex: R = dict(zip(J, ex.map(lambda n: q(old) if n == "old" else q(c, **J[n]), J)))
    np.savez(f"{RES}/omt_pam106.npz", **R["typ"][1]); json.dump(dict(taps=c, **{n: {**{a: v for a, v in m.items() if a not in ("w", "d", "npre")}, "vj_min": j.min(), "vj_max": j.max()} for n, (m, _, j) in R.items()}), open(f"{RES}/omt_pam106.json", "w"), indent=1, default=float)
    for n, (m, _, j) in R.items(): print(f"{n:5s}", f(m), "junction %.2f..%.2f V" % (j.min(), j.max()))
