import { strict as assert } from "node:assert";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

// The pinned SDK carries the previous release's replay inputs. Keep every
// independent deck and tolerance while installing the new Worker observations
// in the disposable SDK. process-reference.test.ts covers the additional ACs.
export function upgrade(records, candidate) {
  const sky = records.sky130;
  assert.equal(sky.environment.processRelease.version, "1.0.1");
  assert.equal(candidate.environment.processRelease.version, "1.0.2");
  const pending = new Map(candidate.samples.map((row) => [row.id, row]));
  assert.equal(pending.size, 24);
  assert.equal(candidate.samples.length, pending.size);
  for (const row of sky.samples) {
    if (row.path !== "export-only") continue;
    const observed = pending.get(row.id);
    assert.ok(observed, row.id);
    assert.equal(observed.call, row.call.replaceAll(/\bVSS\b/g, "0"));
    assert.equal(row.analysis, "op");
    assert.ok(Number.isFinite(observed.current));
    assert.ok(
      Math.abs(observed.current - row.native[0]) <=
        row.absolute + row.relative * Math.abs(row.native[0]),
    );
    row.path = "prepared";
    row.call = observed.call;
    row.browser = [observed.current];
    pending.delete(row.id);
  }
  assert.equal(pending.size, 0);
  sky.environment = candidate.environment;
}

if (import.meta.main) {
  const path = join(process.argv[2], "config/pdk-replays.json");
  const read = (file) => JSON.parse(readFileSync(file, "utf8"));
  const records = read(path);
  upgrade(records, read(new URL("./sky130-worker.json", import.meta.url)));
  writeFileSync(path, JSON.stringify(records, null, 2) + "\n");
}
