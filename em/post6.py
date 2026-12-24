"""Tap parasitics from the 6-port unit cell (ports: in_l in_r out_l out_r base coll)."""
import numpy as np, json, os
H=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(H+"/lines_em.json")); C0=np.array(D["C"]); L0=np.array(D["L"])
r={k:np.load(f"{H}/res_cell_{k}.npz") for k in (1,3,5,6)}; f=r[1]["f"]; S=np.zeros((len(f),6,6),complex)
S[:,:,0]=r[1]["S"].T; S[:,:,2]=r[3]["S"].T; S[:,:,4]=r[5]["S"].T; S[:,:,5]=r[6]["S"].T
# missing columns 2,4 (right-hand ports) from reciprocity + the measured rows; remaining entries by near left/right symmetry
for a,b in ((1,0),(3,2)):
    for i in (0,2,4,5): S[:,i,a]=S[:,a,i]
    S[:,a,a]=S[:,b,b]
S[:,1,3]=S[:,3,1]=S[:,0,2]
i=np.argmin(abs(f-6e9)); w=2*np.pi*f[i]; I=np.eye(6); Y=np.linalg.inv(I+S[i])@(I-S[i])/50; Z=np.linalg.inv(Y)
IN,OUT=[0,1,4],[2,3,5]; Ct=lambda a,b: Y[np.ix_(a,b)].sum().imag/w
print("C_in total %.2f fF (line %.2f) -> base tap %.2f fF"%(Ct(IN,IN)*1e15,C0[0,0]*220e-6*1e15,(Ct(IN,IN)-C0[0,0]*220e-6)*1e15))
print("C_out total %.2f fF (line %.2f) -> collector riser %.2f fF"%(Ct(OUT,OUT)*1e15,C0[1,1]*220e-6*1e15,(Ct(OUT,OUT)-C0[1,1]*220e-6)*1e15)); print("C_in-out %.3f fF"%(-Ct(IN,OUT)*1e15))
Lb=1/(-Y[4,4].imag*w); Lc=1/(-Y[5,5].imag*w); par=lambda L:(1/(1/L[0]+1/L[1]))
xb=(-10.7+110)/220; xc=.5
print("L base tap %.1f pH, L collector riser %.1f pH"%((Lb-L0[0,0]*220e-6*xb*(1-xb))*1e12,(Lc-L0[1,1]*220e-6*xc*(1-xc))*1e12))
v=dict(Cwb_em=(Ct(IN,IN)-C0[0,0]*220e-6).real,Cwo_em=(Ct(OUT,OUT)-C0[1,1]*220e-6).real,Cio=-Ct(IN,OUT).real,Lbase=float(Lb-L0[0,0]*220e-6*xb*(1-xb)),Lriser=float(Lc-L0[1,1]*220e-6*.25)); json.dump({k:float(x) for k,x in v.items()},open(H+"/taps_em.json","w"))
