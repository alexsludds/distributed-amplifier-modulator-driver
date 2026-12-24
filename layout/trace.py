"""Find how two points are shorted: trace.py LAYER x0 y0 LAYER x1 y1 (prints the chain of merged shapes)."""
import klayout.db as db, sys, os
H=os.path.dirname(os.path.abspath(__file__)); ly=db.Layout(); ly.read(H+"/out/da_mzm_driver.gds"); t=ly.top_cell()
N=dict(M1=8,M2=10,M3=30,M4=50,M5=67,TM1=126,TM2=134); V=[("M1",19,"M2"),("M2",29,"M3"),("M3",49,"M4"),("M4",66,"M5"),("M5",125,"TM1"),("TM1",133,"TM2")]
mim=db.Region(t.begin_shapes_rec(ly.layer(36,0)))
R={k:db.Region(t.begin_shapes_rec(ly.layer(v,0))).merged() for k,v in N.items()}
VR={v:(db.Region(t.begin_shapes_rec(ly.layer(v,0)))-(mim if v==125 else db.Region())) for _,v,_ in V}
def at(l,x,y): return [p for p in R[l].each() if p.inside(db.Point(int(x*1000),int(y*1000)))][0]
a=sys.argv; A=(a[1],at(a[1],float(a[2]),float(a[3]))); B=(a[4],at(a[4],float(a[5]),float(a[6])))
par={(A[0],str(A[1])):None}; fr=[A]
while fr:
    nx=[]
    for l,p in fr:
        for lo,v,hi in V:
            for m,o in ((lo,hi),(hi,lo)):
                if m!=l: continue
                vs=VR[v]&db.Region(p)
                for q in R[o].interacting(vs).each():
                    k=(o,str(q))
                    if k in par: continue
                    c=(vs&db.Region(q)); par[k]=(l,p,c.bbox().center().to_dtype(.001) if c.count()<200 else next(c.each()).bbox().center().to_dtype(.001)); nx.append((o,q))
                    if k==(B[0],str(B[1])):
                        while k and par[k]:
                            l_,p_,c_=par[k]; print(k[0],"<-",l_,p_.bbox().to_dtype(.001),"via at",c_); k=(l_,str(p_))
                        sys.exit()
    fr=nx
print("not connected")
