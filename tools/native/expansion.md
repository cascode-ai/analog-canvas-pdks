# Expansion experiments

These are engineering priorities, separate from Profile admission. Re-run
`inventory` against the pinned [SKY130](../../processes/sky130/licenses/SOURCE.md)
and [SG13G2](../../processes/sg13g2/manifest.json) inputs. All 17 candidates
already have reachable declarations. Reuse their package terms and preserve
notices. A reachable declaration alone establishes neither loading all its
dependencies nor numerical equivalence. Each row needs a drawing and binding,
ordered-terminal and omitted-parameter tests, then matching native and prepared
Worker measurements with an unchanged control. Cost covers initial verification
and ongoing maintenance respectively.

| Rank | SKY130 master after sky130_fd_pr__ | Use and proposed runtime check | Cost |
| --- | --- | --- | --- |
| 1 | res_generic_nd | Diffusion resistor. Check T1 T2 B current, substrate bias and geometry in continuous TT/FF/SS. | Low / low |
| 1 | res_generic_pd | P diffusion. Repeat with reversed substrate bias, check junction current. | Low / low |
| 2 | res_iso_pw | Isolated well resistance. Validate R0 R1 B and substrate leakage across temperature. | Medium / low |
| 2 | npn_05v5_W1p00L2p00 | Gain stages. Reuse four-pin NPN drawing, sweep base drive and substrate current. | Medium / low |
| 3 | npn_11v0_W1p00L1p00 | Higher-voltage gain stages. Separate safe bias range and Gummel sweep. | Medium / medium |
| 4 | nfet_20v0_iso | Isolated switch. Requires independent fifth substrate pin, body sweep and bin search. | High / high |
| 5 | esd_nfet_05v0_nvt | Pad leakage. Verify native bins and near-zero gate transfer first. | High / medium |
| 5 | esd_nfet_g5v0d10v5 | I/O clamp. Check drain orientation and junction currents. | High / medium |
| 5 | esd_pfet_g5v0d10v5 | High-side clamp. Repeat with reversed polarity and well drive. | High / medium |
| 5 | nfet_01v8_esd | Core protection. Separate ordinary NFET controls and transient convergence tests. | High / medium |

| Rank | SG13G2 master | Use and proposed runtime check | Cost |
| --- | --- | --- | --- |
| 2 | cparasitic | Extracted loading. Verify PLUS/MINUS, native units and AC current against a known C. | Low / low |
| 2 | Rparasitic | Extracted resistance. Verify pins 1/2, temperature and DC drop against known R. | Low / low |
| 3 | npn13G2_5t | Electrothermal gain stage. Verify C B E BN T, thermal termination and self-heating. | High / high |
| 3 | npn13G2l_5t | Low-current variant. Repeat at reduced collector drive with distinct BN and T. | High / high |
| 3 | npn13G2v_5t | Voltage variant. Independently check thermal dynamics, gain and convergence. | High / high |
| 5 | nmoscl_2 | Rail clamp. Check VDD/VSS ordering, ramp current and internal model closure. | High / high |
| 5 | nmoscl_4 | Larger clamp. Compare ramp and recovery with the smaller cell. | High / high |

Clamp experiments cannot establish protection ratings. For each thermal device
confirm that the selected engine supports its heat network before exposing T.

## Unresolved declarations

Keep SG13G2 `cap_cmomf` and `cap_cmomi` separate. Both declare PLUS/MINUS.
Resolve `osdi/cap_cmomf.osdi` and `osdi/cap_cmomi.osdi` independently with
the upstream maintainer. Require exact source, redistribution permission,
OSDI ABI, host and browser builds and area/fringe bias sweeps before binding.
Do not infer either from MIM or the other declaration.

## Statistical and advanced models

Run `python3 tools/native/mismatch.py` with the host setup in [README](README.md).
Two nominal controls and seeds 11 through 26 use identical 2 × 0.5 µm NFETs
at 0.9 V gate and drain, 27 °C. Compare drain-current differences in separate
ngspice processes. Replay 11 after 26. Hold if nominal or replay drift reaches
1 pA or if sample deviation stays below 1 pA. This probes the private experiment
section `tt_mm` with process variation off.

Before offering a statistical Profile, pin the RNG, seed binding point, instance
order and startup. Run 256 independent seeds twice in fresh and reused Workers,
reverse device order, then quadruple gate area and measure mean, deviation and
correlation against native runs. Record failures and confidence intervals.
Test process-only variation separately with common-mode and differential
observables. Require an explicit seed in exported experiments and bound batch
costs. Keep mismatch multiplicity independent of electrical parallel copies.
Prioritize deterministic model and ABI closure before thermal, RF noise or
statistical work. Use an independent noise spectrum and bias sweeps for any
noise claim. No yield, sign-off or production accuracy claim follows.
