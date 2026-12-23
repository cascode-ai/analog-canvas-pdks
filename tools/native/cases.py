"""Independent native calls. SKY130 lengths use plain micrometres."""

from circuits import circuits

SKY = "sky130_fd_pr__"
# Length, standard width and alternate FF width in micrometres.
SIZED = {
    "nfet_03v3_nvt": (0.5, 1, 2),
    "nfet_05v0_nvt": (0.9, 1, 2),
    "nfet_g5v0d16v0": (0.7, 5, 20),
    "pfet_g5v0d16v0": (0.66, 5, 20),
}
# Canvas adds these channels at export. Host calls need them explicitly.
FIXED = {
    "nfet_20v0": "l=2.95 w=29.41",
    "nfet_20v0_nvt": "l=1.5 w=30",
    "nfet_20v0_zvt": "l=5 w=30",
    "pfet_20v0": "l=0.5 w=30",
}


def channels(corner):
    for name, (length, width, alternate) in SIZED.items():
        yield name, f"w={alternate if corner == 'ff' else width} l={length}"
    yield from FIXED.items()


def device(
    process,
    section,
    master,
    pins,
    args="",
    bias=0.1,
    drive="",
    temperature=27,
    ac=False,
    variant="base",
):
    instance = "Ddut" if process == "gf180mcu" and "diode" in master else "Xdut"
    call = f"{instance} {pins} {master} {args}".rstrip()
    supply = f"Vd d 0 {bias}" + (" AC 1" if ac else "")
    return dict(
        id=master + "-" + variant,
        process=process,
        section=section,
        master=master,
        circuit=call,
        stimulus=(supply + "\n" + drive).strip(),
        temperature=temperature,
        analysis="ac lin 1 1Meg 1Meg" if ac else "op",
        probe="i(vd)",
        unit="A",
        absolute=1e-17 if ac else 1e-12,
        relative=1e-5,
        variant=variant,
    )


def sky130():
    for corner, temp, gate, width in [("tt", 27, 1.8, 1), ("ff", 85, 1.5, 2), ("ss", 27, 1.5, 1)]:
        label = "base" if corner == "tt" else corner
        for name, channel in channels(corner):
            sign = -1 if name.startswith("p") else 1
            yield device(
                "sky130",
                corner,
                SKY + name,
                "d g 0 0",
                channel + " m=1",
                0.1 * sign,
                f"Vg g 0 {gate * sign}",
                temp,
                variant=label,
            )
        yield device(
            "sky130",
            corner,
            SKY + "res_generic_po",
            "d 0",
            f"w={width} l=10",
            temperature=temp,
            variant=label,
        )
    for name, channel in channels("tt"):
        sign = -1 if name.startswith("p") else 1
        for label, value in (("omitted", None), ("zero", 0), ("explicit", 2)):
            extra = "" if value is None else "".join(
                f" {key}={value}" for key in ("ad", "as", "pd", "ps", "nrd", "nrs")
            )
            yield device(
                "sky130", "tt", SKY + name, "d g 0 0", channel + " m=1" + extra,
                0.1 * sign, f"Vg g 0 {1.8 * sign}", ac=True, variant=label,
            )
    for name in ("ind_03_90", "ind_05_125", "ind_05_220"):
        for hz in (1000000, 100000000):
            row = device("sky130", "tt", SKY + name, "d 0 ct 0", ac=True, variant=str(hz))
            row["analysis"] = f"ac lin 1 {hz} {hz}"
            yield row
    for name in (
        "nfet_01v8 pfet_01v8 nfet_01v8_lvt pfet_01v8_lvt pfet_01v8_hvt "
        "nfet_g5v0d10v5 pfet_g5v0d10v5"
    ).split():
        length = 0.7 if name == "pfet_g5v0d10v5" else 0.5
        sign = -1 if name.startswith("p") else 1
        yield device(
            "sky130",
            "tt",
            SKY + name,
            "d g 0 0",
            f"w=2 l={length} nf=2",
            sign * 0.9,
            f"Vg g 0 {sign * 1.1}",
        )
    for name in ("res_high_po", "res_xhigh_po"):
        yield device("sky130", "tt", SKY + name, "d 0 0", "w=1 l=10")
    for name in ("cap_mim_m3_1", "cap_mim_m3_2"):
        yield device("sky130", "tt", SKY + name, "d 0", "w=6 l=8", ac=True)
    for name in ("diode_pw2nd_05v5", "diode_pd2nw_05v5"):
        yield device("sky130", "tt", SKY + name, "d 0", "area=4 perim=0", -1, ac=True)


def sg13g2():
    for name in ("sg13_lv_nmos", "sg13_lv_pmos", "sg13_hv_nmos", "sg13_hv_pmos"):
        sign = -1 if "pmos" in name else 1
        yield device(
            "sg13g2",
            "nominal",
            name,
            "d g 0 0",
            "w=2u l=500n ng=2",
            sign * 0.9,
            f"Vg g 0 {sign * 1.1}",
        )
    for name in ("ntap1", "ptap1"):
        yield device("sg13g2", "nominal", name, "d 0", bias=1)
    for name in ("rhigh", "rsil", "rppd"):
        yield device("sg13g2", "nominal", name, "d 0 0", "w=1u l=8u")
    for name, pins in [("cap_cmim", "d 0"), ("cap_rfcmim", "d 0 0")]:
        yield device("sg13g2", "nominal", name, pins, "w=12u l=10u", ac=True)
    # Pad 0.8 V beyond its rail, then the clamps in their off state.
    for name, bias in [("diodevdd", 2), ("diodevss", -0.8)]:
        for level in ("_2kv", "_4kv"):
            yield device(
                "sg13g2", "nominal", name + level, "k d 0", bias=bias, drive="Vk k 0 1.2"
            )
    for name in ("nmoscl_2", "nmoscl_4"):
        yield device("sg13g2", "nominal", name, "d 0", bias=3.3)


