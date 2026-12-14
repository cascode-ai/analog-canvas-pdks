"""Reconcile the 1.0.0 Profile records against current, sampled measurements."""

import hashlib
import json
import subprocess

from replay import PROCESSES, ROOT, read, sha

PILOT = "7f099f8e1effa26237d5daf2d435c4b63ce2179b"
BLOCKERS = {
    "sg13_hv_svaricap": "Host MOSVAR runs. No browser mosvar.osdi or startup registration.",
    "sky130_fd_pr__cap_var_lvt": "Missing continuous wrapper and cnwvc_dld.",
}
for suffix in ("ind_03_90", "ind_05_125", "ind_05_220"):
    BLOCKERS["sky130_fd_pr__" + suffix] = "Standalone upstream AC only. No continuous wrapper."
for suffix in ("special_nfet_01v8", "special_pfet_01v8_hvt"):
    BLOCKERS["sky130_fd_pr__" + suffix] = "Missing continuous wrapper and per-device __toxe_mult."


def provenance(path):
    if path.startswith("netlists/gf180mcu/"):
        return (
            "Native ngspice 46, diode-reference.json"
            if path.endswith("diode-native.sp")
            else "Native ngspice 42 archive. Historical paths may require relocation."
        )
    if "/profile-mos/" in path or "/sky130-junction-ac/" in path:
        return "Separate native calls. SDK derives its comparison via the same WASM engine."
    if "-passives/" in path or "-bipolar/" in path:
        return (
            "Separate reference.sp and stored table. Table alone does not identify a host binary."
        )
    if "tap1/" in path:
        return "Separate reference.sp and analytical resistance. Current cannot establish master."
    if "nominal-mos" in path:
        return "Embedded nominal host result in SDK. No host executable digest in deck."
    if "npn-mim" in path:
        return "Separate circuit.spi and SDK targets. No complete standalone numeric trace."
    if "res-xhigh" in path:
        return "Stored ngspice 46 fixture with environment fingerprint."
    raise ValueError("Unreviewed pilot reference " + path)


def pilot_file(process, name):
    return json.loads(
        subprocess.check_output(
            ["git", "show", f"{PILOT}:processes/{process}/{name}.json"], cwd=ROOT
        )
    )


def git_blob(file):
    data = file.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def inventory(observations):
    rows = []
    for process in ("sky130", "sg13g2", "gf180mcu"):
        root = PROCESSES / process
        pilot_tree = subprocess.check_output(
            ["git", "ls-tree", "-r", PILOT, "--", f"processes/{process}/qualification"],
            cwd=ROOT,
            text=True,
        )
        pilot_blobs = {line.split("\t")[1]: line.split()[2] for line in pilot_tree.splitlines()}
        # Profile entries can name a testbench while the oracle lives in an
        # adjacent deck, table or generator. Check the entire pilot closure.
        stale = []
        for path, digest in pilot_blobs.items():
            file = ROOT / path
            if not file.is_file():
                stale.append("missing " + path)
            elif git_blob(file) != digest:
                stale.append("changed " + path)
        if stale:
            raise ValueError("pilot evidence: " + ", ".join(stale))
        old = pilot_file(process, "profile")
        current = read(root / "profile.json")
        devices = pilot_file(process, "devices")["devices"]
        for master in sorted({d["masterName"] for d in devices}):
            matches = [d for d in devices if d["masterName"] == master]
            records = []
            for ref in old["browser"]["references"]:
                if ref["master"] != master:
                    continue
                path = ref["fixture"]
                file = root / "qualification" / path
                records.append(
                    dict(
                        ref,
                        independence=provenance(path),
                        fixtureSha256=sha(file),
                        retained=ref in current["browser"]["references"],
                    )
                )
            samples = [
                k
                for k, v in observations.items()
                if v["inputs"]["master"] == master and v["inputs"]["process"] == process
            ]
            if bool(samples) == (master in BLOCKERS):
                raise ValueError("unreconciled coverage " + master)
            rows.append(
                dict(
                    process=process,
                    library=matches[0]["libraryId"],
                    master=master,
                    bindings=[d["id"] for d in matches],
                    pilotReferences=records,
                    profileListed=master in current["qualifiedScope"]["devices"],
                    samples=samples,
                    blocker=BLOCKERS.get(master),
                )
            )
    if len(rows) != 125 or sum(bool(r["pilotReferences"]) for r in rows) != 109:
        raise ValueError("unexpected pilot inventory")
    return rows
