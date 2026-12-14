"""Probe the optional MOSVAR host module without changing the shipped startup."""

import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

from cases import device
from replay import PROCESSES, measure, sha


def probe(modules, mosvar):
    engine = Path(shutil.which("ngspice")).resolve()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        shutil.copytree(PROCESSES / "sg13g2/models", work / "sg13g2")
        init = (work / "sg13g2/sg13g2.spiceinit").read_text()
        init = init.replace("/opt/sg13g2/models", str(work / "sg13g2/models"))
        init = init.replace("/opt/sg13g2/osdi", str(modules.resolve()))
        startup = work / "startup"
        startup.write_text(init)
        samples = []
        for bias in (0.1, -1, 0, 1, 0.1):
            row = device("sg13g2", "nominal", "sg13_hv_svaricap", "d 0 0 0",
                         "w=5u l=600n", bias, ac=True)
            if not samples:
                try:
                    measure(row, work, engine)
                except ValueError as exc:
                    if "unable to find definition of model xdut:sg13_hv_svaricap" not in str(exc).lower():
                        raise
                else:
                    raise ValueError("Missing module did not fail")
                startup.write_text(init + "\nosdi " + str(mosvar.resolve()) + "\n")
            sample = measure(row, work, engine)
            (point,) = sample["data"]
            hz, _, imag = point
            if hz != 1e6 or not math.isfinite(imag) or imag >= 0:
                raise ValueError("Invalid capacitive response")
            samples.append(dict(bias=bias, capacitanceF=-imag/(2*math.pi*hz), **sample))
        if samples[0]["data"] != samples[-1]["data"] or samples[1]["data"] == samples[3]["data"]:
            raise ValueError("Bias sweep or recovery failed")
        return dict(engine=sha(engine), module=sha(mosvar), samples=samples)


if __name__ == "__main__":
    print(json.dumps(probe(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
