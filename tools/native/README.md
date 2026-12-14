# Reproduce the open process measurements

Run from a full clone of this repository with the pilot commit
`7f099f8e1effa26237d5daf2d435c4b63ce2179b` available. Use Python 3.12+,
Node 24, pnpm 11.25 and a **disposable** Canvas checkout. Candidate assembly
replaces that checkout's lock and generated catalogue. Never publish a local
candidate archive over a release.

## Host and Worker

Use Linux ngspice 46 with OSDI 0.3. The source tarball SHA-256 is
`a0d1699af1940b06649276dcd6ff5a566c8c0cad01b2f7b5e99dedbb4d64c19b`.
Build with `./configure --without-x --with-readline=no --enable-osdi --enable-xspice --disable-debug`.
Use OpenVAF 23.5.0 for OSDI 0.3 to compile the host modules from the
[IHP revision](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/5e6d592e4002946a4616f798c357f0f3c06cf3b6/ihp-sg13g2/libs.tech/verilog-a).
Keep the host binaries outside the package. The Worker loads its own pinned modules.

```sh
# IHP points to a clean IHP-Open-PDK checkout, SDK to a disposable analog-canvas checkout.
test "$(git -C "$IHP" rev-parse HEAD)" = "$(node -p "require('./processes/sg13g2/manifest.json').revision")"
va="$IHP/ihp-sg13g2/libs.tech/verilog-a"
mkdir -p plan/host
for model in psp103 psp103_nqs r3_cmc; do
  openvaf "$va/${model%_nqs}/$model.va" -o "plan/host/$model.osdi"
done
python3 tools/native/replay.py plan/run --osdi plan/host

git -C "$SDK" checkout --detach "$(node -p "require('./sdk.json').canvas")"
pnpm --dir "$SDK" install --frozen-lockfile --ignore-scripts
node "$SDK/scripts/pdk-authoring.mjs" candidate . "$SDK"
pnpm --dir "$SDK" pdk:generate
pnpm --dir "$SDK" --filter @icm/netlist... --if-present build
python3 tools/native/browser.py plan/run "$SDK"
python3 tools/native/compare.py plan/run
python3 tools/native/test_replay.py plan/run
# Replay the stored Profile targets separately, as in package qualification.
pnpm --dir "$SDK" exec vitest run --maxWorkers=2 apps/editor/src/features/simulation/browser-ngspice scripts/pdk-packages.test.mjs scripts/pdk-device-coverage.test.mjs
```

Use a fresh output directory. `native.json` records direct host decks, model
file and executable hashes, host module hashes, warnings and unrounded vectors.
The host never consumes Canvas output. The same hand-authored stimuli and device
calls drive SPICE import, Project save/reopen and the SDK's in-process browser
Worker. This exercises its actual WebAssembly build without a browser UI.
Each browser JSON includes the emitted call, measured environment, log and
analysis. Retain the full directory with the tested revision.

`comparison.json` joins the 125 pilot masters and their binding IDs to samples.
Its 120 pilot Profile entries cover 109 masters. The audit checks retained
records and all pilot qualification files and describes each oracle. The old profile-mos and
junction decks supply independent inputs but both sides of their SDK comparison
use WASM. Stored tables without a host digest cannot identify the producing
binary. Historical GF180 scripts can refer to the old monorepo. Their 42/46
measurements remain historical. The new 46 samples do not regenerate every
old sweep. Missing evidence fails comparison. A blocked master has no sample.

## What a match means

[Cases](cases.py) pin all signed drives, dimensions, sections and probes.
OP and single-frequency complex samples use 10 ppm plus 1 pA for DC devices,
10 aA per AC device component or 1e-9 in the circuit probe unit.
The call comparison preserves ordered terminals, explicit zeros and omissions.
It rejects terminal and width-unit changes. The Worker also executes a wrong
`ptap1` call at the `ntap1` nominal point where both draw 1/262.8 A.

