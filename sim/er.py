"""106 GBd PAM4 study: transmit taps (and driver / MZM / bias variants) for the best OMA - TDECQ, fast model.
usage: er.py "[(name, {driver params}, {MZM params}, bias offset deg), ...]" """
import sys; A = sys.argv[1:]; sys.argv = ["x", "none"]
from tx import *
def static(vmax=1.2, n=16, **k):
    """light dc transfer curve (half sweep, odd symmetry)"""
    net, p = core(**k); d = run(net+f"\nVd d 0 0\nEsp sp 0 VALUE='{p['VBB']}+v(d)/2'\nEsn sn 0 VALUE='{p['VBB']}-v(d)/2'\nRsp sp ippad 50\nRsn sn inpad 50\n"+RL(p), f"dc Vd 0 {vmax*2} {2*vmax/n}", ["v(ippad)-v(inpad)", "v(oppad)", "v(onpad)"])
    from scipy.interpolate import CubicSpline
    x, y = d[:, 1], d[:, 2]-d[:, 3]; X = np.r_[-x[:0:-1], x]; Y = np.r_[-y[:0:-1], y]; g = np.linspace(X[0], X[-1], 241); return dict(vid=g, vod=CubicSpline(X, Y)(g), Vout_q=d[0, 2], sat_vppd=2*y.max())
from tdecq import tdecq, pattern, rx
from scipy.optimize import differential_evolution
B = 106.25e9; LV = pattern(symbols(4, 420))
def model(k, m={}, mm=16):
    M = {**MZ, **m}; n = len(LV); f, eo, _, _ = ac(160e9, 160, m=m, **k); st = static(**k); ph = phase_law(M); T = 1/B; tr = .4*T; fr = np.fft.rfftfreq(n*mm, T/mm); a = np.unwrap(np.angle(eo))
    H = np.interp(fr, f, abs(eo), left=abs(eo[0]), right=0)*np.exp(1j*np.where(fr < f[0], a[0]*fr/f[0], np.interp(fr, f, a)))*band(fr, BW(B))*np.sinc(fr*tr); Hr = rx(fr, B)
    W = np.array([np.fft.irfft(np.fft.rfft(np.repeat(np.roll(LV, i-PRE), mm))*H, n*mm)*VTX/2 for i in range(NT)])/abs(eo[0]); q = np.arange(n); vq = st["Vout_q"]; k0 = np.arange(n)
    z = np.fft.irfft(np.fft.rfft(W[PRE])*Hr, n*mm); d0 = int(np.argmax([(z[(q*mm+d) % (n*mm)]*LV).mean() for d in range(16*mm)]))/mm; ph0 = ph(vq); tt = np.arange(n*mm+1)
    def ev(c, off=0., phases=None):
        v = np.interp(np.array(c)@W, st["vid"], st["vod"]); p = .5*(1+np.sin((ph(vq+v/2)-ph(vq-v/2))*M["len"]-np.radians(off))); y = np.fft.irfft(np.fft.rfft(p)*Hr, n*mm); yy = np.r_[y, y[0]]
        r = tdecq(lambda d: np.interp(((q+d)*mm) % (n*mm), tt, yy), LV, k0, d0+np.arange(-.375, .376, .125) if phases is None else phases)
        if r: r["pad"] = np.ptp(v)
        return r
    return ev, st
def best(ev, off=0., er=0., seed=1, pop=7, it=18):
    def cost(x): r = ev(norm([*x[:2], 1, *x[2:]]), off); return 50. if r is None else -r["omt"]+3*max(0, er-r["er"])
    r = differential_evolution(cost, [(-.15, .15), (-.45, .1), (-.35, .3), (-.15, .15)], seed=seed, popsize=pop, maxiter=it, polish=False); c = norm([*r.x[:2], 1, *r.x[2:]]); return c, ev(c, off)
def show(c, r): return f"OMA-TDECQ {r['omt']:.2f} (OMA {r['oma_dB']:.2f}, TDECQ {r['tdecq']:.2f}) ER {r['er']:.2f} Ceq {r['ceq_dB']:.1f} pad {r['pad']:.1f}V taps {c.round(3)}"
def one(j):
    name, k, m, off = j; ev, st = model(k, m); f, _, s21, s22, _ = sparam(110e9, 55, **k); g = 20*np.log10(abs(s21)); print(f"{name:18s} gain {g[0]:.1f} pk {g.max()-g[0]:+.1f} bw {min(bw(f, s21), 110):.0f} S22 {20*np.log10(abs(s22[f < 50e9]).max()):.0f} sat {st['sat_vppd']:.2f} |", show(*best(ev, off)), flush=True)
if __name__ == "__main__":
    J = eval(A[0])
    if J[0][0] == "now":
        ev, _ = model({}); [print("%-18s" % n, show(np.array(c), ev(c))) for n, c in (("old optical taps", [.038, -.179, .681, -.084, .018]), ("no FFE", [0, 0, 1, 0, 0]))]
    from multiprocessing import get_context
    with get_context("spawn").Pool(4) as p: p.map(one, J, chunksize=1)
