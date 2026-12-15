"""Run the public device matrix with host ngspice in a clean directory."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from cases import cases

ROOT = Path(__file__).resolve().parents[2]
PROCESSES = ROOT / "processes"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_hashes(root):
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


def deck_for(case):
    model = case["process"]
    return f"""Independent {case["id"]}
.lib "{model}/{model}.lib.spice" {case["section"]}
{case["circuit"]}
{case["stimulus"]}
.temp {case["temperature"]}
.control
set numdgt=16
{case["analysis"]}
wrdata data.txt {case["probe"]}
quit
.endc
.end
"""


def measure(case, work, engine):
    deck = deck_for(case)
    model = case["process"]
    (work / "data.txt").unlink(missing_ok=True)
    (work / ".spiceinit").write_text((work / "startup").read_text() if model == "sg13g2" else "")
    run = subprocess.run(
        [engine, "-b"],
        cwd=work,
        env={"HOME": str(work), "PATH": os.environ["PATH"]},
        input=deck,
        capture_output=True,
        text=True,
        timeout=60,
    )
    log = run.stdout + run.stderr
    if run.returncode or "Error:" in log or not (work / "data.txt").exists():
        raise ValueError(case["id"] + "\n" + log[:1200] + log[-1200:])
    data = [list(map(float, line.split())) for line in (work / "data.txt").read_text().splitlines()]
    return dict(
        deck=deck, data=data, warnings=[s for s in log.splitlines() if "warning" in s.lower()]
    )


def native(output, osdi, xschem):
    executable = shutil.which("ngspice")
    if not executable:
        raise ValueError("ngspice 46 missing from PATH")
    engine = Path(executable).resolve()
    version = subprocess.check_output([engine, "-v"], text=True)
    if "ngspice-46 " not in version:
        raise ValueError("Requires ngspice 46")
    result = dict(engine=version, sha256=sha(engine), modules={}, models={}, cases={})
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        for name in ("sky130", "sg13g2", "gf180mcu"):
            root = work / name
            shutil.copytree(PROCESSES / name / "models", root)
            result["models"][name] = model_hashes(root)
        startup = (work / "sg13g2/sg13g2.spiceinit").read_text()
        for module in read(PROCESSES / "sg13g2/profile.json")["models"]["requiredOsdi"]:
            host = (osdi / Path(module).name).resolve()
            result["modules"][module] = sha(host)
            shutil.copyfile(host, work / host.name)
            startup = startup.replace("/opt/sg13g2/" + module, str(work / host.name))
        (work / "startup").write_text(
            startup.replace("/opt/sg13g2/models", str(work / "sg13g2/models"))
        )
        for case in cases():
            result["cases"][case["id"]] = measure(case, work, engine)
            if xschem and case["id"].startswith("ota-"):
                design = "\n".join(s for s in xschem.read_text().splitlines() if s.startswith("X"))
                if design != case["circuit"]:
                    raise ValueError("xschem five.sch calls differ")
                result.setdefault("xschem", {})[case["id"]] = measure(
                    dict(case, circuit=design), work, engine
                )
    output.mkdir(parents=True, exist_ok=True)
    (output / "native.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--osdi", type=Path, required=True)
    parser.add_argument(
        "--xschem", type=Path, help="Reviewed five.spice from the public bridge example"
    )
    args = parser.parse_args()
    native(args.output, args.osdi, args.xschem)
