"""Distributed MZM driver: full netlist (4 coupled TopMetal2 lines, HV-cascode cells, bias, MZM)."""
import sys, os, json, numpy as np
from functools import lru_cache
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'em'))
from ng import run, lib, MODELS
from ms2d import rlgc
from da import summ
from scipy.optimize import least_squares

P = dict(N=8, I=12.5e-3, nxc=5, lec=5.0, nx1=6, RE=32.0, pitch=220.0, wo=5.0, wi=3.0, yo=85.0, yi=30.0, ysh=57.0,
         VTT=4.5, VCAS=2.3, VBB=1.6, Rcb=1., Lcb=5e-12, Rbs=0.0, Rsn=13., Csn=400e-15, Lsn=8e-12, Ccb=0.9e-12, Cde=20.7e-15, Rz=45.0, Cz=199e-15, Rt=50.0, Rbt=45.0, RL=50.0,
         Cwb=5.5e-15, Cwo=14.5e-15, Cwm=5e-15, Cwe=8e-15, Cwt=33e-15, Lstub=27.7e-12, Lbt=12.4e-12, Cio=1.62e-15, Cend=40e-15, lend=0.5, Lin=100.0, Lout=100.0,
         Cpad=30e-15, tail="npn", nxt=10, Vdeg=0.15, T=60, corner="typ", res="ideal", k_r=1.0, k_c=1.0, two=0., twi=0., tp=0., Cinx=0.0, Coutx=0.0, wire=None)
# assumed silicon-photonic travelling-wave MZM, per arm. Junction: cathode on signal, anode on ground.
MZ = dict(len=2.0, L=0.667e-9, Ctl=80e-15, Cj0=365e-15, Vbi=0.9, mj=0.4, Rs=4.0, Rdc=2.0, Rs30=9.0, ng=3.9,
          VpiL=2.2, nseg=20, Lb=40e-12, Cp=25e-15, RT=50.0, Va=0.0, off=10.0)     # Va: anode bias, 0 = grounded; off: optical bias, degrees below quadrature

# supplies +-5 %, resistors and MIM capacitors +-10 %, chip temperature 0 / 60 / 100 C (HBT self-heating is added by the model)
_LO = dict(VTT=4.275, VCAS=2.185, VBB=1.52); _HI = dict(VTT=4.725, VCAS=2.415, VBB=1.68)
CORN = dict(typ={}, cold=dict(T=0), hot=dict(T=100), hbt_bcs=dict(corner="bcs"), hbt_wcs=dict(corner="wcs"), R_hi=dict(k_r=1.1), R_lo=dict(k_r=.9), C_hi=dict(k_c=1.1), C_lo=dict(k_c=.9), V_hi=_HI, V_lo=_LO,
            slow=dict(corner="wcs", T=100, k_r=1.1, k_c=1.1, **_LO), fast=dict(corner="bcs", T=0, k_r=.9, k_c=.9, **_HI), wire_pess=dict(Cwo=22e-15, Cwm=14e-15, Cwb=8e-15))
