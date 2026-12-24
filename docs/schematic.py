"""Draws docs/schematic_top.svg and docs/schematic_cell.svg (values follow layout/gen.py and sim/design.py)."""
import os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.dirname(os.path.abspath(__file__))+"/"; K = dict(c="#1a1a1a", lw=1.4, solid_capstyle="round"); B = "#1b64be"
class S:
    def __init__(s, w, h, x0=0, y0=0, k=.62): s.f, s.a = plt.subplots(figsize=(w*k, h*k)); s.a.set(xlim=(x0, x0+w), ylim=(y0, y0+h), aspect="equal"); s.a.axis("off"); s.f.subplots_adjust(0, 0, 1, 1)
    def w(s, *p, **k): s.a.plot([q[0] for q in p], [q[1] for q in p], **{**K, **k})
    def t(s, x, y, m, ha="left", va="center", fs=9, **k): s.a.text(x, y, m, ha=ha, va=va, fontsize=fs, **k)
    def dot(s, x, y): s.a.plot([x], [y], "o", c="#1a1a1a", ms=4)
    def pin(s, x, y, m, ha="right"): s.a.plot([x], [y], "s", c=B, ms=7); s.t(x+(-.25 if ha == "right" else .25), y, m, ha, color=B, weight="bold", fs=10)
    def res(s, x0, y0, x1, y1, m="", side=1, ha=None):
        L = np.hypot(x1-x0, y1-y0); u = np.array([x1-x0, y1-y0])/L; n = np.array([-u[1], u[0]]); c = np.array([x0+x1, y0+y1])/2; r = .45
        z = [c+u*(-r+2*r*(i+.5)/6)+n*.16*(-1)**i for i in range(6)]; s.w((x0, y0), tuple(c-u*r), *map(tuple, z), tuple(c+u*r), (x1, y1))
        if m: s.t(*(c+(np.array([.3*side, 0]) if abs(u[1]) > .5 else np.array([0, .42*side]))), m, (ha or ("left" if side > 0 else "right")) if abs(u[1]) > .5 else "center")
    def cap(s, x0, y0, x1, y1, m="", side=1):
        L = np.hypot(x1-x0, y1-y0); u = np.array([x1-x0, y1-y0])/L; n = np.array([-u[1], u[0]]); c = np.array([x0+x1, y0+y1])/2; g = .09
        s.w((x0, y0), tuple(c-u*g)); s.w(tuple(c+u*g), (x1, y1)); [s.w(tuple(c+q*u*g-n*.3), tuple(c+q*u*g+n*.3), lw=2) for q in (-1, 1)]
        if m: s.t(*(c+(np.array([.42*side, 0]) if abs(u[1]) > .5 else np.array([0, .5*side]))), m, ("left" if side > 0 else "right") if abs(u[1]) > .5 else "center")
    def gnd(s, x, y): [s.w((x-q, y-d), (x+q, y-d)) for q, d in ((.28, 0), (.18, .11), (.08, .22))]
    def rail(s, x, y, m): s.w((x-.35, y), (x+.35, y), lw=2.2, c="#b5302a"); s.t(x, y+.25, m, "center", color="#b5302a", weight="bold")
    def npn(s, x, y, d=1, m="", mx=.3):
        """collector (x, y+.8), emitter (x, y-.8), base (x-d*.8, y)"""
        b = x-d*.38; s.w((x-d*.8, y), (b, y)); s.w((b, y-.42), (b, y+.42), lw=2.6); s.w((b, y+.18), (x, y+.5), (x, y+.8)); s.w((b, y-.18), (x, y-.5), (x, y-.8))
        s.a.annotate("", (x, y-.5), (b, y-.18), arrowprops=dict(arrowstyle="-|>", color="#1a1a1a", lw=1.2, shrinkA=0, shrinkB=0))
        if m: s.t(x+d*mx, y, m, "left" if d > 0 else "right")
    def diode(s, x, y0, y1):
        """cathode at the top y1, anode at y0"""
        c = (y0+y1)/2; s.w((x, y0), (x, c-.2)); s.w((x, c+.2), (x, y1)); s.a.fill([x-.24, x+.24, x], [c-.2, c-.2, c+.2], c="#1a1a1a"); s.w((x-.24, c+.2), (x+.24, c+.2), lw=2)
    def line(s, x0, x1, y, m="", c="#f3d9c8"): s.a.add_patch(plt.Rectangle((x0, y-.14), x1-x0, .28, fc=c, ec="#1a1a1a", lw=1.1, zorder=3)); m and s.t((x0+x1)/2, y+.36, m, "center", fs=8)
    def box(s, x0, y0, x1, y1, m, fc="#eaf2fc", fs=10): s.a.add_patch(plt.Rectangle((x0, y0), x1-x0, y1-y0, fc=fc, ec="#1a1a1a", lw=1.3, zorder=3)); s.t((x0+x1)/2, (y0+y1)/2, m, "center", fs=fs, zorder=4)
    def save(s, n): s.f.savefig(D+n+".svg", facecolor="white"); s.f.savefig(D+n+".png", facecolor="white", dpi=130); plt.close(s.f)

