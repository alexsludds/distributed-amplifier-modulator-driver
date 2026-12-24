"""Parametric differential distributed amplifier netlist (schematic level + estimated wiring C)."""
import sys, os, numpy as np
from functools import lru_cache
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'em'))
from ng import run, lib
from ms2d import rlgc
from scipy.optimize import least_squares

@lru_cache(None)
def line(w, s, lay="TM2"):
    C, L, Rdc, Rs = rlgc([(-s/2-w, -s/2, lay), (s/2, s/2+w, lay)], 1.46)
    f = np.logspace(8, 11.2, 40); Rt = np.hypot(Rdc[0], Rs[0, 0]*np.sqrt(f/30e9)); w_ = 2j*np.pi*f
    def z(p):
        p = np.exp(p); return Rdc[0] + sum(r*w_*l/(r+w_*l) for r, l in zip(p[::2], p[1::2]))
    r0 = Rs[0, 0]
    sol = least_squares(lambda p: np.log(z(p).real/Rt), np.log([r0*.7, r0*.7/2/np.pi/8e9, r0*2, r0*2/2/np.pi/80e9]))
    return dict(C=C, L=L, Rdc=Rdc[0], sk=np.exp(sol.x))

def seg(name, a1, b1, a2, b2, w, s, l, n=None, lay="TM2"):
    """coupled pair a1->b1 / a2->b2, length l (um), n pi-segments"""
    p = line(w, s, lay); n = n or max(1, int(np.ceil(l/60))); d = l*1e-6/n; o = []
    Cg = (p['C'][0, 0]+p['C'][0, 1])*d; Cm = -p['C'][0, 1]*d; Ls = p['L'][0, 0]*d; k = p['L'][0, 1]/p['L'][0, 0]
    r1, l1, r2, l2 = p['sk']
    nd = lambda j, i: ([a1, a2][j] if i == 0 else [b1, b2][j] if i == n else f"{name}_{j}_{i}")
    for i in range(n+1):
        h = .5 if i in (0, n) else 1
        for j in (0, 1): o.append(f"C{name}g{j}_{i} {nd(j,i)} 0 {Cg*h}")
        o.append(f"C{name}m_{i} {nd(0,i)} {nd(1,i)} {Cm*h}")
    for i in range(n):
        for j in (0, 1):
            a, b, m = nd(j, i), nd(j, i+1), f"{name}x{j}_{i}"
            o += [f"L{name}{j}_{i} {a} {m}a {Ls}", f"R{name}{j}_{i} {m}a {m}b {p['Rdc']*d}",
                  f"Rs1{name}{j}_{i} {m}b {m}c {r1*d}", f"Ls1{name}{j}_{i} {m}b {m}c {l1*d}",
                  f"Rs2{name}{j}_{i} {m}c {b} {r2*d}", f"Ls2{name}{j}_{i} {m}c {b} {l2*d}"]
        o.append(f"K{name}_{i} L{name}0_{i} L{name}1_{i} {k}")
    return "\n".join(o)

D = dict(N=8, I=12e-3, dev="npn13G2", nxc=6, lec=0, nx1=6, RE=32, lo=220, li=220, wo=4, so=30, wi=4, si=30,
         VTT=5.0, Vcas=2.8, Vb=1.75, Rcb=5, Ccb=1e-12, Cwb=4e-15, Cwo=6e-15, Cwm=3e-15, Cde=0, Cinx=0,
         Rt=50, Rbt=50, RL=50, T=60, corner="typ", lend=0.5, tail="ideal", lcas=0)
