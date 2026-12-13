"""U06-A: finite graph-proposal correction and target-consistent error contracts.

PyG graph scores are proposals, NOT posterior likelihoods. A future native worker
must expose a normalized support-preserving q; this module does not run PyG.
"""
from __future__ import annotations
import math, importlib.util
from .common import Refusal


def _law(seq, kind, *, n=None):
    if not isinstance(seq,(list,tuple)) or not seq or (n is not None and len(seq)!=n):
        raise Refusal('U06 missing '+kind+' law')
    a=[]
    for x in seq:
        if type(x) not in (int,float) or not math.isfinite(x) or x<0:
            raise Refusal('U06 '+kind+' contains invalid weight')
        a.append(float(x))
    if kind != 'likelihood' and not math.isclose(math.fsum(a),1.0,rel_tol=0,abs_tol=1e-12):
        raise Refusal('U06 '+kind+' must be normalized')
    return a


def corrected_graph_proposal(prior, likelihood, proposal):
    """Finite-support reference for importance correction of a graph proposal.

    q must retain support wherever prior*likelihood has positive mass. This is
    an exact *discrete probability identity*, not a native PyG implementation
    or an unbiased finite-particle posterior error bound.
    """
    p=_law(prior,'prior'); l=_law(likelihood,'likelihood',n=len(p));q=_law(proposal,'proposal',n=len(p))
    if any(a*b>0 and c<=0 for a,b,c in zip(p,l,q)):
        raise Refusal('U06 graph proposal drops target support')
    z=math.fsum(a*b for a,b in zip(p,l))
    if z<=0:raise Refusal('U06 zero evidence')
    ratios=[a*b/c if c else 0. for a,b,c in zip(p,l,q)]
    expected=math.fsum(qi*wi for qi,wi in zip(q,ratios))
    if not math.isclose(expected,z,rel_tol=1e-12,abs_tol=1e-12):
        raise Refusal('U06 internal proposal correction inconsistency')
    return {'schema':'U06_CORRECTED_FINITE_GRAPH_PROPOSAL_V1',
            'q':q,'target_over_q':ratios,
            'expected_evidence_from_q':expected,
            'exact_discrete_evidence':z,
            'posterior':[a*b/z for a,b in zip(p,l)],
            'graph_proposal_only_not_likelihood':True,
            'pyg_native_worker_qualified':False,
            'bounded_particle_error_proved':False}


def compose_error_chain(links, *, metric, target):
    """Triangle-bound transport only along *same-target*, certified links.

    Conflicting target/metric IDs, skipped intermediate representations and
    empirical errors are rejected; this does not certify a source's claims.
    """
    if metric not in ('TV','ABS_SCALAR') or not isinstance(target,str) or not target:
        raise Refusal('U06 unsupported target or error metric')
    if not isinstance(links,(list,tuple)) or not links or len(links)>12:
        raise Refusal('U06 invalid error-budget chain')
    last=None;total=0.
    for x in links:
        if not isinstance(x,dict) or set(x)!={'source','destination','metric','target','upper','certified'}:
            raise Refusal('U06 incomplete error link')
        if x['metric']!=metric or x['target']!=target or x['certified'] is not True:
            raise Refusal('U06 incompatible or empirical error source')
        if not isinstance(x['source'],str) or not isinstance(x['destination'],str) or x['source']==x['destination']:
            raise Refusal('U06 malformed error-link endpoints')
        if last is not None and x['source']!=last:
            raise Refusal('U06 error links do not form a chain')
        u=x['upper']
        if type(u) not in (int,float) or not math.isfinite(u) or u<0:
            raise Refusal('U06 invalid certified upper')
        total+=float(u);last=x['destination']
    if not math.isfinite(total):raise Refusal('U06 nonfinite budget')
    return {'schema':'U06_COMPOSABLE_ERROR_CHAIN_V1','metric':metric,'target':target,
            'from':links[0]['source'],'to':last,'upper':total,
            'admitted_only_as_sum_of_declared_certified_links':True,
            'total_error_certified_by_this_function':False}


def native_worker_gate(*,engine):
    """Do not report parity by silently substituting torch or networkx."""
    if engine not in ('GPYTORCH','PYG'):raise Refusal('U06 unknown native worker')
    module='gpytorch' if engine=='GPYTORCH' else 'torch_geometric'
    if importlib.util.find_spec(module) is None:
        raise Refusal('U06 '+engine+' native dependency not installed')
    raise Refusal('U06 '+engine+' native version/source/weights/evaluation unqualified')
