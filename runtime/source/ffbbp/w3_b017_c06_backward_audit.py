"""Independent recurrence-order *algorithm* audit of C06/B017 finite-q2 source.

The model kernel and observation source are shared with W3 forward enumerator,
so this is NOT an independent mathematical-law implementation or a ground truth
oracle. Tests forward-prediction, update and smoothed initial marginal using
factor reordering, and independent Algorithm B epoch likelihoods.
"""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
import math
from .common import Refusal
from .d24ad2_c06_q2_emitted import load,SOURCE_INDEX_ARCS,SOURCE_INDEX_INITIAL
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_selected_gaussian import selected_epoch_likelihood
from .e7_e3g_d11_mark_catalog import world_emission_signature, recursive_tuple

def audit(root):
    model,profile,epochs,index,content_sha,file_sha=load(Path(root))
    first=transition_row(model,None,2)
    if len(first)!=SOURCE_INDEX_INITIAL:raise Refusal('native oracle initial world mismatch')
    # Algorithm B source likelihoods cached once per distinct physical emission;
    # the same observed world signature may occur on thousands of legal arcs.
    source_B=[]
    for t,records in enumerate(index['entries']):
        seen={}
        for rec in records:
            for raw in rec['source_order_representative_worlds']:
                w=recursive_tuple(raw);signature=world_emission_signature(w,False)
                if signature not in seen:
                    seen[signature]=selected_epoch_likelihood(model,w,epochs[t],profile,'B')
        if len(seen)!=index['source_order_counts'][t]:
            raise Refusal('incomplete independent Algorithm B emission support')
        source_B.append(seen)
    # Chronological predict/update and reverse sum, without the original
    # W3 joint arcs accumulation or any of its posterior-report code.
    unnorm0={s:p*source_B[0][world_emission_signature(s,False)] for s,p in first}
    predicted=defaultdict(float)
    backward={}
    arcs=0
    for parent,prob0 in unnorm0.items():
        norm_evidence_successors=[]
        for child,p in transition_row(model,parent,2):
            arcs+=1
            predicted[child]+=prob0*p
            like_b=source_B[1][world_emission_signature(child,False)]
            norm_evidence_successors.append(p*like_b)
        backward[parent]=math.fsum(norm_evidence_successors)
    if arcs!=SOURCE_INDEX_ARCS:raise Refusal('native backward missing source arc support')
    numer={s:w*source_B[1][world_emission_signature(s,False)] for s,w in predicted.items()}
    Z=math.fsum(numer.values())
    z0=math.fsum(w*backward[s] for s,w in unnorm0.items())
    if not math.isfinite(Z) or Z<=0 or abs(Z-z0)>1e-11:raise Refusal('normalization/forward-backward mismatch')
    terms=defaultdict(float)
    for s,v in numer.items():
        n=len(s[0][2]);g=any(len(a)>1 for a in s[0][3]);f=s[0][0]
        terms[('terminal_count',n)]+=v
        terms[('group_field',g,f)]+=v
        terms[('field1',f)]+=v
    for s,w in unnorm0.items():
        terms[('field0',s[0][0])]+=w*backward[s]
    posterior={str(k):v/Z for k,v in sorted(terms.items(),key=lambda it:repr(it[0]))}
    return {'schema':'FFBBP_W3_B017_C06_BACKWARD_ALGORITHM_PARITY_V1',
      'case':'C06_B1_unavailable_unscheduled','claim':'SOFT_ONLY',
      'source_model_sha256':model.model_digest,'source_index_file_sha256':file_sha,
      'worlds_initial':len(first),'worlds_second':len(predicted),
      'arcs_full':arcs,'numerical_evidence':Z,'backward_evidence':z0,
      'smoothed_and_filtered_marginals':posterior,
      'calculation':'source B observation, forward alpha0/prediction/update and backward kernel action',
      'not_independent_mathematical_law':True,'not_full_continuous_beta_error_certificate':True,
      'decision':'ABSTAIN_SOURCE_MODEL_TRUTH_FULL_JOINT_NUMERICAL_AND_OPERATIONAL'}
