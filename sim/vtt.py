"""Supply study: how far can VTT drop? driver swing/linearity/bandwidth and modulator bandwidth, bias and efficiency vs VTT, VCAS, VBB."""
import sys
from final import *
F = dict(corner="bcs", T=0, k_r=.9, k_c=.9); SL = dict(corner="wcs", T=100, k_r=1.1, k_c=1.1)
def pt(c):
    k = dict(VTT=c[0], VCAS=c[1], VBB=c[2], **(c[3] if len(c) > 3 else {}))
    try:
        s = static(**k); f, s11, s21, s22, s12 = sparam(120e9, 60, **k); f2, eo, v, _ = ac(80e9, 80, **k)
        return dict(vo=s["Vout_q"], sat=s["sat_vppd"], thd=s["thd_4vppd"], thd3=s["thd_3vppd"], P=s["P_mW"], I=s["Ivtt_mA"], vcbmin=s["VCB_cas_min4"], vce=s["VCE_cas_pk4"], vcein=s["VCE_in_q"], tail=s["Vtail_CE"], g=db(s21)[0], bw=bw(f, s21), pk=db(s21).max()-db(s21)[0], s22=db(s22)[f < 50e9].max(), mu=mu(s11, s21, s22, s12).min(), eo=bw(f2, eo))
    except Exception as e: return dict(err=str(e)[-60:])
def show(cs):
    for c, r in zip(cs, ThreadPoolExecutor(10).map(pt, cs)): print(c[:3], " ".join(f"{a}={b:.2f}" if not isinstance(b, str) else b for a, b in r.items()), flush=True)
if __name__ == "__main__":
    show([(a, b, c) for a in (5., 4.7, 4.4, 4.1, 3.8) for b, c in ((2.5, 1.65), (2.35, 1.65), (2.35, 1.55), (2.2, 1.5))])
