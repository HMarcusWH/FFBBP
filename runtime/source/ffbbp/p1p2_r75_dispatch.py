"""R7.5 four-profile *operator* facade with no cross-model posterior fusion.

The three frozen R7.2 profile routes remain separate and byte unchanged. The
new R7.4 continuous-field H profile uses a different source-identified journal.
All outputs are private synthetic soft posteriors, never operational claims.
"""
from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any

from ffbbp import p1p2_r72_dispatch as D72
from ffbbp import p1p2_r75_transaction as J
from ffbbp import p1p2_r74_contract as H

SCHEMA = 'FFBBP_P1P2_R75_FOUR_PROFILE_DISPATCH_V1'
PROFILE_H = H.PROFILE_ID
RELEASE = 'DENY_FULL_RELEASE'

class Refusal(ValueError): pass
class Stale(Refusal): pass


def capabilities()->dict:
    older=D72.capabilities()
    return {'schema':SCHEMA, 'profiles':older['profiles'] + [{
        'profile_id':PROFILE_H,'model_id':H.MODEL_ID,
        'math_schema':H.SCHEMA,'journal_schema':J.SCHEMA,
        'registry_identity_sha256':J.profile_identity(),
        'model_source_sha256':J.MATH_SOURCE_SHA256,
        'runtime_route':'R75_CONTINUOUS_FIELD_CORRELATED_H_FULL_MIXTURE_JOURNAL',
        'supported_operations':['initialize','status','run','inspect','correct','withdraw','return','verify'],
        'supported_physical_epochs':[0,1],
        'sensor_opportunities':list(H.OPPORTUNITIES),
        'continuous_dynamic_gaussian_field':True,
        'common_nuisance_and_correlated_sensor_residuals':True,
        'unbounded_ppp_prior':True,
        'reference_max_reported_marks':4,
        'general_PMBB_GLMB_closure':False,
        'independent_external_science':False,
        'source_class':'SYNTHETIC_ONLY',
        'programme_release':RELEASE}],
        'cross_profile_fusion':False, 'real_source_admission':False,
        'independent_trust_custody':False,'operational_authorization':False,
        'programme_release':RELEASE}


def _db_schema(path:Path)->str:
    if not path.is_file() or path.is_symlink():
        raise Refusal('R75_DATABASE_NOT_REGULAR_FILE')
    db=None
    try:
        db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        db.execute('PRAGMA query_only=ON')
        row=db.execute('SELECT schema FROM source_meta WHERE id=1').fetchone()
        if row is None or type(row[0]) is not str:
            raise Refusal('R75_DB_IDENTITY_MISSING')
        return row[0]
    except sqlite3.DatabaseError as exc:
        raise Refusal('R75_DB_INVALID_SOURCE_META') from exc
    finally:
        if db: db.close()


