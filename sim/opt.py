"""Optimise line geometry / peaking for flat gain, match and group delay (about a minute)."""
from design import *
from concurrent.futures import ThreadPoolExecutor
import sys, time
BND=dict(pitch=(190,270),wi=(3,8),wo=(4,8),Cde=(0,45e-15),Lstub=(26e-12,34e-12),Rcb=(.5,3),Rbt=(42,50),Rt=(44,52))
FIX=dict(Cwo=9e-15,Cwm=6e-15,Cwb=6e-15)
db=lambda x:20*np.log10(abs(x)+1e-9)
def cost(k,full=False):
    try: f,s11,s21,s22,_=sparam(80e9,40,**k)
    except Exception: return 1e3
    g=db(s21); m=(f<=60e9); gd=-np.gradient(np.unwrap(np.angle(s21)),f)/2/np.pi*1e12
    c=3*np.maximum(0,abs(g[m]-g[0]+.6)-.6).max()+2*max(0,g.max()-g[0]-.2)+.5*max(0,g[0]-3-g[-1])+.35*max(0,db(s11)[m].max()+13)+.35*max(0,db(s22)[m].max()+13)+.15*np.ptp(gd[(f>3e9)&m])
    c+=1.5*max(0,12.4-g[0])
    c+=.004*(k['pitch']-190)
    return c
def main(fix,sec=45,seed=1):
    r=np.random.default_rng(seed); keys=list(BND); lo,hi=np.array([BND[k] for k in keys]).T
    mk=lambda x:{**FIX,**fix,**{k:(round(v*2)/2 if k in("wi","wo") else round(v/5)*5. if k=="pitch" else v) for k,v in zip(keys,x)}}
    n=24; X=lo+(hi-lo)*r.random((n,len(keys))); [lines(o,i,fix.get('yo',80.),fix.get('yi',40.),fix.get('ysh',60.)) for o in np.arange(4,8.1,.5) for i in np.arange(3,8.1,.5)]; t0=time.time()
    with ThreadPoolExecutor(4) as ex:
        F=np.array(list(ex.map(lambda x:cost(mk(x)),X)))
        while time.time()-t0<sec:
            b=X[F.argmin()]; T=[]
            for i in range(n):
                a,c,d=X[r.choice(n,3,False)]; v=np.clip(X[i]+.6*(b-X[i])+.6*(a-c),lo,hi); T.append(np.where(r.random(len(keys))<.85,v,X[i]))
            G=np.array(list(ex.map(lambda x:cost(mk(x)),T)))
            for i in range(n):
                if G[i]<F[i]: X[i],F[i]=T[i],G[i]
    k=mk(X[F.argmin()]); return F.min(),k
if __name__=="__main__":
    fix=eval("dict(%s)"%(sys.argv[1] if len(sys.argv)>1 else ""))
    F,k=main(fix); f,s11,s21,s22,s12=sparam(100e9,50,**k)
    print(f"{F:.2f}",{a:(round(v,2) if v>1e-6 else float(f"{v:.3g}")) for a,v in k.items() if a not in FIX or a in fix}); print("  ",summ(f,s11,s21,s22)); print("   S21",np.round(db(s21)[[0,2,4,9,14,19,24,29,34,39,49]],1))
