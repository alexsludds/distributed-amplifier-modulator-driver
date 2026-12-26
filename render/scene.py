"""3-D renders of the driver chip, built from the GDS shapes with the layer heights of the IHP SG13G2 stack.
~/eda/blender/bin/python render/scene.py CHIP.gds OUT.png VIEW [samples] [width]
VIEW  hero    whole chip, input end in front     output  the output end
      input   input pads, lines, first cells     cell    one gain cell, all layers
      cut     chip sawn through a gain cell      hbt     its transistors, seen from the back with the silicon taken off
CAM='(position), (aim), lens' overrides the camera, FOC='(point), f-number' the focus. 1 unit = 100 um, z = 0 is the silicon surface."""
import sys, os, math, bpy, numpy as np, klayout.db as db
from mathutils import Vector
GDS, OUT, VIEW = sys.argv[1:4]; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64; WX = int(sys.argv[5]) if len(sys.argv) > 5 else 1280
U, XC = .01, 770.                                   # um -> scene units; centre of gain cell 4, the one shown close up
CLOSE = VIEW in ("cell", "cut", "hbt"); BACK = VIEW == "hbt"
CUT = float(os.environ.get("CUT", XC+.3))           # sawing plane of the cut view, um
WIN = dict(input=(-250, -310, 900, 310), cell=(XC-110, -120, XC+140, 120), cut=(CUT, -130, CUT+260, 130), hbt=(XC-75, -60, XC+75, 60)).get(VIEW)   # only this part is built, um
xc, ct = XC*U, CUT*U
CAMS = dict(hero=((-9.6, -10.2, 8.4), (7.0, .1, -1.0), 42), output=((24.6, -5.6, 4.6), (16.6, .1, -.3), 42), input=((-3.3, -2.7, 2.2), (.35, .05, -.1), 38),
            cell=((xc-.95, -1.25, 1.05), (xc+.17, .0, .02), 45), cut=((ct-1.25, .12, .62), (ct+.12, .34, .17), 42), hbt=((xc-.22, -.50, .42), (xc+.01, -.085, -.04), 62))
FOCS = dict(hero=((1., -.8, .1), 2.8), output=((18.5, -.8, .1), 2.8), input=((-.2, -.2, .1), 2.2), cell=((xc+.05, -.1, .1), 4.), cut=((ct, .45, .08), 6.), hbt=((xc, -.12, 0.), 11.))
HP, HA, HL = eval(os.environ["CAM"]) if "CAM" in os.environ else CAMS[VIEW]
FP, FN = eval(os.environ["FOC"]) if "FOC" in os.environ else FOCS[VIEW]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene

