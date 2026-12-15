"""Small positive and mutation checks for the publication inventory."""
import csv
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory as inv


class Inventory(unittest.TestCase):
    def test_inventory_identity_and_references(self):
        with (inv.ROOT / inv.REGISTER).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual(len(rows), 2556)
        by_name = {r["path"]: r for r in rows}
        self.assertEqual({name: (r["mode"], r["git_blob"]) for name, r in by_name.items()},
                         inv.tree(inv.BASE))
        self.assertEqual({r["path"] for r in rows if r["decision"] == "rewrite"}, inv.REWRITE)
        self.assertTrue(all(r["role"] and r["target"] == "=" and r["rights"] == "review" for r in rows))
        self.assertIn("README.md", by_name["docs/CURRENT_ARCHITECTURE.md"]["inbound_docs"].split(","))
        for name, field, referrer in [
                ("pyproject.toml", "sha256_refs", "verification/dev61/source.json"),
                ("docs/BOOTSTRAP.md", "git_refs", "verification/register/BATCH12_42_INTEGRATED_TREE_INVENTORY.csv"),
                ("runtime/source/ffbbp/cli.py", "sha256_refs", "runtime/PUBLIC_MANIFEST.json")]:
            refs = {rows[int(n) - 2]["path"] for n in by_name[name][field].split(",")}
            self.assertIn(referrer, refs)

    def test_change_boundary(self):
        a = ("100644", "a" * 40)
        b = ("100644", "b" * 40)
        original = {"README.md": a, "runtime/a.py": a}
        candidate = {**original, "docs/guide.md": b, "README.md": b}
        self.assertEqual(inv.changes(original, candidate, False), {"README.md", "docs/guide.md"})
        removed = dict(candidate)
        del removed["runtime/a.py"]
        for mutation in [removed, {**candidate, "runtime/a.py": b},
                         {**candidate, "runtime/a.py": ("100755", a[1])},
                         {**candidate, "runtime/extra.py": b},
                         {**candidate, "docs/redirect.md": ("120000", a[1])}]:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                inv.changes(original, mutation, False)
        later = {**candidate, "runtime/a.py": b, "other/features.py": b}
        self.assertEqual(inv.changes(original, later, True), {"README.md", "docs/guide.md"})

    def test_reviewed_paper_only(self):
        pdf = (inv.ROOT / inv.PAPER).read_bytes()
        inv.reviewed_pdf(inv.PAPER, pdf)
        changed = pdf[:20] + bytes([pdf[20] ^ 1]) + pdf[21:]
        for path, data in [(inv.PAPER, changed), (inv.PAPER, pdf[:-24]),
                           ("paper/second.pdf", pdf), ("paper/overleaf.zip", pdf),
                           ("docs/FFBBP_2_0_MASTER_PAPER.pdf", pdf)]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                inv.reviewed_pdf(path, data)
        with self.assertRaises(ValueError):
            inv.public_text(inv.PAPER, pdf)

    def test_revised_paper_has_its_own_identity(self):
        pdf = (inv.ROOT / inv.CURRENT_PAPER).read_bytes()
        inv.reviewed_pdf(inv.CURRENT_PAPER, pdf)
        for path, data in [(inv.PAPER, pdf), (inv.CURRENT_PAPER, pdf[:17] + b"!" + pdf[18:]),
                           (inv.CURRENT_PAPER, (inv.ROOT / inv.PAPER).read_bytes())]:
            with self.assertRaises(ValueError):
                inv.reviewed_pdf(path, data)
        with self.assertRaises(ValueError):
            inv.public_text("paper/unknown.tex", b"unreviewed")

    def test_asset_boundary(self):
        self.assertEqual(inv.public_text("release/example.json", b"{}"), "{}")
        for path in ["paper/article.pdf", "paper/review.zip", "docs/sample.sqlite",
                     "docs/.settings.json", "release/weights.json", "release/run-journal.csv",
                     "docs/source.tar.txt", "verification/dev62/results/old.bin"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                inv.public_text(path, b"example")
        for data in [b"\x00", b"\xff", b"data:text/plain;" + b"base64,eA==", b"A" * 900,
                     b"file:" + b"///example.txt", b"https://drive." + b"google.com/file/example"]:
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                inv.public_text("docs/example.md", data)

    def test_markdown_and_case(self):
        sample = """# Intro
## A *new* check!
## A *new* check!
<!-- [unused](skip.md) -->
[go](guide.md#a-new-check)
![image](plot.png)
[ref]: ../README.md
```sh
[not a link](bad.md)
```
"""
        self.assertEqual(list(inv.links(sample)), ["guide.md#a-new-check", "plot.png", "../README.md"])
        self.assertEqual(inv.headings(sample), {"intro", "a-new-check", "a-new-check-1"})
        docs = {"docs/guide.md": sample, "README.md": "# Overview"}
        for url in ["guide.md#a-new-check-1", "#intro", "../README.md#overview"]:
            self.assertEqual(inv.check_link("docs/guide.md", url, docs, docs.__getitem__), "local")
        for url in ["Guide.md", "#Intro", "#missing", "../readme.md", "../../README.md", "/README.md"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                inv.check_link("docs/guide.md", url, docs, docs.__getitem__)

    def test_pinned_link_kinds(self):
        prefix = "https://github.com/HMarcusWH/FFBBP/"
        doc = f"blob/{inv.BASE}/verification/DEV61_ENGINEERING.md"
        for path in [doc + "#reproduce-the-build", f"tree/{inv.BASE}/verification", f"commit/{inv.BASE}"]:
            self.assertEqual(inv.check_link("README.md", prefix + path, {}, None), "pinned")
        for path in [doc + "#missing", doc.lower(), doc.replace("blob", "tree"),
                     "blob/main/README.md", f"blob/{inv.BASE}/missing", "commit/" + "0" * 40]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                inv.check_link("README.md", prefix + path, {}, None)

    def test_unavailable_historical_object_does_not_authorize_new_link(self):
        url = "https://github.com/HMarcusWH/FFBBP/commit/" + sorted(inv.DETACHED)[0]
        with patch.object(inv, "object_kind", return_value=None):
            self.assertEqual(inv.check_link("archive.md", url, {}, None, archived=True),
                             "historical_object_unavailable")
            with self.assertRaises(ValueError):
                inv.check_link("README.md", url, {}, None)


if __name__ == "__main__":
    unittest.main()
