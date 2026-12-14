import assert from "node:assert/strict";
import { execFileSync, execSync } from "node:child_process";
import {
  constants,
  copyFileSync,
  cpSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import { join, resolve } from "node:path";

const repo = resolve(import.meta.dirname, "..");
const sdk = resolve(process.argv[2]);
const json = (path) => JSON.parse(readFileSync(path, "utf8"));
const write = (path, data) =>
  writeFileSync(path, JSON.stringify(data, null, 2) + "\n");
const git = (...args) =>
  execFileSync("git", ["-C", sdk, ...args], { encoding: "utf8" }).trim();
assert.equal(
  git("rev-parse", "HEAD"),
  json(join(repo, "sdk.json")).canvas,
  "Wrong SDK revision",
);
assert.equal(
  git("status", "--porcelain"),
  "",
  "Use a clean, disposable Canvas checkout",
);

const plan = join(repo, "plan");
mkdirSync(plan, { recursive: true });
const run = mkdtempSync(join(plan, "lesson-"));
console.log("Evidence", run);
const lesson = join(run, "processes/lesson");
const source = join(repo, "examples/lesson");
const lock = join(sdk, "pdk-lock.json");
const cli = (...args) =>
  execFileSync(process.execPath, ["scripts/pdk-authoring.mjs", ...args], {
    cwd: sdk,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });

function install(version) {
  write(join(run, "versions.json"), {
    ...json(join(repo, "versions.json")),
    lesson: version,
  });
  console.log(cli("candidate", run, sdk));
  console.log(json(lock).packages.find((p) => p.id === "lesson"));
  build();
}

function build() {
  execSync(
    "pnpm pdk:generate && pnpm --filter @icm/netlist... --if-present build",
    {
      cwd: sdk,
      stdio: "inherit",
    },
  );
}

function replay(stage) {
  const output = join(run, stage);
  mkdirSync(output);
  if (stage === "verified")
    copyFileSync(
      join(source, "qualification/fixtures/process-references/lesson.json"),
      join(output, "lesson.json"),
    );
  const env = {
    ...process.env,
    LESSON_OUTPUT: output,
    LESSON_STAGE: stage,
    ANALOG_CANVAS_PDK_PROCESS: "lesson",
  };
  delete env.ANALOG_CANVAS_PDK_DEVICE;
  const test = join(
    sdk,
    "apps/editor/src/features/simulation/browser-ngspice/lesson-inverter.test.ts",
  );
  copyFileSync(
    join(repo, "examples/inverter.test.ts"),
    test,
    constants.COPYFILE_EXCL,
  );
  try {
    const command =
      "pnpm exec vitest run process-reference.test.ts lesson-inverter.test.ts";
    if (stage === "upgrade") {
      const report = join(sdk, "output/pdk/lesson-results.json");
      assert.throws(
        () =>
          execSync(
            command +
              " --reporter=json --outputFile=output/pdk/lesson-results.json",
            { cwd: sdk, env, stdio: "inherit" },
          ),
        { status: 1 },
      );
      const results = json(report);
      copyFileSync(report, join(output, "results.json"));
      assert.equal(results.numFailedTests, 4);
      assert.equal(results.numPassedTests, 2);
      for (const test of results.testResults.flatMap(
        (file) => file.assertionResults,
      )) {
        const affected =
          /lesson_(nmos|pmos|resistor)|loaded CMOS inverter/.test(test.title);
        assert.equal(test.status, affected ? "failed" : "passed", test.title);
        if (affected)
          assert.match(
            test.failureMessages.join(" "),
            /to be less than or equal/,
          );
      }
    } else {
      execSync(command + " --reporter=verbose", {
        cwd: sdk,
        env,
        stdio: "inherit",
      });
    }
  } finally {
    unlinkSync(test);
  }
  return readFileSync(join(output, "voltage.txt"), "utf8");
}

// Start with the SDK resistor. Keep its recorded interface through the addition.
cpSync(join(repo, "processes"), join(run, "processes"), { recursive: true });
cli("create", lesson, "lesson");
const previous = join(run, "resistor.json");
const interfaces = join(lesson, "interfaces.json");
copyFileSync(interfaces, previous);
cpSync(source, lesson, { recursive: true });
copyFileSync(previous, interfaces);
cli("seal", lesson);
cli("compatible", previous, lesson);
for (const name of ["manifest.json", "interfaces.json"])
  assert.deepEqual(json(join(lesson, name)), json(join(source, name)));
install("0.2.0");
const inventory = JSON.parse(cli("inventory", lesson));
write(join(run, "inventory.json"), inventory);
assert.deepEqual(inventory.unresolvedBindings, []);
assert.deepEqual(inventory.masters.map((m) => m.name).sort(), [
  "lesson_capacitor",
  "lesson_nmos",
  "lesson_pmos",
  "lesson_resistor",
]);
const capacitor = inventory.masters.find((m) => m.name === "lesson_capacitor")
  .declarations[0];
assert.deepEqual(capacitor.ports, ["1", "2"]);
assert.equal(capacitor.parameters[0].rawValue, "1p");
const baseline = replay("verified");
const verifiedLock = join(run, "verified-lock.json");
copyFileSync(lock, verifiedLock);

// A different pin order cannot replace a saved interface.
const devices = join(lesson, "devices.json");
const changed = json(devices);
changed.devices.find((d) => d.id === "lesson-nmos").terminals.reverse();
write(devices, changed);
assert.throws(
  () => cli("seal", lesson),
  /Changed saved electrical interface lesson-nmos/,
);
console.log("Rejected incompatible NMOS pin order");
copyFileSync(join(source, "devices.json"), devices);

// A stale digest must fail before a run. A fresh digest alone proves no voltages.
const model = join(lesson, "models/lesson.lib.spice");
writeFileSync(
  model,
  readFileSync(model, "utf8").replace("R1 1 2 1k", "R1 1 2 2k"),
);
assert.throws(
  () => cli("pack", lesson, "0.2.1", run),
  /model bytes differ from pinned evidence/,
);
console.log("Rejected altered model bytes");
execFileSync(process.execPath, [join(repo, "examples/pin-model.mjs"), lesson], {
  stdio: "inherit",
});
cli("seal", lesson);
cli("compatible", join(source, "interfaces.json"), lesson);
try {
  install("0.2.1");
  const wrong = Number(replay("upgrade"));
  assert.ok(Number.isFinite(wrong) && wrong !== Number(baseline));
  console.log("Rejected 2 kOhm upgrade at", wrong, "V");
} finally {
  copyFileSync(verifiedLock, lock);
  execFileSync(process.execPath, ["scripts/pdk-sync.mjs", "--cache-only"], {
    cwd: sdk,
    env: { ...process.env, ANALOG_CANVAS_PDK_CACHE: join(sdk, ".pdk-cache") },
    stdio: "inherit",
  });
  build();
}
assert.equal(replay("restored"), baseline);
console.log("Recovered", baseline, "V from", verifiedLock);
