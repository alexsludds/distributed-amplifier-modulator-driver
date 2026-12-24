"""Static large-signal transfer: swing, THD, junction reverse bias, HBT stress."""
from da import *
from concurrent.futures import ThreadPoolExecutor
def dc(vmax=1.2, **k):
    net,p=core(**k); N=p['N']; m=(N+1)//2
    drv=f"""Vd d 0 0
Esp sp 0 VALUE='{p['Vb']}+v(d)/2'
Esn sn 0 VALUE='{p['Vb']}-v(d)/2'
Rsp sp ip0 50
Rsn sn in0 50
RLp op{N+1} vtt {p['RL']}
RLn on{N+1} vtt {p['RL']}
"""
    r=run(net+"\n"+drv,f"dc Vd {-vmax} {vmax} {vmax/60}",
      [f"v(op{N+1})",f"v(on{N+1})","v(ip0)-v(in0)",f"v(op{m})-v(mn{m})",f"v(op{m})-v(vc{m}n)",f"v(mn{m})-v(en{m})","0-i(Vtt)","0-i(Vcas)",f"v(t{m})",f"v(ip{m})-v(mp{m})"])
    return r,p
def rep(r):
    vid=r[:,3];vod=r[:,1]-r[:,2];g=np.gradient(vod,vid);i0=len(vid)//2
    # vin to get 4 Vppd, THD there
    A=np.interp(2.0,vod[i0:],vid[i0:]) if vod.max()>2 else np.nan
    th=np.arange(256)/256*2*np.pi; y=np.interp(A*np.sin(th),vid,vod) if A==A else th*0; F=abs(np.fft.rfft(y))
    thd=np.sqrt((F[2:8]**2).sum())/F[1] if A==A else np.nan
    # output range at 4 Vppd
    w=abs(vid)<=A if A==A else vid<9
    return dict(gain_dB=20*np.log10(g[i0]),sat_Vppd=2*vod.max(),Vin4=2*A,THD4=100*thd,Vout_q=r[i0,1],Vmin4=r[w,1].min(),Vmax4=r[w,1].max(),VCEq=r[i0,4],VCEmax=r[:,4].max(),VCBmin=r[w,5].min(),VCBmax=r[:,5].max(),VCE1=r[i0,6],Vtail=r[i0,9],VBC1max=r[:,10].max(),Ivtt=r[i0,7]*1e3)
if __name__=="__main__":
    B=dict(dev="npn13G2v",nxc=5,lec=5,lo=300,li=300)
    cs=[dict(VTT=5.2,Vcas=2.6,Vb=1.7),dict(VTT=4.8,Vcas=2.5,Vb=1.6),dict(VTT=4.5,Vcas=2.4,Vb=1.6),dict(VTT=5,Vcas=2.5,Vb=1.6,I=13.5e-3),dict(VTT=5,Vcas=2.5,Vb=1.6,I=13.5e-3,RE=36)]
    for c,r in zip(cs,ThreadPoolExecutor(6).map(lambda c:dc(**{**B,**c}),cs)):
        print(c); print("   "+"  ".join(f"{a}={b:.2f}" for a,b in rep(r[0]).items()))
