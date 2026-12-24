# Distributed MZM driver in IHP SG13G2

8-stage differential distributed amplifier for a dual-drive (push-pull) depletion-mode silicon MZM. 2.25 x 0.61 mm including seal ring.
All numbers are simulation; nothing has been fabricated.

![layout](layout_full.png)
![gain cell](layout_cell.png)
![results](../results/summary.png)

## Reverse bias

The MZM junctions are connected **cathode to the driver output, anode to ground**. Outputs are open-collector and DC-coupled:
the on-chip 45 ohm back termination and the MZM's far-end 50 ohm termination both return to VTT = 4.5 V, so the output common mode
(+3.4 V) *is* the reverse bias. There is no bias tee and no DC block. The 50 ohm at the far end must go to VTT, not to ground.

| condition | junction reverse voltage |
|---|---|
| quiescent | 3.41 V |
| 64 GBd NRZ, full swing | 2.11 to 4.47 V |
| lowest over 14 PVT/parasitic cases, 53 GBd NRZ (VTT = 4.275 V) | 1.97 V |
| input overdriven 2x, VTT = 4.275 V | 1.87 V |
| IREF, VBB or VCAS missing | 4.5 V |
| VTT missing, VCAS present | 1.1 V (still reverse, but see bring-up) |

The modulator's junction must be rated for at least 5 V reverse.

VTT was 5 V in the first version. The cascode set that value, not the modulator, and 4.5 V keeps every spec that 5 V met; see the supply table in the [README](../README.md#why-the-supply-is-45-v).

## Architecture

| choice | reason |
|---|---|
| Distributed, 8 sections, 220 um pitch | absorbs HBT capacitance into 50 ohm lines; more sections add loss, fewer lose swing |
| Cascode: `npn13G2` (Nx 6) + `npn13G2V` (Nx 5 x 5 um) | the fast device sees 0.8 V, the high-voltage device takes the output swing |
| 12.5 mA per cell, 32 ohm emitter degeneration | 4 Vppd at 2.5 % THD, needed for PAM4 |
| Emitter R-C (45 ohm + 200 fF) and 21 fF peaking | flattens the low-frequency shelf and pre-compensates MZM roll-off |
| Tail snubber 13 ohm + 400 fF | without it the common mode is potentially unstable above ~110 GHz in the fast corner; no effect on the differential signal |
| OUT- beside IN+, grounded shield between | no RF crossings; without the shield, output-to-input coupling gave 5.7 dB regenerative peaking |

## Post-layout results (typical, 60 C, VTT 4.5 V, VCAS 2.3 V, VBB 1.6 V, IREF 2.5 mA)

| | |
|---|---|
| Differential gain | 12.6 dB, +/-0.7 dB to 67 GHz |
| Driver 3 dB bandwidth | 88 GHz (64 GHz in the slow corner) |
| S11 / S22 to 67 GHz | < -16.4 / < -12.7 dB |
| mu, differential and common mode, to 200 GHz | > 1.03 in every corner |
| Swing at MZM | 4.0 Vppd at 1.04 Vppd in, 2.5 % THD; 4.4 Vppd static limit |
| Driver + MZM optical bandwidth | 43 GHz (28 to 58 GHz over corners); the MZM alone is 39 GHz |
| NRZ optical eye opening | 0.88 / 0.87 / 0.82 at 53 / 64 / 80 GBd; ER 5.7 / 5.5 / 5.2 dB |
| PAM4 53 GBd (106 Gb/s) | 0.59 of ideal eye height, no receiver equalizer, no noise |
| Supply power | 424 mW, including both terminations |

The eye rows use an ideal 1.0 Vppd source without transmit FFE; the README eyes use a band-limited 0.9 Vppd SerDes with FFE.
Full corner results: `results/summary.json`. Corner definitions and the tapered-line study: [README](../README.md#corners-simulated).

## Verification

| check | result |
|---|---|
| DRC, official IHP deck incl. density and antenna, filled GDS | 0 mandatory-rule violations. 8880 markers remain on *recommended* pad rules (Pad.gR, Pad.fR, Pad.kR: via enclosure, metal exit length and vias under pads) |
| LVS, official IHP deck, filled GDS | netlists match |
| Lines, taps, shield | openEMS 3-D FDTD; power conserved to 0.6 %, mesh refinement changes L and C by ~1 % |
| Cascode-base decoupling loop | openEMS: 4.9 pH (limit for stability ~8 pH) |
| Local wiring capacitance | Magic PEX of one gain cell with ground plane |
| Electromigration | hand check against PDK limits on the main DC path |

## Limits and assumptions

* **The MZM is assumed**, not measured: 2.0 mm, biased 10 degrees below quadrature, VpiL 2.2 V.cm, 365 fF/mm at 0 V, 4 ohm.mm, index 3.9, 40 pH bump. Replace `MZ` in `sim/design.py`.
* **Cascode voltage**: peak VCE is 2.8 V (3.0 V worst corner) against BVCEO 2.2-2.5 V. This relies on the low-impedance base (BVCER); peak VCB 2.3 V against BVCBO 7 V. Review with IHP before tape-out.
* Resistors are ideal with +/-10 % corners (the PDK resistor model could not be run on this machine). HBTs use the PDK VBIC models. No mismatch, noise or self-heating coupling between cells.
* EM metal is lossless; line loss comes from a 2-D skin-effect model.
* The emitter equalizer was designed for a 2.5 mm version of this MZM. With R +10 % the optical bandwidth falls to 39 GHz.
* Inputs need external DC-blocking capacitors, 100 nF per side (16 kHz cutoff), unless the source common mode equals VBB. They are ideal in simulation and not included in the eyes.
* Drive it differentially: common-mode gain peaks at 8.9 dB near 41 GHz.
* No ESD protection on the RF pads.

## Bring-up

1. Set current limits: VTT 130 mA, VCAS 20 mA. Turn on VTT first, then VBB, VCAS, IREF. Reverse the order to power down.
2. **Never leave VCAS on without VTT**: the cascode collector junctions conduct and VCAS sources ~190 mA into the VTT rail.

## Files

`layout/gen.py` draws the layout and writes the LVS netlist; `layout/fill.sh` and `layout/verify.sh` run fill, DRC and LVS (Docker image with KLayout 0.30.14).
`sim/design.py` is the post-layout deck, `sim/final.py` the suite (`main`, `corners i n`, `merge`), `sim/plots.py` the figures, `em/` the field simulations.
Final GDS: `layout/out/da_mzm_driver_filled.gds`.

## Sources

[IHP open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) |
[61 GHz breakdown-doubler driver, 130 nm SiGe, 670 mW](https://doaj.org/article/d66c93deb6ad4fc18ba0b36fc5720d4b) |
[Breakdown-voltage doubler](https://chic.caltech.edu/publication/breakdown-voltage-doubler-high-voltage-swing-drivers/) |
[Travelling-wave MZM driver, open collector, 130 nm SiGe](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10205531) |
[DC-coupled linear MZM driver](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9454059) |
[Loaded 50 ohm push-pull Si MZM](https://www.osti.gov/servlets/purl/1118360) |
[Monolithic driver + MZM](https://arxiv.org/pdf/2006.05350). Search summaries were read, not the full papers.
