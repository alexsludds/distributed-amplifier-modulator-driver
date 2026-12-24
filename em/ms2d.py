"""2-D quasi-static solver for (coupled) TopMetal lines over a ground plane, SG13G2 stack.
C from finite-difference Laplace with dielectrics, L from the air-filled C, R from sheet
resistance + incremental-inductance skin loss. um / F/m / H/m."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
Z={'M1':(1.04,1.46),'M2':(2.0,2.49),'M3':(3.03,3.52),'M4':(4.06,4.55),'M5':(5.09,5.58),'TM1':(6.43,8.43),'TM2':(11.23,14.23)}
SIG={'M1':2.164e7,'M3':2.319e7,'TM1':2.78e7,'TM2':3.03e7}
E0=8.854e-12; MU0=4e-7*np.pi; C0=2.998e8
def grid(pts,hmin,hmax,g=1.25):
    pts=sorted(set(np.round(pts,4))); out=[pts[0]]
    for a,b in zip(pts[:-1],pts[1:]):
        L=b-a; h=[];lo=hi=hmin;s=0;l=[];r=[]
        while s<L:
            if len(l)<=len(r): l.append(min(lo,hmax)); s+=l[-1]; lo*=g
            else: r.append(min(hi,hmax)); s+=r[-1]; hi*=g
        h=np.array(l+r[::-1])*L/s; out+=list(a+np.cumsum(h))
    return np.array(out)
def solve(conds,gtop,xmax=120,ymax=80,hmin=.2,inset=0.0,air=False,gnds=()):
    """conds: list of (x0,x1,layer). gtop: top z of ground plane. Returns C matrix F/m."""
    rects=[(x0+inset,x1-inset,Z[l][0]+inset,Z[l][1]-inset) for x0,x1,l in conds]
    grects=[(x0+inset,x1-inset,Z[l][0]+inset,Z[l][1]-inset) for x0,x1,l in gnds]
    y0=gtop-inset
    xs=[-xmax,xmax]+[v for r in rects+grects for v in r[:2]]
    ys=[y0,15.73,16.13,ymax]+[v for r in rects+grects for v in r[2:]]
    x=grid(xs,hmin,6);y=grid([v for v in ys if v>=y0],hmin,5)
    nx,ny=len(x),len(y); yc=(y[1:]+y[:-1])/2
    er=np.where(yc<15.73,4.1,np.where(yc<16.13,6.6,1.0)) if not air else np.ones(ny-1)
    er=np.repeat(er[None,:],nx-1,0)
    dx=np.diff(x);dy=np.diff(y)
    # edge conductances
    gx=np.zeros((nx-1,ny)); gx[:,:-1]+=er*dy/2/dx[:,None]; gx[:,1:]+=er*dy/2/dx[:,None]
    gy=np.zeros((nx,ny-1)); gy[:-1,:]+=er*dx[:,None]/2/dy; gy[1:,:]+=er*dx[:,None]/2/dy
    idx=np.arange(nx*ny).reshape(nx,ny)
    a=np.r_[idx[:-1,:].ravel(),idx[:,:-1].ravel()];b=np.r_[idx[1:,:].ravel(),idx[:,1:].ravel()];g=np.r_[gx.ravel(),gy.ravel()]
    G=sp.coo_matrix((np.r_[g,g,-g,-g],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(nx*ny,)*2).tocsr()
    tag=-np.ones((nx,ny),int); tag[:,0]=0
    def mark(r,t):
        tag[np.ix_((x>=r[0]-1e-6)&(x<=r[1]+1e-6),(y>=r[2]-1e-6)&(y<=r[3]+1e-6))]=t
    for r in grects: mark(r,0)
    for i,r in enumerate(rects): mark(r,i+1)
    t=tag.ravel(); free=np.where(t<0)[0]; fix=np.where(t>=0)[0]
    lu=sla.splu(G[free][:,free].tocsc()); n=len(rects); C=np.zeros((n,n))
    for j in range(n):
        v=np.zeros(nx*ny); v[t==j+1]=1; v[free]=lu.solve(-(G[free][:,fix]@v[fix])); q=G@v
        for i in range(n): C[i,j]=q[t==i+1].sum()*E0
    return (C+C.T)/2
def rlgc(conds,gtop,sig_g=2.164e7,tg=.42,f0=30e9,**k):
    C=solve(conds,gtop,**k); L=np.linalg.inv(solve(conds,gtop,air=True,**k))*MU0*E0
    d=np.sqrt(1/(np.pi*f0*MU0*3e7))*1e6; ins=min(d/2,.35)   # recession of delta/2
    L2=np.linalg.inv(solve(conds,gtop,air=True,inset=ins,**k))*MU0*E0
    Rs=2*np.pi*f0*(L2-L)*(d/2/ins)
    Rdc=np.array([1/(SIG[l]*(x1-x0)*(Z[l][1]-Z[l][0])*1e-12) for x0,x1,l in conds])
    return C,L,Rdc,Rs
def modes(C,L):
    # symmetric pair: odd (differential half) mode
    Lo=L[0,0]-L[0,1];Co=C[0,0]-C[0,1];Le=L[0,0]+L[0,1];Ce=C[0,0]+C[0,1]
    return np.sqrt(Lo/Co),np.sqrt(Le/Ce),Lo,Co
if __name__=="__main__":
    for lay in ("TM2",):
      for w in (3,5,8,12):
        for s in (12,30):
            C,L,Rdc,Rs=rlgc([(-s/2-w,-s/2,lay),(s/2,s/2+w,lay)],1.46)
            zo,ze,Lo,Co=modes(C,L)
            print(lay,w,s,f"Zodd {zo:.1f} Zeven {ze:.1f} Lo {Lo*1e6:.3f} pH/um Co {Co*1e9:.4f} fF/um Rdc {Rdc[0]/1e3:.2f} ohm/mm R30G {(Rs[0,0]-Rs[0,1])/1e3:.2f} ohm/mm")
