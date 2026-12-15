# Which paths can change in DEV62?

[Verification](README.md) · [Path inventory](inventory.tsv) · [Research history](../../docs/history/README.md) · [Release decisions](../../release/README.md)

The [DEV61 merge](https://github.com/HMarcusWH/FFBBP/tree/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433) contains 2,556 tracked files. DEV62 rewrites two entry points, [README.md](../../README.md) and [RESEARCH_STATUS.md](../../RESEARCH_STATUS.md). The [history index](../../docs/history/README.md#before-publication) retains their original versions through commit links. The other 2,554 paths keep the same spelling, Git blob and file mode.

Some names can be misleading. For instance, [CURRENT_ARCHITECTURE.md](../../docs/CURRENT_ARCHITECTURE.md) is a dated reference. Earlier records still cite that path. The current [architecture guide](../../docs/architecture.md) sits alongside it. Similarly, the [bootstrap](../../docs/BOOTSTRAP.md) retains the Git identity recorded in the [mathematical inventory](../register/BATCH12_42_INTEGRATED_TREE_INVENTORY.csv).

## Read one row

The tab-separated [inventory](inventory.tsv) is sorted by Git path. Each row describes the **merge**, including the references that existed before the new guides were written. An edit to the current documentation cannot change the historical denominator.

| Field | Meaning |
|---|---|
| `path`, `mode`, `git_blob` | Repository-relative name, Git file mode and full blob ID at the merge |
| `role` | The subsystem that owns the path. `source/` abbreviates the inherited `runtime/source/` tree. `entry` identifies the two root guides. |
| `target`, `decision` | `=` keeps the same name. `retain` keeps the bytes and mode. `rewrite` permits replacing an entry point in place. |
| `rights` | `review` means that any redistribution requires review under the [publication policy](../../governance/PUBLICATION_SCOPE.md). The [rights matrix](../../release/LICENSE_AND_REDISTRIBUTION_MATRIX.json) records the current decisions. |
| `git_refs`, `sha256_refs` | Line numbers of other text files in the inventory that contain this exact Git blob ID or SHA-256 digest. The header occupies line 1. Commas separate references. |
| `inbound_docs` | Comma-separated paths of other Markdown pages linking to this file through a relative link. Historical URLs and prose mentions have separate meanings and are excluded. |

A dash means no other matching reference was found. Identical bytes can occur at several paths. A digest match is a lead for inspection. A path can also matter through an import, aggregate tree hash, hardcoded filename or workflow. The candidate check therefore preserves every retained row, even where all three reference columns are empty.

For example, find `pyproject.toml`, then follow its `sha256_refs` entry. It leads to the [DEV61 source manifest](../dev61/source.json). That historical build metadata now lives in a [dedicated project file](../dev61/pyproject.toml). The current root builds the [corrected package](../maintenance/README.md). The [edition builder](../dev61/edition.py) independently verifies the staged runtime.

## Run the checks

Use a full Git checkout with Python 3.12. Run from the repository root. These commands need only the standard library, Git and local objects.

```bash
python -I -B verification/dev62/tools/test_inventory.py -v
python -I -B verification/dev62/tools/inventory.py
```

The [checker](tools/inventory.py) regenerates the TSV in memory, compares every byte and checks the candidate. It reads tracked files and nonignored additions, including work in progress. To compare the historical rows independently without writing to the checkout, run

```bash
python -I -B verification/dev62/tools/inventory.py --emit | diff -u verification/dev62/inventory.tsv -
```

Use `--revision` with a full commit ID to inspect a committed candidate instead of local files. For example, on a committed DEV62 checkout, run

```bash
python -I -B verification/dev62/tools/inventory.py --revision "$(git rev-parse HEAD)"
```

The publication workflow passes the pull request base or pre-push commit as `--base`. When that base already contains this inventory, subsequent changes use the maintenance scope. The historical TSV still reproduces from DEV61. The checker reads the current publication pages and checks their links and assets. Later unrelated engineering changes can proceed without preserving every old file. Omitting `--base` always selects the original DEV62 candidate rules.

## What the candidate check covers

- **Existing paths.** Reject a deletion, move, mode change or byte change to any retained file. Check both rewritten entry points.
- **New paths.** Accept publication material under `docs/`, `paper/`, `release/` and `verification/dev62/`, the root changelog, citation file, third-party notices and the publication workflow. Reject unclassified additions and redirected files.
- **Links.** Check local Markdown links and images against case-sensitive paths, including relative directory links, section headings and line ranges. Resolve pinned GitHub commit, tree and blob targets for this repository against the local Git database. Other web URLs are counted separately without a network request. The parser covers the inline links, reference definitions and ATX headings used here. It skips fenced examples.
- **Public assets.** Limit additions and rewrites to reviewed text formats. Reject binary controls, common archive, journal and weight names, private storage references and embedded payloads. These checks catch common mistakes. Human review still determines whether the material is suitable for publication.

## Historical link limits

Some older records cite objects outside the main history. The [mathematics instructions](../BATCH12_47_REPRODUCTION.md) explain how to obtain the separate analytical history, including `266e63fba4c32ea33d66b65f38299153a802cd54` and its ancestor `4bdf8649314605277ae4537bba89d7a2bfe88cb1`. Five links in the [12.36 native audit](../BATCH12_36_NATIVE_ENVIRONMENT_AUDIT.md) cite diagnostic commit `dc87542765570d12b06f14fc14021c05eab4ce1c`, which sits outside the main history. Fetching that object resolved all five targets during review. To include it in a fresh clone, run `git fetch origin dc87542765570d12b06f14fc14021c05eab4ce1c` before the check.

For unchanged historical pages only, the checker counts links to unavailable objects from those three known commits under `historical_object_unavailable`. It verifies their targets whenever the objects are present. An unavailable object in a new publication link fails the check. The [mutation tests](tools/test_inventory.py) exercise that distinction along with path, mode, casing, heading and asset failures.
