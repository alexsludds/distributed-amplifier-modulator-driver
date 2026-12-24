"""Writes README.md; every simulated number is read from results/*.json."""
import json, os
R = os.path.dirname(os.path.abspath(__file__))+"/../"; S = json.load(open(R+"results/summary.json")); C = S["corners"]; F = ("nrz53", "nrz106", "pam53", "pam106"); X = {n: json.load(open(f"{R}results/tx_{n}.json")) for n in F}; E = {n: json.load(open(f"{R}results/eyes_{n}.json")) for n in F}
NM = dict(cold="0 °C", hot="100 °C", hbt_bcs="fast HBT", hbt_wcs="slow HBT", R_hi="R +10%", R_lo="R −10%", C_hi="C +10%", C_lo="C −10%", V_hi="supplies high", V_lo="supplies low", slow="all slow", fast="all fast", wire_pess="extra wiring C", typ="typical")
T = dict(nrz53="53.125 GBd NRZ (53 Gb/s)", nrz106="106.25 GBd NRZ (106 Gb/s)", pam53="53.125 GBd PAM4 (106 Gb/s)", pam106="106.25 GBd PAM4 (212 Gb/s)")
def row(name, k, u, worst, f="{:.1f}"):
    w = (min if worst == "min" else max)(C, key=lambda n: C[n][k]); g = lambda x: "> 100" if x == float("inf") else f.format(x).replace("-", "−"); v = [C[n][k] for n in C]
    return f"| {name} | {g(C['typ'][k])} | {g(min(v))} | {g(max(v))} | {u} | {NM[w]} |"
spec = "\n".join([row("Differential gain", "gain", "dB", "min"), row("Driver 3 dB bandwidth", "bw", "GHz", "min", "{:.0f}"), row("Gain peaking", "pk", "dB", "max"), row("S11, up to 50 GHz", "s11", "dB", "max"), row("S22, up to 50 GHz", "s22", "dB", "max"),
  row("Saturated output swing (DC)", "sat_vppd", "Vppd", "min", "{:.2f}"), row("THD at 4 Vppd", "thd_4vppd", "%", "max"), row("Stability factor µ, differential, to 200 GHz", "mu_dm", "", "min", "{:.2f}"), row("Stability factor µ, common mode, to 200 GHz", "mu_cm", "", "min", "{:.2f}"),
  row("Power, both terminations included", "P_mW", "mW", "max", "{:.0f}"), row("Driver + reference MZM optical bandwidth", "eo_bw", "GHz", "min", "{:.0f}"), row("Lowest junction reverse bias, 53 GBd NRZ", "vj_min", "V", "min", "{:.2f}"), row("Highest junction reverse bias, 53 GBd NRZ", "vj_max", "V", "max", "{:.2f}"), row("Peak cascode VCE at 4 Vppd", "VCE_cas_pk4", "V", "max", "{:.2f}")])
pc = lambda x: "closed" if x <= 0 else f"{100*x:.0f}%"
def erow(n, d, extra):
    m = [X[n][f"{d}_{c}"] for c in ("typ", "slow", "fast")]; return f"| {T[n]} | {pc(X[n][d+'_typ_none']['height'])} | "+" | ".join("**"*(i == 0)+pc(x["height"])+"**"*(i == 0) for i, x in enumerate(m))+" | "+extra(m)+" |"
