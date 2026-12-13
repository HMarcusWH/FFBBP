"""R5 private synthetic profile dispatcher over two immutable, distinct H/G/C/O laws.

No averaging of model posteriors, no dynamic plugin loading, no new observation
law, no real-source admission, no external security/administrative authority.
R1 and R4 retain their original transaction and independent reviewer schemas.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any

from ffbbp import p1p2_r1_shared_reporting as r1_model
from ffbbp import p1p2_r3_transaction as r1_tx
from ffbbp import p1p2_r4_calibration as r4_model
from ffbbp import p1p2_r4_transaction as r4_tx

SCHEMA = 'FFBBP_P1P2_R5_TWO_PROFILE_OPERATOR_V1'
CLAIM = 'PRIVATE_SOFT_ONLY_SYNTHETIC_REFERENCE'
DENIAL = 'DENY_FULL_RELEASE'

class Refusal(ValueError):
    """A refused input is not a failed Bayesian calculation."""

class Stale(Refusal):
    pass


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _json(x: Any) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


@dataclass(frozen=True)
class Profile:
    profile_id: str
    model_id: str
    model_sha256: str
    native_profile_sha256: str
    transaction_schema: str
    regime_variable: str
    shared_likelihoods: tuple[str, ...]
    source_sha256: tuple[tuple[str, str], ...]
    model: Any
    transaction: Any

    def identity_record(self) -> dict:
        return {'schema':SCHEMA, 'profile_id':self.profile_id,
                'model_id':self.model_id,'model_sha256':self.model_sha256,
                'native_profile_sha256':self.native_profile_sha256,
                'transaction_schema':self.transaction_schema,
                'regime_variable':self.regime_variable,
                'shared_likelihoods':list(self.shared_likelihoods),
                'source_sha256':dict(self.source_sha256),
                'source_admission':'SYNTHETIC_ONLY','claim':CLAIM,
                'programme_release':DENIAL}

    @property
    def identity(self) -> str:
        return _sha(_json(self.identity_record()))

    def lock(self) -> None:
        root=Path(__file__).resolve().parent.parent
        for relative, expected in self.source_sha256:
            path=root/relative
            if not path.is_file() or _sha(path.read_bytes())!=expected:
                raise Refusal('R5_BACKEND_SOURCE_LOCK_MISMATCH:'+relative)
        if (self.model.MODEL_ID!=self.model_id or
            self.model.model_digest()!=self.model_sha256 or
            self.model.profile().identity!=self.native_profile_sha256 or
            self.transaction.SCHEMA!=self.transaction_schema):
            raise Refusal('R5_NATIVE_MODEL_PROFILE_CONTRACT_CHANGED')
        self.model.source_lock()


R1_PROFILE='P1P2_R1_SHARED_REPORTING_TWO_EPOCH_FINITE_SYNTHETIC'
R4_PROFILE='P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC'

_PROFILE_TABLE = {
    R1_PROFILE: Profile(
        R1_PROFILE, 'FFBBP_P1P2_R1_SHARED_REPORTING_HGCO_TWO_EPOCH_SYNTHETIC',
        '431f9a952db6d0b8ad4d50a4f5b442db08127a0a246b555016461347e27dab1f',
        'fac7998de1b9563850a6ad0218218a92dce4f33054a26340338431836a2623ce',
        'FFBBP_P1P2_R3_SYNTHETIC_TRANSACTION_V1',
        'D_REPORTING', ('H','C'),
        (('ffbbp/p1p2_r1_shared_reporting.py','4422c4a08ffeab5f04212e5fc48200731be4ad71c390802942342e44659bb599'),
         ('ffbbp/p1p2_r3_transaction.py','bb5a5f0dd84ee2dfedf072c92028300e07156cd2967a3c77e144b59f960c31fa'),
         ('ffbbp_research_reference/p1p2_r1_independent_oracle.py','9eecd1e05dc4b8f2882bb7d6fa628adba67ad06d29b3ccd63e0e66308aebd333'),
         ('ffbbp_research_reference/p1p2_r3_offline.py','f97283c0b2719208141afa69db4d2808df1e429387fb9da214e4885bd0bae4b5')),
        r1_model,r1_tx),
    R4_PROFILE: Profile(
        R4_PROFILE, 'FFBBP_P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC',
        '99c9d3082ac1c5c8ef6b4c15720f1f8e21fe4a5309239d10b1635e514838c3a8',
        '6a6c4a0d830f09a0656f45aa96885e29fdcb55ad17c249ffd652033b165aeca3',
        'FFBBP_P1P2_R4_CALIBRATION_TRANSACTION_V1',
        'K_CALIBRATION', ('H','O'),
        (('ffbbp/p1p2_r4_calibration.py','ed9706f507ae99bfc02c74501da429cfebca18af6f636a50109f929c6032babe'),
         ('ffbbp/p1p2_r4_transaction.py','e1d43a10d664e33b6280b9e31ac304461450ff25ab2390a4a36dc4933067651a'),
         ('ffbbp_research_reference/p1p2_r4_calibration_oracle.py','5abf014ada8abd490fc267dcf7e64d7b3abdd67b8db1506483c6d8811e3a2cac'),
         ('ffbbp_research_reference/p1p2_r4_offline.py','ea865a66332b82e9d78560fcad2cd0e45de92d0e3dec42c9e431d7570ad7dbea')),
        r4_model,r4_tx),
}


def profile(profile_id: str) -> Profile:
    if type(profile_id) is not str or profile_id not in _PROFILE_TABLE:
        raise Refusal('R5_UNREGISTERED_PROFILE')
    spec=_PROFILE_TABLE[profile_id]
    spec.lock()
    return spec


def capabilities() -> dict:
    records=[]
    for key in (R1_PROFILE,R4_PROFILE):
        spec=profile(key)
        records.append({**spec.identity_record(),'registry_identity_sha256':spec.identity,
                        'supported_operations':['initialize','status','run','inspect',
                                                'correct','withdraw','return','verify'],
                        'unsupported':['REAL_DATA','DYNAMIC_MODEL_SWITCH','CROSS_PROFILE_FUSION',
                                       'OPERATIONAL_CLAIM','INDEPENDENT_CUSTODY']})
    return {'schema':SCHEMA,'profiles':records,'status':CLAIM,
            'programme_release':DENIAL}


def _probe_database(path: Path) -> tuple[str,str,str]:
    if not path.is_file() or path.is_symlink():raise Refusal('R5_DATABASE_NOT_REGULAR_FILE')
    con=None
    try:
        con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        con.execute('PRAGMA query_only=ON')
        row=con.execute('SELECT schema,model_sha,profile_sha FROM source_meta WHERE id=1').fetchone()
        if row is None or len(row)!=3:raise Refusal('R5_JOURNAL_META_MISSING')
        return tuple(row)
    except (sqlite3.Error,TypeError,ValueError) as exc:
        if isinstance(exc,Refusal):raise
        raise Refusal('R5_JOURNAL_FORMAT_REFUSED') from exc
    finally:
        if con:con.close()


def _identify_database(path: Path, expected_profile_id: str | None = None) -> Profile:
    meta=_probe_database(path)
    matched=[p for p in _PROFILE_TABLE.values() if meta==(p.transaction_schema,p.model_sha256,p.native_profile_sha256)]
    if len(matched)!=1:raise Refusal('R5_UNKNOWN_OR_FORGED_JOURNAL_MODEL')
    spec=profile(matched[0].profile_id)
    if expected_profile_id is not None and expected_profile_id!=spec.profile_id:
        raise Refusal('R5_PROFILE_JOURNAL_CROSS_USE')
    return spec


class Broker:
    """One versioned operator surface. Native Bayesian state is owned by selected backend."""
    def __init__(self, spec: Profile, transaction: Any):
        self.spec=spec
        self.tx=transaction

    @classmethod
    def initialize(cls, path: str | Path, case: dict, profile_id: str) -> 'Broker':
        spec=profile(profile_id)
        if type(case) is not dict or case.get('model_id')!=spec.model_id or case.get('model_sha256')!=spec.model_sha256:
            raise Refusal('R5_CASE_MODEL_PROFILE_MISMATCH')
        spec.model.validate(case)
        return cls(spec,spec.transaction.Transaction.initialize(path,case))

    @classmethod
    def open(cls,path: str | Path, profile_id: str | None = None) -> 'Broker':
        if profile_id is not None:profile(profile_id)
        spec=_identify_database(Path(path),profile_id)
        return cls(spec,spec.transaction.Transaction(path))

    def close(self) -> None:
        self.tx.close()

    def token(self) -> dict:
        t=self.tx.snapshot()[1]
        return {**t,'r5_dispatch_schema':SCHEMA,'r5_profile_id':self.spec.profile_id,
                'r5_registry_identity_sha256':self.spec.identity}

    def _native_token(self, expected: dict) -> dict:
        current=self.token()
        if type(expected) is not dict or set(expected)!=set(current):
            raise Stale('R5_TOKEN_SCHEMA_OR_PROFILE_MISMATCH')
        if (expected.get('r5_dispatch_schema')!=SCHEMA or
            expected.get('r5_profile_id')!=self.spec.profile_id or
            expected.get('r5_registry_identity_sha256')!=self.spec.identity):
            raise Stale('R5_WRONG_PROFILE_TOKEN')
        if expected!=current:raise Stale('R5_STALE_SOURCE_TOKEN')
        return {k:v for k,v in current.items() if not k.startswith('r5_')}

    def anchor(self) -> dict:
        a=self.tx.anchor()
        return {**a,'r5_dispatch_schema':SCHEMA,'r5_profile_id':self.spec.profile_id,
                'r5_registry_identity_sha256':self.spec.identity,'independent_custody':False}

    def status(self) -> dict:
        result=self.tx.inspect()
        return {'schema':SCHEMA,'profile_id':self.spec.profile_id,
                'registry_identity_sha256':self.spec.identity,'native_transaction_schema':self.spec.transaction_schema,
                'source':self.token(),'result':result,
                'source_class':'SYNTHETIC_ONLY','claim':result['claim'],'programme_release':DENIAL}

    def inspect(self, generation: int | None = None) -> dict:
        result=self.tx.inspect(generation)
        return {'schema':SCHEMA,'profile_id':self.spec.profile_id,
                'registry_identity_sha256':self.spec.identity,'native_transaction_schema':self.spec.transaction_schema,
                'result':result,'programme_release':DENIAL,
                'source_class':'SYNTHETIC_ONLY'}

    def run(self, expected_token: dict) -> dict:
        tok=self._native_token(expected_token)
        result=self.tx.run(tok)
        return {'schema':SCHEMA,'profile_id':self.spec.profile_id,
                'native_receipt':result,'programme_release':DENIAL}

    def correct(self, expected_token: dict, event_id: str, family: str, epoch: int,
                sensor: str, action: str, payload: dict | None = None) -> dict:
        tok=self._native_token(expected_token)
        if action not in ('CORRECT','WITHDRAW','RETURN'):
            raise Refusal('R5_INVALID_ACTION')
        self.tx.correct(event_id,family,epoch,sensor,action,payload,tok)
        return self.token()

    def verify(self, expected_anchor: dict) -> dict:
        # Dispatch into a separately organized read-only reference router.
        from ffbbp_research_reference.p1p2_r5_offline_router import verify_database
        return verify_database(self.tx.path,expected_anchor,self.spec.profile_id)
