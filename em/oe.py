"""openEMS (3-D FDTD, full wave) model of the driver's line cell. Differential mode: electric wall at y=0.
usage: oe.py case excited_port    case: line110 | line220 (straight lines + shield) | cell (6-port with base tap and collector riser)
Metals are lossless here (gives L, C, couplings); conductor loss comes from the skin-effect model."""
import sys, os, json, numpy as np
sys.path[:0] = os.environ.get("OE_PY", "").split(":")
from CSXCAD import ContinuousStructure
from openEMS import openEMS
case, ex = sys.argv[1], int(sys.argv[2]); H = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(H+"/cell.json"))
Z = dict(M1=(1.04, 1.46), M5=(5.09, 5.58), TM1=(6.43, 8.43), TM2=(11.23, 14.23)); LEN = dict(line110=110., line220=220., cell=220.)[case]; hl = LEN/2
F = openEMS(NrTS=400000, EndCriteria=1e-4); F.SetGaussExcite(55e9, 55e9); F.SetBoundaryCond(["PEC"]*6)
C = ContinuousStructure(); F.SetCSX(C); m = C.GetGrid(); m.SetDeltaUnit(1e-6)
X, Y, zb, zt = hl+25, 135., -12., 50.
for n, e, k, a, b in (("si", 11.9, 2.0, zb, 0), ("ox", 4.1, 0, 0, 15.73), ("pass", 6.6, 0, 15.73, 16.13)):
    C.AddMaterial(n, epsilon=e, kappa=k).AddBox([-X, 0, a], [X, Y, b], priority=1)
pec = C.AddMetal("pec"); px = {-hl, hl}; py = {0.}
def poly(lay, pts, pr=10):
    z0, z1 = Z[lay]; p = np.array(pts); pec.AddLinPoly(p.T, "z", z0, z1-z0, priority=pr)
def rect(lay, x0, y0, x1, y1): pec.AddBox([x0, y0, Z[lay][0]], [x1, y1, Z[lay][1]], priority=10); py.update((y0, y1))
rect("TM2", -hl, 28.5, hl, 31.5); rect("TM2", -hl, 82.5, hl, 87.5)
if case == "cell":
    for l in ("M1", "M5", "TM1"): [poly(l, q) for q in G[l]]
    rect("TM2", -hl, 55, hl, 59)
    for a, b in G["shield_via_x"]: pec.AddBox([max(a, -hl), 55.4, 1.04], [min(b, hl), 58.6, 11.3], priority=10); px.update((max(a, -hl), min(b, hl)))
    pec.AddBox([-11.4, 29.3, 5.1], [-10, 30.7, 11.3], priority=10); pec.AddBox([-1, 83.6, 6.5], [1, 86.4, 11.3], priority=10)
    px.update((-11.4, -10, -7, -6, -1, 1, -5.85, 5.85, -5, 5)); py.update((5.5, 6.6, 20, 21.8))
else:
    rect("M1", -X, 0, X, 118.)
    for l in ("TM2", "TM1", "M5"): rect(l, -hl, 55, hl, 59)
    for a in np.arange(-hl+3, hl-2, 21): pec.AddBox([a-2, 55, 1.04], [a+2, 59, 11.3], priority=10)
if case == "cell": pec.AddBox([-X, 0, Z["M1"][0]], [-hl+3, 118, Z["M1"][1]], priority=10); pec.AddBox([hl-3, 0, Z["M1"][0]], [X, 118, Z["M1"][1]], priority=10)
def mesh(p, lo, hi, res, edge):
    p = sorted(set(np.round([q for q in p if lo <= q <= hi], 3)) | {lo, hi}); q = [p[0]]
    for v in p[1:]:
        if v-q[-1] >= .45*edge or v == hi: q.append(v)
    out = [q[0]]
    for a, b in zip(q[:-1], q[1:]):
        L = b-a; h, l, r = [], edge, edge; A = []; B = []
        while sum(A)+sum(B) < L:
            if len(A) <= len(B): A.append(min(l, res)); l *= 1.45
            else: B.append(min(r, res)); r *= 1.45
        h = np.array(A+B[::-1])*L/(sum(A)+sum(B)); out += list(a+np.cumsum(h))
    return np.array(out)
q = float(os.environ.get("MF", "1")); TAG = os.environ.get("TAG", "")   # MF: mesh refinement factor
xs = mesh(px | {-X, X}, -X, X, 5.*q, 1.2*q); ys = mesh(py, 0., Y, 5.*q, .8*q); zs = mesh({zb, 0, 1.04, 1.46, 5.09, 5.58, 6.43, 8.43, 11.23, 14.23, 15.73, 16.13, zt}, zb, zt, 6.*q, .8*q)
for d, v in zip("xyz", (xs, ys, zs)): m.AddLine(d, v)
P = [("in_l", [-hl, 28.5], [-hl+1.2, 31.5], "TM2"), ("in_r", [hl-1.2, 28.5], [hl, 31.5], "TM2"), ("out_l", [-hl, 82.5], [-hl+1.2, 87.5], "TM2"), ("out_r", [hl-1.2, 82.5], [hl, 87.5], "TM2")]
if case == "cell": P += [("base", [-7, 5.5], [-6, 6.6], "M5"), ("coll", [-5, 20.], [5, 21.8], "TM1")]
ports = [F.AddLumpedPort(i+1, 50., [*a, Z["M1"][1]], [*b, Z[l][0]], "z", 1.0 if i+1 == ex else 0, priority=20) for i, (n, a, b, l) in enumerate(P)]
W = f"/tmp/oe_{case}_{ex}"; F.Run(W, cleanup=True, verbose=1, numThreads=int(os.environ.get("NT", "4")))
f = np.linspace(1e9, 100e9, 100); [p.CalcPort(W, f) for p in ports]
S = np.array([p.uf_ref/ports[ex-1].uf_inc for p in ports]); np.savez(H+f"/res{TAG}_{case}_{ex}.npz", f=f, S=S, n=[len(xs), len(ys), len(zs)]); print("cells", len(xs)*len(ys)*len(zs), "sum|S|^2", (abs(S)**2).sum(0)[[4, 29, 79]].round(4))
