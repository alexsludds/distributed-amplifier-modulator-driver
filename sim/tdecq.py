"""TDECQ of one PAM4 waveform after IEEE 802.3-2022 121.8.5, by direct minimization over taps, thresholds and sampling phase.
Common: 4th-order Bessel receiver at baud/2; two 0.04 UI wide histograms centred at 0.45 and 0.55 UI; the larger of the two SERs = 4.8e-4; Qt = 3.414; thresholds free by +-1% of OMA; OMA over the centre 2 UI of seven 3s / six 0s.
mode "2022": 5-tap T-spaced FFE, largest tap is 1, 2 or 3 and >= 0.8, OMA on the equalized signal (121.8.5.3, 121.8.5.4).
mode "dj"  : P802.3dj drafts for 106.25 GBd: 15-tap FFE + 1-tap DFE with the tap limits of Draft 2.1 Table 180-15 (pre-post limit as revised Sept 2026), OMA on the signal before the equalizer. "ffe15": the same without DFE.
OMA is relative to the modulator's full-on output. OMA - TDECQ = 6 Qt sigma, so it does not depend on where OMA is measured."""
import numpy as np
from scipy.special import erfc
from scipy.optimize import minimize
QT = 3.414; SER = 4.8e-4
def pattern(base): return np.concatenate([base[:60], [1.]*7, [-1.]*6, base[60:]])       # known runs: 3s at 60..66, 0s at 67..72
def rx(fr, baud):
    from tb_mzm import bessel4
    s = 2j*np.pi*fr; return np.prod([1/(1+s/(w*Q)+(s/w)**2) for w, Q in bessel4(baud/2)], 0)
_f = np.linspace(0, 6, 6001)
def _R(n=15):
    h = abs(rx(_f*1e9, 1e9))**2; r = np.array([(h*np.cos(2*np.pi*_f*i)).sum() for i in range(n)]); r /= r[0]; return r[abs(np.subtract.outer(range(n), range(n)))]