# --- materials
def mat(n, col, metal=0., rough=.4, emit=0., coat=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; i = m.node_tree.nodes["Principled BSDF"].inputs
    i["Base Color"].default_value = (*col, 1); i["Metallic"].default_value = metal; i["Roughness"].default_value = rough; i["Coat Weight"].default_value = coat
    if emit: i["Emission Color"].default_value = (*col, 1); i["Emission Strength"].default_value = emit
    return m
def clear(n, tint, ior):
    """see-through without bending the view: tinted transparency plus a reflection on outer faces"""
    m = bpy.data.materials.new(n); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; [N.remove(q) for q in list(N)]
    t, g, f, b, o, h = [N.new("ShaderNode"+k) for k in ("BsdfTransparent", "BsdfGlossy", "Fresnel", "MixShader", "OutputMaterial", "NewGeometry")]
    t.inputs[0].default_value = (*tint, 1); g.inputs["Roughness"].default_value = .06; f.inputs[0].default_value = ior
    k = N.new("ShaderNodeMath"); k.operation = "SUBTRACT"; k.inputs[0].default_value = 1.; w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY"
    for x, y in ((h.outputs["Backfacing"], k.inputs[1]), (k.outputs[0], w.inputs[0]), (f.outputs[0], w.inputs[1]), (w.outputs[0], b.inputs[0]), (t.outputs[0], b.inputs[1]), (g.outputs[0], b.inputs[2]), (b.outputs[0], o.inputs[0])): L.new(x, y)
    return m
TM2 = mat("top metal 2", (1., .72, .36), 1., .24); TM1 = mat("top metal 1", (.50, .58, .80), 1., .3); W_ = mat("tungsten", (.62, .64, .68), 1., .35)
M1, M2, M3, M4, M5 = [mat(f"metal{i+1}", c, 1., .32) for i, c in enumerate(((.62, .27, .11), (.96, .70, .36), (.80, .84, .92), (.45, .60, .92), (.70, .56, .86)))]
MIM = mat("mim plate", (.05, .30, 1.), 0., .4, .6); ACT = mat("active silicon", (.05, .55, .50), .1, .3, .12); POLY = mat("polysilicon", (.80, .16, .30), .1, .35, .1); EM = mat("emitter", (1., .42, .05), 0., .4, 14.)
SUB = mat("silicon", (.055, .075, .12), .25, .42); SAW = mat("sawn silicon", (.11, .15, .23), .1, .5); OX = clear("oxide", (.93, .97, 1.), 1.12); FL = mat("floor", (.006, .008, .014), .2, .32)

# --- geometry
def mesh(n, polys, z0, z1, m):
    """extrude hole-free polygons (um) from z0 to z1"""
    if BACK: polys, z0, z1 = [[(x, -y) for x, y in p][::-1] for p in polys], -z1, -z0       # chip turned over
    V, F = [], []
    for p in polys:
        k, b = len(p), len(V); V += [(x*U, y*U, z0*U) for x, y in p]+[(x*U, y*U, z1*U) for x, y in p]
        F += [tuple(range(b+k, b+2*k)), tuple(range(b+k-1, b-1, -1))]+[(b+i, b+(i+1) % k, b+k+(i+1) % k, b+k+i) for i in range(k)]
    if not V: return
    e = bpy.data.meshes.new(n); e.from_pydata(V, [], F); e.update(); o = bpy.data.objects.new(n, e); S.collection.objects.link(o); e.materials.append(m)
ly = db.Layout(); ly.read(GDS); top = ly.top_cell(); dbu = ly.dbu; bb = top.dbbox()
if WIN: bb = bb & db.DBox(*WIN)
clip = db.Region(bb.to_itype(dbu))
def region(k): return db.Region(top.begin_shapes_rec(ly.layer(*k))).merged() & clip
def polys(r):
    """pieces without holes, counter-clockwise"""
    r = r.decompose_trapezoids_to_region() if any(q.holes() for q in r.each()) else r
    return [[(a.x*dbu, a.y*dbu) for a in q.each_point_hull()][::-1] for q in r.each()]
# layer, bottom, top (um above the silicon), material
STACK = [((1, 0), -.27, 0., ACT), ((5, 0), .03, .23, POLY), ((8, 0), .64, 1.06, M1), ((10, 0), 1.6, 2.09, M2), ((30, 0), 2.63, 3.12, M3), ((50, 0), 3.66, 4.15, M4), ((67, 0), 4.69, 5.18, M5),
         ((36, 0), 5.23, 5.38, MIM), ((126, 0), 6.03, 8.03, TM1), ((134, 0), 10.83, 13.83, TM2)]
if CLOSE or VIEW == "input": STACK += [((6, 0), 0., .64, W_), ((19, 0), 1.06, 1.6, W_), ((29, 0), 2.09, 2.63, W_), ((49, 0), 3.12, 3.66, W_), ((66, 0), 4.15, 4.69, W_), ((125, 0), 5.18, 6.03, W_), ((129, 0), 5.38, 6.03, W_), ((133, 0), 8.03, 10.83, W_)]
if BACK or VIEW == "cut": STACK += [((33, 0), -.52, -.27, EM), ((156, 0), -.52, -.27, EM)]          # emitter windows, marked by a glow just behind the silicon
if VIEW == "cut": STACK = [(k, a+.27 if k[0] == 1 else a, b+.05 if k[0] == 1 else b, m) if k[0] not in (33, 156) else (k, .06, .3, m) for k, a, b, m in STACK]   # front side: lift them onto the silicon
for k, a, b, m in STACK: mesh("%d/%d" % k, polys(region(k)), a, b, m)
ZT, ZB = 15.73, -180.; rect = [[(bb.left, bb.bottom), (bb.right, bb.bottom), (bb.right, bb.top), (bb.left, bb.top)]]
if not BACK:
    mesh("silicon", rect, ZB, -.3, SAW if VIEW == "cut" else SUB)
    if VIEW not in ("cell", "cut"): mesh("oxide", polys(clip-region((9, 0))), .001, ZT, OX)          # insulator and passivation, open over the pads
FZ = -.6 if BACK else ZB*U-.02
bpy.ops.mesh.primitive_plane_add(size=400, location=(9, 0, FZ)); bpy.context.object.data.materials.append(FL)

# --- light, camera
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; q = W.node_tree.nodes["Background"].inputs; q[0].default_value = (.012, .02, .045, 1); q[1].default_value = 1.6
def area(loc, at, sx, sy, e, col):
    if VIEW == "output": loc, at = [(17.6-p[0], p[1], p[2]) for p in (loc, at)]          # same rig, turned to the other end
    l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = sx, sy, e, col; o = bpy.data.objects.new("a", l); S.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(at)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area((32, 24, 17), (18, 0, 0), 100, 16, 10500, (.55, .72, 1.)); area((-16, -12, 13), (4, 0, 0), 14, 14, 3000, (1., .82, .62)); area((34, -8, 18), (12, 0, 0), 24, 14, 5500, (.75, .62, 1.))
if VIEW == "cut": area((ct-3., 1.5, 1.6), (ct, .3, 0.), 2., 2., 55, (1., .88, .74)); area((ct-2., -1.5, .5), (ct, .2, -.1), 1.5, 1., 20, (.6, .85, 1.))          # onto the sawn face
C = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", C); S.collection.objects.link(o); S.camera = o
o.location = HP; o.rotation_euler = (Vector(HA)-Vector(HP)).to_track_quat("-Z", "Y").to_euler(); C.lens = HL; C.clip_start = .005; C.clip_end = 1000
C.dof.use_dof = True; C.dof.focus_distance = (o.rotation_euler.to_matrix().transposed() @ (Vector(FP)-Vector(HP))).z*-1; C.dof.aperture_fstop = FN
S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.kernel_optimization_level = "OFF"; pr.get_devices()          # OFF: no per-scene shader compilation, which can stall for minutes
for d in pr.devices: d.use = d.type == "METAL"
y = S.cycles; y.device = "GPU"; y.samples = SPP; y.use_denoising = True; y.max_bounces = 12; y.transparent_max_bounces = 48
S.render.resolution_x = WX; S.render.resolution_y = WX*9//16; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = float(os.environ.get("EXP", 0.))
S.render.filepath = OUT; S.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True); print("rendered", OUT)
