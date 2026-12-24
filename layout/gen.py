"""SG13G2 distributed MZM driver layout generator (KLayout Python + IHP PCells) and LVS reference netlist."""
import sys, os
K = os.environ.get("PDK_ROOT_IHP", os.path.expanduser("~/eda/IHP-Open-PDK")) + "/ihp-sg13g2/libs.tech/klayout"
sys.path[:0] = [K+"/python", K+"/python/pycell4klayout-api/source/python"]
import klayout.db as db
_t = db.Technology.create_technology("sg13g2"); _t.load(K+"/tech/sg13g2.lyt")
_o = os.dup(1); os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
import sg13g2_pycell_lib
os.dup2(_o, 1)
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE+"/out"; os.makedirs(OUT, exist_ok=True)
L = dict(Activ=1, GatPoly=5, Cont=6, M1=8, M2=10, M3=30, M4=50, M5=67, TM1=126, TM2=134, V1=19, V2=29, V3=49, V4=66, TV1=125, TV2=133, pSD=14, MIM=36, Vmim=129, Passiv=9)
ORDER = ["M1", "M2", "M3", "M4", "M5", "TM1", "TM2"]
VIA = {("M1", "M2"): ("V1", .19, .29, .06), ("M2", "M3"): ("V2", .19, .29, .06), ("M3", "M4"): ("V3", .19, .29, .06), ("M4", "M5"): ("V4", .19, .29, .06),
       ("M5", "TM1"): ("TV1", .42, .42, .43), ("TM1", "TM2"): ("TV2", .90, 1.06, .5)}
