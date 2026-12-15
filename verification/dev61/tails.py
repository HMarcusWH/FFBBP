"""Build the DEV61 numerical edition in a checked, disposable source copy.

The historical source and its expectations remain independent inputs. Rebind
only active code dependencies. The source ledger in FULL_BACKLOG_CANONICAL
describes the archived edition and must never be regenerated for this build.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = HERE.parent / "evidence/DEV59_SOURCE.json"
MAP_SHA = "a9169892186d49c8b33961d545a91a01411db3f0ffc982aacf96d97403cad5c6"
GUARD = "ffbbp/dev60_hgco.py"
GUARD_SHA = "36d9a9b5a0a1ceb78c74c6b4ea1527619dd1cf0b74e1579b83f030305c9f804f"
COUNT = "ffbbp/dev61_count.py"
N29 = "ffbbp/n29_variable_hgco.py"
N30 = "ffbbp/n30_durable_replay.py"
REF = "ffbbp_research_reference/"
ORACLE = REF + "n29_independent_variable_oracle.py"
R1 = "ffbbp/p1p2_r1_shared_reporting.py"
R4 = "ffbbp/p1p2_r4_calibration.py"
R5 = "ffbbp/p1p2_r5_dispatch.py"
R1_REF = REF + "p1p2_r1_independent_oracle.py"
R4_REF = REF + "p1p2_r4_calibration_oracle.py"
R3_AUDIT = REF + "p1p2_r3_offline.py"
R4_AUDIT = REF + "p1p2_r4_offline.py"
R5_AUDIT = REF + "p1p2_r5_offline_router.py"


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _canonical_sha(data):
    return _sha(json.dumps(json.loads(data), sort_keys=True, separators=(",", ":")).encode())


def _replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError("ambiguous or missing DEV61 source binding: " + old[:80])
    return text.replace(old, new)


# The oracle deliberately uses a different identity and arithmetic from the
# runtime. Use enough decimal digits to resolve the complement near zero.
_ORACLE_TAIL = '''@lru_cache(maxsize=256)
def _tail(lam):
    if not math.isfinite(lam) or lam <= 0:
        raise ValueError("invalid oracle count rate")
    r = Decimal.from_float(lam)
    precision = 60 + 2 * max(0, -r.adjusted())
    with localcontext(Context(prec=precision)):
        p = float(1 - (1 + r) * (-r).exp())
    if not sys.float_info.min <= p < 1:
        raise ValueError("unresolved oracle count tail")
    return p'''


def _joint(text, weight, *, oracle=False):
    """The W3 prior, transitions and every enumerated origin have positive mass."""
    error = "ValueError" if oracle else "Refusal"
    text = _replace(text, "import math\n", "import math\nimport sys\n")
    # Reject lost atoms before a shared underflow can pass a posterior check.
    marker = f"if {weight}>0:"
    offset = text.index(marker)
    indent = text[text.rindex("\n", 0, offset) + 1:offset]
    return _replace(text, marker,
                    f"if not sys.float_info.min <= {weight} < math.inf:\n"
                    f'{indent}    raise {error}("lost or subnormal joint path mass")\n{indent}')


def _numerics(edit, count_sha):
    producer = edit(N29)
    start = producer.index("def _p2plus(lam):")
    end = producer.index("\ndef H_parts", start)
    producer = _replace(producer, producer[start:end], '''def _p2plus(lam):
    try:
        return dev61_count.poisson_two_or_more(lam)
    except ValueError as exc:
        raise Refusal(str(exc)) from exc

''')
    producer = _replace(producer, "def source_lock():",
                        f'''from ffbbp import dev61_count


def source_lock():
    if hashlib.sha256(Path(dev61_count.__file__).read_bytes()).hexdigest() != "{count_sha}":
        raise Refusal("count kernel source mismatch")''')
    producer = _replace(producer, "        if not p:continue\n", "")
    producer = _replace(producer, "    return report,joint", '''    report["implementation_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return report,joint''')
    edit(N29, _joint(producer, "q"))

    oracle = _replace(edit(ORACLE), "import math\n",
                      "import math\nimport hashlib\nfrom pathlib import Path\n"
                      "from decimal import Context, Decimal, localcontext\nfrom functools import lru_cache\n")
    oracle = _replace(oracle, "def _tail(lam):\n    return max(0.,-math.expm1(-lam)-lam*math.exp(-lam))",
                      _ORACLE_TAIL)
    oracle = _replace(oracle, "    evidence,ref,operator=exhaustive(case)", '''    if not __debug__:
        raise ValueError("oracle verification requires assertions enabled")
    evidence,ref,operator=exhaustive(case)
    if not math.isclose(evidence, report["evidence_density"], rel_tol=1e-12, abs_tol=0.):
        raise ValueError("N29 relative evidence mismatch")''')
    oracle = _replace(oracle, "'independent_evidence':evidence,",
                      "'independent_evidence':evidence,\n       'oracle_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),")
    edit(ORACLE, _joint(oracle, "m", oracle=True))

    journal = _replace(edit(N30), "    if schema!=SCHEMA or type(gen)!=int or gen<0 or source_sha!=N29_MODULE_SHA or model_sha!=n29.model_digest():",
                       '''    if source_sha!=N29_MODULE_SHA:
        raise JournalCorrupt("different N29 executable, replay with the matching historical edition")
    if schema!=SCHEMA or type(gen)!=int or gen<0 or model_sha!=n29.model_digest():''')
    # A bad database can fail during the very first setup PRAGMAs.
    journal = _replace(journal, '''        self.db.execute('PRAGMA busy_timeout=20000')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        lock_source()
        self.snapshot()''', '''        try:
            self.db.execute('PRAGMA busy_timeout=20000')
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('PRAGMA journal_mode=WAL')
            self.snapshot()
        except BaseException:
            self.db.close()
            raise''')
    # A repeat commit is idempotent only when the complete stored record
    # agrees with the fresh reconstruction under the same write transaction.
    journal = _replace(journal, '''            present=self.db.execute('SELECT receipt_sha FROM verified_receipts WHERE generation=?',(tok['generation'],)).fetchone()
            if present:
                if present[0]!=receipt_sha:raise JournalCorrupt('receipt generation conflicts')''',
                       '''            present = self.db.execute(
                'SELECT head,case_sha,report_json,oracle_json,joint_sha,receipt_sha '
                'FROM verified_receipts WHERE generation=?', (tok['generation'],)).fetchone()
            if present is not None:
                if present != (tok['head'], tok['case_sha256'], report_json, oracle_json,
                               prepared['joint_sha'], receipt_sha):
                    raise JournalCorrupt('receipt generation conflicts')''')
    journal = _replace(journal, "        report,joint=n29.run(case)", '''        try:
            report,joint=n29.run(case)
        except n29.Refusal as exc:
            raise Refusal(str(exc)) from exc''')
    journal = _replace(journal, "        review=independent.review(case,report,joint)", '''        try:
            review=independent.review(case,report,joint)
        except (ValueError, AssertionError) as exc:
            raise Refusal("independent N29 verification failed") from exc''')
    journal = _replace(journal, "    initial=digest_bytes(", '''    for report, oracle in con.execute("SELECT report_json, oracle_json FROM verified_receipts"):
        try:
            if (json.loads(report)["implementation_sha256"] != N29_MODULE_SHA
                    or json.loads(oracle)["oracle_sha256"] != N29_ORACLE_SHA):
                raise JournalCorrupt("receipt source mismatch")
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise JournalCorrupt("unversioned or malformed receipt") from exc
    initial=digest_bytes(''')
    edit(N30, journal)

    offline = REF + "n30_independent_offline.py"
    replay = _replace(edit(offline), "import copy,hashlib", "from contextlib import closing\nimport copy,hashlib")
    replay = _replace(replay, "with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True,timeout=10) as db:",
                      'with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=10)) as db:')
    replay = _replace(replay, "        assert h(bline.encode())==bsha",
                      '''        if not __debug__ or ssha != h(Path(n29.__file__).read_bytes()):
            raise ValueError("N30 verification requires the matching N29 source and assertions")
        oracle_sha=h(Path(independent.__file__).read_bytes())
        assert h(bline.encode())==bsha''')
    edit(offline, _replace(replay, "            assert rgen in head_history", '''            if (json.loads(report_json).get("implementation_sha256") != ssha
                    or json.loads(oracle_json).get("oracle_sha256") != oracle_sha):
                raise ValueError("N30 receipt requires matching producer and oracle")
            assert rgen in head_history'''))

    guard = edit(GUARD)
    guard = _replace(guard, "The owner and oracle subtract near-equal terms for censored counts.",
                     "Cross-check the production kernel with a forward series.")
    guard = _replace(guard, "                    actual = law.C_factor(state, op)", '''                    try:
                        actual = law.C_factor(state, op)
                    except law.Refusal as exc:
                        raise Refusal("unresolved censored count tail") from exc''')
    guard = _replace(guard, "def _prepare(journal, token):",
                     "def _prepare(journal, token, *, include_laws=False):")
    guard = _replace(guard, "    _check_count_tails(case)", '''    return _prepare_case(journal, case, current, include_laws=include_laws)


def _prepare_case(journal, case, current, *, include_laws=False):
    _check_count_tails(case)''')
    guard = _replace(guard, 'raise Refusal("N29 did not resolve this posterior")',
                     'raise Refusal(str(exc))')
    guard = _replace(guard, "_, reference, _ = oracle.exhaustive(case)",
                     "_, reference, operators = oracle.exhaustive(case)")
    guard = _replace(guard, "except AssertionError as exc:", "except (AssertionError, ValueError) as exc:")
    edit(GUARD, _replace(guard, "    return prepared, projection", '''    if include_laws:
        return prepared, projection, joint, reference, operators
    return prepared, projection'''))


def _siblings(edit):
    # R1 and R4 call the identical N29 factor and must guard their own
    # regime-expanded path products. Their separate oracles share only the
    # independent decimal implementation of the Poisson tail.
    edit(R1, _joint(edit(R1), "v"))
    edit(R4, _joint(edit(R4), "v"))
    r1 = _replace(edit(R1_REF), "return 1.-math.exp(-lam)*(1.+lam)", "return op_ref._tail(lam)")
    r1 = _replace(r1, "                if not w:continue\n", "")
    edit(R1_REF, _joint(r1, "v", oracle=True))
    r4 = _replace(edit(R4_REF), "return max(0.,-math.expm1(-x)-x*math.exp(-x))", "return scalar._tail(x)")
    edit(R4_REF, _joint(r4, "p", oracle=True))


def apply(source: Path):
    """Update an unmodified staging copy. Validate every input before writing."""
    source = Path(source).resolve()
    if source == (HERE.parents[1] / "runtime/source").resolve():
        raise ValueError("use a disposable copy")
    raw = MAP.read_bytes()
    if _sha(raw) != MAP_SHA:
        raise ValueError("invalid DEV59 source map")
    count_sha = _sha((HERE / "runtime" / COUNT).read_bytes())
    original = json.loads(raw) | {GUARD: GUARD_SHA, COUNT: count_sha}
    old, staged = {}, {}

    def edit(path, body=None):
        target = source / path
        if path not in old:
            if target.resolve() != target or not target.is_file() or target.stat().st_nlink != 1:
                raise ValueError("expected unlinked regular input " + path)
            old[path] = target.read_bytes()
            if _sha(old[path]) != original[path]:
                raise ValueError("modified stage input " + path)
        if body is not None:
            staged[path] = body.encode()
        return staged.get(path, old[path]).decode()

    def bind(target, *dependencies, canonical=()):
        code = edit(target)
        for path in dependencies:
            code = _replace(code, original[path], _sha(staged[path]))
        for path in canonical:
            code = _replace(code, _canonical_sha(old[path]), _canonical_sha(staged[path]))
        edit(target, code)

    edit(COUNT)
    _numerics(edit, count_sha)
    bind(N30, N29, ORACLE)
    _siblings(edit)
    bind(R1, N29)
    bind(R4, R1)
    _profiles(edit, bind)

    # Reissue the N29 card's dependent digests in topological order. Only
    # hash literals are changed in the discovery and policy files.
    registry = "release/P1_REFERENCE_PROFILE_REGISTRY.json"
    bridge = "ffbbp/p1_n29_contract_bridge.py"
    c1 = "release/P1_C1_CAPABILITY_MATRIX.json"
    c2 = "release/P1_C2_PORTFOLIO_CONTRACT.json"
    r91 = "release/P1_C1_CAPABILITY_MATRIX_R91_V2.json"
    r92 = "release/P1_R92_AUTHENTICATED_SYNTHETIC_SERVICE_POLICY_V1.json"
    r93 = "release/P1_R93_EXTERNAL_CUSTODY_WITNESS_POLICY_V1.json"
    bind(registry, N29)
    bind(bridge, registry)
    bind(c1, bridge)
    bind("ffbbp/p1_c2_contracts.py", canonical=(c1,))
    bind(c2, c1, canonical=(c1,))
    bind("schemas/p1_c2_portfolio_v1.schema.json", canonical=(c1,))
    bind("release/P1_C2_MIGRATION_REGISTRY.json", canonical=(c1, c2))
    for item in ("ACCEPTANCE_PROTOCOL", "PRODUCT_INTERFACE"):
        bind(f"release/P1_C2_{item}.json", canonical=(c2,))
    bind(r91, c1)
    bind(r92, r91)
    bind("ffbbp/r92_synthetic_service_v1.py", r92)
    bind(r93, r92)
    bind("ffbbp/r93_external_custody_v1.py", r93)
    for path, data in staged.items():
        (source / path).write_bytes(data)


def _profiles(edit, bind):
    # These are reviewed constants, checked in tests against R1/R4 model
    # contracts and routing records. Neither auditor trusts a live producer.
    def update(paths, before, after):
        for path in paths:
            edit(path, _replace(edit(path), before, after))

    # The four synthetic inputs contain their own model and case hashes.
    # Preserve the observations byte for byte. Case hashes are the P1
    # canonical digest of each corresponding make_case(...) result.
    cases = tuple(f"research_cases/{prefix}CASE_{name}.json"
                  for prefix in ("", "R4_") for name in ("A", "B"))
    for path, digest in zip(cases, (
            "1b300b551205909b1ecc303fa83eb229f295ad3ab709d0a4257cd2745d786b39",
            "a67c81bf205ad4eb39dec82743b9d20ea47e69301bd56766cea9b3f089b3b969",
            "af785f45b45b97b8d87f632ae021684fb3b0a2e5bb77c8d2024bb052404f3f73",
            "57dd932c91dcfe2ac42f1ffea899bc5a639073e27a77c5710a5de9707d401256"), strict=True):
        update((path,), json.loads(edit(path))["case_sha256"], digest)

    update((R1_REF, R3_AUDIT, R5, R5_AUDIT, *cases[:2]),
           "431f9a952db6d0b8ad4d50a4f5b442db08127a0a246b555016461347e27dab1f",
           "2a11bd8e3476a9ee4f34f266c0878927c79c0bbb0b8ad58ba29b83ed09c3d7e1")
    update((R3_AUDIT, R5, R5_AUDIT),
           "fac7998de1b9563850a6ad0218218a92dce4f33054a26340338431836a2623ce",
           "d50947b86e6c488f11e9118c77c8820c90abe53626ab9633386e1dbfb3e34b39")
    update((R4_REF, R4_AUDIT, R5, R5_AUDIT, *cases[2:]),
           "99c9d3082ac1c5c8ef6b4c15720f1f8e21fe4a5309239d10b1635e514838c3a8",
           "07465ae6f5b26b4ae9d9efdfe9cba337e3954bfde62c08e2e3348681831ef158")
    update((R4_AUDIT, R5, R5_AUDIT),
           "6a6c4a0d830f09a0656f45aa96885e29fdcb55ad17c249ffd652033b165aeca3",
           "76bb6f655c6554887894903afc74cf02e4ae7bb30231c7bc9c9d1257be7c01a2")
    bind(R5, R1, R4, R1_REF, R4_REF, R3_AUDIT, R4_AUDIT)
    update((R5_AUDIT,),
           "d3b59e660a9d9497121bd5daa2286922a950ed6ba9bf9ff2b2cab8444b01b4e9",
           "497013a2ded59e1e97e8138d2311c528774b8d4637789cb60a9f0ca3d88bb542")
    update((R5_AUDIT,),
           "4a638fd6b47c50330289e85e3b7d5e0d6842d040d1dafd2e35814e6f8b4c6029",
           "c5156cbd37064a47586241cd0045fc99d80b19a150c734303bd0ae08bb900758")
