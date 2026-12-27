"""Portable controls for the checks that precede loading native code.

Use every filename in the public manifests, with distinct inert bytes. Never
pass these fixtures to an inference, tracking or evaluation implementation.
Real native controls keep their own fixtures and their own environment.
"""
from hashlib import sha256
import json
from pathlib import Path
import zipfile

import owners

BYTE = owners.BYTE
R02 = "tests/test_r02_detector_core.py"
EVAL = "tests/test_u08_native_evaluation.py"
PIPELINE = "tests/test_u08_native_pipeline.py"
CASES = {
    BYTE: ("test_stage_checks_members_beyond_archive_digest",),
    R02: ("test_runtime_substitution_refuses", "test_extra_runtime_source_refuses"),
    EVAL: ("test_native_source_and_parent_process_boundary", "test_wrong_native_bytes_refused",
           "test_native_missing_member_refused", "test_native_timeout_validation"),
    PIPELINE: ("test_native_source_substitution_refused",),
}
MODULES = frozenset(CASES)


def portable(identity):
    module, _, name = identity.partition("::")
    return name.partition("[")[0] in CASES.get(module.replace(".", "/") + ".py", ())


def payload(name):
    return ("# manifest validation fixture " + name + "\n").encode()


def tree(folder, members, size):
    owners.require(len(members) == size, "unexpected manifest size")
    mapping = {}
    for name in sorted(members):
        path = folder / name
        owners.require(path.resolve().is_relative_to(folder.resolve()), "invalid manifest path")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload(name))
        mapping[name] = sha256(payload(name)).hexdigest()
    return mapping


def archive(folder, names, size):
    owners.require(len(names) == size, "unexpected archive size")
    path = folder / "fixture.zip"
    with zipfile.ZipFile(path, "x") as z:
        for name in sorted(names):
            z.writestr(zipfile.ZipInfo(name), payload(name))
    return sha256(path.read_bytes()).hexdigest()


def prepare_byte(stage, folder, test):
    owners.prepare_byte(stage)
    lock = json.loads((stage / "release/U08C_BYTETRACK_NATIVE_LOCK.json").read_bytes())
    names = []
    for key, group in lock["root_manifests"].items():
        for name in group:
            member = key + "/" + name
            names.append(member)
            group[name] = sha256(payload(member)).hexdigest()
    lock["runtime_archive_sha256"] = archive(folder, names, 182)
    (folder / "lock.json").write_text(json.dumps(lock))
    owners.change(test, "archive=Path(os.environ['U08C_RUNTIME_ARCHIVE']);lock=json.loads(LOCK_PATH.read_text())",
                  """folder = Path(__file__).resolve().parents[1] / 'evidence/native_validation'
    archive = folder / 'fixture.zip'
    lock = json.loads((folder / 'lock.json').read_text())
    assert stage(archive, tmp_path/'control', folder/'lock.json')['files'] == 182""")
    owners.change(test, "with pytest.raises(ValueError):stage(new,tmp_path/'out',lp)", """reason = {
        'extra': 'native runtime membership mismatch',
        'duplicate': 'native runtime membership mismatch',
        'corrupt': 'native runtime member identity mismatch',
        'unsafe': 'unsafe native runtime path',
        'symlink': 'unsafe native runtime path',
    }[case]
    with pytest.raises(ValueError,match='^' + reason + '$'):stage(new,tmp_path/'out',lp)""")


