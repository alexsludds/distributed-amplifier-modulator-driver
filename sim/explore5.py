"""Built-in CTLE (series R-C across emitter degeneration): driver flatness, E/O bandwidth, PAM4 eye"""
from tb_mzm import *
from concurrent.futures import ThreadPoolExecutor
import itertools
db=lambda x:20*np.log10(abs(x))
def go(k):
    try:
        f,s11,s21,s22,_=sparam(100e9,50,**k); f2,eo,v,_=ac(**k); r=tran(53.125e9,130,4,0.9,**k); e=eye_metrics(r)
        return f"S11 {db(s11)[f<67e9].max():.1f} gain {db(s21)[0]:.1f} pk {db(s21).max()-db(s21)[0]:+.1f} dip {(db(s21)-db(s21)[0])[f<67e9].min():.1f} EO {bw(f2,eo):.0f}G EO@30 {(db(eo)-db(eo)[0])[29]:.1f} PAM4 {e[0]*3:.2f} ER {e[1]:.1f}"
    except Exception as ex: return "ERR"+str(ex)[-80:]
if __name__=="__main__":
    cs=[dict()]+[dict(Rz=float(r),Cz=c*1e-15,Cde=d*1e-15) for r,c,d in itertools.product((30,45,60),(120,160,200),(14,20))]
    for c,r in zip(cs,ThreadPoolExecutor(8).map(go,cs)): print({k:(v if v>1 else round(v*1e15)) for k,v in c.items()},r)
