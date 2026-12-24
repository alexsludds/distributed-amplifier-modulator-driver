"""openEMS: inductance of the cascode-base decoupling loop (device base -> strap -> stack -> MIM -> M5/M1 ground). MIM is a short; lossless metal."""
import sys, os, numpy as np
sys.path[:0] = os.environ.get("OE_PY", "").split(":")
from CSXCAD import ContinuousStructure
from openEMS import openEMS
q = float(os.environ.get("MF", "1")); H = os.path.dirname(os.path.abspath(__file__))
F = openEMS(NrTS=int(60000/q), EndCriteria=1e-4); F.SetGaussExcite(80e9, 80e9); F.SetBoundaryCond(["PEC"]*6)
C = ContinuousStructure(); F.SetCSX(C); m = C.GetGrid(); m.SetDeltaUnit(1e-6)
Z = dict(M1=(1.04, 1.46), M5=(5.09, 5.58), TM1=(6.43, 8.43)); B = (-20, 80, -8, 45, -15, 35)
for n, e, k, a, b in (("si", 11.9, 2., B[4], 0), ("ox", 4.1, 0, 0, 15.7)): C.AddMaterial(n, epsilon=e, kappa=k).AddBox([B[0], B[2], a], [B[1], B[3], b], priority=1)
p = C.AddMetal("pec"); px, py = set(), set()
def r(x0, y0, x1, y1, a, b=None):
    p.AddBox([x0, y0, Z[a][0]], [x1, y1, Z[b or a][1]], priority=10); px.update((x0, x1)); py.update((y0, y1))
r(9.6, -8, 80, 45, "M1"); r(-20, 8, 4.4, 10.8, "M1"); r(4.4, 8, 9.6, 10.8, "M1"); r(7.65, 13.9, 9.6, 21.6, "M1"); r(-20, 22, 9.6, 45, "M1")     # ground plane and guard rings
r(5., 12.35, 7., 13., "M1"); r(6.2, 11.2, 9., 13.3, "M1"); r(6.6, 11.2, 9., 13.3, "M1", "TM1"); r(6.6, 11.2, 12.5, 13.9, "TM1")                      # base strap
r(9.9, 10.9, 61.1, 25.5, "M5"); r(13.5, 9.5, 61.1, 11.5, "M5"); r(10.5, 24.4, 60.5, 25.5, "M1", "M5"); r(13.5, 9.5, 60.5, 10.6, "M1", "M5")
r(10.5, 11.5, 60.5, 23.5, "M5", "TM1")
def mesh(s, lo, hi, e, res):
    s = sorted(set(np.round([v for v in s if lo <= v <= hi], 3)) | {lo, hi}); k = [s[0]]
    for v in s[1:]:
        if v-k[-1] >= .5*e or v == hi: k.append(v)
    o = [k[0]]
    for a, b in zip(k[:-1], k[1:]):
        A, D, l = [], [], e
        while sum(A)+sum(D) < b-a: (A if len(A) <= len(D) else D).append(min(l, res)); l *= 1.25
        h = np.array(A+D[::-1])*(b-a)/(sum(A)+sum(D)); o += list(a+np.cumsum(h))
    return np.array(o)
G = [mesh(px, B[0], B[1], .5*q, 5), mesh(py, B[2], B[3], .5*q, 4), mesh({0, 1.04, 1.46, 5.09, 5.58, 6.43, 8.43, 15.7}, B[4], B[5], .5*q, 4)]
for d, v in zip("xyz", G): m.AddLine(d, v)
P = F.AddLumpedPort(1, 50., [5., 10.8, 1.04], [5.6, 12.35, 1.46], "y", 1., priority=20)
F.Run("/tmp/loop%s" % q, cleanup=True, verbose=1, numThreads=2); f = np.linspace(20e9, 140e9, 7); P.CalcPort("/tmp/loop%s" % q, f)
z = P.uf_tot/P.if_tot; print("cells", np.prod([len(v) for v in G])); print("L pH", (z.imag/2/np.pi/f*1e12).round(2)); print("R", z.real.round(2))
np.savez(H+"/loop_%s.npz" % q, f=f, z=z)