GTOP = 1.46   # solid Metal1 ground under the RF lines (mesh elsewhere)
@lru_cache(None)
def lines(wo, wi, yo, yi, ysh=None, wsh=4.0):
    c = [(-yo-wo/2, -yo+wo/2, "TM2"), (-yi-wi/2, -yi+wi/2, "TM2"), (yi-wi/2, yi+wi/2, "TM2"), (yo-wo/2, yo+wo/2, "TM2")]
    C, L, Rdc, Rs = rlgc(c, GTOP, xmax=200, gnds=[(q*ysh-wsh/2, q*ysh+wsh/2, l) for q in (-1, 1) for l in ('TM2', 'TM1', 'M5')] if ysh else ())
    fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'em', 'lines_em.json')
    if os.path.exists(fn) and (yo, yi, ysh) == (85., 30., 57.):   # openEMS result for the laid-out geometry; other widths scale by the same EM/2-D ratio
        D = json.load(open(fn)); C = C.copy(); L = L.copy()
        for M, e, r in ((C, np.array(D['C']), np.array(D['C2d'])), (L, np.array(D['L']), np.array(D['L2d']))):
            for i, j, a, b in ((2, 2, 0, 0), (3, 3, 1, 1), (2, 3, 0, 1)):
                M[i, j] *= e[a, b]/r[a, b]; M[3-i, 3-j] = M[i, j]
            M[3, 2] = M[2, 3]; M[0, 1] = M[2, 3]; M[1, 0] = M[2, 3]
    f = np.logspace(8, 11.2, 40); w = 2j*np.pi*f; sk = []
    for i in range(4):
        Rt = np.hypot(Rdc[i], Rs[i, i]*np.sqrt(f/30e9)); r0 = Rs[i, i]
        z = lambda p: Rdc[i]+sum(r*w*l/(r+w*l) for r, l in zip(np.exp(p[::2]), np.exp(p[1::2])))
        sk.append(np.exp(least_squares(lambda p: np.log(z(p).real/Rt), np.log([r0*.7, r0*.7/5e10, r0*2, r0*2/5e11])).x))
    return C, L, Rdc, sk
def seg(name, A, B, l, p, which=(0, 1, 2, 3)):
    """A,B: node names for outn,inn,inp,outp"""
    C, L, Rdc, sk = lines(p['wo'], p['wi'], p['yo'], p['yi'], p['ysh']); n = max(1, int(np.ceil(l/65))); d = l*1e-6/n; o = []
    nd = lambda j, i: A[j] if i == 0 else B[j] if i == n else f"{name}_{j}_{i}"
    for i in range(n+1):
        h = d*(.5 if i in (0, n) else 1)
        for j in which:
            o.append(f"C{name}g{j}_{i} {nd(j,i)} 0 {sum(C[j,m] for m in which)*h:.6g}")
            for m in which:
                if m > j: o.append(f"C{name}m{j}{m}_{i} {nd(j,i)} {nd(m,i)} {-C[j,m]*h:.6g}")
    for i in range(n):
        for j in which:
            a, b, x = nd(j, i), nd(j, i+1), f"{name}x{j}_{i}"; r1, l1, r2, l2 = sk[j]
            o += [f"L{name}{j}_{i} {a} {x}a {L[j,j]*d:.6g}", f"R{name}{j}_{i} {x}a {x}b {Rdc[j]*d:.6g}",
                  f"Rs1{name}{j}_{i} {x}b {x}c {r1*d:.6g}", f"Ls1{name}{j}_{i} {x}b {x}c {l1*d:.6g}",
                  f"Rs2{name}{j}_{i} {x}c {b} {r2*d:.6g}", f"Ls2{name}{j}_{i} {x}c {b} {l2*d:.6g}"]
            for m in which:
                if m > j: o.append(f"K{name}{j}{m}_{i} L{name}{j}_{i} L{name}{m}_{i} {L[j,m]/np.sqrt(L[j,j]*L[m,m]):.6g}")
    return "\n".join(o)
def R(name, a, b, val, p, wmin=2.0):
    """resistor: ideal, or PDK rppd (ideal values are layout targets; see layout/params.py)"""
    return f"R{name} {a} {b} {val*p['k_r']}"
