"""MZM bias / length study for 106 GBd PAM4, transistor level, P802.3dj reference receiver (15-tap FFE + 1-tap DFE).
usage: mzbias.py "[({MZM params}, {driver params}, [taps or None], [phase offsets in deg]), ...]"
Offset > 0 biases the MZM below quadrature. OMA is relative to the modulator's full-on output at that length; LOSS dB/mm of phase shifter is then charged relative to the 2.5 mm reference."""
import sys; ARGS = sys.argv[1:]; sys.argv = ["x", "none"]
from omt import *
LOSS = 1.5; TAPS = [0, -.073, .913, -.014, 0]
def rcv(t, p):
    g = np.arange(0, len(LV)*T, T/32); p = np.interp(g+20e-12, t, p); n = len(g); fr = np.fft.rfftfreq(2*n, g[1]); y = np.fft.irfft(np.fft.rfft(np.r_[p, np.full(n, p[-1])]-p[0])*rx(fr, B), 2*n)[:n]+p[0]; s = np.arange(len(LV)); k0 = np.arange(20, len(LV)-26); smp = lambda d: np.interp((s+d)*T, g, y)
    d0 = max(np.arange(0, 16, 1/16), key=lambda d: (smp(d)[k0]*LV[k0]).mean()); return tdecq(smp, LV, k0, d0+np.arange(-.25, .26, .125))
def job(j):
    import warnings; warnings.filterwarnings("ignore"); m, k, c, off = j; c = norm(c or TAPS); M = {**MZ, **m}; r = tran(B, len(LV), 2, VTX, raw=shape(LV, c), txbw=BW(B), m=m, **k); o = []
    for a in off:
        q = rcv(r["t"], .5*(1+np.sin(r["dphi"]-np.radians(a)))); q = {x: float(q[x]) for x in ("omt", "oma_dB", "tdecq", "er", "b")}; q.update(m=m, k=k, taps=c.round(3).tolist(), off=a, net=q["omt"]+LOSS*(2.5-M["len"]), pave=float(.5*(1+np.sin(r["dphi"]-np.radians(a))).mean()), vj=[float(r["J"].min()), float(r["J"].max())]); o.append(q)
    return o
def show(q): return f"{q['m']} {q['k'] or ''} off {q['off']:4.0f} | TDECQ {q['tdecq']:.2f} ER {q['er']:.2f} OMA {q['oma_dB']:.2f} O-T {q['omt']:.2f} O-T incl. loss {q['net']:.2f} | Pave {q['pave']:.2f} vj {q['vj'][0]:.1f}..{q['vj'][1]:.1f} {q['taps']}"
def run_all(J, n=6):
    from multiprocessing import get_context
    with get_context("spawn").Pool(n) as p:
        out = []
        for o in p.imap(job, J): out += o; [print(show(q), flush=True) for q in o]
    return out
if __name__ == "__main__" and ARGS and ARGS[0] != "none": run_all(eval(ARGS[0]))
