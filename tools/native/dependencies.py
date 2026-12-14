"""Test missing SKY130 dependencies and their upstream TT owners in isolation."""

import json
import shutil
import sys
import tempfile
from pathlib import Path

from cases import SKY, device
from replay import PROCESSES, measure, sha


def probes(source):
    engine = Path(shutil.which("ngspice")).resolve()
    for name in ("cap_var_lvt", "special_nfet_01v8", "special_pfet_01v8_hvt"):
        master = SKY + name
        cap = name == "cap_var_lvt"
        cell = source / "cells" / name
        wrapper = cell / (master + (".model.spice" if cap else ".pm3.spice"))
        corner = (source / "models/corners/tt/nonfet.spice" if cap
                  else cell / (master + "__tt.corner.spice"))
        missing = "cnwvc_dld" if cap else master + "__toxe_mult"
        row = device("sky130", "tt", master, "d 0 0" if cap else "d g 0 0",
                     "" if cap else "w=1 l=0.5", drive="Vg g 0 1", ac=True)
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            shutil.copytree(PROCESSES / "sky130/models", work / "sky130")
            for path in [wrapper, corner] + ([] if cap else [cell / (master + "__tt.pm3.spice")]):
                shutil.copyfile(path, work / path.name)
            row["circuit"] = f'.include "{wrapper.name}"\n' + row["circuit"]
            try:
                measure(row, work, engine)
            except ValueError as exc:
                if missing not in str(exc).lower():
                    raise
            else:
                raise ValueError("Expected missing " + missing)
            if not cap:
                # The corner includes the binned model itself.
                row["circuit"] = row["circuit"].split("\n", 1)[1]
            row["circuit"] = f'.include "{corner.name}"\n' + row["circuit"]
            try:
                result = measure(row, work, engine)
            except ValueError as exc:
                result = {"additionalFailure": str(exc)}
            yield dict(master=master, missing=missing, engine=sha(engine),
                       wrapper=sha(wrapper), corner=sha(corner), **result)


if __name__ == "__main__":
    print(json.dumps(list(probes(Path(sys.argv[1]))), indent=2))
