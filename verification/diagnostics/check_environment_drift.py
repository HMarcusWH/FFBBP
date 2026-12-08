"""Compare full kernel inventories independently of the order of emitted rows."""

import sys
from pathlib import Path

from BATCH12_36_CHECK_ENVIRONMENT import read_environment


def inventory(path):
    rows, modules = read_environment(path.read_text())
    return set(modules), {row["name"]: row for row in rows}


def main(reference, observed):
    old_modules, old = inventory(reference)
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
    main(*(Path(arg) for arg in sys.argv[1:]))
