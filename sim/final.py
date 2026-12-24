"""Post-layout verification suite -> results/*.npz, results/summary.json"""
from tb_mzm import *
import sys, glob
from cm import cm
from concurrent.futures import ThreadPoolExecutor
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results'); db = lambda x: 20*np.log10(abs(x)+1e-12)
def mu(s11, s21, s22, s12): D = s11*s22-s12*s21; return (1-abs(s11)**2)/(abs(s22-D*np.conj(s11))+abs(s12*s21))
def static(vmax=1.3, **k):
    """DC transfer with 50 ohm far-end terminations: swing, THD, device stress (last cell sees the largest swing)"""
    net, p = core(**k); N = p['N']; cells = (1, 4, 8)
    drv = f"Vd d 0 0\nEsp sp 0 VALUE='{p['VBB']}+v(d)/2'\nEsn sn 0 VALUE='{p['VBB']}-v(d)/2'\nRsp sp ippad 50\nRsn sn inpad 50\n"+RL(p)
    v = ["v(oppad)", "v(onpad)", "v(ippad)-v(inpad)", "0-i(Vtt)", "0-i(Vcas)", "v(t4)", "v(et4)", "v(mp4)-v(ep4)", "v(bp4)-v(mp4)"]
    for i in cells: v += [f"v(cp{i})-v(mp{i})", f"v(cp{i})-v(vbp{i})"]
    d = run(net+"\n"+drv, f"dc Vd {-vmax} {vmax} {vmax/65}", v); vid = d[:, 3]; vod = d[:, 1]-d[:, 2]; i0 = len(vid)//2
    A = np.interp(2., vod[i0:], vid[i0:]); th = np.arange(512)/512*2*np.pi
    def thd(a): F = abs(np.fft.rfft(np.interp(a*np.sin(th), vid, vod))); return 100*np.sqrt((F[2:8]**2).sum())/F[1]
    w = abs(vid) <= A; ce = d[:, [10, 12, 14]]; cb = d[:, [11, 13, 15]]
    return dict(vid=vid, vod=vod, op=d[:, 1], on=d[:, 2], sat_vppd=2*vod.max(), vin_4vppd=2*A, thd_4vppd=thd(A), thd_3vppd=thd(np.interp(1.5, vod[i0:], vid[i0:])), Ivtt_mA=1e3*d[i0, 4], Ivcas_mA=1e3*d[i0, 5], P_mW=1e3*(d[i0, 4]*p['VTT']+d[i0, 5]*p['VCAS']),
                Vout_q=d[i0, 1], VCE_cas_q=ce[i0].max(), VCE_cas_pk4=ce[w].max(), VCB_cas_pk4=cb[w].max(), VCB_cas_min4=cb[w].min(), VCE_in_q=d[i0, 8], VBC_in_pk=d[w, 9].max(), Vtail_CE=d[i0, 6]-d[i0, 7])
def states():
    """reverse bias of the junction (dc) for supply sequencing and fault states; cathode = output pad, anode = 0 V"""
    o = {}
    for n, k in dict(on={}, no_iref=dict(Itrim=1e-6), no_vbb=dict(VBB=0.), no_vcas=dict(VCAS=0.), no_vtt=dict(VTT=0.), all_off=dict(VTT=0., VCAS=0., VBB=0., Itrim=1e-6)).items():
        net, p = core(**k); d = run(net+"\nVsp sp 0 %g\nRsp sp ippad 50\nRsn sp inpad 50\n" % p['VBB']+RL(p), f"dc Vtt {p['VTT']} {p['VTT']+.001} 0.001", ["v(oppad)", "0-i(Vtt)", "0-i(Vcas)"]); o[n] = dict(Vj_reverse=d[0, 1], Itt_mA=1e3*d[0, 2], Icas_mA=1e3*d[0, 3])
    return o
def corner(k):
    c = cm(fmax=200e9, n=200, **k); q = sparam(200e9, 200, **k)
    f, s11, s21, s22, s12 = sparam(100e9, 50, **k); st = static(**k); f2, eo, v, _ = ac(60e9, 60, **k); r = tran(53.125e9, 90, 2, 1.0, **k); n = r['t'] > 12*r['T']
    return dict(mu_cm=mu(*c[1:]).min(), mu_dm=mu(*q[1:]).min(), gain=db(s21)[0], bw=bw(f, s21), s11=db(s11)[f < 50e9].max(), s22=db(s22)[f < 50e9].max(), pk=db(s21).max()-db(s21)[0], eo_bw=bw(f2, eo), swing=np.ptp(r['vod'][n]), vj_min=r['J'].min(), vj_max=r['J'].max(), **{a: st[a] for a in ("sat_vppd", "thd_4vppd", "P_mW", "VCE_cas_pk4", "VCB_cas_pk4", "VCE_cas_q")})
