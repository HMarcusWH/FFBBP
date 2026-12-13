# Replay the 18 strict numerical cases

This runner executes the original pytest cases under an emulated Linux x86-64 CPU. It checks the NumPy AVX-512 SKX feature and both SciPy and NumPy OpenBLAS dispatches in the same process as pytest. Each group runs in a fresh guest. A full pass requires all 18 original identities with zero skips, failures or errors across a single set of three group receipts.

| Group | Frozen zero-based indices | Count |
|---|---|---:|
| a | 0–11 | 12 |
| b | 12–14 | 3 |
| c | 15–17 | 3 |

The selector order comes from the strict list in [plan.json](plan.json). Its digest and the three original test module digests are pinned in [verify.py](verify.py). Supply the approved source extraction as `SOURCE`, pointing directly to the directory containing `tests/` and the required Python modules and fixtures. Use a fresh extraction without symlinks, bytecode, caches or unrelated files. The runner records a digest of every input filename and its bytes. Validate the intended bundle against its own manifest before use.

## Run on a Linux x86-64 runner

These commands start from the parent of `ci18` on a Docker-equipped runner such as `ubuntu-latest`. Use a normal user whose UID can read the source and write the output. The Docker build context contains the runner alone. It uses Debian trixie, verifies the nine Debian payloads against [debian.sha256](debian.sha256), and verifies the eight Python wheels against [requirements.txt](requirements.txt). The installer tries the live Debian mirror and the 11 December 2026 snapshot. For the kernel it also tries the live Debian security archive and its snapshot from the same date. The build stops if no mirror supplies the recorded bytes.

```bash
set -euo pipefail
python3 -I -B runtime/ffbbp_build.py check
python3 -I -B runtime/evidence/r8/check.py
export SOURCE="$(realpath runtime/source)"
receipts="$(mktemp -d)"
python3 -I -B ci18/selftest.py
docker build --platform linux/amd64 -t ffbbp-ci18 ci18
for group in a b c; do
    mkdir "$receipts/$group"
    docker run --rm --platform linux/amd64 \
        --user "$(id -u):$(id -g)" --network none \
        --cap-drop ALL --security-opt no-new-privileges \
        -v "$SOURCE:/source:ro" -v "$receipts/$group:/out" \
        -e GROUP="$group" ffbbp-ci18
    python3 -I -B ci18/verify.py --group "$group" "$receipts/$group"
done
python3 -I -B ci18/verify.py --all "$receipts" --source "$SOURCE"
```

For GitHub Actions use one matrix job per group with `fail-fast: false`. Use the same source bundle and commit for every job. Keep each group in an empty, separate directory. Allow up to 350 minutes per job. The emulator timeout is 300 minutes. Save each receipt directory even after a failure. Download the three directories as `a/`, `b/` and `c/` under one parent and run the aggregate verifier against that parent.

The host checks use only the Python standard library. The offline self-tests compare the exact selector digests with the 18 pending rows in the [R8 snapshot](../runtime/evidence/r8/README.md) in order. They also simulate package downloads and guest receipts. They do not run the numerical tests.

For `verify.py --group` and `--all`, exit 0 means all selected tests passed. Exit 1 means the receipt contains a failure, error or skip. Exit 2 means verification could not establish a consistent result. For a missing or rejected receipt, start with the named group and check its build, boot and serial records.

## Evidence and limits

The non-root container starts one Bochs process with a read-only boot CD and no guest host shares. Only the guest runs its own init process as root. The runner clears inherited environment variables before guest assembly. It emits progress counters to CI and keeps the raw records in the output mount. These records may contain test names, tracebacks and input values. Keep them within the intended visibility of the test bundle.

After sending the XML and final marker, the guest waits for the serial driver to drain before powering off. A successful pytest status followed by truncated data is an incomplete run. Never splice the kernel line out of the payload or infer missing bytes. The original raw stream and a fresh run are both needed to diagnose and recheck that failure.

- `build.json` records source and selector digests, the exact identities, kernel, CD and readback inventory. The packer compares all archive members, their modes and device numbers to the boot image.
- `serial.log`, `console.log`, `shutdown.log`, `boot.exit` and `bochsrc` preserve the evidence used to check completion. Debian Bochs 3.0 exits with code 1 on normal ACPI soft power-off. A code of 1 alone never passes verification. The checker also requires the exact console and ACPI shutdown records, guest power-down, test status, profile and XML.
- `tests.xml` contains the unmodified decoded JUnit payload. `result.json` records outcomes and evidence hashes. The verifier regenerates both from the raw records and compares their bytes. The aggregate check rejects mixed source trees, extra or missing test identities, or inconsistent groups.

An emulator timeout, host interruption, package mismatch or incomplete receipt cannot establish a pass. These checks cover the frozen finite examples and the reported arithmetic profile. They do not establish the model of the original physical processor, performance on physical hardware, scientific validation or authority to release software.
