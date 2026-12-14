"""Compare fresh host and Canvas evidence. Any missing case fails the run."""

import json
import math
import re
import sys
from pathlib import Path

from audit import PILOT, inventory
from cases import FIXED, SIZED, SKY, cases
from replay import PROCESSES, ROOT, deck_for, model_hashes, read


CHANNELS = {SKY + name for name in (*FIXED, *SIZED)}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def calls(text):
    # These scalar fixtures have no continuations or expressions. Keep all
    # positional tokens in order and preserve every explicit argument.
    result = []
    for line in text.lower().splitlines():
        fields = line.split()
        if not fields or fields[0].startswith("*"):
            continue
        pins = [f for f in fields if "=" not in f]
        result.append(pins + sorted(f for f in fields if "=" in f))
    return sorted(result)


def ota(points):
    require(len(points) == 91, "incomplete AC sweep")
    curve = []
    for i, (hz, real, imag) in enumerate(points):
        require(math.isclose(hz, 10 ** (i / 10)), "wrong OTA frequency")
        curve.append((hz, 20 * math.log10(math.hypot(real, imag))))
    for (f1, a), (f2, b) in zip(curve, curve[1:]):
        if a > 0 >= b:
            return {"gainDbAt1kHz": curve[30][1], "unityHz": f1 + (f2 - f1) * a / (a - b)}
    raise ValueError("no falling unity crossing")


def ring(points):
    edges = [
        t + (u - t) * (0.9 - a) / (b - a)
        for (t, a), (u, b) in zip(points, points[1:])
        if t >= 5e-9 and a < 0.9 <= b
    ]
    require(len(edges) >= 4 and math.isclose(points[-1][0], 30e-9), "incomplete oscillation")
    return {"frequencyHz": (len(edges) - 1) / (edges[-1] - edges[0])}


def metrics(row, points):
    if row["id"].startswith("ota-"):
        return ota(points)
    if row["id"] == "ring":
        return ring(points)
    require(len(points) == 1, "wrong number of samples")
    if row["analysis"].startswith("ac"):
        hz, real, imag = points[0]
        if row["master"].startswith("sky130_fd_pr__ind_"):
            require(hz == int(row["variant"]), "inductor frequency")
            impedance = -1 / complex(real, imag)
            return dict(real=real, imag=imag, resistanceOhm=impedance.real,
                        reactanceOhm=impedance.imag, inductanceH=impedance.imag / (2 * math.pi * hz))
        require(hz == (1000 if row["id"] == "common-source" else 1e6), "AC frequency")
        return {"real": real, "imag": imag}
    return {"op": points[0][1]}


def browser_points(row, analysis):
    kind = analysis["analysis"]
    require(row["analysis"].split()[0] == kind, "wrong analysis")
    (probe,) = [p for p in analysis["probes"] if p["name"] == row["probe"]]
    require(probe["unit"] == row["unit"], "wrong unit")
    if kind == "op":
        return [[None, probe["value"]]]
    if kind == "ac":
        return list(zip(analysis["frequencyHz"], probe["real"], probe["imag"], strict=True))
    return list(zip(analysis["timeSeconds"], probe["value"], strict=True))


def comparison(reference, observed, row):
    result = {}
    for name, expected in reference.items():
        actual = observed[name]
        if name == "gainDbAt1kHz":
            limit = 0.1
        elif name in ("reactanceOhm", "resistanceOhm", "inductanceH"):
            floor = 1e-18 if name == "inductanceH" else 1e-9
            limit = floor + row["relative"] * abs(expected)
        elif name in ("unityHz", "frequencyHz"):
            limit = abs(expected) * 0.01
        else:
            limit = row["absolute"] + row["relative"] * abs(expected)
        delta = abs(actual - expected)
        result[name] = dict(
            native=expected, browser=actual, difference=delta, limit=limit, passed=delta <= limit
        )
    return result


