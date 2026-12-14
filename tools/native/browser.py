"""Install the adapter temporarily into a disposable, prepared Canvas SDK."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from cases import FIXED, SIZED, SKY, cases
from replay import PROCESSES, ROOT, read


def browser(output, sdk):
    pin = read(ROOT / "sdk.json")["canvas"]
    if subprocess.check_output(["git", "-C", sdk, "rev-parse", "HEAD"], text=True).strip() != pin:
        raise ValueError("Wrong Canvas checkout")
    # Compare the installed lock to archives made from this checkout, including fixtures.
    subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            """
        import {packProcess} from "./scripts/pdk-authoring.mjs";
        import {readFileSync} from "node:fs";
        import {join} from "node:path";
        import {deepStrictEqual} from "node:assert";
        const root = process.argv[1];
        const versions = JSON.parse(readFileSync(join(root, "versions.json")));
        const pins = [];
        for (const id of Object.keys(versions).sort()) {
          pins.push((await packProcess(join(root, "processes", id), versions[id])).pin);
        }
        deepStrictEqual(JSON.parse(readFileSync("pdk-lock.json")).packages, pins);
    """,
            ROOT,
        ],
        cwd=sdk,
        check=True,
    )
    rows = []
    for row in cases():
        row["profileId"] = read(PROCESSES / row["process"] / "profile.json")["id"]
        name = row["master"].removeprefix(SKY)
        row["exportOnly"] = name in SIZED or name in FIXED
        row["source"] = row["circuit"]
        if name in FIXED:
            row["source"] = f"Xdut d g 0 0 {row['master']} m=1"
        rows.append(row)
    output.mkdir(parents=True, exist_ok=True)
    receipt = output / "sdk.json"
    receipt.unlink(missing_ok=True)
    for row in rows:
        (output / (row["id"] + ".json")).unlink(missing_ok=True)
    (output / "inputs.json").write_text(json.dumps(rows, indent=2))
    shutil.copyfile(sdk / "pdk-lock.json", output / "lock.json")
    test = sdk / "apps/editor/src/features/simulation/browser-ngspice/native-replay.test.ts"
    with test.open("xb") as f:
        f.write(Path(__file__).with_name("browser.ts").read_bytes())
    try:
        subprocess.run(
            [shutil.which("pnpm"), "exec", "vitest", "run", test.name],
            cwd=sdk,
            env=dict(os.environ, REPLAY_DIR=str(output.resolve())),
            check=True,
        )
        receipt.write_text(json.dumps({"canvas": pin}) + "\n")
    finally:
        test.unlink()


if __name__ == "__main__":
    browser(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
