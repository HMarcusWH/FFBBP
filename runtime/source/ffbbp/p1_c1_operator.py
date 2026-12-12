"""P1-C1 local public-test-fixture workflow on the *existing* atomic product owner.

No general job API, unsupervised sensor ingestion, real-source rights, cancellation
or retrospective science validation is implemented here.  Replay is an internal
source-event reconstruction, NOT a no-refit external prediction.
"""
from __future__ import annotations
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import json
import math
import os
import sqlite3
import urllib.parse

from . import p1_c1_contracts as contracts
from . import p1_product_admission_v1 as product
from . import p1_product_gateway_v4 as gateway
from . import d24bd_admission as review
from . import d24bc_signed_journal as journal
from . import d24bc_source_authority as auth
from tools.verify_p1_product_admission_independent import verify as independent_product_verifier

SCHEMA = 'FFBBP_P1_C1_LOCAL_SYNTHETIC_OPERATOR_JOURNEY_V1'

class Refusal(ValueError):
    pass


def _write_new(path, value):
    """Write new private evidence; never overwrite a prior receipt."""
    path = Path(path)
    data = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True,
                      allow_nan=False).encode('utf8') + b'\n'
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, 'O_NOFOLLOW'):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return sha256(data).hexdigest()


def _policies():
    rp = review.fixture_policy()
    p = product.policy_fixture()
    return rp, review.digest(rp), p, product.policy_digest(p)


