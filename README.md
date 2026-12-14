# Analog Canvas PDKs

This repository publishes the redistributable open process packages used by [Analog Canvas](https://github.com/cascode-ai/analog-canvas). Each release pins upstream assets, the electrical interface, Profiles and the independent references used to qualify the package.

Original repository material is available under [AGPL-3.0-only](LICENSE.md). Each package includes upstream terms and a separate `licenses/CANVAS.md` attribution.

## Ownership

| Repository | Responsibility |
| --- | --- |
| Analog Canvas PDKs | Per-process declarations, simulator assets, licenses, provenance, native references and package qualification |
| Analog Canvas | [Process contract](https://github.com/cascode-ai/analog-canvas/blob/main/docs/specs/process-packages.md), shared symbols, editor, Project format, netlist generation, engine builds and application integration |

Each process has its own version in `versions.json`. GitHub Releases pair the exact archive and its SHA-256 digest with the source commit. Canvas selects the versions it ships with its own Web, regional and offline builds.

| Package | Runtime |
| --- | --- |
| [SKY130](processes/sky130) | ngspice 46 with the continuous models |
| [IHP SG13G2](processes/sg13g2) | ngspice 46 with the pinned OSDI modules and startup |
| [GF180MCU](processes/gf180mcu) | ngspice 46 with the core, MIM and high-voltage cards |

## Contribute

1. Check out the Canvas commit in `sdk.json` and install its frozen dependencies. The Canvas CLI supplies the shared schema and validator.
2. Add a device to the process declaration or scaffold a new compatible process with `node scripts/pdk-authoring.mjs create <package-directory> <process-id>` from Canvas. Replace the synthetic example with licensed, pinned upstream data.
3. Run `pnpm --filter @icm/netlist... build`, then `node scripts/pdk-authoring.mjs inventory <package-directory>`. Review every newly claimed master, its ordered pins, native defaults, model dependencies and sections. Inventory includes scoped declarations and size bins. Review unresolved names before making a measurement claim.
4. Add an independent native fixture and its expected numerical values. Maintain the Profile and record method, engine, sections, dimensions, biases, units and tolerances. Requalify the dependency closure when shared models or the simulator change.
5. After verifying the references, run `node scripts/pdk-authoring.mjs seal <package-directory>` to record additions to the interface fingerprints and refresh the reference digest. Compatible releases preserve previous electrical interfaces.
6. Run `node scripts/pdk-authoring.mjs candidate <PDK-checkout> <Canvas-checkout>` in a disposable Canvas checkout. It installs local candidate archives through the same digest-checked path as published releases and writes the build-only candidate lock. Generate the catalogue with `pnpm pdk:generate`. Use the qualification workflow's browser tests for full or process-focused coverage. For a fixture in `qualification/fixtures/process-references`, use one `<process-id>.json` array per process. An expected probe reads an operating-point value by default. Add `ac` with `frequencyHz` and `component` (`real` or `imag`) for a complex sample, as in the [resistor and capacitor examples](processes/gf180mcu/qualification/fixtures/process-references/gf180mcu.json). Set `ANALOG_CANVAS_PDK_PROCESS` to the process ID or `ANALOG_CANVAS_PDK_DEVICE` to its master and run `pnpm test:local process-reference.test.ts`.
7. Bump each affected release in `versions.json`. Publish the qualified archive and its checksum together under `<process>-v<version>`. Reference the qualification run in the release notes. Update the Canvas lock using the verified public archive.

Verify redistribution terms for model cards, compiled modules and supporting files before submission. Preserve original bytes and notices. Document upstream revisions and local section adapters beside each package. Restrict this public repository to redistributable process assets and synthetic reference designs.

## Replay native GF180MCU references

Run the driver with an isolated output directory. Use native ngspice 42 for
MOS, resistor/eFuse, capacitor, bipolar and mixed references. Use native ngspice
46 for the direct diode comparison. The archive retains the historical native scripts
and original fixture bytes so previously recorded digests remain verifiable.

```sh
python3 tools/gf180-native.py mos plan/gf180-mos
python3 tools/gf180-native.py resistors plan/gf180-resistors
```
