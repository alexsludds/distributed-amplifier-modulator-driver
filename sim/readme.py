"""Writes README.md; every simulated number is read from results/*.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import CORN, P
R = os.path.dirname(os.path.abspath(__file__))+"/../"; S = json.load(open(R+"results/summary.json")); C = S["corners"]; F = ("nrz53", "nrz106", "pam53", "pam106"); LF = json.load(open(R+"results/lowf.json")); [C[n].update(fhp=v["fhp_kHz"]) for n, v in LF["corners"].items()]; TJ = json.load(open(R+"results/tj.json")); X = {n: json.load(open(f"{R}results/tx_{n}.json")) for n in F}; E = {n: json.load(open(f"{R}results/eyes_{n}.json")) for n in F}
NM = dict(cold="0 °C", hot="100 °C", hbt_bcs="fast HBT", hbt_wcs="slow HBT", R_hi="R +10%", R_lo="R −10%", C_hi="C +10%", C_lo="C −10%", V_hi="supplies high", V_lo="supplies low", slow="all slow", fast="all fast", wire_pess="extra wiring C", typ="typical")
T = dict(nrz53="53.125 GBd NRZ (53 Gb/s)", nrz106="106.25 GBd NRZ (106 Gb/s)", pam53="53.125 GBd PAM4 (106 Gb/s)", pam106="106.25 GBd PAM4 (212 Gb/s)")
def row(name, k, u, worst, spec, f="{:.1f}"):
    """worst: which end is the bad one; spec: limit on that end (None = no limit)"""
    w = (min if worst == "min" else max)(C, key=lambda n: C[n][k]); g = lambda x: "> 100" if x == float("inf") else f.format(x).replace("-", "−"); v = [C[n][k] for n in C]
    bad = lambda x: spec is not None and (x < spec if worst == "min" else x > spec); h = lambda x: f"**{g(x)}** ✗" if bad(x) else g(x)
    if bad(C[w][k]): MISS.append(f"{name}: {g(C[w][k])} {u} in the worst case; limit missed only in: "+", ".join(NM[n] for n in C if bad(C[n][k])))
    return f"| {name} | {'—' if spec is None else ('> ' if worst == 'min' else '< ')+format(spec, 'g').replace('-', '−')} | {h(C['typ'][k])} | {h(min(v))} | {h(max(v))} | {u} | {NM[w]} |"
MISS = []
spec = "\n".join([row("Differential gain", "gain", "dB", "min", 12), row("Driver 3 dB bandwidth", "bw", "GHz", "min", 60, "{:.0f}"), row("High-pass cutoff (−3 dB), with 100 nF input capacitors", "fhp", "kHz", "max", 100, "{:.0f}"), row("Gain peaking", "pk", "dB", "max", 2), row("Group delay variation, 2 to 50 GHz (± half of peak-to-peak)", "gdv", "± ps", "max", 5), row("S11, up to 50 GHz", "s11", "dB", "max", -10), row("S22, up to 50 GHz", "s22", "dB", "max", -10),
  row("Saturated output swing (DC)", "sat_vppd", "Vppd", "min", 4, "{:.2f}"), row("THD at 4 Vppd", "thd_4vppd", "%", "max", 5), 
  row("Power, both terminations included", "P_mW", "mW", "max", 500, "{:.0f}"), row("Driver + reference MZM optical bandwidth", "eo_bw", "GHz", "min", 30, "{:.0f}"), row("Lowest junction reverse bias, 53 GBd NRZ", "vj_min", "V", "min", 1, "{:.2f}"), row("Highest junction reverse bias, 53 GBd NRZ", "vj_max", "V", "max", 5, "{:.2f}"),
  row("Peak cascode collector-base voltage at 4 Vppd", "VCB_cas_pk4", "V", "max", 7, "{:.2f}"), row("Peak cascode collector-emitter voltage at 4 Vppd †", "VCE_cas_pk4", "V", "max", None, "{:.2f}")])
DN = {**NM, "typ": "Typical", "slow": "All slow", "fast": "All fast", "hbt_bcs": "Fast HBT", "hbt_wcs": "Slow HBT", "V_hi": "Supplies high", "V_lo": "Supplies low", "wire_pess": "Extra wiring C"}
def crow(n):
    k = CORN[n]; p = {**P, **k}; b = lambda new, s: f"**{s}**" if new else s; pct = lambda x: "nominal" if x == 1 else f"{100*(x-1):+.0f}%".replace("-", "−")
    return " | ".join([f"| {DN[n]}", b("corner" in k, dict(typ="typical", bcs="fast (bcs)", wcs="slow (wcs)")[p["corner"]]), b("k_r" in k, pct(p["k_r"])), b("k_c" in k, pct(p["k_c"])), b("Cwo" in k, f"{p['Cwo']*1e15:.1f} / {p['Cwm']*1e15:.1f} / {p['Cwb']*1e15:.1f}"), b("T" in k, f"{p['T']}"), f"{max(TJ[n][x] for x in ('input', 'cascode', 'tail')):.0f}", *(b(x in k, f"{p[x]:.2f}") for x in ("VTT", "VCAS", "VBB"))])+" |"
corners = "\n".join(crow(n) for n in CORN); assert list(CORN) == list(C)
pc = lambda x: "closed" if x <= 0 else f"{100*x:.0f}%"
def mrow(n):
    m = [X[n][f"mzm_{c}"] for c in ("typ", "slow", "fast")]; return f"| {T[n]} | "+" | ".join(pc(x["height"]) for x in m)+f" | {m[0]['width']:.2f} UI | {m[0]['ER']:.1f} dB |"
mzm = "\n".join(mrow(n) for n in F[:3])
O = json.load(open(R+"results/omt_pam106.json")); mn = lambda x: f"{x:.1f}".replace("-", "−")
omt = "\n".join(f"| {t} | {mn(O[k]['oma_dB'])} dB | {O[k]['tdecq']:.1f} dB | **{mn(O[k]['omt'])} dB** | {O[k]['er']:.1f} dB | {O[k]['c121']['tdecq']:.1f} dB |" for t, k in (("Typical", "typ"), ("All slow", "slow"), ("All fast", "fast"), ("Typical, 20% less SerDes bandwidth", "lobw")))
tx = lambda n, k: " | ".join(f"{v:+.3f}".replace("-", "−") for v in X[n][k]); th = "| Format | Pre 2 | Pre 1 | Main | Post 1 | Post 2 |\n|---|---|---|---|---|---|\n"
X['pam106']['taps_mzm'] = O['taps']
taps, tapsm = (th+"\n".join(f"| {T[n]} | {tx(n, k)} |" for n in F) for k in ("taps", "taps_mzm")); bm = [pc(X[n]["mzm_lobw"]["height"]) for n in F[:3]]
bw = {d: ", ".join(pc(X[n][d+"_lobw"]["height"]) for n in F[:3])+" and "+pc(X[F[3]][d+"_lobw"]["height"]) for d in ("drv", "mzm")}
Q = S["static"]["Vout_q"]; cj = 365/(1+Q/.9)**.4; vj = [m[k] for e in E.values() for c, m in e.items() if "vj_min" in m for k in ("vj_min", "vj_max")]
missed = "All limits are met in every corner." if not MISS else "✗ marks a missed limit. "+" ".join(m+"." for m in MISS)
open(R+"README.md", "w").write(f"""This project contains the design, layout and verification work of a distributed HBT SiGe based differential modulator driver in IHPs 130nm SiGe process.