def core(**k):
    p = {**P, **k}; N = p['N']
    o = [lib(p['corner']), f".temp {p['T']}"]
    # physical order bottom->top. Each half-cell inverts, so OUT- runs beside IN+ and nothing crosses
    nm = lambda i: (f"op{i}", f"in{i}", f"ip{i}", f"on{i}")
    for i in range(N+1): o.append(seg(f"s{i}", nm(i), nm(i+1), p['pitch']*(p['lend'] if i in (0, N) else 1)*(1+p['tp']*(i/N-.5)), {**p, 'wo': round(p['wo']+p['two']*(i/N-.5), 1), 'wi': round(p['wi']+p['twi']*(i/N-.5), 1)}))   # tw*, tp: linear taper of width / section length
    # line extensions to pads: input (left) and output (right)
    o.append(seg("fi", ("x", "inpad", "ippad", "x"), nm(0), p['Lin'], p, (1, 2)))
    o.append(seg("fo", nm(N+1), ("oppad", "x", "x", "onpad"), p['Lout'], p, (0, 3)))
    for i in range(1, N+1):
        for a, b in (("p", "n"), ("n", "p")):
            # input p steals current from output n -> output p rises with input p
            o += [f"XQ{a}{i} m{a}{i} bi{a}{i} e{a}{i} 0 npn13G2 Nx={p['nx1']}", f"Rbs{a}{i} b{a}{i} bi{a}{i} {max(p['Rbs']*p['k_r'], 1e-3)}", R(f"E{a}{i}", f"e{a}{i}", f"t{i}", p['RE'], p),
                  f"XC{a}{i} c{a}{i} vb{a}{i} m{a}{i} 0 npn13G2v Nx={p['nxc']} le={p['lec']}e-6",
                  f"Lst{a}{i} c{a}{i} o{b}{i} {p['Lstub']}", f"Rcb{a}{i} vb{a}{i} vbl{a}{i} {p['Rcb']}\nLcb{a}{i} vbl{a}{i} vbx{a}{i} {p['Lcb']+1e-16}\nCcb{a}{i} vbx{a}{i} 0 {p['Ccb']*p['k_c']}\nRvc{a}{i} vbx{a}{i} vcas {20*p['k_r']}",
                  f"Lbt{a}{i} i{a}{i} b{a}{i} {p['Lbt']}", f"Cio{a}{i} i{a}{i} o{b}{i} {p['Cio']}", f"Cwb{a}{i} b{a}{i} 0 {p['Cwb']+p['Cinx']}", f"Cwo{a}{i} o{b}{i} 0 {p['Cwo']+p['Coutx']}", f"Cwm{a}{i} m{a}{i} 0 {p['Cwm']}", f"Cwe{a}{i} e{a}{i} 0 {p['Cwe']}"]
        if p['Cde']: o.append(f"Cde{i} ep{i} en{i} {p['Cde']*p['k_c']}")
        if p['Rz']: o += [f"Req{a}{i} e{a}{i} eq{a}{i} {p['Rz']*p['k_r']}\nCeq{a}{i} eq{a}{i} t{i} {p['Cz']*p['k_c']}\nCegq{a}{i} eq{a}{i} 0 4f" for a in 'pn']   # built-in CTLE
        o += [f"Cwt{i} t{i} 0 {p['Cwt']}"]
        if p['Csn']: o += [f"Rsnub{i} t{i} snub{i} {p['Rsn']*p['k_r']}", f"Csnub{i} snub{i} snul{i} {p['Csn']*p['k_c']}\nLsnub{i} snul{i} 0 {p['Lsn']}"]   # common-mode snubber on the tail node
        if p['tail'] == "ideal": o.append(f"It{i} t{i} 0 {p['I']}")
        else: o += [f"XT{i} t{i} vbt{i} et{i} 0 npn13G2 Nx={p['nxt']}", R(f"T{i}", f"et{i}", "0", p['Vdeg']/p['I'], p), R(f"bt{i}", f"vbt{i}", "vbt", 100, p), f"Cbt{i} vbt{i} 0 500f"]
    if p['tail'] != "ideal":
        # 1:8 reference: IREF pad -> diode with beta helper, npn13G2 from VCAS
        o += [f"Iref vcas iref {p['I']*(p.get('Itrim',1.0))/5}", "XTR iref vbtr etr 0 npn13G2 Nx=2", R("TR", "etr", "0", 5*p['Vdeg']/p['I'], p), "XBH vcas iref vbt 0 npn13G2 Nx=2",
              R("BTr", "vbt", "vbtr", 100, p), R("BHd", "vbt", "0", 1000, p), "Cbt vbt 0 2p", "Ciref iref 0 2p"]
    o += [f"Vcas vcas 0 {p['VCAS']}", f"Vtt vtt 0 {p['VTT']}", f"Vbb vbb 0 {p['VBB']}",
          R("tp", f"ip{N+1}", "vbb", p['Rt'], p), R("tn", f"in{N+1}", "vbb", p['Rt'], p), R("bp", "op0", "vtt", p['Rbt'], p), R("bn", "on0", "vtt", p['Rbt'], p),
          f"Cendp op0 0 {p['Cend']}", f"Cendn on0 0 {p['Cend']}",
          *[f"Cp{x} {x}pad 0 {p['Cpad']}" for x in ("ip", "in", "op", "on")]]
    return "\n".join(o), p
