"""Host feasibility probe. Never adds a statistical corner to a Profile."""

import json
import math
import shutil
import statistics
import tempfile
from pathlib import Path

from cases import SKY, device
from replay import PROCESSES, measure, sha


def experiment():
    engine = Path(shutil.which("ngspice")).resolve()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        shutil.copytree(PROCESSES / "sky130/models", work / "sky130")
        def pair(section, seed):
            row = device("sky130", section, SKY + "nfet_01v8", "d g 0 0",
                         "w=2 l=0.5", 0.9, "Vg g 0 0.9")
            twin = row["circuit"].replace("Xdut d ", "Xtwin e ")
            row["circuit"] += "\n" + twin + "\nVe e 0 0.9\n.option seed=" + str(seed)
            row["probe"] = "i(vd) i(ve)"
            _, left, _, right = measure(row, work, engine)["data"][0]
            if not all(math.isfinite(x) and x < 0 for x in (left, right)):
                raise ValueError("Invalid operating point")
            return left - right

        controls = [pair("tt", seed) for seed in (11, 12)]
        differences = [pair("tt_mm", seed) for seed in range(11, 27)]
        replay = pair("tt_mm", 11)
        sigma = statistics.stdev(differences)
        return dict(engine=sha(engine), nominalA=controls, mismatchA=differences,
                    replayA=replay, sigmaA=sigma,
                    repeatable=abs(replay-differences[0]) < 1e-12,
                    responsive=sigma > 1e-12 and max(map(abs, controls)) < 1e-12)


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, allow_nan=False))
