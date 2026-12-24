"""Line-taper study: uniform vs tapered lines, both optimized with the same cost and budget. usage: taper.py uniform|tapered"""
import sys
from final import *
from scipy.optimize import differential_evolution
V = dict(uniform=["wo", "wi", "pitch", "Rbt", "Rz"], tapered=["wo", "wi", "pitch", "Rbt", "Rz", "two", "twi", "tp"]); B = dict(wo=(3.5, 9), wi=(2.2, 6), pitch=(180, 260), Rbt=(40, 90), Rz=(30, 70), two=(-6, 8), twi=(-3, 4), tp=(-.6, .6))
def met(**k):
    f, s11, s21, s22, s12 = sparam(110e9, 55, **k); g = db(s21); gd = -np.gradient(np.unwrap(np.angle(s21)), f)/2/np.pi*1e12; a = f <= 67e9; q = a & (f > 2.1e9)
    return dict(gain=g[0], rip=np.ptp(g[a]), gdv=np.ptp(gd[q]), bw=min(bw(f, s21), 110), s11=db(s11)[a].max(), s22=db(s22)[a].max(), mu=mu(s11, s21, s22, s12).min())
def cost(m): return m["rip"]+.12*m["gdv"]-.02*m["bw"]-1.*m["gain"]+.5*max(0, m["s22"]+10)+.5*max(0, m["s11"]+12)+20*max(0, 1.05-m["mu"])
def ev(k):
    if k["wo"]-abs(k.get("two", 0))/2 < 2.5 or k["wi"]-abs(k.get("twi", 0))/2 < 2: return 50.
    try: return cost(met(**k))
    except Exception: return 50.
if __name__ == "__main__":
    n = V[sys.argv[1]]; ref = met(); print(sys.argv[1], "as laid out: cost %.2f" % cost(ref), {a: round(b, 2) for a, b in ref.items()}, flush=True); rnd = lambda x: {a: (round(v, 1) if a in ("wo", "wi", "two", "twi") else round(v, 3)) for a, v in zip(n, x)}
    ex = ThreadPoolExecutor(5); r = differential_evolution(lambda x: ev(rnd(x)), [B[a] for a in n], workers=lambda f, xs: list(ex.map(f, xs)), updating="deferred", popsize=40//len(n), maxiter=22, seed=1, polish=False)
    k = rnd(r.x); m = met(**k); st = static(**k); print(sys.argv[1], "best: cost %.2f" % cost(m), k, {a: round(b, 2) for a, b in m.items()}, "sat %.2f thd4 %.2f P %.0f Vout %.2f" % (st["sat_vppd"], st["thd_4vppd"], st["P_mW"], st["Vout_q"]))
