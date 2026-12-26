This project contains the design, layout and verification work of a distributed HBT SiGe based differential modulator driver in IHPs 130nm SiGe process.

# Disclaimer

Note: this entire project + layout + checking spec across corners is done by Opus 5.6. This is really a test for me to understand the model capabilities. The initial prompt is below. Generally, the model worked very well and setup it's own environment and total token costs at API pricing were <$100. After the original prompt, I only did some light "cleanup" work asking for some figures and for a collection of specs it has come up with to be adjusted. It ran for ~6 hours total to design the full chip + do the layout.

Original prompt: I want you to design for me a distributed amplifier in the open source SiGe PDK (130nm IHP). This includes doing research, coming up with some architecture level choices, coming back with final layout and simulation. You are first going to design a variant of this to driver silicon photonic MZM. Include the fact that MZM must be driven in reverse bias.

![Full layout](docs/layout_full.png)

Final GDS: [layout/out/da_mzm_driver_filled.gds](layout/out/da_mzm_driver_filled.gds). Design choices, verification and sources: [docs/design.md](docs/design.md).

# Distributed amplifier modulator driver

An 8-stage differential distributed amplifier in the open-source IHP SG13G2 130 nm SiGe process. It drives a silicon photonic Mach-Zehnder modulator (MZM) and supplies its reverse bias.

