"""R8.1 fifth-profile registry facade. Four inherited native routes are untouched."""
from __future__ import annotations
from pathlib import Path
import sqlite3
from typing import Any
from ffbbp import p1p2_r75_dispatch as D75
from ffbbp import p1p2_r81_transaction as J
from ffbbp import p1p2_r80_contract as C

SCHEMA='FFBBP_P1P2_R81_FIVE_PROFILE_DISPATCH_V1'
PROFILE_ID=C.PROFILE_ID
RELEASE='DENY_FULL_RELEASE'

class Refusal(ValueError):pass
class Stale(Refusal):pass


def capabilities():
    old=D75.capabilities()
    return {'schema':SCHEMA,'profiles':old['profiles']+[{
        'profile_id':PROFILE_ID,'model_id':C.MODEL_ID,
        'math_schema':C.SCHEMA,'journal_schema':J.SCHEMA,
        'registry_identity_sha256':J.profile_identity(),
        'model_source_sha256':{**J.MATH_SHA,**J.R80_MATH_SHA},
        'runtime_route':'R81_HGCO_COMPLETE_ORIGIN_FUNCTIONAL_POISSON_TILT_JOURNAL',
        'supported_operations':['initialize','status','run','inspect','correct','withdraw',
                                'return','mark_missing','report','verify'],
        'physical_epochs':[0,1],'source_roots':list(C.ROOT_KEYS),
        'continuous_gaussian_field':True,'origin_uncertainty':True,
        'retains_non_gaussian_functional_density':True,
        'poisson_count_law_truncated':False,'numerical_count_observation_cap':5,
        'observed_h_mark_cap':4,'real_source_admission':False,
        'external_administrator':False,'general_PMBB_GLMB_closure':False,
        'source_class':'SYNTHETIC_ONLY','programme_release':RELEASE}],
        'cross_profile_fusion':False,'independent_science':False,
        'operational_authorization':False,'programme_release':RELEASE}


def _db_schema(path):
    p=Path(path)
    if not p.is_file() or p.is_symlink():raise Refusal('R81_NO_REGULAR_DB')
    con=None
    try:
        con=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
        con.execute('PRAGMA query_only=ON')
        r=con.execute('SELECT schema FROM source_meta WHERE id=1').fetchone()
        if not r or type(r[0]) is not str:raise Refusal('R81_NO_SOURCE_PROFILE')
        return r[0]
    except sqlite3.DatabaseError as exc:raise Refusal('R81_DB_READ_ONLY_SCHEMA_ERROR') from exc
    finally:
        if con:con.close()

class Broker:
    def __init__(self,profile_id:str,native:Any):
        if profile_id not in (x['profile_id'] for x in capabilities()['profiles']):
            raise Refusal('R81_UNREGISTERED_PROFILE')
        self.profile_id=profile_id;self.native=native
        self.registry_sha=J.profile_identity() if profile_id==PROFILE_ID else native.registry_sha
        self.journal_schema=J.SCHEMA if profile_id==PROFILE_ID else native.journal_schema

    @classmethod
    def initialize(cls,path,case,profile_id):
        if type(profile_id) is not str:raise Refusal('R81_PROFILE_REQUIRED')
        if profile_id==PROFILE_ID:native=J.Transaction.initialize(path,case)
        elif profile_id in (x['profile_id'] for x in D75.capabilities()['profiles']):
            native=D75.Broker.initialize(path,case,profile_id)
        else:raise Refusal('R81_UNKNOWN_PROFILE')
        return cls(profile_id,native)

    @classmethod
    def open(cls,path,profile_id=None):
        schema=_db_schema(path)
        if schema==J.SCHEMA:
            if profile_id not in (None,PROFILE_ID):raise Refusal('R81_CROSS_PROFILE_JOURNAL')
            native=J.Transaction(path);identified=PROFILE_ID
        else:
            try:native=D75.Broker.open(path,profile_id)
            except (D75.Refusal,ValueError,sqlite3.DatabaseError) as exc:
                raise Refusal('R81_UNKNOWN_OR_FOREIGN_DATABASE') from exc
            identified=native.profile_id
            if identified==PROFILE_ID:raise Refusal('R81_NATIVE_PROFILE_COLLISION')
        return cls(identified,native)

    def close(self):self.native.close()

    def token(self):
        return {**self.native.token(), 'r81_dispatch_schema':SCHEMA,
                'r81_profile_id':self.profile_id,
                'r81_registry_identity_sha256':self.registry_sha}

    def _unwrap(self,t):
        now=self.token()
        if type(t) is not dict or set(t)!=set(now) or t!=now:
            raise Stale('R81_FACADE_STALE_OR_CROSS_PROFILE_TOKEN')
        return {k:v for k,v in now.items() if not k.startswith('r81_')}

    def status(self):
        s=self.native.status()
        claim=s['posterior']['claim'] if self.profile_id==PROFILE_ID else s['claim']
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'journal_schema':self.journal_schema,'registry_sha256':self.registry_sha,
                'native_status':s,'claim':claim,'programme_release':RELEASE}

    def inspect(self,generation=None):
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'registry_sha256':self.registry_sha,
                'native_transaction_schema':self.journal_schema,
                'result':self.native.inspect(generation),'programme_release':RELEASE}

    def run(self,expected):
        r=self.native.run(self._unwrap(expected))
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'native_receipt':r,'programme_release':RELEASE}

    def correct(self,expected,event_id,family,epoch,sensor,action,payload=None):
        token=self._unwrap(expected)
        if self.profile_id==PROFILE_ID:
            if type(epoch) is not int or family not in ('H','G','C','O'):
                raise Refusal('R81_NOT_ADMITTED_FAMILY_OR_CLOCK')
            if family=='H':
                if epoch not in (0,1) or sensor not in ('H0','H1'):
                    raise Refusal('R81_WRONG_PHYSICAL_H_SENSOR')
                slot=f'E{epoch}_{sensor}'
            else:
                if epoch!=1 or sensor!=family:
                    raise Refusal('R81_GCO_ONLY_SAME_EPOCH_1')
                slot='E1_'+family
            self.native.correct(token,event_id,slot,action,payload)
        else:
            self.native.correct(token,event_id,family,epoch,sensor,action,payload)
        return self.token()

    def anchor(self):
        return {**self.native.anchor(), 'r81_dispatch_schema':SCHEMA,
                'r81_profile_id':self.profile_id,
                'r81_registry_identity_sha256':self.registry_sha,
                'programme_release':RELEASE}

    def verify(self,expected_anchor):
        if type(expected_anchor) is not dict or expected_anchor.get('r81_dispatch_schema')!=SCHEMA or expected_anchor.get('r81_profile_id')!=self.profile_id or expected_anchor.get('r81_registry_identity_sha256')!=self.registry_sha:
            raise Refusal('R81_FACADE_ANCHOR_REFUSED')
        native={k:v for k,v in expected_anchor.items() if not k.startswith('r81_')}
        v=self.native.verify(native)
        return {'schema':SCHEMA,'profile_id':self.profile_id,
                'independent_offline_review':v,'programme_release':RELEASE}
