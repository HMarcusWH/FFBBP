"""R7.2 three-profile facade, preserving old R5/R6A native contracts verbatim.

The new Gaussian H family owns its separate posterior/journal schema. Existing
R1/R4 continue through the original R6A-guarded R5 engines. No probability-law
mixing, model averaging, arbitrary plugin loading, or release promotion.
"""
from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any

from ffbbp import p1p2_r5_dispatch as R5
from ffbbp import p1p2_r6a_continuity as R6A
from ffbbp import p1p2_r71_contract as H
from ffbbp import p1p2_r72_transaction as J

SCHEMA='FFBBP_P1P2_R72_THREE_PROFILE_DISPATCH_V1'
PROFILE_H=H.PROFILE_ID
RELEASE='DENY_FULL_RELEASE'

class Refusal(ValueError):pass
class Stale(Refusal):pass


def capabilities():
    old=R5.capabilities()
    return {'schema':SCHEMA,'profiles':[
         {**x,'runtime_route':'R6A_GUARDED_UNMODIFIED_R5_BACKEND',
          'source_class':'SYNTHETIC_ONLY','programme_release':RELEASE}
          for x in old['profiles']
        ]+[
         {'profile_id':PROFILE_H,'model_id':H.MODEL_ID,
          'math_schema':H.SCHEMA,'journal_schema':J.SCHEMA,
          'registry_identity_sha256':J.profile_identity(),
          'model_source_sha256':J.MATH_SOURCE_SHA256,
          'runtime_route':'R72_GAUSSIAN_FULL_MIXTURE_JOURNAL',
          'supported_operations':['initialize','status','run','inspect','correct','withdraw','return','verify'],
          'supported_physical_epochs':[0,1], 'sensor_opportunities':list(H.OPPORTUNITIES),
          'correlated_shared_nuisance':True,'general_continuous_GP':False,
          'independent_external_science':False,'source_class':'SYNTHETIC_ONLY',
          'programme_release':RELEASE}],
        'cross_profile_fusion':False,'real_source_admission':False,
        'independent_trust_custody':False,'operational_authorization':False,
        'programme_release':RELEASE}


def _database_type(path:Path):
    if not path.is_file() or path.is_symlink():raise Refusal('R72_DB_NOT_REGULAR_FILE')
    db=None
    try:
        db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        db.execute('PRAGMA query_only=ON')
        row=db.execute('SELECT schema FROM source_meta WHERE id=1').fetchone()
        if row is None or type(row[0]) is not str:raise Refusal('R72_DB_SOURCE_META_NOT_FOUND')
        if row[0]==J.SCHEMA:return PROFILE_H
        if row[0] in (R5._PROFILE_TABLE[R5.R1_PROFILE].transaction_schema,
                      R5._PROFILE_TABLE[R5.R4_PROFILE].transaction_schema):
            # Do not accept a non-R6A guarded legacy DB through this facade.
            spec=R5._identify_database(path)
            return spec.profile_id
        raise Refusal('R72_UNKNOWN_OR_FORGED_DB_MODEL')
    except sqlite3.DatabaseError as exc:
        raise Refusal('R72_INVALID_DB_SOURCE_META') from exc
    finally:
        if db:db.close()


