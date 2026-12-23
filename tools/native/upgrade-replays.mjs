import { strict as assert } from "node:assert";
import { createHash } from "node:crypto";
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

// SG13G2 1.0.1 adds the ESD cells and changes no existing model file. Point the
// stored replays at the candidate tree and release. The browser suite then has
// to reproduce every stored value exactly.
export function rebind(record, manifest, pin) {
  const { environment } = record;
  assert.equal(environment.processRelease.version, "1.0.0");
  assert.equal(environment.processRelease.id, manifest.id);
  assert.equal(environment.processRelease.revision, manifest.revision);
  assert.equal(environment.simulator.binarySha256, manifest.evidence.simulator);
  assert.equal(environment.startupSha256, manifest.evidence.startup);
  assert.equal(pin.id, manifest.id);
  assert.equal(pin.version, "1.0.1");
  assert.notEqual(environment.models.contentSha256, manifest.evidence.model);
  environment.models.contentSha256 = manifest.evidence.model;
  environment.processRelease.version = pin.version;
  environment.processRelease.sha256 = pin.sha256;
  const { fingerprint: _, ...facts } = environment;
  environment.fingerprint = createHash("sha256")
    .update(JSON.stringify(facts))
    .digest("hex");
}

if (import.meta.main) {
  const path = join(process.argv[2], "config/pdk-replays.json");
  const read = (file) => JSON.parse(readFileSync(file, "utf8"));
  const installed = join(
    process.argv[2],
    "packages/devices/src/processes/installed",
  );
  const records = read(path);
  upgrade(records, read(new URL("./sky130-worker.json", import.meta.url)));
  rebind(
    records.sg13g2,
    read(join(installed, "devices/sg13g2/manifest.json")),
    read(join(installed, "releases.json")).find(({ id }) => id === "sg13g2"),
  );
  writeFileSync(path, JSON.stringify(records, null, 2) + "\n");
}
