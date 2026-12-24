"""Band-limited SerDes (4th-order Bessel) with transmit FFE (2 pre, main, 2 post; sum|c| = 1, 0.9 Vppd peak) optimized for the cleanest driver output eye.
usage: tx.py opt <fmt> [mzm] | eval <fmt> | plot
score = worst-eye height / ideal height (optical taps: absolute worst-eye height in units of full-on power), minimum over +-0.1 UI around the sampling instant (rewards width as well as height)"""
import sys, eyes, tb_mzm
from eyes import *
from scipy.optimize import linprog
BW = lambda baud: 30e9 if baud < 80e9 else 55e9      # SerDes + package -3 dB bandwidth
VTX = 0.9; NT = 5; PRE = 2
def band(f, fbw): s = 2j*np.pi*f; return np.prod([1/(1+s/(w*Q)+(s/w)**2) for w, Q in bessel4(fbw)], 0)
def symbols(pam, n):
    if pam == 2: return prbs(n)*2-1.
    a, b = prbs(n, 9), prbs(n, 11, 5); return (2*a+(a ^ b))*2/3-1.
def shape(lv, c): return np.convolve(lv, c)[PRE:PRE+len(lv)]          # c[0] = pre2 ... c[2] = main ... c[4] = post2
def norm(c): c = np.array(c, float); return c/abs(c).sum()
def drive(baud, y, dut="drv", bwtx=None, **k):
    """driver (50 ohm) or driver + MZM transient for symbol-rate SerDes levels y (-1..1)"""
    if dut == "mzm": q = tran(baud, len(y), 2, VTX, raw=y, txbw=bwtx or BW(baud), **k); return dict(t=q["t"], y=q["P"], T=q["T"], J=q["J"])
    net, p = core(**k); T = 1/baud; drv = txsrc(*wave(y, T, min(.4*T, 8e-12)), VTX/2, bwtx or BW(baud))+"\n"+RL(p)
    d = run(net+"\n"+drv, f"tran {min(T/30, .5e-12)} {len(y)*T+20e-12}", ["v(oppad)", "v(onpad)"], post="linearize", timeout=580); return dict(t=d[:, 0], y=d[:, 1]-d[:, 2], T=T)
def score(t, y, T, lv, absolute=False):
    k = np.arange(14, len(lv)-20); L = np.unique(lv); ph = np.arange(-1, 14, 1/20); r = []; m = [lv[k] == l for l in L]
    for d in ph:
        s = np.interp((k+d)*T+20e-12, t, y); g = [s[q] for q in m]; A = g[-1].mean()-g[0].mean(); r.append(min(b.min()-a.max() for a, b in zip(g[:-1], g[1:]))/(1 if absolute else A)*(len(L)-1) if A > 0 else -9)
    r = np.array(r); return max(min(r[i-2:i+3]) for i in range(2, len(r)-2))
def linear_taps(baud):
    f, _, s21, _, _ = sparam(200e9, 400); T = 1/baud; tr = min(.4*T, 8e-12); P = T*np.sinc(f*T)*np.sinc(f*tr)*band(f, BW(baud)); K = np.arange(-4, 40); best = None
    p = lambda t: 2*(f[1]-f[0])*np.real(np.exp(2j*np.pi*np.outer(t, f))@(P*s21))+f[0]*T*abs(s21[0])
    for d in np.arange(0, 6, 1/16):
        H = [np.array([p((d+e+K-i+PRE)*T) for i in range(NT)]).T for e in (-.1, 0, .1)]; k0 = 4; n = len(K)       # H[e][k, tap]
        # min z : |isi_k| <= u, sum u <= z, for each timing offset; main cursor at the centre = 1
        nv = NT+3*n+1; A = []; b = []
        for e, h in enumerate(H):
            for k in range(n):
                g = h[k]-(H[1][k0] if k == k0 else 0)
                for s in (1, -1): q = np.zeros(nv); q[:NT] = s*g; q[NT+e*n+k] = -1; A.append(q); b.append(0)
            q = np.zeros(nv); q[NT+e*n:NT+(e+1)*n] = 1; q[-1] = -1; A.append(q); b.append(0)
        Ae = np.zeros((1, nv)); Ae[0, :NT] = H[1][k0]; co = np.zeros(nv); co[-1] = 1
        r = linprog(co, A_ub=A, b_ub=b, A_eq=Ae, b_eq=[1], bounds=[(None, None)]*NT+[(0, None)]*(nv-NT))
        if r.status == 0 and r.x[2] > 0 and abs(r.x[2]) == abs(r.x[:NT]).max() and (best is None or r.fun < best[0]): best = (r.fun, r.x[:NT], d)
    return norm(best[1]), best[0]
