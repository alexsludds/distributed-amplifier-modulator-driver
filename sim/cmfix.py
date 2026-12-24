"""Base-stopper choice: common/differential-mode mu to 200 GHz (typ and fast corner) vs cascode-base loop inductance."""
import sys
from cm import *
from tb_mzm import bw, ac
F = dict(corner="bcs", T=0, k_r=.9, k_c=.9, VTT=5.25, VCAS=2.6)
def one(c, full=True):
    r = []
    for cor in ({}, F):
        f, s11, s21, s22, s12 = cm(fmax=200e9, n=200, **c, **cor); m = mu(s11, s21, s22, s12); r.append(f"CM {m.min():5.2f}@{f[m.argmin()]/1e9:3.0f}")
        f, s11, s21, s22, s12 = sparam(200e9, 200, **c, **cor); m = mu(s11, s21, s22, s12); g = db(s21)-db(s21)[0]
        r.append(f"DM {m.min():5.2f}@{f[m.argmin()]/1e9:3.0f} bw {bw(f, s21):3.0f} pk {g.max():.1f} g50 {g[f<=50e9][-1]:4.1f}")
    f, eo, v, s = ac(60e9, 60, **c); r.append(f"EO {bw(f, eo):.0f}")
    return " | ".join(r)
if __name__ == "__main__":
    cs = [dict(Rbs=r, Lcb=l*1e-12, Rcb=q) for r in (0, 8, 12, 16) for l, q in ((0, 1), (4, 1), (8, 1), (8, 3), (15, 2))]
    for c, r in zip(cs, ThreadPoolExecutor(8).map(one, cs)): print(f"Rbs {c['Rbs']:2d} Lcb {c['Lcb']*1e12:2.0f}p Rcb {c['Rcb']} :", r)