class Broker:
    def __init__(self,profile_id:str,native:Any):
        if profile_id not in (R5.R1_PROFILE,R5.R4_PROFILE,PROFILE_H):
            raise Refusal('R72_UNREGISTERED_PROFILE')
        self.profile_id=profile_id;self.native=native
        self.journal_schema=J.SCHEMA if profile_id==PROFILE_H else native.spec.transaction_schema
        self.registry_sha=J.profile_identity() if profile_id==PROFILE_H else native.spec.identity

    @classmethod
    def initialize(cls,path:str|Path,case:dict,profile_id:str):
        if type(profile_id) is not str:raise Refusal('R72_PROFILE_REQUIRED')
        if profile_id==PROFILE_H:
            J.math_lock()
            native=J.Transaction.initialize(path,case)
        elif profile_id in (R5.R1_PROFILE,R5.R4_PROFILE):
            native=R6A.Broker.initialize(path,case,profile_id)
        else:raise Refusal('R72_UNREGISTERED_PROFILE')
        return cls(profile_id,native)

    @classmethod
    def open(cls,path:str|Path,profile_id:str|None=None):
        p=Path(path)
        inferred=_database_type(p)
        if profile_id is not None and profile_id!=inferred:
            raise Refusal('R72_CROSS_PROFILE_DATABASE_REFUSED')
        if inferred==PROFILE_H:
            native=J.Transaction(p)
        else:
            native=R6A.Broker.open(p,inferred)
        return cls(inferred,native)

    def close(self):self.native.close()

    def _native_token(self):return self.native.token()

    def token(self)->dict:
        return {**self._native_token(),'r72_dispatch_schema':SCHEMA,
                'r72_profile_id':self.profile_id,
                'r72_registry_identity_sha256':self.registry_sha}

    def _unwrap(self,expected:dict)->dict:
        current=self.token()
        if type(expected) is not dict or set(expected)!=set(current):
            raise Stale('R72_FACADE_TOKEN_SCHEMA')
        if expected!=current:
            raise Stale('R72_FACADE_STALE_OR_CROSS_PROFILE')
        return {k:v for k,v in current.items() if not k.startswith('r72_')}

    def status(self)->dict:
        result=self.native.status()
        if self.profile_id==PROFILE_H:
            claim=result['posterior']['claim']
        else:
            claim=result.get('result',{}).get('claim','ABSTAIN')
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'registry_identity_sha256':self.registry_sha,
                'native_transaction_schema':self.journal_schema,
                'native_status':result,
                'source_class':'SYNTHETIC_ONLY','claim':claim,
                'programme_release':RELEASE}

    def inspect(self,generation:int|None=None)->dict:
        result=self.native.inspect(generation)
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'registry_identity_sha256':self.registry_sha,
                'native_transaction_schema':self.journal_schema,
                'result':result,'source_class':'SYNTHETIC_ONLY',
                'programme_release':RELEASE}

    def run(self,expected:dict)->dict:
        inner=self._unwrap(expected)
        result=self.native.run(inner)
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'native_receipt':result,'programme_release':RELEASE}

    def correct(self,expected:dict,event_id:str,family:str,epoch:int,sensor:str,
                action:str,payload:dict|None=None)->dict:
        inner=self._unwrap(expected)
        if self.profile_id==PROFILE_H:
            if family!='H' or type(epoch) is not int or epoch not in (0,1) or sensor not in ('H0','H1'):
                raise Refusal('R72_H_ONLY_TWO_EPOCH_SENSOR_SCOPE')
            self.native.correct(inner,event_id,f'E{epoch}_{sensor}',action,payload)
        else:
            self.native.correct(inner,event_id,family,epoch,sensor,action,payload)
        return self.token()

    def anchor(self)->dict:
        return {**self.native.anchor(),
                'r72_dispatch_schema':SCHEMA,'r72_profile_id':self.profile_id,
                'r72_registry_identity_sha256':self.registry_sha,
                'programme_release':RELEASE}

    def verify(self,expected_anchor:dict|None=None)->dict:
        if type(expected_anchor) is not dict or expected_anchor.get('r72_dispatch_schema')!=SCHEMA or expected_anchor.get('r72_profile_id')!=self.profile_id or expected_anchor.get('r72_registry_identity_sha256')!=self.registry_sha:
            raise Refusal('R72_EXPECTED_ANCHOR_PROFILE_REFUSAL')
        native={k:v for k,v in expected_anchor.items() if not k.startswith('r72_')}
        if self.profile_id==PROFILE_H:
            out=self.native.verify(native)
        else:out=self.native.verify(native)
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'independent_offline_review':out,
                'programme_release':RELEASE}