# ------------------------------------------------------------ top level
s = S(28.2, 12.4, -5.4, -6.2); XC = [3.4, 6.6, 11.4]
for q, inn, out, y in ((1, "INP", "OUTN", 0), (-1, "INN", "OUTP", 0)):
    yi, yo = q*1.9, q*3.7; s.pin(-.6, yi, inn, "left"); s.a.texts[-1].set_position((-.95, yi-.42*q)); s.cap(-3.2, yi, -2.0, yi); s.t(-2.6, yi-.6*q, "100 nF", "center"); s.w((-2.0, yi), (-.6, yi)); s.w((-4.0, yi), (-3.2, yi)); s.t(-4.1, yi, "SerDes", "right"); s.w((-.6, yi), (13.6, yi)); s.w((1.2, yo), (14.6, yo))
    for a, b in ((1.6, 2.8), (4.0, 6.0), (7.2, 8.3), (9.7, 10.8), (12.0, 13.1)):
        s.line(a, b, yi, c="#d9e8d4"); s.line(a, b, yo)
    for a in (yi, yo): s.a.add_patch(plt.Rectangle((8.45, a-.2), 1.1, .4, fc="white", ec="none", zorder=4)); s.t(9, a, "• • •", "center", zorder=5)
    s.w((1.2, yo), (1.2, q*4.0)); s.res(1.2, q*4.0, 1.2, q*5.2, "45 Ω back termination"); s.rail(1.2, q*5.2 if q > 0 else -5.2, "") ; s.t(1.65, q*5.35, "VTT (+4.5 V)", color="#b5302a", weight="bold")
    s.res(13.6, yi, 13.6, q*.45, "50 Ω"); s.dot(1.2, yo)
    for x in XC: s.w((x-.35, yi), (x-.35, q*1.0)); s.dot(x-.35, yi); s.w((x+.35, yo), (x+.35, q*1.0), c="#1a1a1a"); s.dot(x+.35, yo)
    s.pin(14.6, yo, out, "left"); s.w((14.6, yo), (16.3, yo)); s.a.texts[-1].set_position((14.35, yo+.4*q))
    # reference modulator arm
    s.line(16.5, 20.2, yo, c="#fbe7b2"); s.w((16.3, yo), (16.5, yo)); s.w((20.2, yo), (20.9, yo), (20.9, yo+.0)); 
    s.res(20.9, yo, 20.9, yo+q*1.5, "50 Ω far end"); s.w((20.55, yo+q*1.5), (21.25, yo+q*1.5), c="#b5302a", lw=2.2); s.t(21.35, yo+q*1.5, "VTT", color="#b5302a", weight="bold")
    for x in (17.1, 18.35, 19.6): s.diode(x, yo-1.5, yo-.14); s.gnd(x, yo-1.5)
s.w((13.6, .45), (13.6, -.45)); s.dot(13.6, 0); s.w((13.6, 0), (14.3, 0)); s.t(14.4, 0, "VBB 1.6 V", color="#b5302a", weight="bold")
for x, n in zip(XC, (1, 2, 8)): s.box(x-.75, -1, x+.75, 1, f"gain\ncell {n}")
s.t(9, 0, "• • •", "center"); s.t(5, 4.25, "output lines: 220 µm per section, 5 µm TopMetal2", "left", fs=8.5); s.t(-1.7, 2.6, "input lines: 220 µm per\nsection, 3 µm TopMetal2", "left", fs=8.5)
s.a.add_patch(plt.Rectangle((15.9, -5.75), 6.75, 11.5, fc="none", ec="#888", ls="--", lw=1.2)); s.t(19.3, 6.0, "reference MZM (off chip)", "center", fs=10, weight="bold")
s.t(21.05, 0, "junctions:\ncathode on signal,\nanode at ground,\n+3.4 V reverse bias", "center", fs=8.5, style="italic"); s.save("schematic_top")