def surrogate(b, lv):
    """fast eye score: linear pattern response of SerDes + driver (AC analysis) followed by the driver's dc transfer curve"""
    f, _, s21, _, _ = sparam(200e9, 400); T = 1/b; tr = min(.4*T, 8e-12); n = len(lv); m = 20; fr = np.fft.rfftfreq(n*m, T/m); g0 = abs(s21[0]); st = np.load(RES+"/static.npz")
    H = np.interp(fr, f, np.unwrap(np.angle(s21))); H = np.interp(fr, f, abs(s21), left=g0, right=0)*np.exp(1j*np.where(fr < f[0], H[np.searchsorted(fr, f[0])]*fr/f[0], H))*band(fr, BW(b))*np.sinc(fr*tr)
    hold = lambda l: np.fft.irfft(np.fft.rfft(np.repeat(l, m))*H, n*m)*VTX/2      # periodic pattern
    W = np.array([hold(np.roll(lv, i-PRE)) for i in range(NT)]); L = np.unique(lv); k = np.arange(8, n-12); M = [lv[k] == l for l in L]; ph = np.arange(0, 7*m)
    def sc(c):
        y = np.interp(norm(c)@W/g0, st["vid"], st["vod"]); s = y[(k[None]*m+ph[:, None])]; lo = [s[:, q].min(1) for q in M]; hi = [s[:, q].max(1) for q in M]; A = s[:, M[-1]].mean(1)-s[:, M[0]].mean(1)
        r = np.where(A > .5, np.min([a-b for a, b in zip(lo[1:], hi[:-1])], 0)/np.where(A > .5, A, 1)*(len(L)-1), -9); return max(min(r[i-2:i+3]) for i in range(2, len(r)-2))
    return sc
def surrogate_opt(b, lv, **k):
    """fast optical eye score: linear driver + MZM response (AC), junction phase law slope and raised-sine transfer of the MZM; score = absolute worst-eye opening (fraction of full-on power), so it rewards extinction ratio as well as a clean eye"""
    f, eo, _, _ = ac(160e9, 320, **k); p = {**P, **k}; T = 1/b; tr = min(.4*T, 8e-12); n = len(lv); m = 20; fr = np.fft.rfftfreq(n*m, T/m)
    a = np.unwrap(np.angle(eo)); H = np.interp(fr, f, abs(eo), left=abs(eo[0]), right=0)*np.exp(1j*np.where(fr < f[0], a[0]*fr/f[0], np.interp(fr, f, a)))*band(fr, BW(b))*np.sinc(fr*tr)
    from final import static
    ph = phase_law(MZ); st = static(**k); W = np.array([np.fft.irfft(np.fft.rfft(np.repeat(np.roll(lv, i-PRE), m))*H, n*m)*VTX/2 for i in range(NT)])/abs(eo[0]); L = np.unique(lv); q = np.arange(8, n-12); M = [lv[q] == l for l in L]; D = np.arange(0, 14*m)
    def sc(c, full=False):
        v = np.interp(norm(c)@W, st["vid"], st["vod"]); vq = st["Vout_q"]; dp = (ph(vq+v/2)-ph(vq-v/2))*MZ["len"]; y = .5*(1+np.sin(dp-np.radians(MZ["off"]))); s = y[(q[None]*m+D[:, None]) % len(y)]; lo = [s[:, u].min(1) for u in M]; hi = [s[:, u].max(1) for u in M]; A = s[:, M[-1]].mean(1)-s[:, M[0]].mean(1)
        e = np.min([x-z for x, z in zip(lo[1:], hi[:-1])], 0)*(len(L)-1); r = np.where(A > .05, e, -9); w = [min(r[i-2:i+3]) for i in range(2, len(r)-2)]; i = int(np.argmax(w))+2
        return (max(w), r[i], e[i], 10*np.log10(s[i, M[-1]].mean()/s[i, M[0]].mean())) if full else max(w)
    return sc
