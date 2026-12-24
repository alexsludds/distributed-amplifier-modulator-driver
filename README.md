<img src="assets/icon.svg" width="64" height="64" alt="">

# Distributed amplifier modulator driver

An 8-stage differential distributed amplifier in the open-source IHP SG13G2 130 nm SiGe process. It drives a silicon photonic Mach-Zehnder modulator (MZM) and supplies its reverse bias.

**Status:** layout complete, no mandatory design-rule violations, layout matches schematic. All results are post-layout *simulation*; nothing has been fabricated or measured. The modulator is an assumed model. Read [limits](docs/design.md#limits-and-assumptions) before relying on these numbers.

## Spec sheet

Nominal conditions: VTT 5 V, VCAS 2.5 V, VBB 1.65 V, IREF 2.5 mA, 60 °C, 50 Ω per side. Die size 2.25 × 0.61 mm.

| Parameter | Typical | Min | Max | Unit | Worst case |
|---|---|---|---|---|---|
| Differential gain | 12.6 | 12.3 | 13.0 | dB | slow HBT |
| Driver 3 dB bandwidth | 92 | 66 | > 100 | GHz | all slow |
| Gain peaking | 0.6 | 0.0 | 1.9 | dB | all fast |
| S11, up to 50 GHz | −16.1 | −17.4 | −15.0 | dB | R +10% |
| S22, up to 50 GHz | −12.8 | −13.8 | −11.8 | dB | extra wiring C |
| Saturated output swing (DC) | 4.39 | 4.15 | 4.61 | Vppd | all fast |
| THD at 4 Vppd | 2.4 | 1.7 | 4.2 | % | R −10% |
| Stability factor µ, differential, to 200 GHz | 1.04 | 1.03 | 1.06 |  | all fast |
| Stability factor µ, common mode, to 200 GHz | 1.04 | 1.03 | 1.06 |  | all fast |
| Power, both terminations included | 473 | 446 | 496 | mW | supplies high |
| Driver + reference MZM optical bandwidth | 40 | 28 | 50 | GHz | all slow |
| Lowest junction reverse bias, 53 GBd NRZ | 2.57 | 2.36 | 2.79 | V | supplies low |
| Highest junction reverse bias, 53 GBd NRZ | 4.97 | 4.63 | 5.29 | V | all fast |
| Peak cascode VCE at 4 Vppd | 3.12 | 2.90 | 3.37 | V | all fast |

Min and max are over 14 cases: typical, 0 and 100 °C, fast and slow HBT, resistors ±10%, capacitors ±10%, supplies ±5%, pessimistic wiring capacitance, and all-slow and all-fast combinations. Mismatch is not included.

With a larger 1.0 Vppd input, across all four eye-diagram formats and the typical, all-slow and all-fast cases, the junction stays between 2.41 and 5.37 V reverse. Choose a modulator rated for at least 5.5 V reverse.

### Eye opening at the driver output

With the 0.9 Vppd SerDes and transmit FFE [described below](#serdes-output). Taps are fixed at their typical-case values in every corner.

| Format | Typical, no FFE | Typical, FFE | All slow, FFE | All fast, FFE | Height, typ. FFE | Width, typ. FFE | Swing, typ. FFE |
|---|---|---|---|---|---|---|---|
| 53.125 GBd NRZ (53 Gb/s) | 90% | **97%** | 89% | 93% | 3015 mV | 0.94 UI | 3.4 Vppd |
| 106.25 GBd NRZ (106 Gb/s) | 85% | **89%** | 87% | 85% | 2331 mV | 0.91 UI | 3.2 Vppd |
| 53.125 GBd PAM4 (106 Gb/s) | 70% | **80%** | 76% | 70% | 819 mV | 0.59 UI | 3.3 Vppd |
| 106.25 GBd PAM4 (212 Gb/s) | 51% | **64%** | 59% | 50% | 590 mV | 0.44 UI | 3.2 Vppd |

Percentages are the height of the worst eye relative to a perfect eye of the same outer amplitude (for PAM4, one third of the outer amplitude).

## Schematic

![Top-level schematic](docs/schematic_top.svg)

The 5 V termination supply sets the output DC level to 3.9 V. With the MZM cathodes on the outputs and the anodes at ground, that level is the reverse bias, so no bias tee is needed. **The far-end 50 Ω must return to VTT, not to ground.**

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
| 53.125 GBd NRZ (53 Gb/s) | +0.008 | −0.039 | +0.907 | −0.012 | −0.034 |
| 106.25 GBd NRZ (106 Gb/s) | +0.027 | −0.164 | +0.763 | +0.036 | +0.010 |
| 53.125 GBd PAM4 (106 Gb/s) | +0.004 | −0.040 | +0.902 | −0.029 | −0.025 |
| 106.25 GBd PAM4 (212 Gb/s) | +0.028 | −0.138 | +0.803 | +0.012 | +0.019 |

- **Tuning goal:** the largest worst-eye height at the *driver output*, relative to the eye's amplitude and held over ±0.1 UI of timing. Taps were refined on the transistor-level driver.
- **Bandwidth:** 4th-order Bessel low-pass standing in for the output stage and package, −3 dB at 30 GHz for 53 GBd and 55 GHz for 106 GBd (about 0.55 × the symbol rate). This is an assumption, not a vendor's figure.
- **Swing limit:** the 0.9 Vpp limit applies before the bandwidth limit, so fast patterns reach less than ±450 mV.
- **Not modelled:** jitter, noise, level mismatch, and loss or reflections between SerDes and driver.
- **Sensitivity:** with 20% less bandwidth (24 and 44 GHz) and the same taps, the typical driver eye is 92%, 93%, 82% and 78% of ideal height, in table order. At 106 GBd the peak height rises but PAM4 tolerates less timing error.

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
| 53.125 GBd NRZ (53 Gb/s) | 80% | **87%** | 77% | 93% | 99% / 98% / 99% | 4.5 dB |
| 106.25 GBd NRZ (106 Gb/s) | 56% | **69%** | 51% | 84% | 95% / 92% / 97% | 3.0 dB |
| 53.125 GBd PAM4 (106 Gb/s) | 33% | **66%** | 37% | 81% | 83% / 91% / 81% | 4.4 dB |
| 106.25 GBd PAM4 (212 Gb/s) | closed | **15%** | closed | 47% | 83% / 74% / 86% | 3.2 dB |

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
