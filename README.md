# Analog Canvas PDKs

This repository publishes the redistributable open process packages used by [Analog Canvas](https://github.com/cascode-ai/analog-canvas). Each release pins upstream assets, the electrical interface, Profiles and the independent references used to qualify the package.

Original repository material is available under [AGPL-3.0-only](LICENSE.md). Published processes include upstream terms and a separate `licenses/CANVAS.md` attribution. See the [teaching package notice](examples/lesson/licenses/NOTICE) for its inputs.

## Ownership

| Repository | Responsibility |
| --- | --- |
| Analog Canvas PDKs | Per-process declarations, simulator assets, licenses, provenance, native references and package qualification |
| [Analog Canvas](https://github.com/cascode-ai/analog-canvas#contributing) | [Process contract](https://github.com/cascode-ai/analog-canvas/blob/main/docs/specs/process-packages.md), shared symbols, editor, Project format, netlist generation, engine builds and application integration |
| [Plugins](https://github.com/cascode-ai/analog-canvas-plugins/blob/main/CONTRIBUTING.md) | External integrations |

Each process has its own version in `versions.json`. GitHub Releases pair the exact archive and its SHA-256 digest with the source commit. Canvas selects the versions it ships with its own Web, regional and offline builds.

| Package | Runtime |
| --- | --- |
| [SKY130](processes/sky130) | ngspice 46 with the continuous models |
| [IHP SG13G2](processes/sg13g2) | ngspice 46 with the pinned OSDI modules and startup |
| [GF180MCU](processes/gf180mcu) | ngspice 46 with the core, MIM and high-voltage cards |

## Contribute

Start with [your first process device](examples/README.md) for setup,
independent measurement, local installation and rollback. Use
[Issues](https://github.com/cascode-ai/analog-canvas-pdks/issues) for support
or to adopt a device family. Include the process, master, SDK SHA, public
reproducer and expected result. Keep restricted material out of issues,
archives and logs.

### First contribution checklist

- [ ] Agree scope and a reviewer on the issue. Record authors, upstream
      revision, redistribution terms and notices for every input. Preserve
      original bytes. Explain local adapters and disclose Agent assistance
      and what you verified yourself.
- [ ] Inspect ordered pins, native defaults, sections, scoped models, bins
      and unresolved names with `inventory`. Give each master a unique
      drawing. Follow the [process contract](https://github.com/cascode-ai/analog-canvas/blob/main/docs/specs/process-packages.md)
      for omitted parameters and saved interfaces.
- [ ] Prepare an independent native fixture. Record model, engine, startup,
      corner, temperature, dimensions, bias, analysis, probes, values, units
      and tolerances. Include native decks and expected inputs in the
      Profile references and manifest evidence. Seal only after checking
      those inputs.
- [ ] Bump the affected process in `versions.json`. In a disposable SDK
      run the commands below. Attach the archive digest, reviewed call,
      native and Canvas results, failures and reproduction steps to the PR.

From the pinned Canvas checkout with frozen dependencies, use the paths
from the lesson. First build once with the unchanged packages to bootstrap
`inventory`. Repeat after adding and sealing a device.

```sh
node scripts/pdk-authoring.mjs candidate ../pdks .
pnpm pdk:generate
pnpm --filter @icm/netlist... --if-present build
node scripts/pdk-authoring.mjs inventory ../pdks/processes/gf180mcu
```

Run `node scripts/pdk-authoring.mjs seal <package-directory>` for compatible
additions. For [process reference cases](processes/gf180mcu/qualification/fixtures/process-references/gf180mcu.json),
use one `<process-id>.json` array. Probes default to OP. For AC specify
`ac.frequencyHz` and `ac.component` (`real` or `imag`). Set
`ANALOG_CANVAS_PDK_PROCESS` or `ANALOG_CANVAS_PDK_DEVICE` and run
`pnpm exec vitest run process-reference.test.ts`. Use the
[qualification workflow](.github/workflows/qualification.yml) for full coverage.

Before the full browser suite, install the SKY130 1.0.2 Worker observations
once in the disposable SDK. The pinned SDK ships 1.0.1 replay inputs.
The same command points the stored SG13G2 replays at the 1.0.1 model tree
and requires their previous values exactly. Keep the independent decks and
tolerances unchanged. Retire this adapter when moving to an SDK that already
ships the new inputs.

```sh
node ../pdks/tools/native/upgrade-replays.test.mjs .
node ../pdks/tools/native/upgrade-replays.mjs .
pnpm exec vitest run device-replay.test.ts process-reference.test.ts
```

### Review, adoption and publication

1. **Contributors** own the proposed change and reproducer. Recheck saved
   Projects, exported target and node order as well as numbers. Requalify
   every dependent device and section after a shared model, startup,
   simulator or SDK change. Include unchanged controls. Keep unsupported
   cases explicit.
2. **Reviewers** replay independently and record accept, hold or rollback
   with reasons. Preserve binding IDs and fingerprints on compatible
   upgrades. Hold breaking changes for a reviewed migration and saved
   Project regression. Never discard old fingerprints to pass a check.
3. **Maintainers** resolve discrepancies on the issue, confirm redistribution
   and scope, and require passing checks before merge. To adopt an area,
   name a lead and backup, complete the [handover](examples/README.md#hand-over-and-recover)
   and record maintainer acceptance and support coverage on the issue.
   Co-review does not grant publishing rights.
4. **Publishers** verify the tagged source commit, qualification run, archive,
   SHA-256 and notices. Use a fresh `<process>-v<version>` release with both
   files and a link to the run. Never replace a published archive. Recheck
   public downloads before proposing a separate Canvas lock update. On a
   regression restore the previous verified lock, sync, regenerate, rebuild
   and replay affected evidence before promotion.

## Replay native GF180MCU references

Run the driver with an isolated output directory. Use native ngspice 42 for
MOS, resistor/eFuse, capacitor, bipolar and mixed references. Use native ngspice
46 for the direct diode comparison. The archive retains the historical native scripts
and original fixture bytes so previously recorded digests remain verifiable.

```sh
python3 tools/gf180-native.py mos plan/gf180-mos
python3 tools/gf180-native.py resistors plan/gf180-resistors
```
