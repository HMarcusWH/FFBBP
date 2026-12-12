"""Exact finite kernel/observation quotient checks (not Lean certification).

Conceptual bridge to PermanssonLean's KernelIntertwines and path-law
pushforward theorems, with FFBBP's additional measurement-compatibility
obligation. The concrete Python check is exhaustive for finite Fraction laws.
This module does not import or prove the PermanssonLean theorems.
"""
from __future__ import annotations
from fractions import Fraction
from collections import defaultdict
from .common import Refusal


def rational(value):
    if isinstance(value, bool):raise Refusal('boolean is not rational probability')
    try:x=Fraction(value)
    except (TypeError,ValueError,OverflowError) as exc:raise Refusal('invalid rational probability') from exc
    if not 0<=x<=1:raise Refusal('rational probability must be within [0,1]')
    return x


def check_quotient(states, kernel, observations, mapping, *, interventions=None):
    """Test both Kq=qKbar (state compression) AND emitted-observation equality.

    K is indexed by states and returns a complete probability dictionary.
    Observation pmf must match exactly inside each quotient fiber. Every
    declared intervention gets the same test; equivalence under baseline
    alone is insufficient for intervention-invariant certificates.
    """
    states=tuple(states)
    if not states or len(set(states))!=len(states):raise Refusal('finite distinct states required')
    if set(mapping)!=set(states) or set(kernel)!=set(states) or set(observations)!=set(states):
        raise Refusal('kernel/observation/quotient state mismatch')
    def normalized_prob(rows,support,label):
        if set(rows)!=set(support):raise Refusal(f'{label} incomplete support')
        values={k:rational(v) for k,v in rows.items()}
        if sum(values.values())!=1:raise Refusal(f'{label} row not normalized')
        return values
    def evaluate(candidate):
        if set(candidate)!=set(states):raise Refusal('intervention kernel state mismatch')
        reduced={};witness=[]
        for s in states:
            row=normalized_prob(candidate[s],states,'transition')
            bucket=defaultdict(Fraction)
            for t,p in row.items():bucket[mapping[t]]+=p
            reduced[s]=dict(bucket)
            normalized_prob(observations[s],observations[s].keys(),'observation')
        groups={}
        for s in states:groups.setdefault(mapping[s],[]).append(s)
        for label,items in groups.items():
            a=items[0]
            for b in items[1:]:
                if reduced[a]!=reduced[b]:
                    witness.append({'type':'transition','fiber':str(label),'left':str(a),'right':str(b),
                                    'left_target':{str(k):str(v) for k,v in reduced[a].items()},
                                    'right_target':{str(k):str(v) for k,v in reduced[b].items()}})
                if {k:rational(v) for k,v in observations[a].items()} != {k:rational(v) for k,v in observations[b].items()}:
                    witness.append({'type':'observation','fiber':str(label),'left':str(a),'right':str(b)})
        answer={str(k):{str(b):str(v) for b,v in reduced[slist[0]].items()} for k,slist in groups.items()}
        return {'passes':not witness,'witnesses':witness,'reduced_transition_if_valid':answer if not witness else None}
    baseline=evaluate(kernel)
    inter={}
    for name,k in (interventions or {}).items():
        if not isinstance(name,str) or not name:raise Refusal('typed intervention id required')
        inter[name]=evaluate(k)
    return {'baseline':baseline,'interventions':inter,
            'joint_observation_transition_preservation':baseline['passes'] and all(x['passes'] for x in inter.values()),
            'claim_scope':'EXACT_FINITE_EXHAUSTIVE_CHECK; NO_LEAN_PROOF; NO_GENERAL_XI_CLOSURE'}