# ------------------------------------------------------------ gain cell and bias
s = S(18.2, 16.9, -9.2, -7.7)
for q, i, o, n in ((-1, "INP line", "OUTN line", "p"), (1, "INN line", "OUTP line", "n")):
    x = q*2.6; d = -q
    s.npn(x, 3.2, d, "Q1\nnpn13G2\n6 × 0.07×0.9 µm" if q < 0 else ""); s.npn(x, 5.8, d, "Q2\nnpn13G2V\n5 × 0.12×5 µm" if q < 0 else "")
    s.w((x, 4.0), (x, 5.0)); s.w((x, 6.6), (x, 8.2)); s.a.plot([x], [8.2], "s", c=B, ms=7); s.t(x, 8.6, o, "center", color=B, weight="bold")
    s.w((x+q*.8, 3.2), (x+q*4.6, 3.2)); s.a.plot([x+q*4.6], [3.2], "s", c=B, ms=7); s.t(x+q*4.6, 3.65, i, "center", color=B, weight="bold")
    b = x+q*1.6; s.w((x+q*.8, 5.8), (b, 5.8)); s.dot(b, 5.8); s.cap(b, 5.8, b, 4.4, "0.9 pF", q); s.gnd(b, 4.4); s.res(b, 5.8, x+q*3.7, 5.8, "20 Ω"); s.w((x+q*3.7, 5.8), (x+q*3.7, 6.4)); s.rail(x+q*3.7, 6.4, "VCAS +2.3 V")
    e = 2.0; s.w((x, 2.4), (x, e)); s.dot(x, e); s.w((x+q*2.9, e), (q*.7, e))      # emitter node bar
    for xx in (q*.7, x, x+q*2.9): pass
    s.res(q*.7, e, q*.7, 0, "32 Ω", q); s.cap(x, e, x, 0, "41 fF", q); s.res(x+q*2.9, e, x+q*2.9, 1.0, "45 Ω", q); s.cap(x+q*2.9, 1.0, x+q*2.9, 0, "200 fF", q); s.w((q*.7, 0), (x+q*2.9, 0)); s.dot(x, 0); s.dot(q*.7, 0)
s.w((-.7, 0), (.7, 0)); s.dot(0, 0); s.t(.2, -.35, "tail node"); s.w((0, 0), (0, -1.4)); s.npn(0, -2.2, 1, "Q3  npn13G2, 10 fingers\n12.5 mA"); s.res(0, -3.0, 0, -4.4, "12 Ω"); s.gnd(0, -4.4)
s.w((2.6, 0), (2.6, -.6)); s.dot(2.6, 0); s.w((2.6, -.6), (5.6, -.6)); s.res(5.6, -.6, 5.6, -1.9, "13 Ω"); s.cap(5.6, -1.9, 5.6, -3.2, "400 fF"); s.gnd(5.6, -3.2); s.t(6.7, -1.9, "common-mode\nsnubber", fs=8.5, style="italic")
s.t(6.4, 1.05, "  equalizer", fs=8.5, style="italic"); s.t(-6.4, 1.05, "equalizer  ", "right", fs=8.5, style="italic")
s.w((-.8, -2.2), (-1.5, -2.2)); s.dot(-1.5, -2.2); s.cap(-1.5, -2.2, -1.5, -3.5, "0.5 pF", 1) ; s.gnd(-1.5, -3.5); s.res(-1.5, -2.2, -3.2, -2.2, "100 Ω")
# shared bias
s.w((-3.2, -2.2), (-4.3, -2.2)); s.dot(-4.3, -2.2); s.t(-3.75, -2.55, "VBT", "center", fs=8.5)
s.a.add_patch(plt.Rectangle((-9.0, -7.5), 5.6, 7.0, fc="none", ec="#888", ls="--", lw=1.2)); s.t(-8.8, -7.2, "bias, shared by all 8 cells", fs=9, weight="bold")
s.npn(-7.6, -4.1, -1, ""); s.t(-7.85, -4.1, "Q4\n2 fingers", "right", fs=8); s.w((-6.8, -4.1), (-6.4, -4.1)); s.res(-6.4, -4.1, -4.9, -4.1, "100 Ω"); s.w((-4.9, -4.1), (-4.3, -4.1), (-4.3, -2.2)); s.dot(-4.3, -4.1); s.res(-4.3, -4.1, -4.3, -5.9, "1 kΩ", -1); s.gnd(-4.3, -5.9)
s.res(-7.6, -4.9, -7.6, -6.2, "60 Ω"); s.gnd(-7.6, -6.2); s.w((-7.6, -3.3), (-7.6, -1.5)); s.a.plot([-7.6], [-1.5], "s", c=B, ms=7); s.t(-7.6, -1.1, "IREF 2.5 mA", "center", color=B, weight="bold", fs=8.5)
s.w((-7.6, -2.6), (-8.5, -2.6)); s.cap(-8.5, -2.6, -8.5, -3.4); s.gnd(-8.5, -3.4); s.t(-8.9, -2.3, "0.5 pF", fs=8); s.dot(-7.6, -2.6); s.w((-7.6, -2.6), (-6.3, -2.6), (-6.3, -2.2)); s.npn(-5.3, -2.2, 1, ""); s.w((-6.3, -2.2), (-6.1, -2.2)); s.w((-5.3, -3.0), (-5.3, -3.2), (-4.3, -3.2)); s.dot(-4.3, -3.2); s.t(-5.2, -1.95, "Q5", fs=8); s.w((-5.3, -1.4), (-5.3, -1.25)); s.rail(-5.3, -1.25, "VCAS")
s.save("schematic_cell")