def prepare_detector(stage, folder, test):
    lock = json.loads((stage / "release/R02_DETECTOR_LOCK.json").read_bytes())
    mapping = tree(folder / "members", lock["runtime_members"], 182)
    (folder / "members.json").write_text(json.dumps(mapping))
    owners.change(test, "def test_runtime_substitution_refuses(lock,tmp_path):", """
def validator_tree(lock):
 folder = Path(__file__).resolve().parents[1] / 'evidence/native_validation'
 manifest = json.loads((folder/'members.json').read_text())
 assert set(manifest) == set(lock['runtime_members'])
 # Exercise the version gate for the dependency present on both profiles.
 local = dict(lock, runtime_members=manifest, host_versions={'numpy': lock['host_versions']['numpy']})
 assert validate_runtime(folder/'members', local)['members'] == 182
 return folder/'members', local

def test_runtime_substitution_refuses(lock,tmp_path):""")
    owners.change(test, "source=Path(os.environ['R02_NATIVE_ROOT']);root=tmp_path/'r'",
                  "source,lock=validator_tree(lock);root=tmp_path/'r'")
    owners.change(test, "root=tmp_path/'r';shutil.copytree(Path(os.environ['R02_NATIVE_ROOT']),root)",
                  "source,lock=validator_tree(lock);root=tmp_path/'r';shutil.copytree(source,root)")
    pattern = "match='MEMBERSHIP'):validate_runtime(root,lock)"
    raw = test.read_text()
    owners.require(raw.count(pattern) == 2, "unexpected detector controls")
    test.write_text(raw.replace(pattern, "match='^RUNTIME_MEMBERSHIP_OR_BYTES$'):validate_runtime(root,lock)"))


def prepare_evaluator(stage, folder, test):
    lock = json.loads((stage / "release/U08_TRACKEVAL_SOURCE_LOCK.json").read_bytes())
    names = {"TrackEval-master/" + name: name for name in lock["members"]}
    lock["archive_sha256"] = archive(folder, names, 86)
    lock["members"] = {name: sha256(payload(member)).hexdigest() for member, name in names.items()}
    (folder / "lock.json").write_text(json.dumps(lock))
    old = test.read_text()
    fixture = old[old.index("@pytest.fixture(scope='module')\ndef native_assets"):old.index("def test_native_source")]
    control = """@pytest.fixture(scope='module')
def validation_assets(tmp_path_factory):
    folder = Path(__file__).resolve().parents[1] / 'evidence/native_validation'
    archive = folder / 'fixture.zip'
    lock_path = folder / 'lock.json'
""" + fixture[fixture.index("    lock=json.loads"):]
    owners.change(test, fixture, fixture + control)
    for name, reason in zip(CASES[EVAL], ("native evaluation requires its dedicated process",
                                           "native source bytes changed: Readme[.]md",
                                           "native source membership changed", "invalid native timeout"), strict=True):
        raw = test.read_text()
        start = raw.index("def " + name + "(")
        body = raw[start:raw.index("\n\n", start)]
        owners.require(body.count("native_assets") == 2 and body.count("pytest.raises(Refusal)") == 1,
                       "unexpected evaluator control")
        updated = body.replace("native_assets", "validation_assets").replace(
            "pytest.raises(Refusal)", "pytest.raises(Refusal,match='^" + reason + "$')")
        owners.change(test, body, updated)


def prepare_pipeline(stage, folder, test):
    manifest = json.loads((stage / "release/U08_NATIVE_SOURCE_LOCKS.json").read_bytes())["stonesoup"]["manifest"]
    mapping = tree(folder / "members", manifest, 543)
    (folder / "members.json").write_text(json.dumps(mapping))
    owners.change(test, "root,m=native('stonesoup');bad=dict(m)", """folder = Path(__file__).resolve().parents[1] / 'evidence/native_validation'
    root = folder / 'members'
    m = json.loads((folder/'members.json').read_text())
    assert set(m) == set(LOCKS['stonesoup']['manifest'])
    # An absent package reaches the next check only after exact tree validation.
    with pytest.raises(Refusal, match='^native package root$'):native_root(root,'absent',m)
    bad=dict(m)""")
    owners.change(test, "with pytest.raises(Refusal):native_root(root,'stonesoup',bad)",
                  "with pytest.raises(Refusal,match='^native source tree not equal to frozen manifest$'):"
                  "native_root(root,'stonesoup',bad)")


def prepare(stage: Path, module: str):
    owners.require(not stage.resolve().is_relative_to(owners.ROOT), "use a disposable tree")
    folder = stage / "evidence/native_validation"
    folder.mkdir()
    handlers = {BYTE: prepare_byte, R02: prepare_detector, EVAL: prepare_evaluator, PIPELINE: prepare_pipeline}
    handlers[module](stage, folder, stage / module)
