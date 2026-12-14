"""Run the original GF180MCU native fixtures from a separate checkout."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def run(family: str, output: Path) -> None:
    source = Path(__file__).resolve().parents[1] / "processes" / "gf180mcu"
    output.mkdir(parents=True, exist_ok=True)
    programs = source / "qualification" / "netlists" / "gf180mcu"
    with TemporaryDirectory(prefix="gf180-reference-") as scratch:
        work = Path(scratch)
        fixtures = work / "netlists" / "gf180mcu"
        # Preserve the layout and original bytes used by the historical reference
        # drivers. All writes go to the temporary tree or the selected output.
        cards = work / "apps/editor/src/features/simulation/browser-ngspice/gf180mcu"
        shutil.copytree(programs, fixtures)
        shutil.copytree(source / "models", cards)
        arguments = {
            "mos": ["mos-family-native.py", "--scratch", str(output / "mos"),
                    "--output", str(output / "mos-family-native.json")],
            "resistors": ["replay-resistors.py", "--output", str(output / "resistors-native.json")],
            "capacitors": ["capacitors/replay-native.py", str(cards),
                           str(output / "capacitors"), str(output / "capacitors.jsonl")],
            "bipolar": ["bjt/reference.py", "--models", str(cards),
                        "--work", str(output / "bipolar"), "--output", str(output / "bipolar.json")],
            "diodes": ["record-diode-reference.py", "--cards", str(cards),
                       "--decks", str(output / "diodes"), "--out", str(output / "diodes.json")],
            "mixed": ["mixed.py", str(cards)],
        }
        script, *args = arguments[family]
        subprocess.run([sys.executable, str(fixtures / script), *args], cwd=work, check=True)
        if family == "mixed":
            shutil.copyfile(fixtures / "mixed.json", output / "mixed.json")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=["mos", "resistors", "capacitors", "bipolar", "diodes", "mixed"])
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    run(args.family, args.output_directory.resolve())


if __name__ == "__main__":
    main()