def optimize(n, dut="drv"):
    """dut drv: taps for the cleanest driver output eye (taps_<fmt>.json); dut mzm: taps for the cleanest optical eye (taps_mzm_<fmt>.json)"""
    from scipy.optimize import differential_evolution
    out = f"{RES}/taps_{'mzm_' if dut == 'mzm' else ''}{n}.json"
    b, pam, _, _ = FMT[n]; lv = symbols(pam, 170 if pam == 2 else 420); ev = lambda c: score(**{k: v for k, v in drive(b, shape(lv, c), dut).items() if k in "tyT"}, lv=lv, absolute=dut == "mzm"); rng = np.random.default_rng(1); sc = (surrogate_opt if dut == "mzm" else surrogate)(b, lv); C = []
    for sd in range(3):       # global search on the fast model, three independent seeds
        r = differential_evolution(lambda x: -sc([x[0], x[1], 1, x[2], x[3]]), [(-.3, .3), (-.5, .5), (-.5, .5), (-.3, .3)], seed=sd, popsize=12, maxiter=45, tol=1e-5, polish=False); C.append(norm([r.x[0], r.x[1], 1, r.x[2], r.x[3]])); print(n, dut, "fast model %.3f" % -r.fun, C[-1].round(3), flush=True)
    old = norm(json.load(open(out))["taps"]) if os.path.exists(out) else C[0]
    with ThreadPoolExecutor(int(os.environ.get("NW", "3"))) as ex:
        pop = [old]+C; s = list(ex.map(ev, pop)); i = int(np.argmax(s)); c, best = pop[i], s[i]; sg = .015; print(n, dut, "circuit: old %.3f global" % s[0], np.round(s[1:], 3), flush=True)
        for g in range(4):    # local refinement on the transistor-level deck
            q = [norm(c+sg*rng.standard_normal(NT)*(1, 1, 0, 1, 1)) for _ in range(6)]; r = list(ex.map(ev, q)); j = int(np.argmax(r))
            if r[j] > best: c, best = q[j], r[j]
            else: sg *= .6
    c = np.round(c, 3); c[PRE] = 1-abs(np.delete(c, PRE)).sum(); print(n, dut, "refined %.3f" % best, c.round(3), flush=True); json.dump(dict(taps=c.tolist(), score=best), open(out, "w"), indent=1)
if __name__ == "__main__" and sys.argv[1] == "opt": optimize(*sys.argv[2:4])
def evaluate(n):
    """driver eyes use the driver-tuned taps, optical eyes the optical-tuned taps; both stay fixed over corners"""
    b, pam, _, _ = FMT[n]; W = dict(drv=json.load(open(f"{RES}/taps_{n}.json"))["taps"], mzm=json.load(open(f"{RES}/taps_mzm_{n}.json"))["taps"]); J = [(d, k) for d in ("drv", "mzm") for k in ("typ", "slow", "fast", "lobw")]+[("drv", "none")]
    def one(j):
        d, k = j; lv = symbols(pam, 170 if pam == 2 else (280 if k in ("slow", "fast") else 420)); y = shape(lv, [0, 0, 1, 0, 0] if k == "none" else W[d]); r = drive(b, y, d, **(dict(bwtx=.8*BW(b)) if k == "lobw" else CORN.get(k, {}))); q = dict(t=r["t"], y=r["y"], T=r["T"], lv=lv); m = meas(**q); m["pp"] = np.ptp(r["y"][r["t"] > 14*r["T"]])
        if d == "mzm": m.update(vj_min=r["J"].min(), vj_max=r["J"].max(), ER=10*np.log10(m["hi"]/m["lo"]))
        if k in ("typ", "none"): np.savez(f"{RES}/tx_{d}_{n}_{'none' if k == 'none' else 'ffe'}.npz", **q, delay=m["delay"])
        return m
    with ThreadPoolExecutor(3) as ex: o = list(ex.map(one, J))
    R = {f"{d}_{k}": m for (d, k), m in zip(J, o)}; json.dump(dict(taps=W["drv"], taps_mzm=W["mzm"], **R), open(f"{RES}/tx_{n}.json", "w"), indent=1, default=float)
    for k, m in R.items(): print(f"{n:7s} {k:9s} h {m['height']:.2f} abs {m['height_abs']:.3f} w {m['width']:.2f} pp {m['pp']:.2f}", *(f"{q} {m[q]:.2f}" for q in ("ER", "vj_min", "vj_max") if q in m))