class Broker:
    def __init__(self,profile_id:str,native:Any):
        if profile_id not in tuple(x['profile_id'] for x in capabilities()['profiles']):
            raise Refusal('R75_UNREGISTERED_PROFILE')
        self.profile_id=profile_id
        self.native=native
        self.journal_schema=J.SCHEMA if profile_id==PROFILE_H else native.journal_schema
        self.registry_sha=J.profile_identity() if profile_id==PROFILE_H else native.registry_sha

    @classmethod
    def initialize(cls,path:str|Path,case:dict,profile_id:str):
        if type(profile_id) is not str:raise Refusal('R75_PROFILE_REQUIRED')
        if profile_id==PROFILE_H:
            native=J.Transaction.initialize(path,case)
        elif profile_id in tuple(x['profile_id'] for x in D72.capabilities()['profiles']):
            native=D72.Broker.initialize(path,case,profile_id)
        else:raise Refusal('R75_UNREGISTERED_PROFILE')
        return cls(profile_id,native)

    @classmethod
    def open(cls,path:str|Path,profile_id:str|None=None):
        p=Path(path)
        schema=_db_schema(p)
        if schema==J.SCHEMA:
            inferred=PROFILE_H
            if profile_id is not None and profile_id!=inferred:
                raise Refusal('R75_CROSS_PROFILE_DATABASE_REFUSED')
            native=J.Transaction(p)
        else:
            # D72 still enforces its R5/R6A trust and journal guards.
            try:native=D72.Broker.open(p,profile_id)
            except (D72.Refusal,ValueError,sqlite3.DatabaseError) as exc:
                raise Refusal('R75_UNKNOWN_OR_CROSS_PROFILE_DATABASE') from exc
            inferred=native.profile_id
            if inferred==PROFILE_H:raise Refusal('R75_SOURCE_IDENTITY_COLLISION')
        return cls(inferred,native)

    def close(self):self.native.close()

    def token(self)->dict:
        return {**self.native.token(),
                'r75_dispatch_schema':SCHEMA,
                'r75_profile_id':self.profile_id,
                'r75_registry_identity_sha256':self.registry_sha}

    def _unwrap(self,expected:dict)->dict:
        current=self.token()
        if type(expected) is not dict or set(expected)!=set(current):
            raise Stale('R75_FACADE_TOKEN_SCHEMA')
        if expected!=current:
            raise Stale('R75_FACADE_STALE_OR_CROSS_PROFILE')
        return {k:v for k,v in current.items() if not k.startswith('r75_')}

    def status(self)->dict:
        result=self.native.status()
        claim=result['posterior']['claim'] if self.profile_id==PROFILE_H else result['claim']
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'registry_identity_sha256':self.registry_sha,
                'native_transaction_schema':self.journal_schema,
                'native_status':result,'claim':claim,
                'source_class':'SYNTHETIC_ONLY','programme_release':RELEASE}

    def inspect(self,generation:int|None=None)->dict:
        result=self.native.inspect(generation)
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'registry_identity_sha256':self.registry_sha,
                'native_transaction_schema':self.journal_schema,
                'result':result,'source_class':'SYNTHETIC_ONLY',
                'programme_release':RELEASE}

    def run(self,expected:dict)->dict:
        result=self.native.run(self._unwrap(expected))
        if self.profile_id!=PROFILE_H:
            result=result['native_receipt']
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'native_receipt':result,'programme_release':RELEASE}

    def correct(self,expected:dict,event_id:str,family:str,epoch:int,sensor:str,
                action:str,payload:dict|None=None)->dict:
        inner=self._unwrap(expected)
        if self.profile_id==PROFILE_H:
            if (family!='H' or type(epoch) is not int or epoch not in (0,1) or
                 sensor not in ('H0','H1')):
                raise Refusal('R75_H_TWO_EPOCH_SENSOR_SCOPE_ONLY')
            self.native.correct(inner,event_id,f'E{epoch}_{sensor}',action,payload)
        else:
            self.native.correct(inner,event_id,family,epoch,sensor,action,payload)
        return self.token()

    def anchor(self)->dict:
        return {**self.native.anchor(),
                'r75_dispatch_schema':SCHEMA,'r75_profile_id':self.profile_id,
                'r75_registry_identity_sha256':self.registry_sha,
                'programme_release':RELEASE}

    def verify(self,expected_anchor:dict|None=None)->dict:
        if (type(expected_anchor) is not dict or expected_anchor.get('r75_dispatch_schema')!=SCHEMA
                or expected_anchor.get('r75_profile_id')!=self.profile_id
                or expected_anchor.get('r75_registry_identity_sha256')!=self.registry_sha):
            raise Refusal('R75_EXPECTED_ANCHOR_PROFILE_REFUSAL')
        native={k:v for k,v in expected_anchor.items() if not k.startswith('r75_')}
        result=self.native.verify(native)
        if self.profile_id!=PROFILE_H:
            result=result['independent_offline_review']
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'independent_offline_review':result,
                'programme_release':RELEASE}