def negative_controls(directory, observations):
    tap = read(directory / "ntap1-base.json")
    wrong = tap["negative"]
    row = tap["input"]
    require(
        browser_points(row, tap["analysis"]) == browser_points(row, wrong["analysis"]),
        "equal-current control no longer equal",
    )
    require(
        "ptap1" in wrong["call"] and calls(wrong["call"]) != calls(row["circuit"]),
        "missed wrong tap",
    )
    mos = read(directory / "sky130_fd_pr__nfet_01v8-base.json")
    for old, new in [("d g ", "g d "), ("w=2", "w=2u"), ("w=2", "w=2 ad=0")]:
        bad = mos["call"].replace(old, new)
        require(calls(bad) != calls(mos["input"]["circuit"]), "missed " + new)
    first, second, restored = [observations[f"ota-{i}"]["comparison"] for i in range(3)]
    for key in ("native", "browser"):
        require(second["unityHz"][key] < first["unityHz"][key] * 0.99, "load insensitive")
        for name in first:
            require(
                abs(first[name][key] - restored[name][key]) <= first[name]["limit"],
                "OTA recovery " + name,
            )
    require(
        abs(second["unityHz"]["browser"] - first["unityHz"]["native"]) > first["unityHz"]["limit"],
        "wrong OTA load accepted",
    )
    return dict(
        equalCurrentWrongTap=wrong,
        rejected=["terminal swap", "width unit", "omission to zero", "wrong OTA load"],
        recovery=True,
    )


def verify_environment(row, env, pin):
    manifest = read(PROCESSES / row["process"] / "manifest.json")
    release = env["processRelease"]
    require(
        env["reproducibility"] == "pinned"
        and env["executor"] == "browser-wasm"
        and env["profileId"] == row["profileId"]
        and env["simulator"]["version"] == "ngspice-46"
        and env["simulator"]["binarySha256"] == manifest["evidence"]["simulator"]
        and env["models"]["contentSha256"] == manifest["evidence"]["model"]
        and env["startupSha256"] == manifest["evidence"]["startup"]
        and release["revision"] == manifest["revision"]
        and all(release[k] == pin[k] for k in ("id", "version", "sha256")),
        "wrong browser environment " + row["id"],
    )


def verify_references(observations):
    fixtures = read(PROCESSES / "sky130/qualification/fixtures/process-references/sky130.json")
    pending = {(r["master"], r["section"], r["circuit"], r["stimulus"]): r for r in fixtures}
    require(len(pending) == len(fixtures), "duplicate packaged reference")
    for item in observations.values():
        row = item["inputs"]
        if row["process"] != "sky130" or not (
            row["id"] == "sky130_fd_pr__res_generic_po-base"
            or row["master"].startswith("sky130_fd_pr__ind_")
            or row["master"] in CHANNELS
        ):
            continue
        stimulus = (row["stimulus"] + f'\n.temp {row["temperature"]}\n.control\n'
                    + row["analysis"] + "\nwrite out.raw i(vd)\n.endc")
        key = row["master"], row["section"], row["circuit"], stimulus
        fixture = pending.pop(key, None)
        require(fixture and fixture["profileId"] == row["profileId"], "missing fixture " + row["id"])
        ac = row["analysis"].startswith("ac")
        parts = ["real", "imag"] if ac else ["op"]
        for part, point in zip(parts, fixture["expected"], strict=True):
            frequency = int(row["variant"]) if "__ind_" in row["master"] else 1000000
            require(point.get("ac") == (dict(frequencyHz=frequency, component=part) if ac else None)
                    and point["probe"] == row["probe"]
                    and point["absoluteTolerance"] == row["absolute"]
                    and point["relativeTolerance"] == row["relative"]
                    and abs(point["value"] - item["comparison"][part]["native"])
                    <= row["absolute"] + abs(point["value"]) * row["relative"],
                    "stale fixture " + row["id"])
    require(not pending, "unmeasured packaged reference")


