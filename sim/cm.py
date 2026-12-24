"""Common-mode two-port (both halves driven in phase), with ideal and inductive supplies."""
from design import *
db = lambda x: 20*np.log10(abs(x)+1e-12)
def mu(s11, s21, s22, s12): D = s11*s22-s12*s21; return (1-abs(s11)**2)/(abs(s22-D*np.conj(s11))+abs(s12*s21))
from concurrent.futures import ThreadPoolExecutor
def cm(Lsup=0, fmax=120e9, n=240, **k):
    net, p = core(**k)
    if Lsup:   # package/probe inductance per rail + on-chip MIM decoupling with some loss
        for r, v, c in (("cas", p['VCAS'], 34e-12), ("tt", p['VTT'], 17e-12), ("bb", p['VBB'], 13e-12)):
            net = net.replace(f"V{r} v{r} 0 {v}", f"V{r} v{r}x 0 {v}\nLs{r} v{r}x v{r}y {Lsup}\nRs{r} v{r}y v{r} 0.1\nRd{r} v{r} v{r}d 0.3\nCd{r} v{r}d 0 {c}")
    pr = lambda a, b: [f"vr({a})+vr({b})", f"vi({a})+vi({b})"]; a = f"ac lin {n} {fmax/n} {fmax}"
    fwd = f"Vsp sp 0 dc {p['VBB']} ac 0.5\nRsp sp ippad 50\nRsn sp inpad 50\nVsl sl 0 {p['VTT']}\nRLp oppad sl 50\nRLn onpad sl 50"
    rev = f"Vsi si 0 {p['VBB']}\nRsp si ippad 50\nRsn si inpad 50\nVsp sp 0 dc {p['VTT']} ac 0.5\nRLp oppad sp 50\nRLn onpad sp 50"
    d = run(net+"\n"+fwd, a, pr("ippad", "inpad")+pr("oppad", "onpad")); e = run(net+"\n"+rev, a, pr("oppad", "onpad")+pr("ippad", "inpad"))
    c = lambda d, i: d[:, i]+1j*d[:, i+1]
    return d[:, 0], 2*c(d, 1)-1, 2*c(d, 3), 2*c(e, 1)-1, 2*c(e, 3)
if __name__ == "__main__":
    cs = [dict(Lsup=l, **k) for l in (0, 50e-12, 200e-12) for k in ({}, dict(corner="bcs", T=0, k_r=.9, k_c=.9, VTT=5.25, VCAS=2.6))]
    for c, (f, s11, s21, s22, s12) in zip(cs, ThreadPoolExecutor(6).map(lambda c: cm(**c), cs)):
        m = mu(s11, s21, s22, s12); i = m.argmin(); print(f"L={c['Lsup']*1e12:.0f}pH {c.get('corner','typ')}: Scc21 {db(s21)[0]:.1f} dB low-f, max {db(s21).max():.1f} dB @ {f[db(s21).argmax()]/1e9:.1f} GHz; |S11|max {db(s11).max():.1f} |S22|max {db(s22).max():.1f}; mu min {m[i]:.2f} @ {f[i]/1e9:.1f} GHz")
