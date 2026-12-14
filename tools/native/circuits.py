"""Synthetic SKY130 regression designs. Values in SPICE units."""

N = "sky130_fd_pr__nfet_01v8"
P = "sky130_fd_pr__pfet_01v8"


def circuit(name, devices, bench, probe="v(out)", analysis="op"):
    return dict(
        id=name,
        process="sky130",
        master="",
        circuit=devices,
        stimulus=bench,
        probe=probe,
        analysis=analysis,
        section="tt",
        temperature=27,
        unit="V" if probe.startswith("v") else "A",
        absolute=1e-9,
        relative=1e-5,
        variant="circuit",
    )


def circuits():
    rail = "Vrail plus 0 1.8\n"
    yield circuit("divider", "R1 plus out 10k\nR2 out 0 20k", rail)
    inverter = f"Xn out vin 0 0 {N} w=2 l=0.5\nXp out vin plus plus {P} w=4 l=0.5"
    yield circuit("inverter", inverter, rail + "Vin vin 0 0.9")
    mirror = f"Xref ref ref 0 0 {N} w=4 l=1\nXcopy out ref 0 0 {N} w=4 l=1"
    yield circuit("mirror", mirror, "Iref 0 ref 15u\nVout out 0 1.2", "i(vout)")
    yield circuit(
        "common-source",
        f"Xn out vin 0 0 {N} w=4 l=1\nR1 plus out 10k",
        rail + "Vin vin 0 0.85 AC 1",
        analysis="ac lin 1 1k 1k",
    )
    pair = (
        f"X1 left inp tail 0 {N} w=4 l=1\nX2 out inm tail 0 {N} w=4 l=1\n"
        "R1 plus left 30k\nR2 plus out 30k"
    )
    yield circuit("differential", pair, rail + "It tail 0 15u\nVp inp 0 1.01\nVm inm 0 1")
    # Public five.sch in xschem-bridge 09b1a256. Bias replica outside the five-device core.
    ota = f"""XP1 mirror mirror plus plus {P} l=0.8 w=24 nf=4
XP2 out mirror plus plus {P} l=0.8 w=24 nf=4
XN1 mirror inp tail minus {N} l=1 w=12
XN2 out inm tail minus {N} l=1 w=12
XT tail bias minus minus {N} l=1 w=25"""
    bias = (
        rail + f"Vlow minus 0 0\nXbias bias bias minus minus {N} l=1 w=25\n"
        "Iref plus bias 15u\nVp inp 0 1 AC 0.5\nVm inm 0 1 AC 0.5 180\n"
    )
    for step, load in enumerate((1, 2, 1)):
        yield circuit(f"ota-{step}", ota, bias + f"Cload out 0 {load}p", analysis="ac dec 10 1 1G")
    ring = []
    for j, (src, dst) in enumerate([("c", "a"), ("a", "b"), ("b", "c")]):
        ring.extend(
            [f"Xn{j} {dst} {src} 0 0 {N} w=2 l=0.5", f"Xp{j} {dst} {src} plus plus {P} w=4 l=0.5"]
        )
    yield circuit(
        "ring",
        "\n".join(ring),
        rail + "Ca a 0 20f\nCb b 0 20f\nCc c 0 20f\n.ic v(a)=0 v(b)=1.8 v(c)=0",
        "v(a)",
        "tran 10p 30n uic",
    )
