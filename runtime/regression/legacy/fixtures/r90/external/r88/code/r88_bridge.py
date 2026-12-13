"""R88: finite synthetic observation-factor owner and correction/replay contract.

This is a separate tiny mathematical reference. It is NOT an adapter admitted into
FFBBP R04, a physical observation model, tracker, sensor, or claim authority.

External R83--R87 ZIPs are byte-locked. Only unchanged R83, R84 and R85
reference modules are executed; R86/87 hashes are documentary lineage locks.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from typing import Any
import hashlib, importlib.util, json, sys, tempfile, zipfile

PROTO_SHA = '6211ffbabc14822d4d72392acbbf7a58f46cff4b280d376b7bffd4785cb43449'
GENESIS = hashlib.sha256(b'FFBBP_R88_LOCAL_SYNTHETIC_JOURNAL_GENESIS_V1').hexdigest()

class Refusal(ValueError): pass


def canonical(x:Any)->bytes:
    return (json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')


def sha(b:bytes)->str:return hashlib.sha256(b).hexdigest()

def digest(x:Any)->str:return sha(canonical(x))

def frac(q):
    if q is None:return None
    return str(q.numerator) if q.denominator==1 else f'{q.numerator}/{q.denominator}'

def _is_sha(s):return isinstance(s,str) and len(s)==64 and all(c in '0123456789abcdef' for c in s)


def load_protocol(file:str|Path):
    raw=Path(file).read_bytes()
    if sha(raw)!=PROTO_SHA:raise Refusal('R88_FROZEN_PROTOCOL_MUTATION')
    try:d=json.loads(raw)
    except (ValueError,UnicodeError) as e:raise Refusal('MALFORMED_PROTOCOL') from e
    mandatory={'schema','study','synthetic_only','epochs','model_fixture_sha256','r83_model_source_sha256',
      'external_archives_sha256','source_id','source_provenance_sha256','event_ids','event_time_ticks',
      'clock_semantics','models','likelihood_abs_error_target','posterior_path_tv_error_target',
      'certified_evidence_minimum','numeric_grid_denominator','event_policy','ledger_policy',
      'permitted_claim','programme'}
    if set(d)!=mandatory or d['schema']!='FFBBP_R88_SYNTHETIC_FACTOR_PROTOCOL_V1' or d['study']!='R88' or d['synthetic_only'] is not True:
        raise Refusal('BAD_PROTOCOL_SCHEMA')
    if d['epochs']!=3 or d['event_time_ticks']!=[0,1,2] or d['event_ids']!=[f'R88_EPOCH_{i:03d}' for i in range(3)]:raise Refusal('UNSUPPORTED_EPOCH_CONTRACT')
    if d['models']!=['all_scores','high_only'] or d['clock_semantics']!='EXACT_DISCRETE_ONLY':raise Refusal('UNSUPPORTED_OBSERVATION_CONTRACT')
    if (d['numeric_grid_denominator'],d['likelihood_abs_error_target'],d['posterior_path_tv_error_target'],d['certified_evidence_minimum'])!=(65536,'1/1024','1/20','1/1024'):raise Refusal('NUMERIC_TOLERANCE_MUTATION')
    if d['permitted_claim']!='SYNTHETIC_EXACT_REFERENCE_ONLY' or d['programme']!='PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE':raise Refusal('RELEASE_MUTATION')
    if set(d['external_archives_sha256'])!={f'r{i}' for i in range(83,88)} or not all(_is_sha(s) for s in d['external_archives_sha256'].values()):raise Refusal('BAD_SOURCE_ROSTER')
    for key in ('model_fixture_sha256','r83_model_source_sha256','source_provenance_sha256'):
        if not _is_sha(d[key]):raise Refusal('INVALID_SOURCE_HASH')
    return d


def _load_module(raw:bytes,name:str):
    with tempfile.TemporaryDirectory(prefix='ffbbp_r88_trusted_source_') as tmp:
        file=Path(tmp)/(name+'.py');file.write_bytes(raw)
        spec=importlib.util.spec_from_file_location(name,file)
        if spec is None or spec.loader is None:raise Refusal('INVALID_PREDECESSOR_MODULE')
        mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod
        try:spec.loader.exec_module(mod)
        except BaseException:
            sys.modules.pop(name,None)
            raise
    return mod


@dataclass(frozen=True)
class Sources:
    protocol:dict
    r83:Any
    r84:Any
    r85:Any
    law:Any


def load_sources(protocol_path:str|Path,archive_paths:dict[str,str|Path])->Sources:
    proto=load_protocol(protocol_path)
    if set(archive_paths)!={f'r{i}' for i in range(83,88)}:raise Refusal('REQUIRED_EXTERNAL_SOURCE_SET_INCOMPLETE')
    modules={}
    for name,expected in proto['external_archives_sha256'].items():
        p=Path(archive_paths[name]);
        if not p.is_file() or sha(p.read_bytes())!=expected:raise Refusal('EXTERNAL_PREDECESSOR_ARCHIVE_MISMATCH_'+name)
        if name in ('r83','r84','r85'):
            with zipfile.ZipFile(p) as z:
                paths={'r83':['code/r83_joint_law.py','fixtures/R83_SYNTHETIC_JOINT_LAW.json'],
                       'r84':['code/r84_certified_approx.py'],
                       'r85':['code/r85_path_cert.py']}[name]
                if not set(paths).issubset(z.namelist()):raise Refusal('MISSING_TRUSTED_SOURCE_MEMBER_'+name)
                modules[name]=[z.read(s) for s in paths]
    if sha(modules['r83'][0])!=proto['r83_model_source_sha256'] or sha(modules['r83'][1])!=proto['model_fixture_sha256']:
        raise Refusal('R83_SOURCE_OR_FIXTURE_IDENTITY_MISMATCH')
    r83=_load_module(modules['r83'][0],'r88_pinned_r83_'+sha(modules['r83'][0])[:12])
    r84=_load_module(modules['r84'][0],'r88_pinned_r84_'+sha(modules['r84'][0])[:12])
    r85=_load_module(modules['r85'][0],'r88_pinned_r85_'+sha(modules['r85'][0])[:12])
    law=r83.R83Law.from_dict(json.loads(modules['r83'][1]))
    if law.epochs!=3 or law.slots!=3:raise Refusal('OUTSIDE_DECLARED_TOY_WORLD')
    return Sources(proto,r83,r84,r85,law)


EVENT_FIELDS={'schema','study','synthetic_only','source_id','source_provenance_sha256','model_fixture_sha256',
              'epoch','event_time_tick','clock_semantics','event_id','revision','score_mode','kind','high','low','partition','factor_digest'}
KINDS={'UNAVAILABLE','AVAILABLE_EMPTY','FULL_MARKS','CENSORED_HIGH_ONLY','RETRACT'}


def event_payload(proto:dict,epoch:int,revision:int,score_mode:str,kind:str,high=None,low=None):
    """Fixture helper. Generates a typed self-digest; not an authenticity signature."""
    e={'schema':'FFBBP_R88_OBSERVATION_OPPORTUNITY_V1','study':'R88','synthetic_only':True,
       'source_id':proto['source_id'],'source_provenance_sha256':proto['source_provenance_sha256'],
       'model_fixture_sha256':proto['model_fixture_sha256'],'epoch':epoch,'event_time_tick':epoch,
       'clock_semantics':'EXACT_DISCRETE_ONLY','event_id':proto['event_ids'][epoch],
       'revision':revision,'score_mode':score_mode,'kind':kind,'high':high,'low':low,'partition':'SYNTHETIC_ONLY'}
    e['factor_digest']=digest(e)
    return e


def check_event(proto,event,mode):
    if not isinstance(event,dict) or set(event)!=EVENT_FIELDS:raise Refusal('OBSERVATION_MESSAGE_SCHEMA_MISMATCH')
    if event['schema']!='FFBBP_R88_OBSERVATION_OPPORTUNITY_V1' or event['study']!='R88' or event['synthetic_only'] is not True or event['partition']!='SYNTHETIC_ONLY':
        raise Refusal('REAL_OR_UNRECOGNIZED_MESSAGE_REFUSED')
    if event['source_id']!=proto['source_id'] or event['source_provenance_sha256']!=proto['source_provenance_sha256'] or event['model_fixture_sha256']!=proto['model_fixture_sha256']:
        raise Refusal('SOURCE_OR_MODEL_FACTOR_BINDING_MISMATCH')
    t=event['epoch']
    if type(t) is not int or not 0<=t<3 or event['event_id']!=proto['event_ids'][t]:raise Refusal('WRONG_FACTOR_IDENTITY_OR_EPOCH')
    if type(event['revision']) is not int or event['revision']<1:raise Refusal('INVALID_REVISION')
    if type(event['event_time_tick']) is not int or event['event_time_tick']!=proto['event_time_ticks'][t] or event['clock_semantics']!='EXACT_DISCRETE_ONLY':
        raise Refusal('UNSUPPORTED_PARTIAL_OR_UNCERTAIN_CLOCK')
    if event['score_mode']!=mode or mode not in proto['models']:raise Refusal('SCORE_MODE_CHANGED_OR_UNSUPPORTED')
    kind=event['kind']
    if kind not in KINDS:raise Refusal('UNKNOWN_OPPORTUNITY_KIND')
    high,low=event['high'],event['low']
    if kind in ('UNAVAILABLE','RETRACT'):
        if high is not None or low is not None:raise Refusal('ABSENT_OPPORTUNITY_CANNOT_CARRY_MARKS')
    elif kind=='AVAILABLE_EMPTY':
        if mode!='all_scores' or high!=0 or low!=0 or type(high) is not int or type(low) is not int:raise Refusal('WRONG_EMPTY_SEMANTICS')
    elif kind=='FULL_MARKS':
        if mode!='all_scores' or type(high) is not int or type(low) is not int or min(high,low)<0 or high+low>3 or high+low==0:
            raise Refusal('INVALID_FULL_SCORE_MARKS')
    elif kind=='CENSORED_HIGH_ONLY':
        if mode!='high_only' or type(high) is not int or not 0<=high<=3 or low is not None:
            raise Refusal('CENSORED_MARKS_MUST_NOT_ASSERT_LOW_COUNT')
    if not _is_sha(event['factor_digest']) or event['factor_digest']!=digest({k:v for k,v in event.items() if k!='factor_digest'}):
        raise Refusal('FACTOR_DIGEST_MISMATCH')
    return dict(event)


def observable(event):
    if event['kind']=='UNAVAILABLE':return None
    if event['kind']=='AVAILABLE_EMPTY':return (0,0)
    if event['kind']=='FULL_MARKS':return (event['high'],event['low'])
    if event['kind']=='CENSORED_HIGH_ONLY':return event['high']
    raise Refusal('RETRACTED_SOURCE_IS_MISSING_FACTOR_NOT_UNAVAILABLE')


def exact_math(src:Sources, obs,mode):
    """Independent exact algorithms under the fixed R83 law."""
    r83,r84,r85,law=src.r83,src.r84,src.r85,src.law
    a=r85.exact_path_masses(r83,law,obs,mode,'a')
    b=r85.exact_path_masses(r83,law,obs,mode,'b')
    if a!=b:raise Refusal('EXACT_REFERENCE_A_B_PATH_PARITY_FAIL')
    d=sum(a.values(),F(0))
    if d!=r83.reference_a(law,obs,mode) or d!=r83.reference_b(law,obs,mode):raise Refusal('EXACT_EVIDENCE_PARITY_FAIL')
    end=r84.exact_final_numerators(r83,law,obs,mode)
    if end!=tuple(sum((v for p,v in a.items() if p[-1]==z),F(0)) for z in (0,1)):
        raise Refusal('R84_FINAL_STATE_MARGINAL_MISMATCH')
    return a,d,end


def certified_math(src:Sources,obs,mode):
    c=src.r85.certified_path(src.r83,src.law,obs,mode,65536,F(1,1024),F(1,20),F(1,1024))
    # The historical R85 check reconstructs BOTH path references and the R84 marginal.
    x=src.r85.verify_certificate(src.r83,src.r84,src.law,obs,mode,c)
    return c,x


class TinyPosteriorOwner:
    """Single owner, source-factor ledger, latest revision per exact synthetic epoch."""
    def __init__(self,src:Sources,mode='all_scores'):
        if mode not in src.protocol['models']:raise Refusal('UNSUPPORTED_MODE')
        self.src=src;self.mode=mode;self.events=[];self.latest={};self.head=GENESIS

    def _selected(self):
        return {k:v for k,v in self.latest.items() if v['kind']!='RETRACT'}

    def apply(self,raw):
        evt=check_event(self.src.protocol,raw,self.mode)
        t=evt['epoch'];prior=self.latest.get(t)
        if prior is None and evt['revision']!=1:raise Refusal('INITIAL_REVISION_MUST_BE_ONE')
        if prior is None and evt['kind']=='RETRACT':raise Refusal('RETRACT_WITHOUT_PREVIOUS_FACTOR')
        if prior is not None:
            if evt['revision']==prior['revision']:
                if evt==prior:return {'status':'IDEMPOTENT_DUPLICATE_NO_CHANGE','head':self.head,'journal_length':len(self.events),
                                     'factor_count':len(self._selected())}
                raise Refusal('CONFLICTING_DUPLICATE_REVISION')
            if evt['revision']<prior['revision']:raise Refusal('STALE_SOURCE_REVISION')
            if evt['revision']!=prior['revision']+1:raise Refusal('SOURCE_REVISION_GAP')
        pre=self.head
        entry={'index':len(self.events),'previous_head':pre,'event':evt}
        entry['head']=digest(entry)
        # All validation and deterministic receipt construction precede publication.
        # No mutable factor is incrementally multiplied into a cached posterior.
        new_events=self.events+[entry];new_latest={**self.latest,t:evt}
        self.events=new_events;self.latest=new_latest;self.head=entry['head']
        return {'status':'ACCEPTED_'+evt['kind'],'head':self.head,'journal_length':len(self.events),
                'factor_count':len(self._selected()),'exactly_one_active_per_epoch':True}

    def snapshot(self,with_numeric=True):
        selected=self._selected()
        base={'schema':'FFBBP_R88_TINY_OWNER_SNAPSHOT_V1','study':'R88','synthetic_only':True,
              'mode':self.mode,'source_model_sha256':self.src.protocol['model_fixture_sha256'],
              'source_provenance_sha256':self.src.protocol['source_provenance_sha256'],
              'journal_head':self.head,'journal_length':len(self.events),
              'factor_count':len(selected),'factor_epochs':sorted(selected),
              'factor_digests':{str(k):v['factor_digest'] for k,v in sorted(selected.items())},
              'revision_roster':{str(k):v['revision'] for k,v in sorted(self.latest.items())},
              'release':'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE','claims_allowed':['FINITE_SYNTHETIC_EXACT_REFERENCE_ONLY'],
              'physical_science_admitted':False,'operational_authority':False}
        if len(selected)!=3:
            return {**base,'status':'REFUSE_INCOMPLETE_OR_RETRACTED_FACTOR_SET',
                    'exact_joint_evidence':None,'reference_path_posterior':None,
                    'numerical_certificate':None,'numerical_posterior':None,
                    'missing_factor_epochs':[t for t in range(3) if t not in selected]}
        obs=tuple(observable(selected[t]) for t in range(3))
        a,d,end=exact_math(self.src,obs,self.mode)
        if d==0:raise Refusal('INTERNAL_IMPOSSIBLE_FULL_FACTOR_RECORD')
        base.update({'status':'COMPLETE_SYNTHETIC_FACTORS','exact_joint_evidence':frac(d),
             'reference_path_posterior':{''.join(map(str,p)):frac(w/d) for p,w in sorted(a.items())},
             'exact_final_marginal':[frac(w/d) for w in end],
             'observation':[list(o) if isinstance(o,tuple) else o for o in obs],
             'missing_factor_epochs':[]})
        if not with_numeric:
            return {**base,'numerical_certificate':None,'numerical_posterior':None,
                    'status':'EXACT_SYNTHETIC_REFERENCE_ONLY_NO_NUMERIC_CERT'}
        c,check=certified_math(self.src,obs,self.mode)
        nc={'likelihood_qualified':c.likelihood_qualified,'posterior_qualified':c.path_posterior_qualified,
            'evidence_lower':frac(c.evidence_lower),'evidence_upper':frac(c.evidence_upper),
            'likelihood_error_upper':frac(c.likelihood_error_bound),
            'path_tv_upper':frac(c.path_tv_bound),'reasons':list(c.reasons),
            'grid':65536,'target_likelihood_abs':'1/1024','target_path_tv':'1/20','evidence_floor':'1/1024'}
        base['numerical_certificate']=nc
        base['numerical_posterior']={''.join(map(str,p)):frac(c.path_posterior_estimate[i]) for i,p in enumerate(c.paths)} if c.path_posterior_qualified else None
        base['status']='SYNTHETIC_NUMERIC_PATH_CERTIFIED_ONLY' if c.path_posterior_qualified else 'REFUSE_NUMERIC_POSTERIOR_REFERENCE_RETAINED'
        return base


def verify_journal_and_reconstruct(src:Sources,mode:str,entries,expected_head):
    """From immutable entries only: verify the hash chain and rebuild a new owner."""
    owner=TinyPosteriorOwner(src,mode)
    for i,entry in enumerate(entries):
        if not isinstance(entry,dict) or set(entry)!={'index','previous_head','event','head'} or entry['index']!=i or entry['previous_head']!=owner.head:
            raise Refusal('JOURNAL_CHAIN_OR_ORDER_INVALID')
        candidate={k:v for k,v in entry.items() if k!='head'}
        if digest(candidate)!=entry['head']:raise Refusal('JOURNAL_ENTRY_HASH_CHANGED')
        res=owner.apply(entry['event'])
        if res['status']=='IDEMPOTENT_DUPLICATE_NO_CHANGE' or owner.head!=entry['head']:
            raise Refusal('REPLAYED_JOURNAL_CONTAINS_DUPLICATE_OR_WRONG_HEAD')
    if owner.head!=expected_head:raise Refusal('FINAL_JOURNAL_HEAD_MISMATCH')
    return owner


def audit_snapshot_against_replay(owner:TinyPosteriorOwner):
    replay=verify_journal_and_reconstruct(owner.src,owner.mode,owner.events,owner.head)
    snapA=owner.snapshot();snapB=replay.snapshot()
    if snapA!=snapB:raise Refusal('INDEPENDENT_REPLAY_POSTERIOR_MISMATCH')
    return {'status':'PASS_EXACT_REPLAY_IDENTITY','journal_head':owner.head,'journal_length':len(owner.events),
            'factor_count':snapA['factor_count'],'posterior_status':snapA['status'],
            'snapshot_sha256':digest(snapA),'model_fixture_sha256':owner.src.protocol['model_fixture_sha256']}
