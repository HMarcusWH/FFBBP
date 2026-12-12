"""FFBBP E1: source/feature/factor ancestry with fail-closed factor admission.

The graph makes multiple computations of one source identifiable, so two
features from one camera frame cannot masquerade as independent measurements.
Distinct raw ancestors are *necessary*, not sufficient, for conditional
independence: the declared model must still account for nuisance dependence.

The digest chain is tamper *evidence*, not external authenticity or a proof of
statistical independence. A proposal may share ancestors without becoming a
second likelihood factor.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from .common import Refusal, digest

KINDS=frozenset(('SOURCE','DERIVED','MODEL_FIT','FACTOR','PROPOSAL'))
PARTITIONS=frozenset(('TRAIN','SELECT','CONFIRM','AUDIT','EXPERIMENT'))


def _identifier(v,label):
    if not isinstance(v,str) or not v or len(v)>256 or '\x00' in v:
        raise Refusal(f'{label} must be a bounded nonempty identifier')
    return v


def _hash(v,label):
    if not isinstance(v,str) or len(v)!=64 or any(c not in '0123456789abcdef' for c in v):
        raise Refusal(f'{label} must be lowercase SHA-256')
    return v


@dataclass(frozen=True)
class EvidenceNode:
    node_id: str
    kind: str
    content_digest: str
    parents: tuple[str,...] = ()
    partition: str = 'EXPERIMENT'
    likelihood_semantics: str | None = None

    def __post_init__(self):
        _identifier(self.node_id,'node ID')
        if self.kind not in KINDS:raise Refusal('invalid evidence node kind')
        _hash(self.content_digest,'content digest')
        if self.partition not in PARTITIONS:raise Refusal('invalid evidence partition')
        if not isinstance(self.parents,(list,tuple)):raise Refusal('parents must be list/tuple')
        for p in self.parents:_identifier(p,'parent ID')
        if self.node_id in self.parents or len(set(self.parents))!=len(self.parents):
            raise Refusal('cyclic/duplicate direct evidence parent')
        if self.kind=='SOURCE' and self.parents:raise Refusal('SOURCE cannot depend on a derived record')
        if self.kind!='SOURCE' and not self.parents:raise Refusal('non-SOURCE node requires source ancestry')
        if self.kind=='MODEL_FIT' and self.partition not in ('TRAIN','SELECT'):
            raise Refusal('fitted-model parameters require TRAIN/SELECT provenance')
        if self.kind=='FACTOR':
            _identifier(self.likelihood_semantics,'factor likelihood semantics')
            if self.partition=='AUDIT':raise Refusal('AUDIT/oracle evidence cannot be a likelihood factor')
        elif self.likelihood_semantics is not None:
            raise Refusal('non-factor evidence cannot claim likelihood semantics')
        object.__setattr__(self,'parents',tuple(sorted(self.parents)))

    @property
    def node_digest(self):return digest(asdict(self))


class EvidenceGraph:
    """Source-ordered DAG with one-use factor admissions.

    Prevents factor provenance overlap. Does not infer that different physical
    sources are probabilistically independent; the observation model owns that.
    """
    def __init__(self):
        self.nodes:dict[str,EvidenceNode]={}
        self.factors:dict[str,dict]={}

    def add(self,node:EvidenceNode)->bool:
        if not isinstance(node,EvidenceNode):raise Refusal('invalid evidence graph node')
        if node.node_id in self.nodes:
            if self.nodes[node.node_id]==node:return False
            raise Refusal('conflicting duplicate source/feature/factor node')
        for p in node.parents:
            if p not in self.nodes:raise Refusal('missing/forward evidence dependency')
            parent=self.nodes[p]
            # TRAIN/SELECT-fitted model parameters may legitimately be applied
            # to later partitions. Their original training rows must remain
            # visible for audit, but are not re-counted as new measurement
            # likelihood factors each time the fitted model is evaluated.
            model_application=(parent.kind=='MODEL_FIT' and
                parent.partition in ('TRAIN','SELECT') and
                node.partition in ('SELECT','CONFIRM','AUDIT','EXPERIMENT'))
            if parent.partition!=node.partition and not model_application:
                raise Refusal('cross-partition dependency is not admitted')
            if parent.kind=='FACTOR':raise Refusal('likelihood factor cannot be parent of another data factor')
        self.nodes[node.node_id]=node
        return True

    def roots(self,node_id:str,*,include_fitted_model_training:bool=False)->frozenset[str]:
        if node_id not in self.nodes:raise Refusal('unknown evidence node')
        visited=set();todo=[node_id];roots=set()
        while todo:
            n=todo.pop()
            if n in visited:continue
            visited.add(n)
            node=self.nodes[n]
            if node.kind=='SOURCE':roots.add(n)
            elif node.kind=='MODEL_FIT' and not include_fitted_model_training:continue
            else:todo.extend(node.parents)
        return frozenset(roots)

    def admit_factor(self,node_id:str,*,model_digest:str,epoch:int)->bool:
        node=self.nodes.get(node_id)
        if node is None or node.kind!='FACTOR':raise Refusal('only registered likelihood factors may be admitted')
        _hash(model_digest,'factor model digest')
        if type(epoch) is not int or epoch<0:raise Refusal('factor epoch')
        if node_id in self.factors:
            old=self.factors[node_id]
            if old['model_digest']==model_digest and old['epoch']==epoch:return False
            raise Refusal('factor identity cannot be reused for another model/epoch')
        root_ids=self.roots(node_id)
        for prev in self.factors.values():
            if root_ids.intersection(prev['roots']):
                raise Refusal('derived evidence shares a consumed raw source: joint likelihood required')
        self.factors[node_id]={'roots':tuple(sorted(root_ids)),
                              'complete_provenance_roots':tuple(sorted(self.roots(node_id,include_fitted_model_training=True))),
                              'model_digest':model_digest,'epoch':epoch}
        return True

    def summary(self)->dict:
        return {'schema':'FFBBP_EVIDENCE_DEPENDENCY_DAG_V1',
                'nodes':[asdict(self.nodes[k]) for k in sorted(self.nodes)],
                'factors':[{'node_id':k,**self.factors[k]} for k in sorted(self.factors)]}

    @property
    def graph_digest(self)->str:return digest(self.summary())


def graph_for_epochs(epochs,model_digest:str):
    """Bind finite PhysicalEpoch records to their immutable physical origins.

    raw_evidence_id is mandatory *when* two transforms share a physical image;
    a default source:event root is for genuine distinct source observations.
    A missing linkage supplied by a faulty adapter cannot be proved absent.
    """
    from .multisensor_group import PhysicalEpoch,MEASURE
    graph=EvidenceGraph()
    for e in epochs:
        if not isinstance(e,PhysicalEpoch):raise Refusal('expected PhysicalEpoch')
        for op in e.opportunities:
            raw_id='source:'+ (op.raw_evidence_id if op.raw_evidence_id is not None
                               else op.source_id+':'+op.event_id)
            graph.add(EvidenceNode(raw_id,'SOURCE',op.source_sha256))
            if op.status=='ACTIVE':
                factor_id='factor:'+op.source_id+':'+op.event_id+':'+str(op.revision)
                graph.add(EvidenceNode(factor_id,'FACTOR',op.factor_digest,(raw_id,),likelihood_semantics=MEASURE))
                graph.admit_factor(factor_id,model_digest=model_digest,epoch=e.epoch)
    return graph