def mzm(p, m=None):
    """bump + pads + two travelling-wave arms, far-end 50 ohm to VTT (reverse bias feed)."""
    m = {**MZ, **(m or {})}; o = []; n = m['nseg']; d = m['len']/n
    r1, l1, r2, l2 = m['Rs30']*.75, m['Rs30']*.75/5.0e10, m['Rs30']*1.4, m['Rs30']*1.4/4e11
    for s in ("p", "n"):
        o += [f"Lb{s} o{s}pad z{s}0 {m['Lb']}", f"Cpp{s} z{s}0 0 {m['Cp']}", f"Rtz{s} z{s}{n} vtt {m['RT']}"]
        for i in range(n):
            a, b, x = f"z{s}{i}", f"z{s}{i+1}", f"zx{s}{i}"
            o += [f"L{x} {a} {x}a {m['L']*d}", f"R{x} {x}a {x}b {m['Rdc']*d}", f"R{x}_1 {x}b {x}c {r1*d}", f"L{x}_1 {x}b {x}c {l1*d}",
                  f"R{x}_2 {x}c {x}d {r2*d}", f"L{x}_2 {x}c {x}d {l2*d}", f"V{x} {x}d {b} 0", f"C{x} {b} 0 {m['Ctl']*d}", f"Rj{x} {b} j{s}{i} {m['Rs']/d}",
                  # charge of depletion capacitance, vj = reverse bias (clamped just below Vbi)
                  f"Cj{x} j{s}{i} 0 Q='{m['Cj0']*d*m['Vbi']/(1-m['mj']):.6g}*(max(1+(v(j{s}{i})-({m['Va']}))/{m['Vbi']},0.05)^{1-m['mj']}-1)'"]
    return "\n".join(o), m
RL = lambda p: f"RLp oppad vtt {p['RL']}\nRLn onpad vtt {p['RL']}"
def sparam(fmax=120e9, n=120, mode="d", **k):
    net, p = core(**k); e = lambda a, b: [f"vr({a})-vr({b})", f"vi({a})-vi({b})"]
    drv = f"Vsp sp 0 dc {p['VBB']} ac 0.5\nVsn sn 0 dc {p['VBB']} ac {-0.5 if mode == 'd' else 0.5}\nRsp sp ippad 50\nRsn sn inpad 50\n"+RL(p)
    rev = f"Rsp ippad vbb 50\nRsn inpad vbb 50\nVsp sp 0 dc {p['VTT']} ac 0.5\nVsn sn 0 dc {p['VTT']} ac -0.5\nRLp oppad sp 50\nRLn onpad sn 50"
    a = f"ac lin {n} {fmax/n} {fmax}"
    d = run(net+"\n"+drv, a, e("ippad", "inpad")+e("oppad", "onpad")); d2 = run(net+"\n"+rev, a, e("oppad", "onpad")+e("ippad", "inpad"))
    c = lambda d, i: d[:, i]+1j*d[:, i+1]
    return d[:, 0], 2*c(d, 1)-1, 2*c(d, 3), 2*c(d2, 1)-1, 2*c(d2, 3)
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    C, L, Rdc, sk = lines(4., 4., 80., 40.); print(np.round(C*1e9, 5)); print(np.round(L*1e6, 4))
    cs = [dict(pitch=pt, Cde=cd, Cinx=cx) for pt in (220., 250., 280.) for cd in (15e-15, 25e-15, 35e-15) for cx in (0, 10e-15)]
    for c, r in zip(cs, ThreadPoolExecutor(8).map(lambda c: summ(*sparam(**c)[:4]), cs)): print(c, r)