def gf180():
    for family, geometry in [
        ("03v3 03v3_dss", "w=4u l=0.6u"),
        ("05v0", "w=4u l=0.8u"),
        ("06v0 06v0_dss", "w=4u l=0.9u"),
        ("10v0_asym", "w=18u l=1.2u"),
    ]:
        for suffix in family.split():
            for kind, sign in [("nfet_", 1), ("pfet_", -1)]:
                yield device(
                    "gf180mcu",
                    "typical",
                    kind + suffix,
                    "d g 0 0",
                    geometry + " nf=2",
                    sign * 1.8,
                    f"Vg g 0 {sign * 1.5}",
                )
    yield device(
        "gf180mcu", "typical", "nfet_06v0_nvt", "d g 0 0", "w=6u l=2.4u nf=2", 1.8, "Vg g 0 1.5"
    )
    for name in (
        "nplus_u pplus_u nplus_s pplus_s nwell npolyf_u ppolyf_u npolyf_s "
        "ppolyf_s ppolyf_u_1k ppolyf_u_2k ppolyf_u_1k_6p0 ppolyf_u_2k_6p0 "
        "ppolyf_u_3k rm1 rm2 rm3 rm4 tm6k tm9k tm11k tm30k"
    ).split():
        pins = "d 0" if name.startswith(("rm", "tm")) else "d 0 0"
        yield device("gf180mcu", "res_typical", name, pins, "r_length=10u r_width=2u")
    yield device("gf180mcu", "efuse", "efuse", "d 0", "pblow=0")
    for name in (
        "nd2ps_03v3 pd2nw_03v3 nw2ps_03v3 nd2ps_06v0 pd2nw_06v0 nw2ps_06v0 pw2dw dw2ps"
    ).split() + ["sc_diode"]:
        master = "diode_" + name if name != "sc_diode" else name
        yield device(
            "gf180mcu", "diode_typical", master, "d 0", "area=4e-12 pj=8e-6 m=1", -1, ac=True
        )
    for mos in ("nmos", "pmos"):
        for voltage in ("03v3", "06v0", "03v3_b", "06v0_b"):
            yield device(
                "gf180mcu",
                "moscap_typical",
                f"cap_{mos}_{voltage}",
                "d 0",
                "c_length=5u c_width=5u",
                -0.75,
                ac=True,
            )
    for density in ("1f0", "1f5", "2f0"):
        for suffix in ["ff"] + [f"_m{i}m{i + 1}_noshield" for i in range(2, 6)]:
            yield device(
                "gf180mcu",
                "mimcap_typical",
                "cap_mim_" + density + suffix,
                "d 0",
                "c_length=5u c_width=5u",
                ac=True,
            )


def bipolar():
    for process, section, masters in [
        (
            "sky130",
            "tt",
            [
                SKY + name
                for name in ("npn_05v5_W1p00L1p00", "pnp_05v5_W0p68L0p68", "pnp_05v5_W3p40L3p40")
            ],
        ),
        ("sg13g2", "nominal", ["npn13G2", "npn13G2l", "npn13G2v", "pnpMPA"]),
        (
            "gf180mcu",
            "bjt_typical",
            (
                "npn_00p54x02p00 npn_00p54x04p00 npn_00p54x08p00 "
                "npn_00p54x16p00 npn_05p00x05p00 npn_10p00x10p00 "
                "pnp_05p00x00p42 pnp_10p00x00p42 pnp_05p00x05p00 pnp_10p00x10p00"
            ).split(),
        ),
    ]:
        for master in masters:
            sign = -1 if "pnp" in master else 1
            pins = "d b 0 0" if sign == 1 else "d b 0"
            yield device(
                process, section, master, pins, bias=sign * 1.2, drive=f"Vb b 0 {sign * 0.7}"
            )


def variations():
    # Deterministic, one family corner at a time on the mixed libraries.
    for corner in ("ff", "ss"):
        yield device(
            "sg13g2",
            f"mos-{corner}_hbt-typ_res-typ_cap-typ",
            "sg13_lv_nmos",
            "d g 0 0",
            "w=4u l=500n ng=2",
            0.9,
            "Vg g 0 0.9",
            85,
            variant=corner,
        )
        yield device(
            "gf180mcu",
            "res_" + corner,
            "ppolyf_u_1k",
            "d 0 0",
            "r_length=18u r_width=3u",
            0.4,
            temperature=85,
            variant=corner,
        )
        yield device(
            "gf180mcu",
            "mimcap_" + corner,
            "cap_mim_1f0ff",
            "d 0",
            "c_length=18u c_width=9u",
            0.75,
            ac=True,
            variant=corner,
        )
        yield device(
            "gf180mcu",
            "diode_" + corner,
            "diode_nd2ps_03v3",
            "d 0",
            "area=9e-12 pj=8e-6 m=1",
            0.4,
            ac=True,
            variant=corner,
        )
        yield device(
            "gf180mcu",
            "bjt_" + corner,
            "npn_00p54x02p00",
            "d b 0 0",
            bias=1.2,
            drive="Vb b 0 0.65",
            variant=corner,
        )


def cases():
    yield from sky130()
    yield from sg13g2()
    yield from gf180()
    yield from bipolar()
    yield from variations()
    yield from circuits()
