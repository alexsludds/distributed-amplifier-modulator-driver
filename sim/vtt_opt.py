"""Optical eye vs supply voltage: transmit taps re-tuned for the optical eye at each supply (fast model)."""
import sys, json; a = sys.argv[1:]; sys.argv = ["x", "none"]
from tx import *
from scipy.optimize import differential_evolution
def one(j):
    n, (vt, vc, vb) = j; b, pam, _, _ = FMT[n]; sc = surrogate_opt(b, symbols(pam, 170 if pam == 2 else 420), VTT=vt, VCAS=vc, VBB=vb)
    r = differential_evolution(lambda x: -sc([x[0], x[1], 1, x[2], x[3]]), [(-.3, .3), (-.5, .5), (-.5, .5), (-.3, .3)], seed=1, popsize=10, maxiter=30, polish=False); c = norm([r.x[0], r.x[1], 1, r.x[2], r.x[3]]); w, h, oma, er = sc(c, True); print(f"{n:7s} VTT {vt} robust {w:.2f} height {h:.2f} abs {oma:.3f} ER {er:.1f} dB taps {c.round(3)}", flush=True)
v = eval(a[1]); one((a[0], v))
