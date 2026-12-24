"""bare PCell GDS for each HBT (to remove device-internal metal from the wiring extraction)"""
import os,sys; sys.argv=["x"]; H=os.path.dirname(os.path.abspath(__file__))
import klayout.db as db
K=os.environ.get("PDK_ROOT_IHP",os.path.expanduser("~/eda/IHP-Open-PDK"))+"/ihp-sg13g2/libs.tech/klayout"; sys.path[:0]=[K+"/python",K+"/python/pycell4klayout-api/source/python"]
t=db.Technology.create_technology("sg13g2"); t.load(K+"/tech/sg13g2.lyt"); import sg13g2_pycell_lib
for nm,p,lab in (("npn13G2",dict(Nx=6),[("b","M1",4.6,-1.14),("c","M1",4.6,1.24),("e","M2",4.6,0)]),("npn13G2V",dict(Nx=5,le="5u"),[("b","M1",8.5,1.8),("c","M1",8.5,9.4),("e","M2",8.5,5.6)])):
    ly=db.Layout(); ly.dbu=.001; ly.technology_name="sg13g2"; c=ly.create_cell("dev"); q=ly.create_cell(nm,"SG13_dev",p); c.insert(db.DCellInstArray(q.cell_index(),db.DTrans())); c.flatten(True); c.shapes(ly.layer(63,0)).clear()
    for net,l,x,y in lab:
        n=dict(M1=8,M2=10)[l]; c.shapes(ly.layer(n,2)).insert(db.DBox(x-.1,y-.1,x+.1,y+.1)); c.shapes(ly.layer(n,25)).insert(db.DText(net,x,y))
    o=db.SaveLayoutOptions(); o.write_context_info=False; ly.prune_subcells(c.cell_index(),-1) if 0 else None; o.add_cell(c.cell_index()) if 0 else None; ly.write(H+f"/out/pex/dev_{nm}.gds",o)
