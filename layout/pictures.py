"""Clean solid-colour layout pictures for the README (metals drawn bottom to top, annotated)."""
import os, klayout.lay as lay, klayout.db as db
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); G = H+"/out/da_mzm_driver.gds"; D = H+"/../docs/"
# layer, colour, name (drawn in this order)
LY = [(1, "#9fd18b", "active"), (5, "#c0392b", "poly"), (8, "#c9d6e6", "Metal1"), (10, "#a3b8d4", "Metal2"), (30, "#8fb8a8", "Metal3"), (50, "#7fa36b", "Metal4"), (67, "#b9a7d6", "Metal5"), (36, "#7d5fb2", "MIM"), (126, "#e8b04a", "TopMetal1"), (134, "#d9622b", "TopMetal2")]
v = lay.LayoutView(); v.load_layout(G, False); v.max_hier(); v.clear_layers()
for n, c, _ in LY:
    p = lay.LayerPropertiesNode(); p.source = f"{n}/0@1"; q = int(c[1:], 16) | 0xff000000; p.fill_color = p.frame_color = q; p.dither_pattern = 0; p.width = 1; p.visible = True; v.insert_layer(v.end_layers(), p)
v.set_config("background-color", "#ffffff"); v.set_config("grid-visible", "false"); v.set_config("text-visible", "false"); v.set_config("cell-box-visible", "false")
def shot(name, box, notes, w=2400, fw=13, fs=9, hide=()):
    for i in v.each_layer(): i.visible = i.source_layer not in hide
    v.zoom_box(db.DBox(*box)); h = int(w*(box[3]-box[1])/(box[2]-box[0])); v.save_image("/tmp/_s.png", w, h)
    f, a = plt.subplots(figsize=(fw, fw*h/w+.75)); a.imshow(plt.imread("/tmp/_s.png"), extent=(box[0], box[2], box[1], box[3])); a.set_xlabel("µm"); a.set_ylabel("µm"); a.tick_params(labelsize=8)
    for t, xy, xt in notes: a.annotate(t, xy, xt, fontsize=fs, ha="center", va="center", bbox=dict(boxstyle="round,pad=.25", fc="white", ec="#333", lw=.7), arrowprops=None if xy == xt else dict(arrowstyle="-|>", color="#111", lw=1.1))
    f.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=c) for n, c, _ in LY if n not in hide], labels=[m for n, _, m in LY if n not in hide], ncol=10, fontsize=8, frameon=False, loc="lower center"); f.tight_layout(rect=(0, .05, 1, 1)); f.savefig(D+name, dpi=130); plt.close(f)
P = lambda t, x, y: (t, (x, y), (x, y))
K = {0: "VTT", 1: "VTT", 3: "VCAS", 5: "VCAS", 7: "IREF", 9: "VCAS", 11: "VCAS", 14: "VBB", 16: "VBB"}
n = [P(K.get(k, "GND") if s > 0 or k != 7 else "GND", 20+110*k, s*195) for k in range(17) for s in (1, -1)]
n += [P(t, x, y) for x, a in ((-140, ("INP", "INN")), (1900, ("OUTN", "OUTP"))) for t, y in zip(("GND", a[0], "GND", a[1], "GND"), (200, 100, 0, -100, -200))]
n += [P(f"cell {i+1}", 75+220*i, 0) for i in range(8)]
shot("layout_full.png", (-250, -310, 2010, 310), n, 2600, 15, 6.5)
shot("layout_input.png", (-200, -130, 260, 130), [("input pads (GSGSG)", (-140, 80), (-140, 20)), ("45 Ω output back\ntermination to VTT", (-22, 85), (-60, 118)), ("input line", (25, 30), (5, 8)), ("output line", (60, 85), (60, 116)), ("grounded shield", (150, 57), (195, 116)), ("gain cell 1", (125, 0), (215, 10))])
shot("layout_cell.png", (55, -45, 190, 45), [("npn13G2 input pair", (110, 8), (80, 20)), ("npn13G2V cascodes", (110, 17), (80, 38)), ("cascode-base decoupling, 0.9 pF", (145, 17), (150, 38)), ("equalizer 45 Ω + 200 fF", (146, -5), (150, -38)), ("tail snubber\n13 Ω + 400 fF", (172, 0), (180, -22)), ("12.5 mA tail", (80, 0), (72, -14)), ("emitter resistors", (110, -2), (90, -38))], hide=(126, 134), fw=11)
shot("layout_output.png", (1560, -130, 1950, 130), [("50 Ω input termination\nto VBB", (1766, 30), (1800, 0)), ("output line to pad", (1810, 85), (1800, 118)), ("output pads (GSGSG)", (1900, -80), (1895, -28)), ("gain cell 8", (1665, 0), (1620, -12))])