def inspect(path, *, full=True, include_coordinates=False):
    """First verify independent read-only source/joint, then expose latest local soft state."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise Refusal('C1_JOURNAL_MISSING_OR_SYMLINK')
    rp, rh, policy, ph = _policies()
    result = independent_product_verifier(path, rp, rh, policy, ph, full=full)
    if result['real_sources_admitted'] != 0 or result['full_release_allowed'] is not False:
        raise Refusal('C1_INDEPENDENT_REVIEW_WOULD_PROMOTE_CLAIM')
    uri = 'file:' + urllib.parse.quote(str(path.resolve())) + '?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        state = db.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation DESC LIMIT 1').fetchone()
        if state is None:
            raise Refusal('C1_NO_CHECKPOINT')
        generation, encoded_snapshot, snapshot_sha = state
        if sha256(encoded_snapshot.encode()).hexdigest() != snapshot_sha:
            raise Refusal('C1_CHECKPOINT_SHA_INVALID')
        if generation != result['generations']:
            raise Refusal('C1_REPLAY_GENERATION_CONFLICT')
        snap = json.loads(encoded_snapshot)
        got = db.execute('''SELECT projection_json,projection_sha,full_joint_json,full_joint_sha
                            FROM p1_d24bc_binding WHERE generation=?''', (generation,)).fetchone()
    if generation and got is None:
        raise Refusal('C1_MISSING_PROJECTION')
    if got:
        projection_json, projection_sha, full_json, full_sha = got
        if sha256(projection_json.encode()).hexdigest() != projection_sha:
            raise Refusal('C1_PROJECTION_DIGEST_INVALID')
        proj = json.loads(projection_json)
        if proj.get('generation') != generation or proj.get('model_complete') is not True:
            if proj.get('model_complete') is not False or full_json is not None:
                raise Refusal('C1_UNQUALIFIED_FULL_POSTERIOR')
        if full_json is not None:
            if sha256(full_json.encode()).hexdigest() != full_sha:
                raise Refusal('C1_POSTERIOR_DIGEST_INVALID')
            full_posterior = json.loads(full_json)
            rows = full_posterior['coordinates']
            if full_posterior['coordinate_count'] != 10000 or len(rows) != 10000:
                raise Refusal('C1_WRONG_FULL_POSTERIOR_SUPPORT')
            mass = math.fsum(float.fromhex(row['probability_binary64_hex']) for row in rows)
            if abs(mass-1) > 5e-12:
                raise Refusal('C1_POSTERIOR_NOT_NORMALIZED')
        else:
            full_posterior = None
            full_sha = None
    else:
        proj = None
        full_posterior = None
        full_sha = None
        mass = None
    out = {
        'schema': 'FFBBP_P1_C1_VERIFIED_SOFT_POSTERIOR_VIEW_V1',
        'profile_id': contracts.PROFILE,
        'status': snap['status'],
        'generation': generation,
        'active_source_revisions': snap['source_revisions'],
        'source_factor_ledger_sha256': proj.get('factor_commitment') if proj else None,
        'source_factor_count': len(proj['factor_ledger']) if proj else 0,
        'full_joint_coordinates': full_posterior['coordinate_count'] if full_posterior else 0,
        'full_joint_content_sha256': full_sha,
        'normalized_probability_mass': mass if full_posterior else None,
        'full_continuous_T_posterior_available': False,
        'real_source_admitted': False,
        'claim': contracts.RELEASE_STATE,
        'internal_event_replay': 'VERIFIED',
        'independent_referee': {
            'generations': result['generations'],
            'full_joint_coordinates_recomputed': result.get('full_joint_coordinates_recomputed'),
            'max_abs_coordinate_difference': result.get('max_abs_coordinate_difference'),
            'real_sources_admitted': result['real_sources_admitted'],
        },
    }
    if include_coordinates:
        out['posterior'] = full_posterior
    return out


def run_public_test_fixture(output, *, explicit_public_fixture=False):
    """Six synthetic updates: complete model, CC correction, C unavailable correction."""
    if explicit_public_fixture is not True:
        raise Refusal('C1_EXPLICIT_SYNTHETIC_FIXTURE_FLAG_REQUIRED')
    matrix = contracts.build_matrix()
    root = contracts.SOURCE_ROOT / 'release' / 'P1_C1_CAPABILITY_MATRIX.json'
    if not root.is_file() or root.is_symlink():
        raise Refusal('C1_MATRIX_NOT_INSTALLED')
    serialized = root.read_bytes()
    frozen = json.loads(serialized)
    contracts.verify_frozen_matrix(frozen, contracts.digest(matrix))
    if frozen != matrix:
        raise Refusal('C1_MATRIX_NOT_PINNED')
    output = Path(output)
    if output.is_symlink() or output.exists() or not output.parent.is_dir():
        raise Refusal('C1_REQUIRES_NEW_OUTPUT_DIRECTORY')
    old_mask = os.umask(0o077)
    try:
        output.mkdir(mode=0o700)
    finally:
        os.umask(old_mask)
    rp,rh,p,ph = _policies()
    dbpath = output / 'P1_C1_SYNTHETIC_SOURCE_JOURNAL.sqlite'
    owner = gateway.open_owner(contracts.PROFILE, dbpath, create=True,
              review_policy=rp,review_sha=rh,product_policy=p,product_sha=ph)
    specs = [('HG',1,{}),('C',1,{}),('O',1,{}),('CC',1,{}),
             ('CC',2,{'b_status':'SCHEDULED_MISSING','a_time':.62}),
             ('C',2,{'b_status':'UNAVAILABLE'})]
    events = []
    baseline = None
    for generation,(family,revision,options) in enumerate(specs):
        request = contracts.make_request('RUN_PUBLIC_SYNTHETIC_FIXTURE',generation,
                                         f'fixture-{generation+1}')
        contracts.validate_request(request,matrix,contracts.digest(matrix))
        event = journal.issue(family,revision,
                    signer=auth.test_signer_only() if family == 'CC' else None, **options)
        admission = product.make_receipt(event,p,ph)
        response = owner.commit(event,review.fixture_reviews(event),
                    admission_receipt=admission,expected_generation=generation)
        if response.get('generation') != generation+1 or response.get('idempotent') is not False:
            raise Refusal('C1_UNEXPECTED_COMMIT_OR_REPLAY')
        events.append({'generation':generation+1,'family':family,'source_revision':revision,
                       'source_event_sha256':admission['source_event_sha256'],
                       'admission_receipt_sha256':product.policy_digest(admission)})
        if generation==3:
            baseline=inspect(dbpath,full=True,include_coordinates=True)
            _write_new(output/'BEFORE_CORRECTION_SOFT_POSTERIOR.json',baseline)
    after=inspect(dbpath,full=True,include_coordinates=True)
    if baseline is None or baseline['full_joint_coordinates']!=10000 or after['full_joint_coordinates']!=10000:
        raise Refusal('C1_NO_TWO_COMPLETE_SOFT_POSTERIORS')
    if baseline['full_joint_content_sha256']==after['full_joint_content_sha256']:
        raise Refusal('C1_CORRECTION_DID_NOT_INVALIDATE_CURRENT_POSTERIOR')
    if after['active_source_revisions']!={'HG':1,'C':2,'O':1,'CC':2}:
        raise Refusal('C1_SUPERSEDED_FACTOR_IN_CURRENT_POSTERIOR')
    # Four source families form six native factor blocks (HG:2, C:2, O:1, CC:1);
    # corrections REPLACE affected blocks, not append extra ones.
    if after['source_factor_count']!=6:
        raise Refusal('C1_FACTOR_ANCESTRY_NOT_CONSUMED_ONCE')
    _write_new(output/'AFTER_CORRECTION_SOFT_POSTERIOR.json',after)
    full_report= {
        'schema': SCHEMA, 'disposition':'PASS_SCOPED_SYNTHETIC_OPERATOR_JOURNEY_ONLY',
        'profile_id': contracts.PROFILE,
        'capability_matrix_sha256': contracts.digest(matrix),
        'policy_sha256':ph, 'review_policy_sha256':rh,
        'events': events, 'generation': after['generation'],
        'before_revision_sha256': baseline['full_joint_content_sha256'],
        'current_revision_sha256': after['full_joint_content_sha256'],
        'source_factor_count_current': after['source_factor_count'],
        'source_family_count_current': len(after['active_source_revisions']),
        'current_active_source_revisions': after['active_source_revisions'],
        'independent_review': after['independent_referee'],
        'source_journal_sha256': sha256(dbpath.read_bytes()).hexdigest(),
        'rights_externally_verified':False, 'physical_clock_measured':False,
        'independent_key_custody':False, 'real_sources_admitted':0,
        'external_no_refit_validation':'NOT_PERFORMED',
        'scientific_claim':'NOT_QUALIFIED',
        'claim_ceiling': contracts.RELEASE_STATE,
        'complete_P1_acceptance':False,
        'full_programme_release':'DENY_FULL_RELEASE',
    }
    _write_new(output/'OPERATOR_JOURNEY_RECEIPT.json',full_report)
    return full_report