**Status:** layout complete, no mandatory design-rule violations, layout matches schematic. All results are post-layout *simulation*; nothing has been fabricated or measured. The modulator is an assumed model. Read [limits](docs/design.md#limits-and-assumptions) before relying on these numbers.

## Spec sheet

Nominal conditions: VTT 4.5 V, VCAS 2.3 V, VBB 1.6 V, IREF 2.5 mA, 60 °C chip temperature, 50 Ω per side. Die size 2.25 × 0.61 mm.

| Parameter | Spec | Typical | Min | Max | Unit | Worst case corner |
|---|---|---|---|---|---|---|
| Differential gain | > 12 | 12.6 | 12.3 | 13.0 | dB | slow HBT |
| Driver 3 dB bandwidth | > 60 | 88 | 64 | > 100 | GHz | all slow |
| High-pass cutoff (−3 dB), with 100 nF input capacitors | < 100 | 16 | 15 | 17 | kHz | all fast |
| Gain peaking | < 2 | 0.6 | 0.0 | 1.9 | dB | all fast |
| Group delay variation, 2 to 50 GHz (± half of peak-to-peak) | < 5 | 2.4 | 1.8 | 3.4 | ± ps | all slow |
| S11, up to 50 GHz | < −10 | −16.4 | −17.7 | −15.1 | dB | R +10% |
| S22, up to 50 GHz | < −10 | −12.8 | −13.8 | −11.7 | dB | extra wiring C |
| Saturated output swing (DC) | > 4 | 4.37 | 4.14 | 4.58 | Vppd | R −10% |
| THD at 4 Vppd | < 5 | 2.5 | 1.7 | 4.4 | % | R −10% |
| Power, both terminations included | < 500 | 424 | 398 | 447 | mW | supplies high |
| Driver + reference MZM optical bandwidth | > 30 | 43 | **28** ✗ | 58 | GHz | all slow |
| Lowest junction reverse bias, 53 GBd NRZ | > 1 | 2.15 | 1.97 | 2.34 | V | supplies low |
| Highest junction reverse bias, 53 GBd NRZ | < 5 | 4.44 | 4.15 | 4.73 | V | all fast |
| Peak cascode collector-base voltage at 4 Vppd | < 7 | 2.10 | 1.96 | 2.27 | V | all fast |
| Peak cascode collector-emitter voltage at 4 Vppd † | — | 2.82 | 2.65 | 3.03 | V | all fast |

Specs are this project's own targets, not a customer or standard requirement. ✗ marks a missed limit. Driver + reference MZM optical bandwidth: 28 GHz in the worst case; limit missed only in: all slow.

† Above the 2.2 V open-base breakdown (BVCEO) of `npn13G2V`. The design relies on the low-impedance cascode base, so collector-base breakdown (BVCBO, 7 V minimum) is the limit that applies. IHP should confirm this before tape-out.

### Corners simulated

Min and max above are over these 14 cases. Bold marks what changes from typical.

| Corner | HBT model | Resistors | MIM capacitors | Local wiring C (fF) ‡ | Chip temp. (°C) | Hottest junction (°C) | VTT (V) | VCAS (V) | VBB (V) |
|---|---|---|---|---|---|---|---|---|---|
| Typical | typical | nominal | nominal | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| 0 °C | typical | nominal | nominal | 14.5 / 5.0 / 5.5 | **0** | 10 | 4.50 | 2.30 | 1.60 |
| 100 °C | typical | nominal | nominal | 14.5 / 5.0 / 5.5 | **100** | 110 | 4.50 | 2.30 | 1.60 |
| Fast HBT | **fast (bcs)** | nominal | nominal | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| Slow HBT | **slow (wcs)** | nominal | nominal | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| R +10% | typical | **+10%** | nominal | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| R −10% | typical | **−10%** | nominal | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| C +10% | typical | nominal | **+10%** | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| C −10% | typical | nominal | **−10%** | 14.5 / 5.0 / 5.5 | 60 | 70 | 4.50 | 2.30 | 1.60 |
| Supplies high | typical | nominal | nominal | 14.5 / 5.0 / 5.5 | 60 | 71 | **4.72** | **2.42** | **1.68** |
| Supplies low | typical | nominal | nominal | 14.5 / 5.0 / 5.5 | 60 | 70 | **4.28** | **2.19** | **1.52** |
| All slow | **slow (wcs)** | **+10%** | **+10%** | 14.5 / 5.0 / 5.5 | **100** | 110 | **4.28** | **2.19** | **1.52** |
| All fast | **fast (bcs)** | **−10%** | **−10%** | 14.5 / 5.0 / 5.5 | **0** | 10 | **4.72** | **2.42** | **1.68** |
| Extra wiring C | typical | nominal | nominal | **22.0 / 14.0 / 8.0** | 60 | 70 | 4.50 | 2.30 | 1.60 |

- ‡ Per half-cell, to ground, at the output / cascode middle / input base node. Typical is from layout extraction; the extra-wiring case is a deliberately high estimate.
- **Junction temperature** is chip temperature plus self-heating from the HBT model, with no signal. Heating between neighbouring cells is not modelled.
- **Held constant:** IREF at 2.5 mA, the field-solved transmission lines, the reference MZM, and the 50 Ω off-chip terminations.
- **Not simulated:** device mismatch, and combinations other than all slow and all fast.

With a larger 1.0 Vppd input, across all four eye-diagram formats and the typical, all-slow and all-fast cases, the junction stays between 2.02 and 4.83 V reverse. Choose a modulator rated for at least 5 V reverse.

### AC coupling and high-pass cutoff

- **Input: AC coupled, off chip.** The input pads sit at VBB (1.6 V), so each side needs a series DC-blocking capacitor unless the SerDes has that same common mode. With the 50 Ω source and 50 Ω on-chip termination, the cutoff is 1 / (2π × 100 Ω × C).
- **Capacitor: 100 nF per side**, giving 16 kHz. 100 kHz needs at least 18 nF (87 kHz typical) left after tolerance and voltage derating. That is too large to put on chip.
- **Output: DC coupled**, because that is how the modulator gets its reverse bias. It adds no high-pass cutoff.
- **Below 1 GHz** the gain stays within 0.2 dB of its 1 GHz value down to 1 MHz in every corner, self-heating included.

The capacitors are ideal in this simulation, and the eye diagrams do not include them. Use broadband types: their parasitics matter at these data rates.

### Why the supply is 4.5 V

It was 5 V in the first version. That value gave the cascode transistors headroom; the modulator did not need it. Lowering it leaves the layout unchanged. Typical case:

| VTT / VCAS / VBB (V) | Junction bias | Power | THD at 4 Vppd | Cascode VCB, lowest | Cascode VCE, peak | Optical bandwidth |
|---|---|---|---|---|---|---|
| 5.0 / 2.5 / 1.65 | 3.9 V | 473 mW | 2.4% | 0.36 V | 3.12 V | 45 GHz |
| **4.5 / 2.3 / 1.6** | **3.4 V** | **424 mW** | **2.5%** | **0.07 V** | **2.82 V** | **43 GHz** |
| 4.1 / 2.2 / 1.5 | 3.0 V | 384 mW | 2.8% | −0.22 V | 2.52 V | 42 GHz |
| 3.8 / 2.2 / 1.5 | 2.7 V | 357 mW | 3.2% | −0.51 V | — | 40 GHz |

4.5 V is close to the floor. Collector-base voltage at the bottom of the swing is just above zero typically and dips to −0.09 V in the worst corner, too little forward bias to conduct meaningfully. Going lower also costs optical bandwidth, because the modulator's capacitance rises.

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

The 4.5 V termination supply sets the output DC level to 3.4 V. With the MZM cathodes on the outputs and the anodes at ground, that level is the reverse bias, so no bias tee is needed. **The far-end 50 Ω must return to VTT, not to ground.**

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

| Format | Pre 2 | Pre 1 | Main | Post 1 | Post 2 |
|---|---|---|---|---|---|
| 53.125 GBd NRZ (53 Gb/s) | +0.005 | −0.027 | +0.922 | −0.011 | −0.035 |
| 106.25 GBd NRZ (106 Gb/s) | +0.024 | −0.157 | +0.783 | +0.025 | +0.011 |
| 53.125 GBd PAM4 (106 Gb/s) | +0.001 | −0.031 | +0.909 | −0.027 | −0.032 |
| 106.25 GBd PAM4 (212 Gb/s) | +0.031 | −0.113 | +0.770 | +0.061 | +0.025 |

- **Tuning goal:** the largest worst-eye height at the *driver output*, relative to the eye's amplitude and held over ±0.1 UI of timing. Taps were refined on the transistor-level driver. The [optical eyes](#reference-modulator-output-eyes) use their own taps.
- **Bandwidth:** 4th-order Bessel low-pass standing in for the output stage and package, −3 dB at 30 GHz for 53 GBd and 55 GHz for 106 GBd (about 0.55 × the symbol rate). This is an assumption, not a vendor's figure.
- **Swing limit:** the 0.9 Vpp limit applies before the bandwidth limit, so fast patterns reach less than ±450 mV.
- **Not modelled:** jitter, noise, level mismatch, and loss or reflections between SerDes and driver.
- **Sensitivity:** with 20% less bandwidth (24 and 44 GHz) and the same taps, the typical driver eye is 90%, 93%, 77% and 54% of ideal height, in table order.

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
| Junction capacitance | 365 fF/mm at 0 V, about 195 fF/mm at 3.4 V reverse |
| Junction series resistance | 4 Ω·mm |
| Line impedance, loaded | about 50 Ω |
| Line loss | 2 Ω/mm DC resistance plus skin effect |
| Optical group index | 3.9 |
| Connection to driver | 40 pH bump and 25 fF pad per side |
| Termination | 50 Ω per arm to VTT |
| Electro-optic bandwidth alone | 39 GHz at 3.4 V reverse |
| Not modelled | optical insertion loss, arm imbalance, laser and receiver noise |

![Modulator output eyes](docs/eyes_modulator.png)

| Format | Eye height, typical | Eye height, all slow | Eye height, all fast | Eye width, typical | Extinction ratio, typical |
|---|---|---|---|---|---|
| 53.125 GBd NRZ (53 Gb/s) | 90% | 80% | 95% | 0.97 UI | 4.5 dB |
| 106.25 GBd NRZ (106 Gb/s) | 80% | 64% | 89% | 0.84 UI | 3.2 dB |
| 53.125 GBd PAM4 (106 Gb/s) | 72% | 46% | 76% | 0.50 UI | 4.4 dB |

Heights are the worst eye relative to a perfect eye of the same outer amplitude (for PAM4, one third of it). Taps stay at these typical-case values in every corner:

| Format | Pre 2 | Pre 1 | Main | Post 1 | Post 2 |
|---|---|---|---|---|---|
| 53.125 GBd NRZ (53 Gb/s) | +0.002 | −0.031 | +0.903 | −0.033 | −0.031 |
| 106.25 GBd NRZ (106 Gb/s) | +0.002 | −0.120 | +0.806 | −0.066 | +0.006 |
| 53.125 GBd PAM4 (106 Gb/s) | +0.017 | −0.045 | +0.875 | −0.033 | −0.030 |
| 106.25 GBd PAM4 (212 Gb/s) | +0.000 | −0.100 | +0.850 | −0.050 | +0.000 |

With 20% less SerDes bandwidth and the same taps, the typical optical eye is 84%, 72% and 53% of ideal height, in table order.

### 106 GBd PAM4: OMA − TDECQ

The modulator is 2.0 mm long and biased 10° below quadrature. An earlier version was 2.5 mm long, biased at quadrature, with less transmit pre-emphasis. Typical case, transistor level:

| Modulator | TDECQ | Extinction ratio | OMA − TDECQ | OMA − TDECQ, crediting 1.5 dB/mm of saved loss |
|---|---|---|---|---|
| 2.5 mm, at quadrature | 2.6 dB | 4.9 dB | −5.4 dB | −5.4 dB |
| **2.0 mm, 10° below quadrature** | **1.9 dB** | **4.0 dB** | **−6.3 dB** | **−5.5 dB** |

The shorter length lowers TDECQ, the bias offset recovers extinction ratio, and the extra pre-emphasis lowers TDECQ further. The cost is OMA. The 1.5 dB/mm phase-shifter loss is an assumption. The sweep is in `sim/mzbias.py`.

Over corners, with the taps fixed:

| Case | OMA | TDECQ | OMA − TDECQ | Extinction ratio | TDECQ, 802.3-2022 5-tap receiver |
|---|---|---|---|---|---|
| Typical | −4.4 dB | 1.9 dB | **−6.3 dB** | 4.0 dB | 2.5 dB |
| All slow | −4.6 dB | 2.4 dB | **−7.0 dB** | 3.8 dB | 3.9 dB |
| All fast | −4.2 dB | 1.6 dB | **−5.8 dB** | 4.2 dB | 1.8 dB |
| Typical, 20% less SerDes bandwidth | −4.4 dB | 2.2 dB | **−6.6 dB** | 4.0 dB | 3.1 dB |

- **Units:** OMA is relative to the modulator's full-on output. Add that power in dBm to get OMA and OMA − TDECQ in dBm.
- **Extinction ratio target:** more than 3.5 dB, the minimum in [IEEE 802.3dj working-group drafts](https://www.ieee802.org/3/dj/public/23_11/welch_3dj_02b_2311.pdf) for 200GBASE-DR1. Check the current draft before relying on it.
- **TDECQ method:** IEEE 802.3-2022 clause 121.8.5.3, with taps, thresholds (±1% of OMA) and sampling phase optimized directly. Histograms are centred at 0.45 and 0.55 UI, each 0.04 UI wide, and the target symbol error ratio is 4.8 × 10⁻⁴.
- **Reference receiver:** 802.3-2022 has no 106 GBd optical specification, so the main columns use the P802.3dj draft receiver: 53.125 GHz fourth-order Bessel filter, 15-tap FFE and 1-tap DFE, with the [Draft 2.1 tap limits](https://www.ieee802.org/3/dj/public/25_09/chayeb_3dj_02b_2509.pdf). The last column uses the 5-tap FFE of 802.3-2022 scaled to 106 GBd.
- **Where TDECQ comes from:** mostly bandwidth. With the 15-tap FFE alone, typical TDECQ is 2.2 dB, of which 1.6 dB is receiver noise amplified by the equalizer. The equalized eye diagram has no noise on it, so it looks better than its TDECQ.
- **Not included:** jitter, laser noise and fibre, and the pattern is 433 symbols rather than SSPRQ. A measured TDECQ will be higher.
- **Why not more transmit FFE:** strong pre-emphasis opens the raw eye but costs signal swing. Taps tuned that way give only 2.7 dB extinction ratio and −7.2 dB OMA − TDECQ.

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