CORN = dict(typ={}, cold=dict(T=0), hot=dict(T=100), hbt_bcs=dict(corner="bcs"), hbt_wcs=dict(corner="wcs"), R_hi=dict(k_r=1.1), R_lo=dict(k_r=.9), C_hi=dict(k_c=1.1), C_lo=dict(k_c=.9), V_hi=dict(VTT=5.25, VCAS=2.6), V_lo=dict(VTT=4.75, VCAS=2.4), slow=dict(corner="wcs", T=100, k_r=1.1, k_c=1.1, VTT=4.75, VCAS=2.4), fast=dict(corner="bcs", T=0, k_r=.9, k_c=.9, VTT=5.25, VCAS=2.6), wire_pess=dict(Cwo=22e-15, Cwm=14e-15, Cwb=8e-15))
def table(S):
    k0 = list(S["corners"]["typ"]); print("%-10s" % "corner", " ".join("%8s" % a[:8] for a in k0))
    for n, r in S["corners"].items(): print("%-10s" % n, " ".join("%8.2f" % r[a] for a in k0) if "error" not in r else r)
if __name__ == "__main__":     # usage: final.py main | corners i n | merge
    os.makedirs(RES, exist_ok=True); part = sys.argv[1]; D = lambda n, o: json.dump(o, open(f"{RES}/part_{n}.json", "w"), indent=1, default=float)
    if part == "corners":
        i, n = int(sys.argv[2]), int(sys.argv[3]); it = list(CORN.items())[i::n]
        with ThreadPoolExecutor(3) as ex: D(f"c{i}", dict(zip([a for a, _ in it], ex.map(corner, [k for _, k in it]))))
    elif part == "merge":
        S = json.load(open(RES+"/part_main.json")); C = {}; [C.update(json.load(open(f))) for f in sorted(glob.glob(RES+"/part_c*.json"))]; S["corners"] = {k: C[k] for k in CORN}
        json.dump(S, open(RES+"/summary.json", "w"), indent=1); [os.remove(f) for f in glob.glob(RES+"/part_*.json")]
        [print(a, json.dumps(json.loads(json.dumps(b), parse_float=lambda x: round(float(x), 3)))) for a, b in S.items() if a != "corners"]; table(S)
    else:
        ex = ThreadPoolExecutor(5); J = dict(sp=ex.submit(sparam, 120e9, 120), sp2=ex.submit(sparam, 200e9, 400), cm=ex.submit(cm, 0, 200e9, 400), ac=ex.submit(ac), st=ex.submit(static), states=ex.submit(states)); S = {}
        for n, b, m, v in (("nrz53", 53.125e9, 2, 1.), ("nrz64", 64e9, 2, 1.), ("nrz80", 80e9, 2, 1.), ("pam53", 53.125e9, 4, .95)): J[n] = ex.submit(tran, b, 260, m, v)
        J["over"] = ex.submit(tran, 53.125e9, 130, 2, 2.0, VTT=4.75, VCAS=2.4)
        f, s11, s21, s22, s12 = J["sp"].result(); w = J["sp2"].result(); c = J["cm"].result(); gd = -np.gradient(np.unwrap(np.angle(s21)), f)/2/np.pi*1e12; b67 = f <= 67e9; g = db(s21)-db(s21)[0]
        np.savez(RES+"/sparam.npz", f=f, s11=s11, s21=s21, s22=s22, s12=s12, gd=gd, f2=w[0], mu_dm=mu(*w[1:]), mu_cm=mu(*c[1:]), scc21=c[2])
        S.update(gain_dB=db(s21)[0], bw3_GHz=bw(f, s21), ripple67_dB=[g[b67].min(), g[b67].max()], s11_67=db(s11)[b67].max(), s22_67=db(s22)[b67].max(), s12_max=db(s12).max(), mu_dm_200G=mu(*w[1:]).min(), mu_cm_200G=mu(*c[1:]).min(), scc21_max=db(c[2]).max(), gd_ps=[gd[(f > 2e9) & b67].min(), gd[(f > 2e9) & b67].max()])
        f, eo, v, _ = J["ac"].result(); np.savez(RES+"/eo.npz", f=f, eo=eo, v=v); S.update(eo_bw_GHz=bw(f, eo), pad_bw_GHz=bw(f, v))
        st = J["st"].result(); np.savez(RES+"/static.npz", **{a: st[a] for a in ("vid", "vod", "op", "on")}); S["static"] = {a: float(x) for a, x in st.items() if np.ndim(x) == 0}; S["states"] = J["states"].result()
        for n in ("nrz53", "nrz64", "nrz80", "pam53", "over"):
            r = J[n].result(); k = r['t'] > 12*r['T']; e = eye_metrics(r); np.savez(RES+f"/{n}.npz", **{a: r[a] for a in ("t", "vod", "vop", "von", "P", "T", "lv")}, vj_min=r['J'].min(1), vj_max=r['J'].max(1), delay=e[2])
            S[n] = dict(Vpad_ppd=np.ptp(r['vod'][k]), Vj_min=r['J'].min(), Vj_max=r['J'].max(), eye=e[0]*(1 if n != "pam53" else 3), ER_dB=e[1])
        D("main", S)
