"""Eye diagrams at the driver output (50 ohm per side to VTT) and at the reference-MZM optical output.
usage: eyes.py run <fmt> | mzm   (1.0 Vppd source without FFE; the README eyes come from tx.py)       fmt: nrz53 nrz106 pam53 pam106"""
import sys, glob
from tb_mzm import *
from concurrent.futures import ThreadPoolExecutor
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results"); DOC = RES+"/../docs"
FMT = dict(nrz53=(53.125e9, 2, 1.0, "53 GBd NRZ (53 Gb/s)"), nrz106=(106.25e9, 2, 1.0, "106 GBd NRZ (106 Gb/s)"), pam53=(53.125e9, 4, .95, "53 GBd PAM4 (106 Gb/s)"), pam106=(106.25e9, 4, .95, "106 GBd PAM4 (212 Gb/s)"))
CORN = dict(typ={}, slow=dict(corner="wcs", T=100, k_r=1.1, k_c=1.1, VTT=4.75, VCAS=2.4), fast=dict(corner="bcs", T=0, k_r=.9, k_c=.9, VTT=5.25, VCAS=2.6))
def drv50(baud, nsym, pam, vppd, **k):
    """same source and pattern as tb_mzm.tran, output into an ideal 50 ohm per side returned to VTT"""
    net, p = core(**k); T = 1/baud; A = vppd/2
    if pam == 2: lv = prbs(nsym)*2-1.
    else: a, b = prbs(nsym, 9), prbs(nsym, 11, 5); lv = (2*a+(a ^ b))*2/3-1.
    t, y = wave(lv, T, min(.4*T, 8e-12)); pw = lambda s: " ".join(f"{a+20e-12:.6g} {p['VBB']+s*A*b:.6g}" for a, b in zip(t, y))
    drv = "\n".join([f"Vsp sp 0 PWL(0 {p['VBB']+A*y[0]:.6g} {pw(1)})", f"Vsn sn 0 PWL(0 {p['VBB']-A*y[0]:.6g} {pw(-1)})", "Rsp sp ippad 50", "Rsn sn inpad 50", RL(p)])
    d = run(net+"\n"+drv, f"tran {min(T/30, .5e-12)} {nsym*T+20e-12}", ["v(oppad)", "v(onpad)"], post="linearize", timeout=580)
    return dict(t=d[:, 0], y=d[:, 1]-d[:, 2], T=T, lv=lv)
def ffe(t, y, T, lv, n=5):
    """T-spaced n-tap feed-forward equalizer, least-squares fit; returns equalized waveform (levels -1..1)"""
    k = np.arange(14, len(lv)-20); best = None
    for d in np.arange(0, 12, 1/16):
        X = np.array([np.interp((k+d-i+n//2)*T+20e-12, t, y) for i in range(n)]+[np.ones(len(k))]).T; w, *_ = np.linalg.lstsq(X, lv[k], rcond=None); e = ((X@w-lv[k])**2).mean()
        if best is None or e < best[0]: best = (e, w)
    w = best[1]; return sum(w[i]*np.interp(t-(i-n//2)*T, t, y) for i in range(n))+w[-1]
def meas(t, y, T, lv):
    """worst-eye height / ideal eye height at the best phase, worst-eye width (UI) there, height in signal units"""
    k = np.arange(14, len(lv)-20); L = np.unique(lv); N = len(L)-1; ph = np.arange(-3, 16, 1/32); H = []; S = []
    for d in ph:
        s = np.interp((k+d)*T+20e-12, t, y); g = [s[lv[k] == l] for l in L]; A = g[-1].mean()-g[0].mean(); S.append(g)
        H.append((min(b.min()-a.max() for a, b in zip(g[:-1], g[1:])), A) if A > 0 else (-9, 1))
    r = np.array([h/a*N for h, a in H]); i = int(r.argmax()); g = S[i]; W = []
    for j in range(N):      # widest opening over threshold, within +-1 UI of the best phase
        w = 0; q = [(g_[j].max(), g_[j+1].min()) for g_ in S[max(i-32, 0):i+33]]; lo, hi = min(a for a, _ in q), max(b for _, b in q)
        for th in np.linspace(lo, hi, 60):
            c = 0
            for a, b in q: c = c+1 if a < th < b else 0; w = max(w, c)
        W.append(min(w/32, 1.))
    return dict(height=r[i], height_abs=H[i][0], width=min(W), delay=ph[i]*T, hi=g[-1].mean(), lo=g[0].mean())
def one(n, c, dut):
    b, pam, v, _ = FMT[n]; ns = 170 if pam == 2 else (420 if c == "typ" else 280)
    if dut == "drv": r = drv50(b, ns, pam, v, **CORN[c]); x = {}
    else: q = tran(b, ns, pam, v, **CORN[c]); r = dict(t=q["t"], y=q["P"], T=q["T"], lv=q["lv"]); x = dict(vj_min=q["J"].min(), vj_max=q["J"].max())
    m = meas(**r); e = ffe(**r); me = meas(r["t"], e, r["T"], r["lv"]); k = r["t"] > 14*r["T"]
    m.update(x, pp=np.ptp(r["y"][k]), ER=10*np.log10(m["hi"]/max(m["lo"], 1e-4)) if dut == "mzm" else None, ffe_height=me["height"], ffe_width=me["width"])
    if c == "typ": np.savez(f"{RES}/eye_{dut}_{n}.npz", **r, eq=e, delay=m["delay"], delay_eq=me["delay"])
    return m
if __name__ == "__main__":
    if sys.argv[1] == "run":
        n = sys.argv[2]; J = [(c, d) for c in CORN for d in ("drv", "mzm")]
        with ThreadPoolExecutor(3) as ex: o = list(ex.map(lambda a: one(n, *a), J))
        json.dump({f"{d}_{c}": m for (c, d), m in zip(J, o)}, open(f"{RES}/eyes_{n}.json", "w"), indent=1, default=float)
        for (c, d), m in zip(J, o): print(n, d, c, {a: round(float(b), 3) for a, b in m.items() if b is not None and a != "delay"})
    if sys.argv[1] == "mzm":      # reference modulator alone, ideal 50 ohm source
        mz, M = mzm(P); n = M["nseg"]; v = [f"{q}(jp{i})" for i in range(n) for q in ("vr", "vi")]
        d = run(f"{lib('typ')}\nVtt vtt 0 5\nVs s 0 dc 5 ac 1\nVs2 s2 0 dc 5 ac 0\nRs s oppad 50\nRs2 s2 onpad 50\nVcm x 0 0\nIb1 oppad 0 44m\nIb2 onpad 0 44m\n"+mz, "ac lin 100 0.8e9 80e9", v+["vr(oppad)", "vi(oppad)"]); f = d[:, 0]; V = d[:, 1:1+2*n:2]+1j*d[:, 2:2+2*n:2]; z = (np.arange(n)+.5)*M["len"]/n
        eo = (V*np.exp(-2j*np.pi*f[:, None]*(M["len"]-z)*1e-3*M["ng"]/2.998e8)).mean(1); s11 = 2*(d[:, 2*n+1]+1j*d[:, 2*n+2])-1; print("EO bw", bw(f, eo), "GHz; S11 max to 40 GHz", (20*np.log10(abs(s11[f < 40e9]))).max())
