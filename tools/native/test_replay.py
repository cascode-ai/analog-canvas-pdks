"""Exercise the comparison CLI on copies of a completed evidence directory."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def rejection_tests(source):
    with tempfile.TemporaryDirectory() as tmp:
        directory = shutil.copytree(source, Path(tmp) / "run")
        command = [sys.executable, Path(__file__).with_name("compare.py"), directory]
        subprocess.run(command, check=True)

        def reject(name, mutate, reason):
            path = directory / (name + ".json")
            saved = path.read_bytes()
            data = json.loads(saved)
            mutate(data)
            path.write_text(json.dumps(data))
            result = subprocess.run(command, capture_output=True, text=True)
            if not result.returncode or reason not in result.stderr:
                raise AssertionError(f"Expected {reason} for {name}: {result.stderr}")
            print("Rejected", reason)
            path.write_bytes(saved)

        reject("sdk", lambda d: d.update(canvas="0" * 40), "stale SDK revision")
        reject(
            "lock",
            lambda d: d["packages"][0].update(version="9.0.0"),
            "stale or incomplete package",
        )
        reject(
            "native", lambda d: d["modules"].update({"osdi/psp103.osdi": ""}), "invalid host digest"
        )
        reject("native", lambda d: d["modules"].clear(), "missing host modules")
        reject("native", lambda d: d["models"]["sky130"].clear(), "stale models")
        reject("ntap1-base", lambda d: d.update(call=d["negative"]["call"]), "wrong call")
        doubled = json.loads((directory / "ota-1.json").read_bytes())
        reject("ota-2", lambda d: d.update(analysis=doubled["analysis"]), "OTA recovery")


if __name__ == "__main__":
    rejection_tests(Path(sys.argv[1]))
