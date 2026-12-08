"""Compare full kernel inventories independently of the order of emitted rows."""

import argparse
from pathlib import Path

from BATCH12_36_CHECK_ENVIRONMENT import read_environment


def inventory(path):
    rows, modules = read_environment(path.read_text())
    return set(modules), {row["name"]: row for row in rows}


def main(references, observed):
    old_modules, old = set(), {}
    for reference in references:
        modules, rows = inventory(reference)
        if old_modules & modules or old.keys() & rows.keys():
            raise ValueError(f"Overlapping reference inventories in {reference}")
        old_modules.update(modules)
        old.update(rows)
    new_modules, new = inventory(observed)
    differences = []
    if old_modules != new_modules:
        differences.append(f"Different module set: {sorted(old_modules ^ new_modules)}")
    for name in sorted(old.keys() | new.keys()):
        if old.get(name) != new.get(name):
            differences.append(f"{name}: expected {old.get(name)}, observed {new.get(name)}")
    if differences:
        raise SystemExit("\n".join(differences))
    print(f"Matched all fields for {len(new)} native constants in {len(new_modules)} modules.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('observed', type=Path)
    parser.add_argument('--extension', type=Path)
    args = parser.parse_args()
    main([r for r in (args.reference, args.extension) if r], args.observed)