def plot():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; plt.rcParams.update({"font.size": 10, "axes.titlelocation": "left", "axes.titlesize": 11, "axes.spines.top": False, "axes.spines.right": False})
    R = {n: json.load(open(f"{RES}/tx_{n}.json")) for n in FMT}
    def fold(a, t, y, T, d, ns, c="#257de0"):
        u = (t-20e-12-d)/T
        for k in range(15, ns-21): q = (u >= k-1.03) & (u <= k+1.03); a.plot(u[q]-k, y[q], c=c, lw=.7, alpha=.2 if ns > 200 else .35)
        a.set(xlim=(-1, 1), xticks=(-1, -.5, 0, .5, 1), xlabel=f"unit intervals (1 UI = {T*1e12:.1f} ps)"); a.grid(color="#e8e8e8"); a.set_axisbelow(True)
    f, a = plt.subplots(4, 2, figsize=(13, 14.5), width_ratios=(2.1, 1))
    for (p, q), (n, (b, pam, _, name)) in zip(a, FMT.items()):
        T = 1/b; lv = symbols(pam, 420 if pam == 4 else 170); c = R[n]["taps"]; tr = min(.4*T, 8e-12); g = np.arange(0, len(lv)*T, T/64); fr = np.fft.rfftfreq(len(g), g[1])
        def w(y): v = np.interp(g, *wave(y, T, tr)); return VTX/2*1e3*np.fft.irfft(np.fft.rfft(v)*band(fr, BW(b)), len(g))      # periodic; only the interior is shown
        k = (g > 20*T) & (g < 52*T); x = g/T-20
        p.plot(x[k], w(lv)[k], c="#f47230", lw=1.2, label="no FFE"); p.plot(x[k], w(shape(lv, c))[k], c="#257de0", lw=1.8, label="with FFE")
        p.set(title=f"{name}    taps: "+", ".join(f"{v:+.3f}" for v in c), ylabel="differential output (mV)", ylim=(-500, 500), xlim=(0, 32), xlabel="symbols"); [p.axhline(s*450, c="#999", lw=1, ls="--") for s in (1, -1)]; p.grid(color="#eee")
        v = w(shape(lv, c)); me = meas(g+20e-12, v, T, lv); fold(q, g+20e-12, v, T, me["delay"], len(lv)); q.set(title=f"SerDes output eye, with FFE, {BW(b)/1e9:.0f} GHz", ylim=(-500, 500))
    a[0, 0].legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(.8, 1.17)); f.tight_layout(); f.savefig(f"{DOC}/serdes_output.png", dpi=110); plt.close(f)
    ttl = lambda m: "worst eye: "+(f"{100*m['height']:.0f}% of ideal height, {m['width']:.2f} UI wide" if m["height"] > 0 else "closed")
    def eye(ax, n, dut, s, lab, yl, lim): r = np.load(f"{RES}/tx_{dut}_{n}_{s}.npz"); fold(ax, r["t"], r["y"], float(r["T"]), float(r["delay"]), len(r["lv"])); ax.set(title=f"{FMT[n][3]}{lab}\n"+ttl(R[n][f"{dut}_{'none' if s == 'none' else 'typ'}"]), ylabel=yl, ylim=lim)
    f, a = plt.subplots(4, 2, figsize=(11, 14.5)); [eye(ax, n, "drv", s, lab, "differential output (V)", (-2.4, 2.4)) for row, n in zip(a, FMT) for ax, s, lab in zip(row, ("none", "ffe"), (", no FFE", ", with FFE"))]
    f.tight_layout(); f.savefig(f"{DOC}/eyes_driver.png", dpi=105); plt.close(f)
    f, a = plt.subplots(2, 2, figsize=(11, 7.6)); [eye(ax, n, "mzm", "ffe", "", "optical power / max", (0, 1)) for ax, n in zip(a.flat, ("nrz53", "nrz106", "pam53"))]
    r = np.load(RES+"/omt_pam106.npz"); m = json.load(open(RES+"/omt_pam106.json"))["typ"]; ax = a.flat[3]; fold(ax, r["g"]+20e-12, r["eq"], float(r["T"]), float(r["d"]*r["T"]), len(r["lv"]))      # 106 GBd PAM4: judged after the TDECQ reference receiver
    ax.set(title=f"{FMT['pam106'][3]}, after FFE + DFE, no noise\nER {m['er']:.1f} dB, TDECQ {m['tdecq']:.1f} dB", ylabel="optical power / max", ylim=(0, 1))
    f.tight_layout(); f.savefig(f"{DOC}/eyes_modulator.png", dpi=120)
if __name__ == "__main__" and sys.argv[1] == "eval": evaluate(sys.argv[2])
if __name__ == "__main__" and sys.argv[1] == "plot": plot()
