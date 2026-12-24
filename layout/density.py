"""global density per layer inside the seal ring outline (drawing + filler datatypes)"""
import klayout.db as db, sys
ly=db.Layout(); ly.read(sys.argv[1]); t=ly.top_cell(); A=db.Region(t.bbox()).area()
b=db.Region(t.begin_shapes_rec(ly.layer(39,4))).bbox(); b=b if not b.empty() else t.bbox(); A=b.area()
for n,l in dict(Activ=1,GatPoly=5,M1=8,M2=10,M3=30,M4=50,M5=67,TM1=126,TM2=134).items():
    r=db.Region(t.begin_shapes_rec(ly.layer(l,0)))+db.Region(t.begin_shapes_rec(ly.layer(l,22))); print(n, "%.1f%%"%(100*r.merged().area()/A))
