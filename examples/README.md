# Your first process device

Build a synthetic resistor, two Level 1 MOS devices and a capacitor.
Verify a loaded CMOS inverter, break its model and recover the saved design.
See [input provenance and terms](lesson/licenses/NOTICE). Keep `lesson` out
of the repository's `processes/`, `versions.json` and release pins.

## Start with two fresh directories

Use Git, Node.js 24, pnpm 11 (the SDK pins 11.16.0) and native ngspice 42
(`sudo apt-get install ngspice` on Ubuntu 24.04). Start in an empty parent
directory. No Canvas login, secret or existing PDK cache is needed.

```sh
git clone https://github.com/cascode-ai/analog-canvas-pdks.git pdks
cd pdks
sha=$(node -p "require('./sdk.json').canvas")
git init ../canvas
git -C ../canvas fetch --depth 1 https://github.com/cascode-ai/analog-canvas.git "$sha"
git -C ../canvas checkout --detach FETCH_HEAD
pnpm --dir ../canvas install --frozen-lockfile --ignore-scripts
node examples/native.mjs
node examples/rehearse.mjs ../canvas
(cd ../canvas/output/pdk && sha256sum -c lesson-v0.2.0.json.gz.sha256)
```

Use a clean **disposable** SDK. The [rehearsal](rehearse.mjs) replaces its
lock, installed packages and generated catalogue and leaves the verified
lesson installed. Discard that checkout after inspection. Skipping install
scripts skips the usual package download. Run `candidate` and `pdk:generate`
before building, or TypeScript will report missing installed device JSON.

The runner creates a scratch package set in `plan/lesson-…`. It preserves
the `create` template's resistor fingerprint, adds the [finished lesson](lesson)
and runs `seal`, `compatible`, `candidate` and `inventory`. The normal SDK
reference tests run alongside a temporary [inverter test](inverter.test.ts).
The URLs printed for synthetic pins are placeholders. Review only the local
archive and checksum.

## Inspect the result

Open `verified/inverter.svg` in the printed evidence directory. SPICE import
places three symbols on its initial grid with named nets. This checks SDK
drawing and rendering without hand routing or interactive UI automation.
Compare `verified/inverter.json` and `verified/inverter.spi`. Check the
masters and drain, gate, source and body order even if two devices give
identical currents.

```spice
XN out input 0 0 lesson_nmos
XP out input rail rail lesson_pmos
XR out rail lesson_resistor
```

The [inverter and capacitor](lesson/qualification/fixtures/process-references/native.sp)
and [resistor](lesson/qualification/fixtures/process-references/lesson.sp)
use direct primitives independent of the package and Canvas export.
The [Canvas cases](lesson/qualification/fixtures/process-references/lesson.json)
call the library. Compare native ngspice 42 with pinned browser ngspice 46
WebAssembly running in the SDK worker. Scope is `nominal` at 27 °C,
1.5 V supply, W = L = 1 µm and these points with absolute tolerances.

| Case | Stimulus | Target | Tolerance |
| --- | --- | ---: | ---: |
| Resistor OP | 1 V across 1 kΩ | −1 mA into source | 1 pA |
| NMOS on | Input 1.5 V, 1 kΩ to supply | 0.348612152276398 V | 1 µV |
| PMOS on | Input 0 V, 1 kΩ to ground | 1.15138784772360 V | 1 µV |
| Capacitor AC | 1 V at 1 MHz | −6.2831853071796 µA imaginary source current | 1 pA |

Expect six passes (selection, four cases and saved inverter), three
rejections and six passes again.

## Add one device by hand

After the rehearsal, stay in `pdks`. Add just the capacitor to a fresh
resistor scaffold. Use the finished files as a worked answer.

```sh
author=../canvas/scripts/pdk-authoring.mjs
p=plan/first/lesson
mkdir -p plan/first
node "$author" create "$p" lesson
cp "$p/interfaces.json" plan/first/previous.json
```

1. Copy the `lesson_capacitor` subcircuit from
   [the library](lesson/models/lesson.lib.spice) before `.endl nominal`.
   Run `node "$author" inventory "$p"`. Find ports `1 2` and `cval=1p`.
2. Append the `lesson-capacitor` entry from [devices](lesson/devices.json)
   to `devices`. Match symbol pins in that order. The optional native
   `targetDefaultValue` and placement seed `defaultValue` are both `1p`
   in farads. Add `"capacitor": "lesson_capacitor"` under `targets` in
   `manifest.json`. Require both masters registered on the next inventory.
3. Derive the reference first. Source current is −j2πfCV. Write a native
   deck with `Vcap c 0 dc 0 ac 1` and `Cref c 0 1e-12`. Use the AC commands
   in `native.sp` above. Save beside `lesson.sp` as `native.sp` and run
   `ngspice -n -b "$p/qualification/fixtures/process-references/native.sp"`.
   Append the capacitor object from the Canvas cases to `lesson.json`
   beside it. Omitting `cval` exercises the 1 pF default.
4. Append the capacitor entry in [the Profile](lesson/profile.json) to
   `browser.references`. Add `lesson_capacitor` and `ac` to the respective
   `qualifiedScope` lists. Keep the template resistor. Copy
   [the notices](lesson/licenses) and set the license as in
   [the manifest](lesson/manifest.json). Review model bytes before using
   the lesson's single-file pin helper.

```sh
node examples/pin-model.mjs "$p"
node "$author" seal "$p"
node "$author" compatible plan/first/previous.json "$p"
node "$author" pack "$p" 0.1.0 plan/first/archive
cp -R processes plan/first/processes
cp -R "$p" plan/first/processes/lesson
node -e "require('fs').writeFileSync('plan/first/versions.json', JSON.stringify({...require('./versions.json'),lesson:'0.1.0'}))"
node "$author" candidate plan/first ../canvas
pnpm --dir ../canvas pdk:generate
pnpm --dir ../canvas --filter @icm/netlist... --if-present build
ANALOG_CANVAS_PDK_PROCESS=lesson pnpm --dir ../canvas exec vitest run process-reference.test.ts
```

Expect three passes including selection. This replaces the four-device
lesson in the disposable SDK. Never publish either teaching archive.

## Hand over and recover

Give a second reviewer the commit, SDK pin and first command block. Have
them verify the digest, ordered calls and measurements independently.
Ask whether to adopt the local 0.2.1 change.

- Reversed NMOS pins fail `seal`. Changing 1 kΩ to 2 kΩ with stale evidence fails `pack`.
- After updating the digest and sealing, installation succeeds. Require
  numerical rejection for the resistor, both inverter cases and the reopened
  Project (about 0.181271 V). The capacitor still passes. Reject the upgrade.
- Restore `verified-lock.json` as the SDK's `pdk-lock.json`, run
  `node scripts/pdk-sync.mjs --cache-only` there with its own `.pdk-cache`,
  regenerate and rebuild. The runner does this automatically. Compare
  `verified/voltage.txt` with `restored/voltage.txt`. Require exact recovery
  using the original Project. If interrupted, restart with a fresh SDK.

Record platform, tools, elapsed time, help needed, generated calls, results
with units and tolerances, failures and the decision. Label technical replays
separately from volunteer reports. Share a human trial only with consent.
See [review and publication](../README.md#contribute).
