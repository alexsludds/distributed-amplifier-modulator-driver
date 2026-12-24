"""Export the upper-half passive unit cell (one pitch, x -110..110, y 0..118) from the tapeout GDS as polygons for openEMS."""
import json, os, klayout.db as db
H = os.path.dirname(os.path.abspath(__file__)); ly = db.Layout(); ly.read(H+"/../layout/out/da_mzm_driver.gds"); t = ly.top_cell()
xc = 770.; bx = db.DBox(xc-110, 0, xc+110, 118); out = {}
def reg(l): return db.Region(t.begin_shapes_rec_touching(ly.layer(l, 0), bx)).merged() & db.Region(bx.to_itype(.001))
m1 = reg(8); big = max(m1.each(), key=lambda p: p.area()); gnd = db.Region(big)
# device area: substrate/collector plane is close to Metal1 level -> treat as ground reference
gnd += db.Region(db.DBox(xc-14, 0, xc+14, 26).to_itype(.001)); gnd.merge()
R = dict(M1=gnd, M5=reg(67), TM1=reg(126), TM2=reg(134))
box = lambda *a: db.Region(db.DBox(*a).to_itype(.001))
# keep RF nets + shield only: base tap (M5), collector riser (TM1), shields
R["M5"] = R["M5"] & (box(xc-12, 5, xc-5.5, 32)+box(xc-110, 50, xc+110, 64))
R["TM1"] = R["TM1"] & (box(xc-12, 27, xc-9, 33)+box(xc-6, 19, xc+6, 90)+box(xc-110, 50, xc+110, 64))
for k, r in R.items():
    r = r.merged(); r.move(int(-xc*1000), 0); out[k] = [[[p.x/1000, p.y/1000] for p in q.each_point_hull()] for q in r.decompose_trapezoids_to_region().each()]
sh = [[q.bbox().left/1000-xc, q.bbox().right/1000-xc] for q in (reg(133) & box(xc-110, 50, xc+110, 64)).sized(1200).merged().each()]
out["shield_via_x"] = sh; json.dump(out, open(H+"/cell.json", "w")); print({k: len(v) for k, v in out.items()}, sh)