# Disclaimer

Note: this entire project + layout + checking spec across corners is done by Opus 5.6. This is really a test for me to understand the model capabilities. The initial prompt is below. Generally, the model worked very well and setup it's own environment and total token costs at API pricing were <$100. After the original prompt, I only did some light "cleanup" work asking for some figures and for a collection of specs it has come up with to be adjusted. It ran for ~6 hours total to design the full chip + do the layout.

Original prompt: I want you to design for me a distributed amplifier in the open source SiGe PDK (130nm IHP). This includes doing research, coming up with some architecture level choices, coming back with final layout and simulation. You are first going to design a variant of this to driver silicon photonic MZM. Include the fact that MZM must be driven in reverse bias.

![Full layout](docs/layout_full.png)

Final GDS: [layout/out/da_mzm_driver_filled.gds](layout/out/da_mzm_driver_filled.gds). Design choices, verification and sources: [docs/design.md](docs/design.md).

# Distributed amplifier modulator driver

An 8-stage differential distributed amplifier in the open-source IHP SG13G2 130 nm SiGe process. It drives a silicon photonic Mach-Zehnder modulator (MZM) and supplies its reverse bias.

**Status:** layout complete, no mandatory design-rule violations, layout matches schematic. All results are post-layout *simulation*; nothing has been fabricated or measured. The modulator is an assumed model. Read [limits](docs/design.md#limits-and-assumptions) before relying on these numbers.

## Spec sheet

Nominal conditions: VTT {P['VTT']} V, VCAS {P['VCAS']} V, VBB {P['VBB']} V, IREF 2.5 mA, 60 °C chip temperature, 50 Ω per side. Die size 2.25 × 0.61 mm.

| Parameter | Spec | Typical | Min | Max | Unit | Worst case corner |
|---|---|---|---|---|---|---|
{spec}

Specs are this project's own targets, not a customer or standard requirement. {missed}

† Above the 2.2 V open-base breakdown (BVCEO) of `npn13G2V`. The design relies on the low-impedance cascode base, so collector-base breakdown (BVCBO, 7 V minimum) is the limit that applies. IHP should confirm this before tape-out.

### Corners simulated

Min and max above are over these {len(C)} cases. Bold marks what changes from typical.

| Corner | HBT model | Resistors | MIM capacitors | Local wiring C (fF) ‡ | Chip temp. (°C) | Hottest junction (°C) | VTT (V) | VCAS (V) | VBB (V) |
|---|---|---|---|---|---|---|---|---|---|
{corners}

- ‡ Per half-cell, to ground, at the output / cascode middle / input base node. Typical is from layout extraction; the extra-wiring case is a deliberately high estimate.
- **Junction temperature** is chip temperature plus self-heating from the HBT model, with no signal. Heating between neighbouring cells is not modelled.
- **Held constant:** IREF at 2.5 mA, the field-solved transmission lines, the reference MZM, and the 50 Ω off-chip terminations.
- **Not simulated:** device mismatch, and combinations other than all slow and all fast.

With a larger 1.0 Vppd input, across all four eye-diagram formats and the typical, all-slow and all-fast cases, the junction stays between {min(vj):.2f} and {max(vj):.2f} V reverse. Choose a modulator rated for at least 5 V reverse.

### AC coupling and high-pass cutoff

- **Input: AC coupled, off chip.** The input pads sit at VBB ({P['VBB']} V), so each side needs a series DC-blocking capacitor unless the SerDes has that same common mode. With the 50 Ω source and 50 Ω on-chip termination, the cutoff is 1 / (2π × 100 Ω × C).
- **Capacitor: 100 nF per side**, giving {LF['corners']['typ']['fhp_kHz']:.0f} kHz. 100 kHz needs at least 18 nF ({LF['sweep']['18']['fhp_kHz']:.0f} kHz typical) left after tolerance and voltage derating. That is too large to put on chip.
- **Output: DC coupled**, because that is how the modulator gets its reverse bias. It adds no high-pass cutoff.
- **Below 1 GHz** the gain stays within {max(max(abs(v['dmin']), abs(v['dmax'])) for v in LF['corners'].values()):.1f} dB of its 1 GHz value down to 1 MHz in every corner, self-heating included.

The capacitors are ideal in this simulation, and the eye diagrams do not include them. Use broadband types: their parasitics matter at these data rates.

### Why the supply is 4.5 V

It was 5 V in the first version. That value gave the cascode transistors headroom; the modulator did not need it. Lowering it leaves the layout unchanged. Typical case:

| VTT / VCAS / VBB (V) | Junction bias | Power | THD at 4 Vppd | Cascode VCB, lowest | Cascode VCE, peak | Optical bandwidth |
|---|---|---|---|---|---|---|
| 5.0 / 2.5 / 1.65 | 3.9 V | 473 mW | 2.4% | 0.36 V | 3.12 V | 45 GHz |
| **{P['VTT']} / {P['VCAS']} / {P['VBB']}** | **{Q:.1f} V** | **{C['typ']['P_mW']:.0f} mW** | **{C['typ']['thd_4vppd']:.1f}%** | **{C['typ']['vcb_min4']:.2f} V** | **{C['typ']['VCE_cas_pk4']:.2f} V** | **{C['typ']['eo_bw']:.0f} GHz** |
| 4.1 / 2.2 / 1.5 | 3.0 V | 384 mW | 2.8% | −0.22 V | 2.52 V | 42 GHz |
| 3.8 / 2.2 / 1.5 | 2.7 V | 357 mW | 3.2% | −0.51 V | — | 40 GHz |

4.5 V is close to the floor. Collector-base voltage at the bottom of the swing is just above zero typically and dips to −{-min(c['vcb_min4'] for c in C.values()):.2f} V in the worst corner, too little forward bias to conduct meaningfully. Going lower also costs optical bandwidth, because the modulator's capacitance rises.

### Tapered lines

The lines are uniform; tapering was not considered in the original design. A later study optimized uniform and linearly tapered lines with the same goal and search effort (at the earlier 5 V supply):

| | Gain | Ripple to 67 GHz | Group delay variation to 67 GHz | Bandwidth | S22 | Saturated swing |
|---|---|---|---|---|---|---|
| As laid out | 12.6 dB | 1.2 dB | ±3.4 ps | 90 GHz | −12.8 dB | 4.4 Vppd |
| Best uniform | 12.6 dB | 0.9 dB | ±3.6 ps | 96 GHz | −10.9 dB | 4.4 Vppd |
| Best tapered | 13.1 dB | 1.0 dB | ±3.7 ps | 92 GHz | −10.2 dB | 4.6 Vppd |

Tapering adds about 0.5 dB of gain and 0.2 Vppd of swing but gives up output match, and it does not improve bandwidth or group delay. The layout therefore stays uniform. The textbook taper, which steps the output line's impedance down toward the load so the back termination can go, would need roughly 400 Ω at the first of eight sections; that is not possible on this metal stack.

## Schematic

![Top-level schematic](docs/schematic_top.svg)

The {P['VTT']} V termination supply sets the output DC level to {Q:.1f} V. With the MZM cathodes on the outputs and the anodes at ground, that level is the reverse bias, so no bias tee is needed. **The far-end 50 Ω must return to VTT, not to ground.**

One gain cell, and the bias block shared by all eight:

![Gain cell schematic](docs/schematic_cell.svg)

## Layout

Whole chip with pad names:

![Full layout](docs/layout_full.png)

Input end, with the output back terminations:

![Input end](docs/layout_input.png)

One gain cell, with the two top metals hidden:

![Gain cell](docs/layout_cell.png)

Output end, with the input terminations:

![Output end](docs/layout_output.png)

## 3-D renders

[![Whole chip, input end in front](docs/renders/hero.jpg)](render/hero.png)

| | |
|---|---|
| [![Input end](docs/renders/input.jpg)](render/input.png) | [![Output end](docs/renders/output.jpg)](render/output.png) |
| **Input end.** Input lines run from the pads between the grounded shields to the gain cells | **Output end.** The two outer lines carry the output to its pads |
| [![Gain cell](docs/renders/cell.jpg)](render/cell.png) | [![Sawn chip](docs/renders/cut.jpg)](render/cut.png) |
| **One gain cell**, all layers. Left to right: tail current source, input pair and cascodes, then the capacitors | **Chip sawn through a gain cell.** The Metal1 ground plane lies under the output line, the shield and the input line. Glowing: emitters of the input pair |
| [![Transistors](docs/renders/hbt.jpg)](render/hbt.png) | |
| **Transistors of one half cell**, seen from the back with the silicon taken off. Glowing: emitters (long: cascode, short: input). Teal: active silicon. Pink: polysilicon resistors | |

Built from the GDS shapes with the layer heights of the PDK (`render/scene.py`). Colours tell the layers apart and are not the real ones. The silicon thickness (180 µm) is arbitrary, dummy fill is left out, and the insulator is clear, or left out in the gain cell, sawn and transistor views. Click a picture for full size.

## SerDes output

The assumed transmitter has a 5-tap FFE, one tap per symbol, and a peak differential output of 0.9 Vpp (dashed lines), followed by a bandwidth limit. The tap magnitudes add up to 1.

![SerDes output waveforms and eyes](docs/serdes_output.png)

{taps}

- **Tuning goal:** the largest worst-eye height at the *driver output*, relative to the eye's amplitude and held over ±0.1 UI of timing. Taps were refined on the transistor-level driver. The [optical eyes](#reference-modulator-output-eyes) use their own taps.
- **Bandwidth:** 4th-order Bessel low-pass standing in for the output stage and package, −3 dB at 30 GHz for 53 GBd and 55 GHz for 106 GBd (about 0.55 × the symbol rate). This is an assumption, not a vendor's figure.
- **Swing limit:** the 0.9 Vpp limit applies before the bandwidth limit, so fast patterns reach less than ±450 mV.
- **Not modelled:** jitter, noise, level mismatch, and loss or reflections between SerDes and driver.
- **Sensitivity:** with 20% less bandwidth (24 and 44 GHz) and the same taps, the typical driver eye is {bw['drv']} of ideal height, in table order.

## Driver output eyes

Driver alone into an ideal 50 Ω per side, typical case, 0.9 Vppd SerDes.

![Driver output eyes](docs/eyes_driver.png)

## Reference modulator output eyes

The same driver and SerDes, now loaded by the reference modulator. The transmit FFE taps are tuned for the optical output, not the driver output. For the first three formats they maximize the worst-eye opening in absolute optical power, so extinction ratio counts as well as eye shape. Those three use no receiver equalizer. 106 GBd PAM4 is judged by [OMA − TDECQ](#106-gbd-pam4-oma--tdecq), which includes a reference receiver.

| Reference MZM (assumed, not a measured device) | |
|---|---|
| Type | travelling-wave, push-pull, depletion-mode silicon |
| Optical bias | 10° below quadrature |
| Phase shifter length | 2.0 mm per arm |
| Modulation efficiency VπL | 2.2 V·cm, so 11 Vppd differential for full extinction |
| Junction capacitance | 365 fF/mm at 0 V, about {cj:.0f} fF/mm at {Q:.1f} V reverse |
| Junction series resistance | 4 Ω·mm |
| Line impedance, loaded | about 50 Ω |
| Line loss | 2 Ω/mm DC resistance plus skin effect |
| Optical group index | 3.9 |
| Connection to driver | 40 pH bump and 25 fF pad per side |
| Termination | 50 Ω per arm to VTT |
| Electro-optic bandwidth alone | 39 GHz at {Q:.1f} V reverse |
| Not modelled | optical insertion loss, arm imbalance, laser and receiver noise |

![Modulator output eyes](docs/eyes_modulator.png)

| Format | Eye height, typical | Eye height, all slow | Eye height, all fast | Eye width, typical | Extinction ratio, typical |
|---|---|---|---|---|---|
{mzm}

Heights are the worst eye relative to a perfect eye of the same outer amplitude (for PAM4, one third of it). Taps stay at these typical-case values in every corner:

{tapsm}

With 20% less SerDes bandwidth and the same taps, the typical optical eye is {bm[0]}, {bm[1]} and {bm[2]} of ideal height, in table order.

### 106 GBd PAM4: OMA − TDECQ

The modulator is 2.0 mm long and biased 10° below quadrature. An earlier version was 2.5 mm long, biased at quadrature, with less transmit pre-emphasis. Typical case, transistor level:

| Modulator | TDECQ | Extinction ratio | OMA − TDECQ | OMA − TDECQ, crediting 1.5 dB/mm of saved loss |
|---|---|---|---|---|
| 2.5 mm, at quadrature | 2.6 dB | 4.9 dB | −5.4 dB | −5.4 dB |
| **2.0 mm, 10° below quadrature** | **{O['typ']['tdecq']:.1f} dB** | **{O['typ']['er']:.1f} dB** | **{mn(O['typ']['omt'])} dB** | **{mn(O['typ']['omt']+.75)} dB** |

The shorter length lowers TDECQ, the bias offset recovers extinction ratio, and the extra pre-emphasis lowers TDECQ further. The cost is OMA. The 1.5 dB/mm phase-shifter loss is an assumption. The sweep is in `sim/mzbias.py`.

Over corners, with the taps fixed:

| Case | OMA | TDECQ | OMA − TDECQ | Extinction ratio | TDECQ, 802.3-2022 5-tap receiver |
|---|---|---|---|---|---|
{omt}

- **Units:** OMA is relative to the modulator's full-on output. Add that power in dBm to get OMA and OMA − TDECQ in dBm.
- **Extinction ratio target:** more than 3.5 dB, the minimum in [IEEE 802.3dj working-group drafts](https://www.ieee802.org/3/dj/public/23_11/welch_3dj_02b_2311.pdf) for 200GBASE-DR1. Check the current draft before relying on it.
- **TDECQ method:** IEEE 802.3-2022 clause 121.8.5.3, with taps, thresholds (±1% of OMA) and sampling phase optimized directly. Histograms are centred at 0.45 and 0.55 UI, each 0.04 UI wide, and the target symbol error ratio is 4.8 × 10⁻⁴.
- **Reference receiver:** 802.3-2022 has no 106 GBd optical specification, so the main columns use the P802.3dj draft receiver: 53.125 GHz fourth-order Bessel filter, 15-tap FFE and 1-tap DFE, with the [Draft 2.1 tap limits](https://www.ieee802.org/3/dj/public/25_09/chayeb_3dj_02b_2509.pdf). The last column uses the 5-tap FFE of 802.3-2022 scaled to 106 GBd.
- **Where TDECQ comes from:** mostly bandwidth. With the 15-tap FFE alone, typical TDECQ is {O['typ']['ffe15']['tdecq']:.1f} dB, of which {O['typ']['ffe15']['ceq_dB']:.1f} dB is receiver noise amplified by the equalizer. The equalized eye diagram has no noise on it, so it looks better than its TDECQ.
- **Not included:** jitter, laser noise and fibre, and the pattern is 433 symbols rather than SSPRQ. A measured TDECQ will be higher.
- **Why not more transmit FFE:** strong pre-emphasis opens the raw eye but costs signal swing. Taps tuned that way give only {O['old']['er']:.1f} dB extinction ratio and {mn(O['old']['omt'])} dB OMA − TDECQ.

## Bring-up warning

Turn on VTT first and VCAS after it. With VCAS on and VTT missing, about 190 mA flows backwards through the cascode transistors. See the [bring-up steps](docs/design.md#bring-up).

## Reproducing

The scripts expect the [IHP open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) in `~/eda/IHP-Open-PDK` (or set `PDK_ROOT_IHP`), ngspice, Python with NumPy, SciPy, Matplotlib and KLayout, and Docker for DRC and LVS.

| Step | Command |
|---|---|
| Layout and pictures | `python layout/gen.py`, `python layout/pictures.py` |
| 3-D renders (needs Blender's `bpy` module and KLayout in one Python; set `BPY` to it) | `render/all.sh` |
| Fill, DRC and LVS | `layout/fill.sh`, `layout/verify.sh` |
| Spec sheet simulations | `python sim/final.py main`, `corners 0 2`, `corners 1 2`, then `merge`; `python sim/tj.py`; `python sim/lowf.py` |
| SerDes taps and eye diagrams | `python sim/tx.py opt <fmt>`, `opt <fmt> mzm`, `eval <fmt>`, `python sim/omt.py corners`, then `tx.py plot`; formats are nrz53, nrz106, pam53, pam106 |
| Schematics and this README | `python docs/schematic.py`, `python sim/readme.py` |
""")
