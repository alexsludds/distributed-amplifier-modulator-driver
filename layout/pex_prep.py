"""Cut one gain cell with surrounding ground plane (x +-108, |y|<100) out of the top GDS and label nets for Magic PEX."""
import os, klayout.db as db
H=os.path.dirname(os.path.abspath(__file__))+"/out"; ly=db.Layout(); ly.read(H+"/da_mzm_driver.gds"); t=ly.top_cell()
xc=770.; bx=db.DBox(xc-108,-100,xc+108,100)
t.flatten(True); n=db.Layout(); n.dbu=.001; c=n.create_cell("pexcell"); ib=bx.to_itype(.001)
for l in ly.layer_indexes():
    i=ly.get_info(l)
    if i.datatype==0 and i.layer!=63: c.shapes(n.layer(i.layer,0)).insert(db.Region(t.begin_shapes_rec_touching(l,bx)) & db.Region(ib))
c.transform(db.DTrans(-xc,0))
num=dict(M1=8,M2=10,M3=30,M5=67,TM1=126,TM2=134)
for net,lay,x,y in [("ip","TM2",50,30),("in","TM2",50,-30),("on","TM2",50,85),("op","TM2",50,-85),("mp","M2",0,11),("mn","M2",0,-11),("ep","M2",0,5.5),("en","M2",0,-5.5),("t","M2",0,0),("vbp","TM1",12,13),("vbn","TM1",12,-13),("vbt","M1",-49.5,-1.2),("et","M2",-30,-2),("gnd","M1",60,85)]:
    for d in (2,25): 
        if d==2: c.shapes(n.layer(num[lay],2)).insert(db.DBox(x-.2,y-.2,x+.2,y+.2))
        else: c.shapes(n.layer(num[lay],25)).insert(db.DText(net,x,y))
opt=db.SaveLayoutOptions(); opt.write_context_info=False; n.write(H+"/pex/pexcell.gds",opt); print(c.dbbox())
