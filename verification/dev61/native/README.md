# DEV61 native verification

The public test exercises the staged ByteTrack admission code without importing Torch. It checks all four root variables, the exact missing-root refusal, earlier permission and process checks, and file identity. When `FFBBP_DEV61_SOURCE` points to a materialized DEV61 source tree, the test also verifies the adapter's bytes and imports that copy.

```bash
python -I -B verification/dev61/native/test_native.py -v
```

The two Gaussian-process cases belong to the separate [CPU backend job](../../../.github/workflows/engineering.yml). That job uses Python 3.12 and the hashed [DEV54 wheel profile](../../../runtime/requirements-native-dev54.txt). Keep this environment separate from the Python 3.13 historical adapters.

## Private asset checks

Use a private working directory outside the checkout. Supply the original U08B graph evidence, R01 integration evidence, and R02 pinned detector inputs. The last archive consists of the two pinned input parts concatenated in order. The R02 integration report is a different file. The runner checks each original SHA-256 before extraction and constructs both fixture sets in a disposable directory. No download is performed.

The old cache digest incorporates four absolute paths in the generated tracker metadata. DEV61 validates the exact metadata bytes against the fresh staging path and hashes all remaining files separately. The ordinary and compatibility payloads contain 1,036 and 1,037 files. The compatibility changes must match [the recorded derivation](../../DEV57_NATIVE.md). The runtime source and the strengthened test copy have separate hashes.

Set `U08B`, `R01` and `R02` to the archive paths and `PRIVATE` to an external private directory. Use Python with the replay dependencies, Pillow and pytest. The runner checks eight original archive controls plus one precise missing-LAP refusal. It also checks the compatible fixture payload. This mode reports `native_execution=false` even on a fully configured host.

```bash
runner=verification/dev61/native/replay.py
python -I -B "$runner" --assets-only --u08b "$U08B" --r01 "$R01" --r02 "$R02" \
    --out "$PRIVATE/asset-observations"
```

## Full research profile

Use Linux x86-64 and CPython 3.13.5. The 43 versions come from the [DEV57 receipt](../../evidence/DEV57_NATIVE.json). The two requirement files pin the exact wheel hashes for this platform. Use a management interpreter with pip and packaging. Keep pip and extra packages out of the worker.

To prepare a fresh wheel directory, run the following commands on a Linux x86-64 machine. Skip the download step if the same files are already available offline. The installation checks their hashes in either case.

```bash
set -eu
native=verification/dev61/native
WHEELS="$PRIVATE/wheels"
mkdir -p "$WHEELS"
python -m pip download --only-binary=:all: --no-deps --python-version 3.13 --require-hashes \
    --index-url https://pypi.org/simple --dest "$WHEELS" -r "$native/requirements-pypi.txt"
python -m pip download --only-binary=:all: --no-deps --python-version 3.13 --require-hashes \
    --index-url https://download.pytorch.org/whl/cpu --dest "$WHEELS" -r "$native/requirements-torch.txt"
```

Install without network access, verify the host and execute both campaigns.

```bash
set -eu
native=verification/dev61/native
runner="$native/replay.py"
python3.13 -m venv --without-pip "$PRIVATE/worker"
worker="$PRIVATE/worker/bin/python"
python -m pip --python "$worker" install --no-index --only-binary=:all: --no-deps --require-hashes \
    --find-links "$WHEELS" -r "$native/requirements-pypi.txt" -r "$native/requirements-torch.txt"
python -m pip --python "$worker" check
"$worker" -I -B "$runner" --check-host
"$worker" -I -B "$runner" --profile FFBBP_DEV61_NATIVE_RESEARCH_V1 \
    --u08b "$U08B" --r01 "$R01" --r02 "$R02" --out "$PRIVATE/native-observations"
```

Each invocation requires a new output directory. A complete run requires the exact 272 test identities and a successful outcome for each in both campaigns. The runner compares tracker sequences, detector tensors and predictions against the pinned observations and enforces the compatibility refusals. Only the dedicated worker may load the native tracker. Keep the inputs and raw outputs private. The results carry no additional historical credit, production admission or independent qualification.