* **SKY130** uses plain µm. The new TT poly point is also a normal Profile
  reference. Use positive W/L because the native zero-length default enters a
  mismatch denominator. The eight FETs still fail Prepare with
  `MODEL_SOURCE_PROFILE_CONFLICT`. Check their structural exports in raw mode
  with VSS tied to zero. Mark them **export-only**, even when numerical results
  agree. SDK `profile-mos.test.ts` requires a common editable geometry and
  junction/series matrix. NVT lacks that interface, 16 V DMOS needs its bins,
  and `browser-ngspice.test.ts` explicitly excludes 20 V. Keep the four fixed
  channels from the package declarations. Omitting them can fail model lookup.
  The 3.3/5 V NVT lengths are 0.5/0.9 µm, 16 V N/P lengths 0.7/0.66 µm at
  widths 5 or 20 µm. Compare [stored host currents](sky130-op.json) at
  TT/27 °C, FF/85 °C and SS/27 °C. The latter two use 1.5 V gate magnitude
  instead of 1.8 V. These combined stress points cannot isolate temperature
  coefficients or establish high-voltage ratings. Retain parasitic diode IKR warnings.
* **SG13G2 and GF180MCU** use SI geometry. Sample the SG13G2 LV NMOS at FF/SS
  with other families nominal, 85 °C, doubled W and reduced gate drive.
  Exercise GF180 resistor, MIM, junction and bipolar FF/SS sections separately
  using the alternate dimensions or biases in their archived families.
* [Circuits](circuits.py) cover divider, inverter, mirror, common source,
  differential pair, five-transistor OTA and three-stage ring. Average rising
  0.9 V ring crossings after 5 ns through 30 ns, within 1%. The OTA has a
  separate 15 µA bias replica, 1.8 V supply, TT, 27 °C and 1 V differential
  AC drive. Check 1 → 2 → 1 pF, gain at 1 kHz within 0.1 dB and first falling
  unity crossing within 1%. Interpolate dB linearly in Hz on AC DEC 10 from
  1 Hz to 1 GHz. Check recovery and reject the wrong load.

The optional OTA cross-check uses the public MIT
[five.sch](https://github.com/cascode-ai/analog-canvas-plugins/tree/09b1a256d4028e7469557394dbd345890f877a6e/plugins/xschem-bridge/examples)
([notice](five.LICENSE)). From that revision's reviewed examples directory run
`xschem --rcfile "$XSCHEM_RC" -n -q -x -o "$OUT" five.sch` with xschem 3.4.4
and the bridge's library setup. Add `--xschem "$OUT/five.spice"` to the host
command to check the five X lines and replay all three loads. The bridge is a
pre-release comparison only. The baseline needs no plugin.

## Excluded from package qualification

At the [pinned SKY130 source](https://github.com/fossi-foundation/skywater-pdk-libs-sky130_fd_pr/tree/afc63d29f811b65b9888b2133fd3348eefc92046/cells),
the six Apache-2.0 wrappers are outside the continuous bundle. Preserve original
notices with any redistribution. To reproduce the standalone probe, add only
the indicated cell file via `.include` after the TT library, use 27 °C,
`Va a 0 0.1 AC 1`, `Vg g 0 1` and `ac lin 1 1Meg 1Meg`. Inspect `i(va)`.
Use the full `sky130_fd_pr__` prefix.

| Cell and file suffix | X pins and parameters | Host outcome and remaining dependency |
| --- | --- | --- |
| ind_03/ind_03_90, ind_05/ind_05_125, ind_05/ind_05_220, .model.spice | a 0 ct 0 | Standalone AC succeeds for each. Absent from the loaded library. Both drawings need CT/substrate and browser checks before inclusion. |
| cap_var_lvt, .model.spice | a 0 0 | Undefined cnwvc_dld. Requires compatible corner parameters. |
| special_nfet_01v8, special_pfet_01v8_hvt, .pm3.spice | a g 0 0, w=1 l=0.5 | Each lacks its own __toxe_mult. The separate binned corner dependencies are absent. |

For SG13G2 use nominal, 27 °C, the same AC probe and
`Xvar a 0 0 0 sg13_hv_svaricap w=5u l=600n`. The wrapper cannot resolve
MOSVAR with the three host modules. Compiling `mosvar/mosvar.va` with the same
OpenVAF and loading the additional host module resolves it. The browser needs
a compatible wasm32 module, startup, hashes and independent replay. The
[ASU/Si2 terms](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/5e6d592e4002946a4616f798c357f0f3c06cf3b6/ihp-sg13g2/libs.tech/verilog-a/mosvar/mosvar.va)
require notices, product acknowledgement, export compliance and no charge for
the code itself. Review all included files before redistribution. No upstream
cells or new modules are bundled here.
