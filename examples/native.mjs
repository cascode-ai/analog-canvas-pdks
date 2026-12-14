import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const dir = new URL(
  "./lesson/qualification/fixtures/process-references/",
  import.meta.url,
);
const run = (...args) =>
  execFileSync("ngspice", args, { cwd: dir, encoding: "utf8" });
console.log(run("--version"));
const resistor = run("-n", "-b", "lesson.sp");
const loaded = run("-n", "-b", "native.sp");
const cases = JSON.parse(readFileSync(new URL("lesson.json", dir)));

function compare(output, expression, master, unit) {
  const line = output
    .split("\n")
    .find((line) => line.startsWith(expression + " = "));
  assert.ok(line, "Missing native measurement " + expression);
  const observed = Number(line.split(" = ")[1].trim());
  const [point] = cases.find((entry) => entry.master === master).expected;
  console.log(
    master,
    line,
    unit,
    "target",
    point.value,
    "+/-",
    point.absoluteTolerance,
    unit,
  );
  assert.ok(
    Number.isFinite(observed) &&
      Math.abs(observed - point.value) <= point.absoluteTolerance,
  );
}

compare(resistor, "i(vbias)", "lesson_resistor", "A");
compare(loaded, "v(low)", "lesson_nmos", "V");
compare(loaded, "v(high)", "lesson_pmos", "V");
compare(loaded, "imag(i(vcap))", "lesson_capacitor", "A");
