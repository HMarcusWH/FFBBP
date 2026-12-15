"""DEV61 U08C transformation. The frozen implementation and tests stay readable."""
from hashlib import sha256
from pathlib import Path

ADAPTER = "ffbbp/u08c_bytetrack.py"
CONFORMANCE = "ffbbp/advance_conformance.py"
CONFORMANCE_ORIGINAL = "540df5301cbc6d7adf623ab773e27bfaeec71f3ddd01e874c3f5148778ba93aa"
TEST = "tests/test_u08c_bytetrack.py"
ORIGINAL = "336e68db129138c397d12c4e6c0cd9ade22559ddbb084233be5bff5271865bea"
TEST_ORIGINAL = "9786d01f0baf98ef796e34165085042f0f10219bd2a16d32f649ffe3489b17ff"
FROZEN = Path(__file__).resolve().parents[3] / "runtime/source"


def revised_adapter(raw: bytes) -> bytes:
    """Check all four required locations before loading heavyweight optional packages."""
    if sha256(raw).hexdigest() != ORIGINAL:
        raise ValueError("unrecognized U08C implementation")
    a = raw.index(b"def admit_bytetrack(")
    b = raw.index(b"    lock = json.loads(LOCK_PATH", a)
    c = raw.index(b"    roots = {}", b)
    d = raw.index(b"    hashes = {key: check_native_tree", c)
    # Move only the environment lookup. Permission, worker, runtime and all
    # native file checks remain mandatory before the first tracker call.
    return (raw[:a] + b"def _native_roots():\n" + raw[c:d] + b"    return roots\n\n\n"
            + raw[a:b] + b"    roots = _native_roots()\n" + raw[b:c] + raw[d:])


def revised_test(raw: bytes) -> bytes:
    """Require the precise refusal after proving every other root is supplied."""
    if sha256(raw).hexdigest() != TEST_ORIGINAL:
        raise ValueError("unrecognized U08C test")
    first = raw.index(b"    monkeypatch.delenv('U08C_LAP_ROOT'")
    last = raw.index(b"\n\ndef test_native_receipt", first)
    return raw[:first] + b"""    from ffbbp.u08c_bytetrack import _native_roots
    assert os.environ.get('U08C_NATIVE_PROCESS') == '1'
    assert set(_native_roots()) == {'bytetrack', 'lap', 'thop', 'bbox'}
    monkeypatch.delenv('U08C_LAP_ROOT')
    with pytest.raises(Refusal, match='^U08C_NATIVE_ENVIRONMENT_REQUIRED$'):
        admit_bytetrack(allow_native_research=True)
""" + raw[last:]


def apply(source: Path) -> None:
    """Install the versioned adapter in a disposable build directory only."""
    target = source / ADAPTER
    if target.is_symlink() or target.samefile(FROZEN / ADAPTER):
        raise ValueError("new U08C build copy required")
    changed = revised_adapter(target.read_bytes())
    consumer = source / CONFORMANCE
    if consumer.is_symlink() or consumer.samefile(FROZEN / CONFORMANCE):
        raise ValueError("new conformance build copy required")
    raw = consumer.read_bytes()
    if sha256(raw).hexdigest() != CONFORMANCE_ORIGINAL or raw.count(ORIGINAL.encode()) != 1:
        raise ValueError("unrecognized U08C conformance pin")
    target.write_bytes(changed)
    consumer.write_bytes(raw.replace(ORIGINAL.encode(), sha256(changed).hexdigest().encode(), 1))
