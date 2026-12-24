"""fT / Ccb / current-density characterisation of npn13G2 and npn13G2v."""
import numpy as np, sys
from concurrent.futures import ThreadPoolExecutor
from ng import run, lib
def pt(a):
    dev,par,ic,vcb,T=a
    net=f"""{lib()}
.temp {T}
.option rshunt=1e12
X1 c b 0 0 {dev} {par}
Bset b0 0 V='v(x)'
Ib 0 b dc 0 ac 1
Lb b x 1
Bx x 0 V='0.9+ v(i)'
Vc c b2 {vcb}
Eb2 b2 0 b 0 1
Gi 0 i VALUE='({ic}-i(Vc)*-1)*0.0'
"""
    # simple approach: force Ic by feedback
    net=f"""{lib()}
.temp {T}
X1 c b 0 0 {dev} {par}
Vcb c b1 {vcb}
Lcb b1 b 1
Cc c 0 1
Ie0 0 b dc {ic} ac 0
Iac 0 b dc 0 ac 1
"""
    # diode-like connection: total current Ic+Ib = ic; at AC, C->gnd, B driven by current
    d=run(net,"ac lin 1 5e9 5e9",["vr(b)","vi(b)","mag(i(Vcb))","real(v(b))"])
    return d
def ftrun(dev,par,ic,vcb,T=60):
    net=f"""{lib()}
.temp {T}
X1 c b 0 0 {dev} {par}
Vcb c b1 {vcb}
Lcb b1 b 1
Cc c cx 1
Vm cx 0 0
Ie0 0 b dc {ic} ac 1
"""
    d=run(net,"ac lin 1 10e9 10e9",["vr(b)","vi(b)","real(i(Vm))","imag(i(Vm))"])
    h=abs(d[3]+1j*d[4]); 
    return h*10
if __name__=="__main__":
    ex=ThreadPoolExecutor(10)
    for dev,par,L in [("npn13G2","Nx=4",3.6),("npn13G2v","Nx=4 le=2.5e-6",10)]:
        for vcb in (0,1,2):
            js=np.array([.1,.2,.35,.5,.7,1,1.3,1.7,2.2,3])*(1 if dev=="npn13G2" else .7)
            r=list(ex.map(lambda j:ftrun(dev,par,j*1e-3*L,vcb),js))
            print(dev,"VCB",vcb,"  ".join(f"{j:.2f}:{f:.0f}" for j,f in zip(js,r)),"(mA/um : fT GHz)")
