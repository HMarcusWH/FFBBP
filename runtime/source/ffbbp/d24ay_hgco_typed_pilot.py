"""D24AY finite synthetic H/G/C/O *contract pilot*, not integrated FFBBP.

Four correlated latent dimensions live in ONE posterior owner. Typed, source-
revision-bound likelihood proposals are admitted once, grouped by raw-source
lineage and a co-timed nuisance block. Zero/missing/unavailable stay distinct.
No native W3/W4/PMBM, source permissions or real-world calibration claimed.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
import hashlib,json

MODEL_ID='FFBBP_D24AY_TINY_HGCO_CONTRACT_DEMONSTRATOR_V1'
INDEPENDENCE='SYNTHETIC_CONDITIONAL_INDEPENDENCE_OF_BLOCKS_GIVEN_ALL_HGCO'
PORTS={'JOINT_SENSOR','EXPOSURE_COUNT','INVERSE_OPERATOR'}
STATUS={'ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'}
MEASURES={'JOINT_SENSOR':'FINITE_MARK_COUNTING', 'EXPOSURE_COUNT':'COUNTING', 'INVERSE_OPERATOR':'COUNTING'}

class Refusal(ValueError): pass


def asq(x):
    if type(x) is not Q:raise Refusal('conditional factor/probability must be an exact Fraction')
    return x


def canonical_digest(o):
    return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

@dataclass(frozen=True)
class World:
    H:int;G:int;C:int;O:int
    def __post_init__(self):
        if any(type(t)!=int or t not in (0,1) for t in (self.H,self.G,self.C,self.O)):
            raise Refusal('tiny-world finite H/G/C/O bits only')

@dataclass(frozen=True)
class SourceOpportunity:
    block_id:str
    epoch:int
    sensor:str
    port:str
    status:str
    marks:tuple
    raw_root:str|None
    shared_nuisance:str|None
    exposure:Q|None=None
    def __post_init__(self):
        if not all(type(v)==str and v for v in (self.block_id,self.sensor,self.port,self.status)):
            raise Refusal('empty source fields')
        if type(self.epoch)!=int or self.epoch<0 or self.port not in PORTS or self.status not in STATUS:
            raise Refusal('unadmitted epoch/port/status')
        if type(self.marks)!=tuple or len(self.marks)>1 or any(type(v)!=Q for v in self.marks):
            raise Refusal('strict marks')
        if self.status=='UNAVAILABLE' and (self.raw_root is not None or self.marks):
            raise Refusal('unavailable does not create a factor or mark')
        if self.status!='UNAVAILABLE' and (type(self.raw_root)!=str or not self.raw_root):
            raise Refusal('observed or scheduled missing source needs a raw root')
        if self.status=='SCHEDULED_MISSING' and self.marks:
            raise Refusal('scheduled missing cannot carry observed marks')
        if self.shared_nuisance is not None and (type(self.shared_nuisance)!=str or not self.shared_nuisance):
            raise Refusal('bad nuisance identity')
        if self.port=='EXPOSURE_COUNT':
            if type(self.exposure)!=Q or self.exposure<0:
                raise Refusal('count requires explicit nonnegative exposure')
            if self.status=='ACTIVE' and (len(self.marks)!=1 or self.marks[0].denominator!=1 or self.marks[0]<0 or self.marks[0]>2):
                raise Refusal('finite synthetic count must be 0, 1 or 2')
            if self.status=='ACTIVE' and self.exposure==0 and self.marks[0]>0:
                raise Refusal('positive count with exactly zero exposure')
        elif self.exposure is not None:
            raise Refusal('exposure belongs only to count port')
    def record(self):
        return {'block_id':self.block_id,'epoch':self.epoch,'sensor':self.sensor,'port':self.port,
                'status':self.status,'marks':[str(m) for m in self.marks],
                'raw_root':self.raw_root,'shared_nuisance':self.shared_nuisance,
                'exposure':str(self.exposure) if self.exposure is not None else None}

@dataclass(frozen=True)
class SourceCase:
    model_id:str
    source_revision:str
    source_class:str
    observations:tuple[SourceOpportunity,...]
    derived_raw_roots:tuple[str,...]=()
    factor_commitments:tuple[tuple[str,str],...]=()
    conditional_independence_declaration:str='UNESTABLISHED'
    def __post_init__(self):
        if self.model_id!=MODEL_ID or self.source_class!='SYNTHETIC_TEST_ONLY' or not self.source_revision or self.conditional_independence_declaration!=INDEPENDENCE:
            raise Refusal('synthetic pilot only: unrecognized model/source revision')
        if type(self.observations)!=tuple or not self.observations or not all(isinstance(x,SourceOpportunity) for x in self.observations):
            raise Refusal('strict source opportunity tuple')
        blocks={};root_map={};nuisance_map={}
        for o in self.observations:
            key=(o.epoch,o.block_id)
            if any(o.sensor==t.sensor for t in blocks.get(key,())):raise Refusal('repeated sensor opportunity')
            blocks.setdefault(key,[]).append(o)
            if o.raw_root is not None:
                if o.raw_root in root_map and root_map[o.raw_root]!=key:
                    raise Refusal('one raw root split across independent source factors')
                root_map[o.raw_root]=key
            if o.shared_nuisance is not None:
                nu=(o.epoch,o.shared_nuisance)
                if nu in nuisance_map and nuisance_map[nu]!=key:
                    raise Refusal('co-timed shared nuisance cannot be split into independent factors')
                nuisance_map[nu]=key
        ids=[k[1] for k in blocks]
        if len(set(ids))!=len(ids):raise Refusal('block ID cannot silently recur across epochs')
        for ops in blocks.values():
            if len({o.port for o in ops})!=1 or len({o.shared_nuisance for o in ops})!=1:
                raise Refusal('one typed likelihood and one nuisance scope per source block')
        if type(self.derived_raw_roots)!=tuple or any(type(s)!=str or not s for s in self.derived_raw_roots):
            raise Refusal('derived proposal root list invalid')
        if type(self.factor_commitments)!=tuple or any(type(x)!=tuple or len(x)!=2 or
              type(x[0])!=str or type(x[1])!=str or len(x[1])!=64 or
              any(c not in '0123456789abcdef' for c in x[1]) for x in self.factor_commitments):
            raise Refusal('factor commitments must be strict hexadecimal digests')
        if len(set(k for k,_ in self.factor_commitments))!=len(self.factor_commitments) or (
            self.factor_commitments and set(k for k,_ in self.factor_commitments)!=set(ids)):
            raise Refusal('factor table commitments must cover precisely the registered blocks')
    @property
    def case_sha256(self):
        return canonical_digest({'schema':'FFBBP_D24AY_SOURCE_CASE_V1',
          'model_id':self.model_id,'source_revision':self.source_revision,'source_class':self.source_class,
          'observations':sorted((o.record() for o in self.observations),key=lambda x:(x['epoch'],x['block_id'],x['sensor'])),
          'derived_raw_roots':list(self.derived_raw_roots),
          'factor_commitments':[list(k) for k in self.factor_commitments],
          'conditional_independence_declaration':self.conditional_independence_declaration})
    def blocks(self):
        result={}
        for o in self.observations:result.setdefault(o.block_id,[]).append(o)
        return {k:tuple(sorted(v,key=lambda x:x.sensor)) for k,v in result.items()}

@dataclass(frozen=True)
class JointFiniteModel:
    worlds:tuple[World,...]
    prior:tuple[Q,...]
    model_id:str=MODEL_ID
    def __post_init__(self):
        if self.model_id!=MODEL_ID or type(self.worlds)!=tuple or len(self.worlds)!=16 or len(set(self.worlds))!=16:
            raise Refusal('only the explicit full 2^4 state space accepted')
        if set(self.worlds)!={World(*bits) for bits in product((0,1),repeat=4)}:
            raise Refusal('missing or duplicated joint state')
        if type(self.prior)!=tuple or len(self.prior)!=16 or any(asq(p)<=0 for p in self.prior) or sum(self.prior)!=1:
            raise Refusal('joint prior must be strictly positive exact normalized')
    @property
    def digest(self):
        return canonical_digest({'model_id':self.model_id,'worlds':[list((w.H,w.G,w.C,w.O)) for w in self.worlds],
                                 'prior':[str(p) for p in self.prior], 'measure':'FINITE_HGCO_COUNTING'})

@dataclass(frozen=True)
class LikelihoodProposal:
    block_id:str
    source_case_sha256:str
    model_digest:str
    port:str
    base_measure:str
    likelihoods:tuple[Q,...]
    role:str='CONDITIONAL_LIKELIHOOD_ONLY'
    def __post_init__(self):
        if self.port not in PORTS or self.base_measure!=MEASURES.get(self.port) or self.role!='CONDITIONAL_LIKELIHOOD_ONLY':
            raise Refusal('model-posterior, worker scores or untyped measure not a likelihood')
        if type(self.likelihoods)!=tuple or len(self.likelihoods)!=16 or any(asq(x)<0 for x in self.likelihoods):
            raise Refusal('must provide one nonnegative likelihood per joint world')
    @property
    def table_sha256(self):
        return canonical_digest({'block_id':self.block_id,'model_digest':self.model_digest,
            'port':self.port,'base_measure':self.base_measure,
            'likelihoods':[str(q) for q in self.likelihoods]})

@dataclass(frozen=True)
class JointPosteriorOwner:
    model:JointFiniteModel
    source_case:SourceCase
    unnormalized:tuple[Q,...]
    accepted_blocks:tuple[str,...]=()
    def __post_init__(self):
        if self.source_case.model_id!=self.model.model_id or len(self.unnormalized)!=16 or any(asq(v)<0 for v in self.unnormalized):
            raise Refusal('source/model mismatch or invalid owner state')
        if not any(v>0 for v in self.unnormalized):raise Refusal('NUMERIC_INCONCLUSIVE: nonpositive evidence')
        if len(set(self.accepted_blocks))!=len(self.accepted_blocks):raise Refusal('duplicate owner factor')
    @classmethod
    def begin(cls,model,source_case):
        if len(source_case.factor_commitments)!=len(source_case.blocks()):
            raise Refusal('uncommitted proposal profile/source factor bytes')
        return cls(model,source_case,model.prior)
    @property
    def posterior(self):
        z=sum(self.unnormalized)
        if z<=0:raise Refusal('NUMERIC_INCONCLUSIVE: normalization zero')
        return tuple(v/z for v in self.unnormalized)
    def admit(self,proposal:LikelihoodProposal):
        if not isinstance(proposal,LikelihoodProposal):raise Refusal('not a typed source likelihood')
        if proposal.block_id in self.accepted_blocks:raise Refusal('already admitted: repeated derived/raw evidence')
        ops=self.source_case.blocks().get(proposal.block_id)
        if ops is None:raise Refusal('unregistered source block / derived proposal')
        if proposal.model_digest!=self.model.digest or proposal.source_case_sha256!=self.source_case.case_sha256:
            raise Refusal('stale model/source revision or factor identity mismatch')
        if proposal.port!=ops[0].port:raise Refusal('wrong typed family port')
        if proposal.table_sha256!=dict(self.source_case.factor_commitments).get(proposal.block_id):
            raise Refusal('likelihood table revision / content commitment mismatch')
        if all(o.status=='UNAVAILABLE' for o in ops) and any(v!=1 for v in proposal.likelihoods):
            raise Refusal('unavailable source must be likelihood-neutral')
        if proposal.port=='EXPOSURE_COUNT' and all(o.exposure==0 and o.status=='ACTIVE' for o in ops) and any(v!=1 for v in proposal.likelihoods):
            raise Refusal('zero exposure with observed zero count must be identity')
        update=tuple(a*b for a,b in zip(self.unnormalized,proposal.likelihoods))
        return JointPosteriorOwner(self.model,self.source_case,update,self.accepted_blocks+(proposal.block_id,))
    def marginals(self):
        p=self.posterior
        result={}
        for name in ('H','G','C','O'):
            result[name]={str(k):sum(p[i] for i,w in enumerate(self.model.worlds) if getattr(w,name)==k) for k in (0,1)}
        return result

# Fully specified SYNTHETIC demonstration. These explicit conditional
# likelihoods DO NOT claim to implement W4's native Poisson/linear-Gaussian.
def example_model():
    w=tuple(World(*p) for p in product((0,1),repeat=4))
    un=[Q(1+2*(x.H==x.G)+3*(x.H==x.C)+4*(x.G==x.O)) for x in w]
    z=sum(un)
    return JointFiniteModel(w,tuple(x/z for x in un))

def example_case(b_status='ACTIVE',count_exposure=Q(2),count_mark=Q(1)):
    if b_status not in STATUS:raise Refusal('invalid B status')
    b_root=None if b_status=='UNAVAILABLE' else 'raw-B0'
    obs=(
      SourceOpportunity('AB0',0,'A','JOINT_SENSOR','ACTIVE',(Q(1),),'camera-A0','nuisance-epoch0'),
      SourceOpportunity('AB0',0,'B','JOINT_SENSOR',b_status,(Q(0),) if b_status=='ACTIVE' else (),b_root,'nuisance-epoch0'),
      SourceOpportunity('C1',1,'COUNT','EXPOSURE_COUNT','ACTIVE',(count_mark,),'meter-count1',None,count_exposure),
      SourceOpportunity('O1',1,'OPERATOR','INVERSE_OPERATOR','ACTIVE',(Q(1),),'meter-operator1',None))
    raw=SourceCase(MODEL_ID,'synthetic-rev-1','SYNTHETIC_TEST_ONLY',obs,('camera-A0',),conditional_independence_declaration=INDEPENDENCE)
    model=example_model()
    # Synthetic source case is issued with a complete immutable table-digest
    # manifest. This is not a cryptographic signature or native worker trust.
    commitments=tuple(sorted((p.block_id,p.table_sha256) for p in example_factors(model,raw)))
    return SourceCase(MODEL_ID,'synthetic-rev-1','SYNTHETIC_TEST_ONLY',obs,('camera-A0',),commitments,INDEPENDENCE)

def example_factors(model:JointFiniteModel,case:SourceCase):
    if model.model_id!=case.model_id:raise Refusal('model source mismatch')
    out=[]
    for block,ops in case.blocks().items():
        kind=ops[0].port
        vals=[]
        for x in model.worlds:
            if kind=='JOINT_SENSOR':
                # One properly JOINT marginalized likelihood from the two
                # co-timed observations, NOT a product of separately averaged.
                subtotal=Q(0)
                for u,pi in ((0,Q(2,5)),(1,Q(3,5))):
                    likelihood=Q(1)
                    for o in ops:
                        if o.status=='UNAVAILABLE':continue
                        if o.sensor=='A':p=Q(2+x.H+x.G+u,8)
                        elif o.sensor=='B':p=Q(1+x.G+x.O+u,8)
                        else:raise Refusal('unknown toy sensor')
                        if o.status=='SCHEDULED_MISSING':likelihood*=Q(2+x.G+u,8)
                        elif not o.marks:likelihood*=Q(1,2)*(1-p)
                        elif o.marks==(Q(1),):likelihood*=p
                        elif o.marks==(Q(0),):likelihood*=1-p
                        else:raise Refusal('unsupported toy mark')
                    subtotal+=pi*likelihood
                vals.append(subtotal)
            elif kind=='EXPOSURE_COUNT':
                if len(ops)!=1:raise Refusal('one toy count port source')
                o=ops[0]
                if o.status=='UNAVAILABLE':vals.append(Q(1))
                elif o.status=='SCHEDULED_MISSING':vals.append(Q(1+x.C,4))
                elif o.exposure==0:vals.append(Q(1))
                elif o.exposure==2:
                    p=Q(1+2*x.C+x.H,8);n=o.marks[0]
                    vals.append((1-p)**2 if n==0 else (2*p*(1-p) if n==1 else p*p))
                else:raise Refusal('synthetic demonstration fixes exposure at 0 or 2')
            else:
                if len(ops)!=1:raise Refusal('one toy operator source')
                o=ops[0];p=Q(2+2*x.O+x.G+x.C,8)
                if o.status=='UNAVAILABLE':vals.append(Q(1))
                elif o.status=='SCHEDULED_MISSING':vals.append(Q(1+x.O,4))
                elif o.marks==(Q(1),):vals.append(p)
                elif o.marks==(Q(0),):vals.append(1-p)
                else:raise Refusal('unsupported toy operator mark')
        out.append(LikelihoodProposal(block,case.case_sha256,model.digest,kind,MEASURES[kind],tuple(vals)))
    return tuple(out)

def example_run(b_status='ACTIVE'):
    model=example_model();case=example_case(b_status)
    owner=JointPosteriorOwner.begin(model,case)
    for proposal in example_factors(model,case):owner=owner.admit(proposal)
    return owner
