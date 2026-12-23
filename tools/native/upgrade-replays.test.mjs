import { strict as assert } from "node:assert";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { rebind, upgrade } from "./upgrade-replays.mjs";

const records = JSON.parse(
  readFileSync(process.argv[2] + "/config/pdk-replays.json"),
);
const candidate = JSON.parse(
  readFileSync(new URL("./sky130-worker.json", import.meta.url)),
);

test("only the prepared path, grounded call, Worker measurement and environment change", () => {
  const next = structuredClone(records);
  upgrade(next, candidate);
  assert.deepEqual(next.sg13g2, records.sg13g2);
  assert.deepEqual(next.gf180mcu, records.gf180mcu);
  assert.equal(next.sky130.samples.length, records.sky130.samples.length);
  next.sky130.samples.forEach((row, index) => {
    const previous = records.sky130.samples[index];
    assert.equal(row.path, "prepared");
    if (previous.path === "prepared") assert.deepEqual(row, previous);
    else
      assert.deepEqual(row, {
        ...previous,
        path: "prepared",
        call: row.call,
        browser: row.browser,
      });
  });
});

for (const [name, mutate] of Object.entries({
  missing: (rows) => rows.pop(),
  duplicate: (rows) => rows.push(rows[0]),
  terminal: (rows) => (rows[0].call += " 0"),
  measurement: (rows) => (rows[0].current = 1),
  absent: (rows) => (rows[0].current = null),
})) {
  test("reject " + name, () => {
    const changed = structuredClone(candidate);
    mutate(changed.samples);
    assert.throws(() => upgrade(structuredClone(records), changed));
  });
}

const manifest = JSON.parse(
  readFileSync(
    new URL("../../processes/sg13g2/manifest.json", import.meta.url),
  ),
);
const pin = { id: "sg13g2", version: "1.0.1", sha256: "a".repeat(64) };
const fingerprint = ({ fingerprint: _, ...facts }) =>
  createHash("sha256").update(JSON.stringify(facts)).digest("hex");

test("SG13G2 1.0.1 moves only the model tree, release and fingerprint", () => {
  const previous = records.sg13g2;
  // The stored fingerprint fixes the field order that rebind has to keep.
  assert.equal(
    fingerprint(previous.environment),
    previous.environment.fingerprint,
  );
  const next = structuredClone(previous);
  rebind(next, manifest, pin);
  assert.deepEqual(next, {
    ...previous,
    environment: {
      ...previous.environment,
      models: {
        ...previous.environment.models,
        contentSha256: manifest.evidence.model,
      },
      processRelease: {
        ...previous.environment.processRelease,
        version: "1.0.1",
        sha256: pin.sha256,
      },
      fingerprint: fingerprint(next.environment),
    },
  });
  assert.throws(() => rebind(next, manifest, pin));
});

for (const field of ["simulator", "startup"])
  test("reject a changed SG13G2 " + field, () => {
    const changed = structuredClone(manifest);
    changed.evidence[field] = "b".repeat(64);
    assert.throws(() => rebind(structuredClone(records.sg13g2), changed, pin));
  });