RN = _R()       # Ceq^2 = w RN w, equation 121-9
LO = np.r_[-.15, -.1, -.5, 1, -.6, -.2, [-.15]*4, [-.1]*5]; HI = np.r_[.1, .25, .1, 1, .2, .3, [.15]*4, [.1]*5]       # w(i)/w(0), i = -3..11
class Side:
    """everything that depends on the phase d; variables z = [w, B, th1, th2, th3, ln sigma_G]; B = peak-to-peak DFE feedback"""
    def __init__(s, smp, lv, k0, d, nf, npre, mode):
        s.nf, s.npre, s.mode, s.R = nf, npre, mode, RN[:nf, :nf]; tap = lambda x, k: np.array([np.roll(x, i-npre)[k] for i in range(nf)]).T
        s.ix = np.tile(np.round((lv[k0]+1)*1.5).astype(int), 3); s.fb = np.tile(np.roll(lv, 1)[k0]/2, 3); s.lk = np.tile(lv[k0]/2, 3)
        X = [np.concatenate([tap(smp(d+c+e), k0) for e in (-.02, 0, .02)]) for c in (-.05, .05)]; s.pav = np.mean([[x[s.ix == j, npre].mean() for j in range(4)] for x in X]); s.X = [x-s.pav for x in X]
        e = np.linspace(-1, 1, 33); r = [np.mean([tap(smp(d+c+q), np.array([k]))[0] for q in e], 0) for k, c in ((63, 0), (69, .5))]; s.g = r[0]-r[1]; s.x3, s.x0 = r[0][npre], r[1][npre]; s.unit = s.x3-s.x0; s.raw = 1.; s.g = s.g/s.unit; s.X = [x/s.unit for x in s.X]       # solve in units of the OMA before the equalizer
        a = [np.mean([x[s.ix == j].mean(0) for x in s.X], 0) for j in (3, 0)]; f = [np.mean(s.fb[s.ix == j]) for j in (3, 0)]; s.a, s.af = a[0]-a[1], f[0]-f[1]
    def ser(s, z):
        w, B, th, ls = z[:s.nf], z[s.nf], z[s.nf+1:s.nf+4], z[-1]; ce = np.sqrt(w@s.R@w); sg = np.exp(ls)*ce; out = []; G = []
        for X in s.X:
            y = X@w-B*s.fb; p = 0; dy = np.zeros(len(y)); dt = np.zeros(3); ds = 0
            for j in range(3):
                sn = np.where(s.ix > j, 1., -1.); u = sn*(y-th[j])/sg; use = (s.ix == j) | (s.ix == j+1) | (s.mode == "2022"); q = np.exp(-u*u/2)/np.sqrt(2*np.pi)*use; p += (.5*erfc(u/2**.5)*use).mean(); dy += -q*sn/sg; dt[j] = (q*sn/sg).mean(); ds += (q*u).mean()
            n = len(y); out.append(np.log(p/SER)); G.append(np.r_[dy@X/n+ds*(s.R@w)/ce**2, -(dy@s.fb)/n, dt, ds]/p)
        return np.array(out), np.array(G)
    def solve(s, dfe):
        nf, m, n = s.nf, s.npre, s.nf+5; e = np.eye(n); dj = s.mode != "2022"
        X = np.concatenate(s.X); B0 = .2*s.raw if dfe else 0; lk = np.r_[s.lk, s.lk]; t = lk*(s.raw-B0)+B0*np.r_[s.fb, s.fb]; o = np.ones((nf, 1))        # start: noise-loaded MMSE, with a typical feedback amplitude
        w = np.linalg.solve(np.block([[X.T@X/len(X)+(s.raw/6/QT*.7)**2*s.R, o], [o.T, np.zeros((1, 1))]]), np.r_[X.T@t/len(X), 1])[:nf]
        if not dj: w[m] = max(w[m], .82); w /= w.sum()
        nom = (lambda z: ((s.a@z[:nf]-z[nf]*s.af), np.r_[s.a, -s.af, 0, 0, 0, 0])) if dj else (lambda z: (s.g@z[:nf], np.r_[s.g, 0, 0, 0, 0, 0]))      # amplitude that sets the nominal thresholds
        a0 = nom(np.r_[w, B0, 0, 0, 0, 0])[0]; z = np.r_[w, B0, -a0/3, 0, a0/3, np.log(a0/6/QT*.6)]
        L = []      # linear inequality rows L z + l0 >= 0
        for j, c in enumerate((-1/3, 0, 1/3)):
            q = nom(z)[1]
            for sgn in (1, -1): L.append((sgn*(q*c-e[nf+1+j])+.01*q, 0))
        if dj:
            for i in range(nf):
                if i != m: L += [(HI[i]*e[m]-e[i], 0), (e[i]-LO[i]*e[m], 0)]
            L += [(e[m], -.9), (-e[m], 2.5)]
            if dfe:       # b = B/A, A = amplitude after the DFE
                q = nom(z)[1]; L += [(.3*q-e[nf], 0)]
        else:
            L += [(np.r_[s.g, np.zeros(5)], -.5), (e[m], -.8)]+[(e[m]-e[i], 0) for i in range(nf) if i != m]+[(e[m]+e[i], 0) for i in range(nf) if i != m]
        LA = np.array([l for l, _ in L]); Lb = np.array([b for _, b in L]); cons = [dict(type="ineq", fun=lambda z: LA@z+Lb, jac=lambda z: LA), dict(type="eq", fun=lambda z: z[:nf].sum()-1, jac=lambda z: np.r_[np.ones(nf), np.zeros(5)]), dict(type="ineq", fun=lambda z: -s.ser(z)[0], jac=lambda z: -s.ser(z)[1])]
        if dj:
            def pp(z): return z[m+1]/z[m]-z[m-1]/z[m]-(z[nf]/nom(z)[0])
            cons.append(dict(type="ineq", fun=lambda z: np.array([pp(z)+.4, .25-pp(z)])))
        # minimize ln(OMA) - ln(sigma); OMA depends on the taps only in mode 2022
        fun = (lambda z: -z[-1]) if dj else (lambda z: np.log(max(s.g@z[:nf], 1e-3))-z[-1]); jac = (lambda z: -e[-1]) if dj else (lambda z: np.r_[s.g/(s.g@z[:nf]), np.zeros(5)]-e[-1])
        r = minimize(fun, z, jac=jac, constraints=cons, bounds=[(-3, 3)]*nf+[(0, s.raw if dfe else 0)]+[(-s.raw, s.raw)]*3+[(z[-1]-1.5, z[-1]+1)], method="SLSQP", options=dict(maxiter=300, ftol=1e-7)); z = r.x
        bad = max(s.ser(z)[0].max(), -(LA@z+Lb).min()*10, abs(z[:nf].sum()-1)*10)
        if bad > .02 or not np.isfinite(z).all(): return None
        w = z[:nf]; oma = s.unit*(1 if dj else s.g@w); sg = np.exp(z[-1])*s.unit; T = 10*np.log10(oma/(6*QT*sg)); A = nom(z)[0]
        return dict(omt=10*np.log10(6*QT*sg), tdecq=T, oma=oma, oma_dB=10*np.log10(oma), er=10*np.log10(s.x3/s.x0), pave=s.pav, ceq_dB=5*np.log10(w@s.R@w), b=z[nf]/A, B=z[nf]*s.unit, w=w, npre=m)
def tdecq(smp, lv, k0, phases, mode="dj"):
    """smp(d): receiver-filtered power at (symbol + d UI) for every symbol; k0: usable symbols; phases: UI offsets to try (coarse), refined around the best"""
    nf = 5 if mode == "2022" else 15; pre = (0, 1, 2) if mode == "2022" else (3,); best = None
    def go(ds):
        nonlocal best
        for d in ds:
            for m in pre:
                r = Side(smp, lv, k0, d, nf, m, mode).solve(mode == "dj")
                if r and (best is None or r["tdecq"] < best["tdecq"]): best = dict(r, d=d)
    go(phases)
    if len(phases) > 1: h = phases[1]-phases[0]; go(best["d"]+np.array([-.5, .5])*h); go(best["d"]+np.array([-.25, .25])*h)
    return best
if __name__ == "__main__":
    rng = np.random.default_rng(0); lv = pattern(rng.integers(0, 4, 2000)*2/3-1); k = np.arange(14, len(lv)-20)
    for md in ("2022", "ffe15", "dj"):
        a = tdecq(lambda d: .5+.2*lv, lv, k, [0.], md); b = tdecq(lambda d: .5+.2*lv+.002*np.roll(lv, 1), lv, k, [0.], md); print(f"{md:6s} ideal samples: TDECQ {a['tdecq']:.3f} dB (expect about 0, below 0 only with DFE); 1% ISI: {b['tdecq']:.3f} dB, b {b['b']:.3f}")