PITCH, N = 220., 8
YI, YO, YS, WI, WO = 30., 85., 57., 3., 5.
XL, XR = 0., N*PITCH                      # line section start / end
ly = db.Layout(); ly.dbu = .001; ly.technology_name = "sg13g2"
li = {k: ly.layer(v, 0) for k, v in L.items()}
g5 = lambda v: round(v*200)/200
def box(x0, y0, x1, y1): return db.DBox(g5(min(x0, x1)), g5(min(y0, y1)), g5(max(x0, x1)), g5(max(y0, y1)))
class C:
    def __init__(s, name): s.c = ly.create_cell(name); s.gnd = db.Region()   # gnd: M1 shapes allowed to touch the plane
    def r(s, lay, x0, y0, x1, y1, gnd=False):
        b = box(x0, y0, x1, y1)
        if gnd and lay == "M1": s.gnd.insert(b.to_itype(.001))
        s.c.shapes(li[lay]).insert(b)
    def poly(s, lay, pts, w):
        """horizontal - 45deg - horizontal trace with all vertices on the 5 nm grid"""
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts; k = g5(w/2*.41421)*(1 if y2 < y1 else -1); h = w/2
        s.c.shapes(li[lay]).insert(db.DPolygon([db.DPoint(g5(x), g5(y)) for x, y in [(x0, y0+h), (x1+k, y1+h), (x2+k, y2+h), (x3, y3+h), (x3, y3-h), (x2-k, y2-h), (x1-k, y1-h), (x0, y0-h)]]))
    def vias(s, a, b, x0, y0, x1, y1):
        v, sz, sp, enc = VIA[(a, b)]
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        nx, ny = [int((d-2*enc+sp+1e-6)//(sz+sp)) for d in (x1-x0, y1-y0)]
        assert nx > 0 and ny > 0, (a, b, x0, y0, x1, y1)
        px = py = sz+sp; ox = g5((x0+x1)/2-(nx*sz+(nx-1)*sp)/2); oy = g5((y0+y1)/2-(ny*sz+(ny-1)*sp)/2)
        for i in range(nx):
            for j in range(ny): s.r(v, ox+i*px, oy+j*py, ox+i*px+sz, oy+j*py+sz)
        return nx*ny
    def stack(s, a, b, x0, y0, x1, y1, gnd=False):
        i, j = ORDER.index(a), ORDER.index(b)
        for k in range(i, j+1): s.r(ORDER[k], x0, y0, x1, y1, gnd)
        for k in range(i, j): s.vias(ORDER[k], ORDER[k+1], x0, y0, x1, y1)
    def inst(s, name, p, x, y, rot=0, mir=False):
        c = ly.create_cell(name, "SG13_dev", p); assert c, name
        s.c.insert(db.DCellInstArray(c.cell_index(), db.DTrans(rot, mir, g5(x), g5(y)))); return c
    def res(s, x, y, w, l, rot=0): return s.inst("rppd", dict(w=f"{w}u", l=f"{l}u", Calculate="R"), x, y, rot)
    def mim(s, x, y, w, l): return s.inst("cmim", dict(w=f"{w}u", l=f"{l}u", Calculate="C"), x, y)
    def ring(s, x0, x1, y0, y1):
        """substrate-ring contacts on a vertical Activ strip x0..x1, with ground M1"""
        s.r("M1", x0-.1, y0, x1+.1, y1, True); xc = (x0+x1)/2; n = int((y1-y0-.3)//.4)
        for i in range(n): s.r("Cont", xc-.08, y0+.15+i*.4, xc+.08, y0+.31+i*.4)
R = dict(RE=(12., 1.21), RT=(20., .66), REQ=(5., .595), RSN=(12., .5), RCC=(8., .5), RBT=(2., .5), RB=(50., 8.38), RI=(20., 3.58), RTR=(4., .655), RBH=(2., 7.42))
M = dict(CB=(50., 12.), CDE=(5.2, 5.2), CEQ=(21.2, 6.2), CSN=(16.3, 16.3), CT=(18.3, 18.3), CZ=(88., 32.), CV=(26., 22.))
if os.environ.get("CDE"): M["CDE"] = (float(os.environ["CDE"]),)*2

# ---------------------------------------------------------------- half cell (upper: IN at +YI, OUT at +YO)
h = C("half")
h.res(-6, 1.9, *R["RE"]); re_t = 1.9+R["RE"][1]
h.r("M1", -5.98, 0, 5.98, 1.83); h.r("M2", -5.98, 0, 5.98, 1.8); h.vias("M1", "M2", -5.98, .1, 5.98, 1.7)                    # tail node
h.r("M1", -5.98, re_t+.07, 5.98, re_t+1.0); h.vias("M1", "M2", -5.98, re_t+.07, 5.98, re_t+1.0)
qy = 7.6; h.inst("npn13G2", dict(Nx=6), -4.625, qy)
h.r("M2", -5.98, re_t+.05, 5.98, 4.9); h.r("M2", -5.37, 4., 5.37, qy+.77)                                                   # emitter
h.ring(-4.625-3.05, -4.625-2.55, qy-2.9, qy+3.2); h.ring(-4.625+11.8, -4.625+12.3, qy-2.9, qy+3.2)
# base tap: M1 strip -> M5 riser -> IN
h.r("M1", -6.8, qy-1.26, -5.5, qy-1.02); h.stack("M1", "M5", -6.8, qy-2.1, -5.8, qy-1.02)
h.r("M5", -11.4, qy-2.1, -5.8, qy-1.0); h.r("M5", -11.4, qy-2.1, -10.0, YI+1); h.stack("M5", "TM2", -11.7, YI-1.0, -9.7, YI+1.0)
# Q1 collector -> cascode emitter
h.r("M1", -5.55, qy+1.02, 5.55, qy+2.1); h.r("M2", -5.55, qy+1.4, 5.55, 14.); h.vias("M1", "M2", -5.55, qy+1.4, 5.55, qy+2.1)
cy = 10.9; h.inst("npn13G2V", dict(Nx=5, le="5u"), -8.55, cy)
h.ring(-8.25, -7.75, cy+.5, cy+10.7); h.ring(7.75, 8.25, cy+3., cy+10.7)
# cascode base -> 0.9 pF MIM (M5 plate = ground)
h.r("M1", 5.0, cy+1.45, 7., cy+2.1); h.r("M1", 6.2, cy+.3, 9., cy+2.4); h.stack("M1", "TM1", 6.6, cy+.3, 9.0, cy+2.4); h.r("TM1", 6.6, cy+.3, 12.5, cy+3.0)   # short, wide: loop inductance sets stability
bx, by = 10.5, 11.5; bw, bh = M["CB"]; h.mim(bx, by, bw, bh)
h.r("M5", bx-.6, by-.6, bx+bw+.6, by+bh+2.0); h.r("M5", bx+3, by-2.0, bx+bw+.6, by)
for y0, y1, xa in ((by+bh+.9, by+bh+2.0, bx), (by-2.0, by-.9, bx+3)): h.stack("M1", "M5", xa, y0, bx+bw, y1, True)
# bias feed resistor to VCAS rail (M3, y 49..52)
rx = bx+bw+3.0; h.r("TM1", bx+bw-3, by+3, rx+1.4, by+5.4); h.stack("M3", "TM1", rx-1.0, by+3, rx+1.4, by+5.4)
h.r("M3", rx-.8, by+3, rx+.8, 45.); h.res(rx-4, 46., *R["RCC"]); h.stack("M1", "M3", rx-2, 44.6, rx+2, 45.92); h.stack("M1", "M3", rx-2, 46.58, rx+2, 50.5)
# collector -> OUT (TM1 under IN and shield)
h.stack("M1", "TM1", -5.85, cy+9.1, 5.85, cy+10.9); h.r("TM1", -1., cy+9.2, 1., YO+1.5); h.stack("TM1", "TM2", -2., YO-1.9, 2., YO+1.9)
# emitter peaking capacitor (emitter = top plate, tail = bottom plate)
ds = M["CDE"][0]; dx, dy = 15., 5.; h.mim(dx-ds/2, dy-ds/2, ds, ds)
h.stack("M2", "TM1", 7.4, 3.4, 9.6, 5.6); h.r("M2", 5.2, 3.4, 9.6, 5.6); h.r("TM1", 7.4, 3.5, dx, 5.5); h.r("M5", dx-ds/2-.6, 0, dx+ds/2+.6, dy)

# built-in CTLE: 45 ohm + 200 fF from emitter to tail
wz, lz = R["REQ"]; xz = 22.5; h.res(xz, 2.6, wz, lz, 1)
h.r("TM1", dx, 3.5, 21.0, 5.5); h.stack("M1", "TM1", 19.2, 2.7, 21.0, 7.5); h.r("M1", 19.2, 2.7, xz-lz-.08, 7.5)
h.stack("M1", "TM1", 22.9, 2.7, 25., 7.5); h.r("M1", xz+.08, 2.7, 25., 7.5)
ew, eh = M["CEQ"]; h.mim(27., 1.7, ew, eh); h.r("TM1", 22.9, 3., 31., 7.); h.r("M5", dx, 0, 27.+ew+.6, 1.3)

# ---------------------------------------------------------------- full gain cell
u = C("gaincell")
u.c.insert(db.DCellInstArray(h.c.cell_index(), db.DTrans())); u.c.insert(db.DCellInstArray(h.c.cell_index(), db.DTrans(db.DTrans.M0)))
tx = -38.; u.inst("npn13G2", dict(Nx=10), tx, 0)
u.ring(tx-3.05, tx-2.55, .5, 3.); u.ring(tx-3.05, tx-2.55, -2.9, -1.6); u.ring(tx+19.2, tx+19.7, -2.9, 3.)
u.r("M1", tx-.9, 1.02, tx+17.5, 2.9); u.stack("M1", "M4", tx-.9, 1.75, tx+17.5, 2.9)
for m in ("M3", "M4"): u.r(m, tx-.9, -2.4, 6., 2.9); u.r(m, 5., -1.2, dx+1, 1.2)
u.stack("M2", "M4", -5.98, -1.2, 5.98, 1.2); u.stack("M4", "M5", dx-2, -1.2, dx+1, 1.2)
rw, rl = R["RT"]; ry = -6.2; u.res(tx+8.3-rw/2, ry, rw, rl)                                                                # tail degeneration
u.r("M2", tx-.9, ry+rl+.07, tx+17.5, .7); u.r("M1", tx-1.5, ry+rl+.07, tx+18.1, ry+rl+1.2); u.vias("M1", "M2", tx-.9, ry+rl+.1, tx+17.5, ry+rl+1.2)
u.r("M1", tx+8.3-rw/2+.1, ry-2.5, tx+8.3+rw/2-.1, ry-.1, True)
# tail base: 100R + 0.5pF to VBT rail (M3, y 62..65)
u.r("M1", -51., -1.7, -48., -.7); u.r("M1", -49., -1.26, tx-.9, -1.02); u.res(-50.5, 1.0, *R["RBT"])
u.r("M1", -50.4, -1.0, -48.6, .93); u.stack("M1", "M4", -50.4, 1.57, -48.6, 3.5); u.r("M4", -50.2, 2.0, -48.8, 65.); u.stack("M3", "M4", -50.5, 62., -48.5, 65.)
cw, ch = M["CT"]; u.mim(-72., -20., cw, ch); u.stack("M1", "TM1", -51., -3.6, -48., -.7); u.r("TM1", -56., -3.6, -48., -1.6)
u.r("M5", -72.6, -22.0, -72.+cw+.6, -19.); u.stack("M1", "M5", -72., -22., -72.+cw, -20.9, True)

# common-mode snubber: tail -> 13 ohm -> 0.4 pF -> ground (virtual ground in differential mode)
sw, sl = R["RSN"]; u.res(51., -sw/2, sw, sl, 1); u.r("M5", 46., -1.3, 50.4, 1.3); u.stack("M1", "M5", 48.6, -sw/2+.1, 51.-sl-.08, sw/2-.1)
u.stack("M1", "TM1", 51.08, -sw/2+.1, 53., sw/2-.1); u.r("TM1", 51.08, -sw/2+.1, 57., sw/2-.1); cs = M["CSN"][0]; u.mim(54.2, -cs/2, cs, cs)
u.r("M5", 53.6, -cs/2-.6, 54.2+cs+2., cs/2+.6); u.stack("M1", "M5", 54.2+cs+.75, -cs/2, 54.2+cs+2., cs/2, True)

# ---------------------------------------------------------------- top
t = C("da_mzm_driver"); XC = [PITCH*(i+.5) for i in range(N)]
for x in XC: t.c.insert(db.DCellInstArray(u.c.cell_index(), db.DTrans(g5(x), 0.)))
PX0, PX1 = -140., 1900.; PH = 40.
def pad(x, y, stack=None):
    t.r("TM2", x-PH, y-PH, x+PH, y+PH); t.c.shapes(ly.layer(41, 0)).insert(box(x-PH, y-PH, x+PH, y+PH)); t.r("Passiv", x-PH+2.5, y-PH+2.5, x+PH-2.5, y+PH-2.5)
def label(net, lay, x, y): t.c.shapes(ly.layer(L[lay], 25)).insert(db.DText(net, x, y)); t.c.shapes(ly.layer(L[lay], 2)).insert(box(x-5, y-5, x+5, y+5))
for s in (1, -1):
    t.r("TM2", XL-6, s*YI-WI/2, XR+2, s*YI+WI/2); t.r("TM2", XL-3, s*YO-WO/2, XR+70, s*YO+WO/2)
    t.poly("TM2", [(-103, s*100), (-93, s*100), (-23, s*30), (-3, s*30)], WI); t.poly("TM2", [(XR+60, s*YO), (XR+70, s*YO), (XR+85, s*100), (PX1-37, s*100)], WO)
    pad(PX0, s*100); pad(PX1, s*100)
    # shield strips, TM1/M5 opened at collector risers
    t.r("TM2", XL-15, s*YS-2, XR+4, s*YS+2)
    ed = [XL-15]+[v for x in XC for v in (x-5, x+5)]+[XR+4]
    for a, b in zip(ed[::2], ed[1::2]):
        t.r("TM1", a, s*YS-2, b, s*YS+2); t.r("M5", a, s*YS-2, b, s*YS+2)
        k = int((b-a)//22)
        for q in range(k+1):
            xq = a+3+q*(b-a-6)/k
            for v in [x-49.5 for x in XC]+[20.+110*z-4 for z in (3, 5, 9, 11)]:   # keep clear of VBT / VCAS drops
                if abs(xq-v) < 5.5: xq = v+6.
            t.stack("M1", "TM2", xq-2, s*YS-2, xq+2, s*YS+2, True)
    # output back-termination
    w, l = R["RB"]; t.res(-3.5, s*YO-w/2, w, l, 1)                        # rotated: body from x=-3.5 toward -x
    xa, xb = -3.5, -3.5-l
    for x0, x1 in ((xa+.08, xa+3.5), (xb-3.5, xb-.08)): t.stack("M1", "TM1", x0, s*YO-w/2+.7, x1, s*YO+w/2-.7)
    nv = t.vias("TM1", "TM2", xa+.5, s*YO-4.9, xa+3.5, s*YO+4.9); t.r("TM2", xa+.5, s*YO-4.9, xa+3.5, s*YO+4.9); assert nv >= 4   # 23 mA dc, 10 mA/TopVia2
    t.r("TM1", -31., s*(YO-w/2+.7), xb-.1, s*150)
    # input termination
    w, l = R["RI"]; xi = XR+3.; t.res(xi+l, s*YI-w/2, w, l, 1)
    t.stack("M1", "TM1", xi-3.5, s*YI-6, xi-.08, s*YI+6); t.stack("TM1", "TM2", xi-3.5, s*YI-1., xi-.6, s*YI+1.); t.r("M1", xi-1.5, s*YI-w/2+.1, xi-.08, s*YI+w/2-.1)
    t.stack("M1", "M4", xi+l+.08, s*YI-w/2+.1, xi+l+4, s*YI+w/2-.1)
    # rails
    t.r("M3", 20, s*50.5-1.5, XR-20, s*50.5+1.5)
xv = xi+l
t.r("M4", xv+.5, -125, xv+4, 125)                                      # VBB
for s in (1, -1):                                                           # join pad zones of one supply
    t.r("TM1", 50, s*148.5, 90, s*152.5); t.r("TM1", 1590, s*148.5, 1750, s*152.5)
t.r("TM1", -31., -65, -28., 65); t.r("M3", 1737, -52, 1740, 52)
t.r("M3", XC[0]-52, 62, XC[-1]-48, 65)                                      # VBT rail (top side)
# DC pad zones
KIND = {0: "VTT", 1: "VTT", 3: "VCAS", 5: "VCAS", 7: "IREF", 9: "VCAS", 11: "VCAS", 14: "VBB", 16: "VBB"}
xk = lambda k: 20.+110*k
gz = [(PX0, 0), (PX0, 200), (PX0, -200), (PX1, 0), (PX1, 200), (PX1, -200)]; zones = []
for k in range(17):
    for s in (1, -1):
        net = KIND.get(k, "GND"); x = xk(k)
        if net == "IREF" and s < 0: net = "GND"
        if net == "GND": gz.append((x, s*195)); continue
        pad(x, s*195)
        if net == "IREF": continue
        zones.append((x, s)); w, l = M["CZ"]; y0 = 113. if s > 0 else -113.-l
        t.mim(x-w/2, y0, w, l); t.r("M5", x-w/2-1.8, y0-.6, x+w/2+1.8, y0+l+.6)
        for q in (-1, 1): t.stack("M1", "M5", x+q*(w/2+1.8), y0, x+q*(w/2+.75), y0+l, True)
        t.r("TM1", x-w/2+2, s*(113+l-4), x+w/2-2, s*158); t.stack("TM1", "TM2", x-w/2+3, s*155.6, x+w/2-3, s*158)
        t.r("TM1", x-w/2+2, y0+2, x+w/2-2, y0+l-2)
        if net == "VCAS": t.r("TM1", x-6, s*106, x-2, s*120); t.stack("M4", "TM1", x-6, s*106, x-2, s*109.5); t.r("M4", x-6, s*49, x-2, s*109); t.stack("M3", "M4", x-6, s*49, x-2, s*52)
        if net == "VBB" and k == 16: t.stack("M4", "TM1", xv+.5, s*107, xv+4, s*111); t.r("TM1", xv+.5, s*107, xv+4, s*118)
for x, y in gz: pad(x, y); [t.stack("M1", "TM2", x+a-1.1, y-36, x+a+1.1, y+36, True) for a in (-37.5, 37.5)]
# bias reference: IREF pad -> 2x mirror diode with beta helper
x = xk(7); q1 = (x-20, 122.); q2 = (x+12, 122.)
for q in (q1, q2): t.inst("npn13G2", dict(Nx=2), *q); t.ring(q[0]-3.05, q[0]-2.55, q[1]-2.9, q[1]+3.2); t.ring(q[0]+4.4, q[0]+4.9, q[1]-2.9, q[1]-1.6); t.ring(q[0]+4.4, q[0]+4.9, q[1]-.6, q[1]+3.2)
t.r("M1", q1[0]-.9, 123.02, q1[0]+2.7, 124.5); t.stack("M1", "M4", q1[0]-.9, 123.4, q1[0]+2.7, 124.5)                         # IREF node
t.stack("M4", "TM2", q1[0]-1.0, 125.5, q1[0]+3.0, 160.); t.r("M4", q1[0]-.9, 123.4, q1[0]+2.7, 127.)
t.r("M1", q2[0]-1.6, 120.74, q2[0]+.5, 120.98); t.stack("M1", "M4", q2[0]-2.0, 119.9, q2[0]-.95, 121.); t.r("M4", q1[0]+1, 126., q2[0]-.95, 127.5); t.r("M4", q2[0]-2.0, 119.9, q2[0]-.95, 127.5)
wr, lr = R["RTR"]; t.res(q1[0]+.925-wr/2, 115.8, wr, lr); t.r("M1", q1[0]-1.0, 115.8+lr+.07, q1[0]+2.85, 117.8); t.r("M2", q1[0]-.9, 115.8+lr+.1, q1[0]+2.7, 122.7); t.vias("M1", "M2", q1[0]-.9, 115.8+lr+.1, q1[0]+2.7, 117.8)
t.r("M1", q1[0]-.9, 113.5, q1[0]+2.75, 115.7, True)
t.r("M1", q1[0]+2.6, 120.74, q1[0]+10., 120.98); t.res(q1[0]+10., 122.0, *R["RBT"]); t.r("M1", q1[0]+9.5, 120.74, q1[0]+11.9, 121.93)     # vbtr, 100R
t.stack("M1", "M3", q1[0]+10.1, 122.57, q1[0]+11.9, 124.4); t.r("M3", q1[0]+10.1, 112., q1[0]+11.9, 124.4)                        # VBT
t.r("M2", q2[0]-.9, 121.3, q2[0]+2.7, 122.7); t.r("M2", q2[0]-.5, 112., q2[0]+2.3, 122.); t.stack("M2", "M3", q2[0]-.5, 112., q2[0]+2.3, 114.)
t.r("M3", q1[0]+10.1, 112., q2[0]+10, 114.); t.r("M3", q1[0]+10.1, 62., q1[0]+13., 114.)
t.res(q2[0]+8.5, 116., *R["RBH"]); t.stack("M1", "M3", q2[0]+8.6, 113.9, q2[0]+10.4, 115.93); t.r("M3", q2[0]+8.6, 112., q2[0]+10.4, 115.9)
t.r("M1", q2[0]+8.6, 123.5, q2[0]+10.4, 126.5, True)
t.r("M1", q2[0]-.9, 123.02, q2[0]+2.7, 124.5); t.stack("M1", "M3", q2[0]-.9, 123.4, q2[0]+2.7, 124.5)                         # helper collector = VCAS
t.r("M3", q2[0]+.2, 123.4, q2[0]+2.7, 130.); t.r("M3", q2[0]+.2, 128., xk(9)-50, 130.); t.stack("M3", "TM1", xk(9)-52.5, 127., xk(9)-49.5, 130.); t.r("TM1", xk(9)-52.5, 127., xk(9)-40, 130.)
cw, ch = M["CV"]; t.mim(x-46, 127., 18., 18.); t.r("TM1", x-34, 138., q1[0]+3., 141.); t.r("M5", x-46.6, 126.4, x-27.4, 128.); t.stack("M1", "M5", x-47.9, 127., x-46.8, 145., True); t.r("M5", x-47.9, 127., x-46., 145.)

# ---------------------------------------------------------------- ground system
X0, X1, Y0, Y1 = -190., 1950., -248., 248.
flat = lambda lay: db.Region(t.c.begin_shapes_rec(li[lay])).merged()
allg = db.Region(); [allg.insert(p) for p in t.gnd.each()]
for it in t.c.each_inst():
    if it.cell.name == "gaincell":
        T = it.trans; allg += u.gnd.transformed(T)
        for q in (db.Trans(), db.Trans(db.Trans.M0)): allg += h.gnd.transformed(T*q)
allg.merge(); um = lambda v: int(round(v*1000)); rb = lambda *a: db.Region(box(*a).to_itype(.001))
def mesh(ox, oy, per=10., hole=6.4):
    c = db.Region(); [c.insert(box(X0+ox+i*per, Y0+oy+j*per, X0+ox+i*per+hole, Y0+oy+j*per+hole).to_itype(.001)) for i in range(int((X1-X0)/per)+1) for j in range(int((Y1-Y0)/per)+1)]
    return rb(X0, Y0, X1, Y1)-c
keep_dev = db.Region(t.c.begin_shapes_rec(ly.layer(26, 0))) + db.Region(t.c.begin_shapes_rec(li["GatPoly"]))
m1sig = flat("M1")-allg
solid = db.Region()
for s in (1, -1): solid += rb(XL-15, s*18, XR+15, s*42) + rb(XL-15, s*73, XR+90, s*97)
p1 = (mesh(1.8, 1.8)+solid).merged()-m1sig.sized(um(.65))-keep_dev.sized(um(.3)); p1 = p1.sized(-um(.25)).sized(um(.25)); p1 = p1.merged()
m1p = (p1+allg).merged()
# drop floating plane islands: keep polygons above 200 um2 or touching ground shapes
m1p = db.Region([q for q in m1p.each() if q.area() > 200e6 or not db.Region(q).interacting(allg).is_empty()])
def brk(r):
    # tile large mesh polygons: keeps GDS polygons below the point limit (abutting tiles stay connected)
    o = db.Region(); o.merged_semantics = False
    for i in range(int((X1-X0)/60)+1):
        for j in range(int((Y1-Y0)/60)+1): o += r & rb(X0+60*i, Y0+60*j, X0+60*(i+1), Y0+60*(j+1))
    return o
t.c.shapes(li["M1"]).insert(brk(m1p.dup()))
lines = db.Region()
for s in (1, -1): lines += rb(-110, s*14, XR+20, s*46) + rb(XL-40, s*69, X1, s*101)
lines += rb(-110, 14, -15, 118)+rb(-110, -118, -15, -14); cells = db.Region(); [cells.insert(box(x-76, -48, x+74, 48).to_itype(.001)) for x in XC]
padk = db.Region(); [padk.insert(box(x-46, y-46, x+46, y+46).to_itype(.001)) for x, y in [(PX0, 100), (PX0, -100), (PX1, 100), (PX1, -100)]]
prev = m1p
for n_, (a, b) in enumerate((("M1", "M2"), ("M2", "M3"), ("M3", "M4"), ("M4", "M5"))):
    r = mesh(1.8+5*((n_+1) % 2), 1.8+5*((n_+1) % 2), 10., 6.0)-flat(b).sized(um(.8))-lines-cells-padk; r = r.sized(-um(.3)).sized(um(.3)).sized(um(.25)).sized(-um(.25)).merged()-flat(b).sized(um(.6))
    r = db.Region([q for q in r.each() if q.area() > 150e6])
    v = db.Region(); ok = (prev & r).sized(-um(.35))
    for i in range(int((X1-X0)/10)):
        for j in range(int((Y1-Y0)/10)):
            for ox, oy in ((9., 4.), (4., 9.)):
                q = box(X0+i*10+ox, Y0+j*10+oy, X0+i*10+ox+.19, Y0+j*10+oy+.19).to_itype(.001); v.insert(q)
    v = v.merged() & ok; v = v.with_area(um(.19)**2, False)
    # only vias not near other vias of the layer
    v = v.outside(flat(VIA[(a, b)][0]).sized(um(.4)))
    t.c.shapes(li[VIA[(a, b)][0]]).insert(v); t.c.shapes(li[b]).insert(brk(r.dup())); prev = r
# TopMetal1 ground mesh outside the RF area (density + supply decoupling), tied to the Metal5 mesh
area = rb(X0, 104, X1, Y1)+rb(X0, Y0, X1, -104)+rb(X0, -46, -112, 46)+rb(XR+25, -46, X1, 46)
r = (mesh(1.8, 1.8, 10., 4.4) & area)-flat("TM1").sized(um(1.8))-lines-padk; r = r.sized(-um(.85)).sized(um(1.75)).sized(-um(.9)).merged()-flat("TM1").sized(um(1.7)); r = r.sized(-um(.85)).sized(um(.85))
for _ in range(8):                                                          # trim residual corner-to-corner notches / necks
    tot = (r+flat("TM1")).merged(); bad = tot.space_check(um(1.66)).polygons(um(.05))+tot.notch_check(um(1.66)).polygons(um(.05))+tot.width_check(um(1.66)).polygons(um(.05))
    bad = bad & r.sized(um(.1))
    if bad.is_empty(): break
    r = (r-bad.extents().sized(um(.6)).snapped(100, 100)).sized(-um(.85)).sized(um(.85)).merged()
print("TM1 mesh residual", bad.count(), "non-manhattan", r.non_rectilinear().count())
r = db.Region([q for q in r.each() if q.area() > 100e6]); v = db.Region(); ok = (prev & r).sized(-um(.45))
for i in range(int((X1-X0)/10)):
    for j in range(int((Y1-Y0)/10)): v.insert(box(X0+i*10+8.8, Y0+j*10+8.8, X0+i*10+9.22, Y0+j*10+9.22).to_itype(.001))
v = v.inside(ok); v = v.outside(flat("TV1").sized(um(.5))); r = r.interacting(v); t.c.shapes(li["TV1"]).insert(v); t.c.shapes(li["TM1"]).insert(brk(r))
for net, lay, xx, yy in [("INP", "TM2", PX0, 100), ("INN", "TM2", PX0, -100), ("OUTN", "TM2", PX1, 100), ("OUTP", "TM2", PX1, -100), ("GND", "TM2", PX0, 0)]: label(net, lay, xx, yy)
for k, net in KIND.items(): label(net, "TM2", xk(k), 195)
label("VTT", "TM2", xk(0), -195)
for k in (3, 14): label(KIND[k], "TM2", xk(k), -195)
SW, SH = X1-X0+60, Y1-Y0+60
sr = t.inst("sealring", dict(l=f"{SW}u", w=f"{SH}u", addLabel="nil", addSlit="nil", edgeBox="25u"), 0, 0); bb = sr.dbbox()
i = [q for q in t.c.each_inst() if q.cell.cell_index() == sr.cell_index()][0]; i.dtrans = db.DTrans(g5((X0+X1)/2-bb.center().x), g5((Y0+Y1)/2-bb.center().y))
o = db.SaveLayoutOptions(); o.write_context_info = False
ly.write(OUT+"/da_mzm_driver.gds", o); print("bbox", t.c.dbbox(), "area mm2 %.2f" % (t.c.dbbox().area()/1e6))

# ---------------------------------------------------------------- reference netlist (written from the schematic, not extracted)
n = ["* LVS reference: distributed MZM driver", ".SUBCKT da_mzm_driver INP INN OUTP OUTN VTT VCAS VBB IREF GND"]
q = lambda i, c, b, e, m, nx, le=None: n.append(f"Q{i} {c} {b} {e} GND {m} "+("le=900.0n we=70.00n" if m == "npn13G2" else f"le={le}u we=120.00n")+f" Nx={nx} m=1")
r = lambda i, a, b, k: n.append(f"R{i} {a} {b} GND rppd w={R[k][0]}u l={R[k][1]}u m=1")
c = lambda i, a, b, k: n.append(f"C{i} {a} {b} cap_cmim w={k[0]}u l={k[1]}u m=1")
for i in range(1, N+1):
    for a, inp, o_ in (("p", "INP", "OUTN"), ("n", "INN", "OUTP")):
        q(f"1{a}{i}", f"m{a}{i}", inp, f"e{a}{i}", "npn13G2", 6); q(f"2{a}{i}", o_, f"vb{a}{i}", f"m{a}{i}", "npn13G2v", 5, "5.0")
        r(f"E{a}{i}", f"e{a}{i}", f"t{i}", "RE"); r(f"CC{a}{i}", f"vb{a}{i}", "VCAS", "RCC"); c(f"B{a}{i}", f"vb{a}{i}", "GND", M["CB"]); c(f"DE{a}{i}", f"e{a}{i}", f"t{i}", M["CDE"]); r(f"EQ{a}{i}", f"e{a}{i}", f"eq{a}{i}", "REQ"); c(f"EQ{a}{i}", f"eq{a}{i}", f"t{i}", M["CEQ"])
    q(f"T{i}", f"t{i}", f"vbt{i}", f"et{i}", "npn13G2", 10); r(f"T{i}", f"et{i}", "GND", "RT"); r(f"BT{i}", f"vbt{i}", "VBT", "RBT"); c(f"T{i}", f"vbt{i}", "GND", M["CT"]); r(f"SN{i}", f"t{i}", f"sn{i}", "RSN"); c(f"SN{i}", f"sn{i}", "GND", M["CSN"])
for a, b, k in (("OUTP", "VTT", "RB"), ("OUTN", "VTT", "RB"), ("INP", "VBB", "RI"), ("INN", "VBB", "RI")): r(f"term_{a}", a, b, k)
q("TR", "IREF", "vbtr", "etr", "npn13G2", 2); q("BH", "VCAS", "IREF", "VBT", "npn13G2", 2); r("TR", "etr", "GND", "RTR"); r("BTR", "vbtr", "VBT", "RBT"); r("BH", "VBT", "GND", "RBH"); c("IREF", "IREF", "GND", (18., 18.))
for j, (k, net) in enumerate([(k, v) for k, v in KIND.items() if v != "IREF" for _ in (0, 1)]): c(f"Z{j}", net, "GND", M["CZ"])
n.append(".ENDS"); open(OUT+"/da_mzm_driver.cdl", "w").write("\n".join(n)+"\n")
