// Only for the lesson's single-file library. Run after reviewing the change.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const root = process.argv[2];
const manifest = JSON.parse(readFileSync(join(root, "manifest.json")));
assert.equal(manifest.id, "lesson");
const profile = JSON.parse(readFileSync(join(root, "profile.json")));
const name = "lesson.lib.spice";
const bytes = readFileSync(join(root, "models", name));
const digest = createHash("sha256")
  .update(JSON.stringify(name) + "\0" + bytes.length + "\0")
  .update(bytes)
  .update("\0")
  .digest("hex");
manifest.revision = manifest.evidence.model = digest;
profile.models.contentSha256 = profile.browser.models.contentSha256 = digest;
writeFileSync(
  join(root, "manifest.json"),
  JSON.stringify(manifest, null, 2) + "\n",
);
writeFileSync(
  join(root, "profile.json"),
  JSON.stringify(profile, null, 2) + "\n",
);
console.log("Lesson model", digest);
