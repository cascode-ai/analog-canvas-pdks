import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { upgrade } from "./upgrade-replays.mjs";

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