def core(**k):
    p = {**D, **k}; N = p['N']; o = [lib(p['corner']), f".temp {p['T']}"]
    cas = p['dev'] + f" Nx={p['nxc']}" + (f" le={p['lec']}e-6" if p['lec'] else "")
    # lines: half-section, N-1 sections, half-section
    for t, l, w, s in (("i", p['li'], p['wi'], p['si']), ("o", p['lo'], p['wo'], p['so'])):
        for i in range(N+1):
            o.append(seg(f"{t}{i}", f"{t}p{i}", f"{t}p{i+1}", f"{t}n{i}", f"{t}n{i+1}", w, s, l*(p['lend'] if i in (0, N) else 1)))
    for i in range(1, N+1):
        for a, b in (("p", "n"), ("n", "p")):   # non-inverting: base p -> collector n of pair, wired so op is in phase
            o += [f"XQ{a}{i} m{a}{i} i{a}{i} e{a}{i} 0 npn13G2 Nx={p['nx1']}", f"RE{a}{i} e{a}{i} t{i} {p['RE']}",
                  f"XC{a}{i} o{b}{i} vc{i}{a} m{a}{i} 0 {cas}", f"Rc{a}{i} vc{i}{a} vcx{i} {p['Rcb']}",
                  f"Cwb{a}{i} i{a}{i} 0 {p['Cwb']+p['Cinx']}", f"Cwo{a}{i} o{a}{i} 0 {p['Cwo']}", f"Cwm{a}{i} m{a}{i} 0 {p['Cwm']}"]
        if p['Cde']: o.append(f"Cde{i} ep{i} en{i} {p['Cde']}")
        o += [f"Cc{i} vcx{i} 0 {p['Ccb']}", f"Rcc{i} vcx{i} vcas 20", f"Ct{i} t{i} 0 15f"]
        o.append(f"It{i} t{i} 0 {p['I']}" if p['tail'] == "ideal" else
                 f"XT{i} t{i} vbt et{i} 0 npn13G2 Nx=10\nRT{i} et{i} 0 {0.15/p['I']}")
    o += [f"Vcas vcas 0 {p['Vcas']}", f"Vtt vtt 0 {p['VTT']}", f"Vbb vbb 0 {p['Vb']}",
          f"Rtp ip{N+1} vbb {p['Rt']}", f"Rtn in{N+1} vbb {p['Rt']}", f"Rbp op0 vtt {p['Rbt']}", f"Rbn on0 vtt {p['Rbt']}"]
    if p['tail'] != "ideal": o.append(f"Vbt vbt 0 {p.get('Vbt',1.0)}")
    return "\n".join(o), p
def sparam(fmax=120e9, n=121, **k):
    net, p = core(**k); N = p['N']
    drv = f"""Vsp sp 0 dc {p['Vb']} ac 0.5
Vsn sn 0 dc {p['Vb']} ac -0.5
Rsp sp ip0 50
Rsn sn in0 50
RLp op{N+1} vtt {p['RL']}
RLn on{N+1} vtt {p['RL']}
"""
    e = lambda a, b: [f"vr({a})-vr({b})", f"vi({a})-vi({b})"]
    d = run(net+"\n"+drv, f"ac lin {n} {fmax/n} {fmax}", e("ip0", "in0")+e(f"op{N+1}", f"on{N+1}"))
    drv2 = f"""Rsp ip0 vbb 50
Rsn in0 vbb 50
Vsp sp 0 dc {p['VTT']} ac 0.5
Vsn sn 0 dc {p['VTT']} ac -0.5
RLp op{N+1} sp {p['RL']}
RLn on{N+1} sn {p['RL']}
"""
    d2 = run(net+"\n"+drv2, f"ac lin {n} {fmax/n} {fmax}", e(f"op{N+1}", f"on{N+1}"))
    c = lambda d, i: d[:, i]+1j*d[:, i+1]
    return d[:, 0], 2*c(d, 1)-1, 2*c(d, 3)*np.sqrt(50/p['RL']), 2*c(d2, 1)-1
def summ(f, s11, s21, s22):
    db = lambda x: 20*np.log10(abs(x)+1e-9); g = db(s21); g0 = g[1]
    bw = f[np.argmax(g < g0-3)]/1e9 if (g < g0-3).any() else 999; m = f < 0.9*min(bw, 100)*1e9
    gd = -np.gradient(np.unwrap(np.angle(s21)), f)/2/np.pi*1e12; m2 = (f > 2e9) & m
    return f"S21 {g0:.1f} dB BW {bw:.0f}G pk {g.max()-g0:+.1f} S11<{db(s11)[m].max():.1f} S22<{db(s22)[m].max():.1f} GD {gd[m2].min():.1f}-{gd[m2].max():.1f}ps"
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    cases = []
    for lo in (180, 230, 280): cases.append(("G2", dict(lo=lo, li=lo)))
    for lo in (230, 300, 400): cases.append(("HV", dict(dev="npn13G2v", nxc=5, lec=5, lo=lo, li=lo)))
    for (n, k), r in zip(cases, ThreadPoolExecutor(6).map(lambda c: summ(*sparam(**c[1])), cases)): print(n, k['lo'], r)
