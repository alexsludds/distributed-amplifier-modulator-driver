"""Extract per-length L, C (differential mode) of the IN/OUT line pair and the tap parasitics from openEMS S-parameters."""
import numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); H = os.path.dirname(os.path.abspath(__file__))
from ms2d import rlgc
def smat(case, tag):
    a, b = np.load(f"{H}/res{tag}_{case}_1.npz"), np.load(f"{H}/res{tag}_{case}_3.npz"); f = a["f"]; S = np.zeros((len(f), 4, 4), complex)
    pm = [1, 0, 3, 2]
    S[:, :, 0] = a["S"][:4].T; S[:, :, 1] = a["S"][pm].T; S[:, :, 2] = b["S"][:4].T; S[:, :, 3] = b["S"][pm].T
    return f, (S+S.transpose(0, 2, 1))/2
def LC(case, tag, f0=6e9):
    f, S = smat(case, tag); i = np.argmin(abs(f-f0)); w = 2*np.pi*f[i]; I = np.eye(4); Y = np.linalg.inv(I+S[i])@(I-S[i])/50
    A = Y[np.ix_([0, 2], [0, 2])]; B = Y[np.ix_([0, 2], [1, 3])]; Ye, Yo = A+B, A-B
    return 2*Ye.imag/w, np.linalg.inv((1j*w*(Yo-Ye)/2)).real
if __name__ == "__main__":
    np.set_printoptions(precision=4, suppress=True); r = {}
    for tag in ("", "f"):
        C2, L2 = LC("line220", tag); C1, L1 = LC("line110", tag); C, L = (C2-C1)/110e-6, (L2-L1)/110e-6; r[tag] = (C, L)
        print("mesh", tag or "coarse", "C fF/um\n", C*1e9, "\nL pH/um\n", L*1e6, "\nZ in/out", np.sqrt(L[0, 0]/C[0, 0]), np.sqrt(L[1, 1]/C[1, 1]))
    c = [(-87.5, -82.5, "TM2"), (-31.5, -28.5, "TM2"), (28.5, 31.5, "TM2"), (82.5, 87.5, "TM2")]
    Cm, Lm, *_ = rlgc(c, 1.46, xmax=200, gnds=[(q*57-2, q*57+2, l) for q in (-1, 1) for l in ("TM2", "TM1", "M5")])
    dm = lambda M: np.array([[M[2, 2]-M[2, 1], M[2, 3]-M[2, 0]], [M[3, 2]-M[3, 1], M[3, 3]-M[3, 0]]])
    print("2-D solver, differential mode\n", dm(Cm)*1e9, "\n", dm(Lm)*1e6)
    C, L = r["f"]; json.dump(dict(C=C.tolist(), L=L.tolist(), C2d=dm(Cm).tolist(), L2d=dm(Lm).tolist()), open(H+"/lines_em.json", "w"))