drv = "\n".join(erow(n, "drv", lambda m: f"{m[0]['height_abs']*1e3:.0f} mV | {m[0]['width']:.2f} UI | {m[0]['pp']:.1f} Vppd") for n in F)
mzm = "\n".join(erow(n, "mzm", lambda m: " / ".join(pc(x["ffe_height"]) for x in m)+f" | {m[0]['ER']:.1f} dB") for n in F)
taps = "\n".join(f"| {T[n]} | "+" | ".join(f"{v:+.3f}".replace("-", "−") for v in X[n]["taps"])+" |" for n in F)
bw = {n: pc(X[n]["drv_lobw"]["height"]) for n in F}
open(R+"README.md", "w").write(f"""<img src="assets/icon.svg" width="64" height="64" alt="">

# Distributed amplifier modulator driver

An 8-stage differential distributed amplifier in the open-source IHP SG13G2 130 nm SiGe process. It drives a silicon photonic Mach-Zehnder modulator (MZM) and supplies its reverse bias.

**Status:** layout complete, no mandatory design-rule violations, layout matches schematic. All results are post-layout *simulation*; nothing has been fabricated or measured. The modulator is an assumed model. Read [limits](docs/design.md#limits-and-assumptions) before relying on these numbers.

## Spec sheet

Nominal conditions: VTT 5 V, VCAS 2.5 V, VBB 1.65 V, IREF 2.5 mA, 60 °C, 50 Ω per side. Die size 2.25 × 0.61 mm.

| Parameter | Typical | Min | Max | Unit | Worst case |
|---|---|---|---|---|---|
{spec}

Min and max are over {len(C)} cases: typical, 0 and 100 °C, fast and slow HBT, resistors ±10%, capacitors ±10%, supplies ±5%, pessimistic wiring capacitance, and all-slow and all-fast combinations. Mismatch is not included.

With a larger 1.0 Vppd input, across all four eye-diagram formats and the typical, all-slow and all-fast cases, the junction stays between {min(m['vj_min'] for e in E.values() for k, m in e.items() if 'vj_min' in m):.2f} and {max(m['vj_max'] for e in E.values() for k, m in e.items() if 'vj_max' in m):.2f} V reverse. Choose a modulator rated for at least 5.5 V reverse.

### Eye opening at the driver output

With the 0.9 Vppd SerDes and transmit FFE [described below](#serdes-output). Taps are fixed at their typical-case values in every corner.

| Format | Typical, no FFE | Typical, FFE | All slow, FFE | All fast, FFE | Height, typ. FFE | Width, typ. FFE | Swing, typ. FFE |
|---|---|---|---|---|---|---|---|
{drv}

Percentages are the height of the worst eye relative to a perfect eye of the same outer amplitude (for PAM4, one third of the outer amplitude).

## Schematic

![Top-level schematic](docs/schematic_top.svg)

The 5 V termination supply sets the output DC level to {S['static']['Vout_q']:.1f} V. With the MZM cathodes on the outputs and the anodes at ground, that level is the reverse bias, so no bias tee is needed. **The far-end 50 Ω must return to VTT, not to ground.**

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

## SerDes output

The assumed transmitter has a 5-tap FFE, one tap per symbol, and a peak differential output of 0.9 Vpp (dashed lines), followed by a bandwidth limit. The tap magnitudes add up to 1.

![SerDes output waveforms and eyes](docs/serdes_output.png)

| Format | Pre 2 | Pre 1 | Main | Post 1 | Post 2 |
|---|---|---|---|---|---|
{taps}

- **Tuning goal:** the largest worst-eye height at the *driver output*, relative to the eye's amplitude and held over ±0.1 UI of timing. Taps were refined on the transistor-level driver.
- **Bandwidth:** 4th-order Bessel low-pass standing in for the output stage and package, −3 dB at 30 GHz for 53 GBd and 55 GHz for 106 GBd (about 0.55 × the symbol rate). This is an assumption, not a vendor's figure.
- **Swing limit:** the 0.9 Vpp limit applies before the bandwidth limit, so fast patterns reach less than ±450 mV.
- **Not modelled:** jitter, noise, level mismatch, and loss or reflections between SerDes and driver.
- **Sensitivity:** with 20% less bandwidth (24 and 44 GHz) and the same taps, the typical driver eye is {bw['nrz53']}, {bw['nrz106']}, {bw['pam53']} and {bw['pam106']} of ideal height, in table order. At 106 GBd the peak height rises but PAM4 tolerates less timing error.

## Driver output eyes

Driver alone into an ideal 50 Ω per side, typical case, 0.9 Vppd SerDes.

![Driver output eyes](docs/eyes_driver.png)

## Reference modulator output eyes

The same driver, SerDes and taps, now loaded by the reference modulator.

| Reference MZM (assumed, not a measured device) | |
|---|---|
| Type | travelling-wave, push-pull, depletion-mode silicon, biased at quadrature |
| Phase shifter length | 2.5 mm per arm |
| Modulation efficiency VπL | 2.2 V·cm, so 8.8 Vppd differential for full extinction |
| Junction capacitance | 365 fF/mm at 0 V, about 187 fF/mm at 3.9 V reverse |
| Junction series resistance | 4 Ω·mm |
| Line impedance, loaded | about 50 Ω |
| Line loss | 2 Ω/mm DC resistance plus skin effect |
| Optical group index | 3.9 |
| Connection to driver | 40 pH bump and 25 fF pad per side |
| Termination | 50 Ω per arm to VTT |
| Electro-optic bandwidth alone | 36 GHz at 3.9 V reverse |
| Not modelled | optical insertion loss, arm imbalance, laser and receiver noise |

![Modulator output eyes](docs/eyes_modulator.png)

| Format | Typical, no FFE | Typical, FFE | All slow, FFE | All fast, FFE | Plus 5-tap receiver FFE (typ / slow / fast) | Extinction ratio, typ. FFE |
|---|---|---|---|---|---|---|
{mzm}

The taps are tuned for the driver output, not for this eye, but they help here too. **106 GBd PAM4 still needs receiver equalization:** the 36 GHz modulator leaves its eye almost closed. An ideal, noise-free 5-tap receiver FFE reopens it:

![Equalized modulator output eyes at 106 GBd](docs/eyes_modulator_ffe.png)

## Bring-up warning

Turn on VTT first and VCAS after it. With VCAS on and VTT missing, about 200 mA flows backwards through the cascode transistors. See the [bring-up steps](docs/design.md#bring-up).

## Reproducing

The scripts expect the [IHP open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) in `~/eda/IHP-Open-PDK` (or set `PDK_ROOT_IHP`), ngspice, Python with NumPy, SciPy, Matplotlib and KLayout, and Docker for DRC and LVS.

| Step | Command |
|---|---|
| Layout and pictures | `python layout/gen.py`, `python layout/pictures.py` |
| Fill, DRC and LVS | `layout/fill.sh`, `layout/verify.sh` |
| Spec sheet simulations | `python sim/final.py main`, `corners 0 2`, `corners 1 2`, then `merge` |
| SerDes taps and eye diagrams | `python sim/tx.py opt <fmt>`, `eval <fmt>`, then `plot`; formats are nrz53, nrz106, pam53, pam106 |
| Schematics and this README | `python docs/schematic.py`, `python sim/readme.py` |

Final GDS: [layout/out/da_mzm_driver_filled.gds](layout/out/da_mzm_driver_filled.gds). Design choices, verification and sources: [docs/design.md](docs/design.md).
""")
