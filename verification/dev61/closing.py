"""Close offline SQLite connections as soon as their transactions finish."""
from hashlib import sha256
from pathlib import Path
import re

ARCHIVE = Path(__file__).resolve().parents[2] / "runtime/source"
AUDITORS = {
    "n31_independent_audit.py": "0f725077d50976937a8ee617e54f3bba2cdd668a28787abce79f869948fb1e4b",
    "n34_independent_commit_review.py": "388192a0ee268a47fec178059238ada24340d1713695c4d5206c3e1eef11f711",
}


def apply(source: Path):
    root = Path(source).resolve()
    if root == ARCHIVE.resolve():
        raise ValueError("use a disposable copy")
    staged = {}
    for name, original in AUDITORS.items():
        path = root / "ffbbp_research_reference" / name
        if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError(f"expected unlinked regular input {name}")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != original:
            raise ValueError(f"modified auditor {name}")
        # A connection's own context commits or rolls back. Preserve that
        # context inside closing(), including for paired backup connections.
        code, count = re.subn(r"(sqlite3\.connect\(.+?\)) as ([a-z]+)",
                              r"closing(\1) as \2, \2", raw.decode())
        if count != 3 or code.count("from pathlib import Path") != 1:
            raise ValueError(f"unexpected SQLite contexts in {name}")
        staged[path] = code.replace("from pathlib import Path",
                                    "from contextlib import closing\nfrom pathlib import Path").encode()
    for path, data in staged.items():
        path.write_bytes(data)
