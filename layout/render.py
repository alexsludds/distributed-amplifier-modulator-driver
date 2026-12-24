"""Render GDS to PNG with the PDK layer colours: render.py gds out.png [x0 y0 x1 y1] [width]"""
import sys, os, klayout.lay as lay, klayout.db as db
K = os.environ.get("PDK_ROOT_IHP", os.path.expanduser("~/eda/IHP-Open-PDK"))+"/ihp-sg13g2/libs.tech/klayout/tech"
g, out = sys.argv[1:3]; b = list(map(float, sys.argv[3:7])); w = int(sys.argv[7]) if len(sys.argv) > 7 else 1800
v = lay.LayoutView(); v.load_layout(g, True); v.load_layer_props(K+"/sg13g2.lyp"); v.max_hier()
v.set_config("background-color", "#ffffff"); v.set_config("grid-visible", "false"); v.set_config("text-visible", "false")
bb = db.DBox(*b) if b else v.active_cellview().cell.dbbox(); v.zoom_box(bb)
v.save_image(out, w, int(w*bb.height()/bb.width()))