def compare(directory):
    (directory / "comparison.json").unlink(missing_ok=True)
    sdk = read(directory / "sdk.json")
    require(sdk == read(ROOT / "sdk.json"), "stale SDK revision")
    native = read(directory / "native.json")
    require("ngspice-46 " in native["engine"], "wrong native engine")
    pins = {p["id"]: p for p in read(directory / "lock.json")["packages"]}
    require(
        {k: v["version"] for k, v in pins.items()} == read(ROOT / "versions.json"),
        "stale or incomplete package lock",
    )
    modules = read(PROCESSES / "sg13g2/profile.json")["models"]["requiredOsdi"]
    require(set(native["modules"]) == set(modules), "missing host modules")
    for digest in [native["sha256"], *native["modules"].values()]:
        require(
            isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest), "invalid host digest"
        )
    for process in pins:
        root = PROCESSES / process / "models"
        require(
            native["models"][process] == model_hashes(root),
            "stale models " + process,
        )
    selectable = {
        d["masterName"]: d["id"]
        for d in read(PROCESSES / "sky130/devices.json")["devices"]
        if not d.get("legacy")
    }
    observations = {}
    environments = {}
    for row in cases():
        name = row["id"]
        source = native["cases"][name]
        actual = read(directory / (name + ".json"))
        inputs = actual["input"]
        master = row["master"]
        if master in CHANNELS or master.startswith(SKY + "ind_"):
            require(actual.get("binding") == selectable[master], "wrong binding " + name)
        require(
            actual["path"] == "prepared",
            "wrong replay path",
        )
        require(all(inputs[k] == v for k, v in row.items()), "stale browser " + name)
        require(deck_for(row) == source["deck"], "stale native " + name)
        verify_environment(inputs, actual["environment"], pins[row["process"]])
        environments[row["process"]] = actual["environment"]
        require(
            calls(actual["call"]) == calls(row["circuit"]),
            "wrong call " + name + " " + actual["call"],
        )
        reference = metrics(row, source["data"])
        observed = metrics(row, browser_points(row, actual["analysis"]))
        check = comparison(reference, observed, row)
        observations[name] = dict(
            inputs=inputs,
            observedBinding=actual.get("binding"),
            call=actual["call"],
            path=actual["path"],
            comparison=check,
            passed=all(v["passed"] for v in check.values()),
        )
        if "xschem" in native and name.startswith("ota-"):
            external = ota(native["xschem"][name]["data"])
            require(reference == external, "xschem replay differs")
            observations[name]["xschem"] = external
    masters = inventory(observations)
    stored = read(Path(__file__).with_name("sky130-op.json"))
    require(stored["models"] == environments["sky130"]["models"], "old SKY130 models")
    gaps = {
        name
        for name, item in observations.items()
        if item["inputs"]["master"] in CHANNELS | {SKY + "res_generic_po"}
        and item["inputs"]["variant"] in ("base", "ss", "ff")
    }
    require(gaps == set(stored["currentA"]), "incomplete SKY130 reference")
    for name, value in stored["currentA"].items():
        op = observations[name]["comparison"]["op"]
        op["recorded"] = value
        require(
            abs(op["native"] - value) <= 1e-12 + abs(value) * 1e-5, "native reference drift " + name
        )
    verify_references(observations)
    report = dict(
        pilot=PILOT,
        masters=masters,
        sdk=sdk,
        packages=pins,
        environments=environments,
        native={k: native[k] for k in ("engine", "sha256", "modules")},
        controls=negative_controls(directory, observations),
        observations=observations,
    )
    require(
        all(r["fixtureSha256"] and r["retained"] for m in masters for r in m["pilotReferences"]),
        "missing or stale references",
    )
    failures = [k for k, v in observations.items() if not v["passed"]]
    (directory / "comparison.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    require(not failures, "outside tolerance " + str(failures))
    print(len(observations), "comparisons passed")


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
