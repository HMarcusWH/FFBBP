"""E7/E3G-B — bounded quadrature approximation of the actual B017 G prior.

This module, unlike E7/E3G-A, sums over endogenous interacting B017
birth/survival, field, group event, motion, continuous W and latent extent.
W is integrated with a *finite beta-quantile product quadrature*. This is
NOT an exact integral or a certified error bound. Conditional observations
are the unchanged E7/E3G-A selected Poisson-Gaussian Janossy law.

No E7 binary detection guarantees transfer, no source parameters are calibrated,
no general G posterior, no security-sensitive operational decisions. SOFT_ONLY.
"""
from __future__ import annotations
from collections import defaultdict
from functools import lru_cache
from itertools import product
from dataclasses import dataclass
from math import fsum, isfinite, prod
import numpy as np
from scipy.special import betaincinv
from .common import Refusal, BudgetExceeded, NumericInconclusive, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel, BridgeWorld
from .continuous_influence import _base_stub
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile,selected_epoch_likelihood,_validated

_SCHEMA='FFBBP_E7_E3G_B_G_POPULATION_QUADRATURE_V1'
_MAX_WORLDS=30000
_MAX_ARCS=200000

@lru_cache(maxsize=6)
def unit_gauss(order:int):
    if type(order) is not int or not 1<=order<=3:raise Refusal('quadrature order 1..3 only')
    roots,weights=np.polynomial.legendre.leggauss(order)
    nodes=tuple(float((x+1)/2) for x in roots)
    weights=tuple(float(x/2) for x in weights)
    if abs(fsum(weights)-1)>1e-14 or any(not 0<x<1 for x in nodes):
        raise NumericInconclusive('invalid quadrature base measure')
    return nodes,weights


def beta_quantiles(model:GaussianGroupBridgeModel,old,identifier,order):
    """Gauss-Legendre on uniform u transformed by the true B017 Beta CDF.

    At each transition: W_j=BetaQuantile(U_j | source alpha/beta), U_j~Unif(0,1).
    Quadrature weights are positive and sum to one. The transform's numerical
    accuracy is UNBOUNDED; this is an approximation of the continuous W law.
    """
    nodes,weights=unit_gauss(order)
    shapes=model.group.influence_shapes(None if old is None else old[0],identifier)
    rows=[]
    for a,b in shapes:
        vals=tuple(float(betaincinv(a,b,u)) for u in nodes)
        if any(not isfinite(x) or not 0<x<1 for x in vals):
            raise NumericInconclusive('beta quantile is not strictly interior')
        rows.append(tuple(zip(vals,weights)))
    return tuple(((x,y),wx*wy) for (x,wx),(y,wy) in product(*rows))


def _bounded_model(model,profile,epochs,order):
    if not isinstance(model,GaussianGroupBridgeModel) or not isinstance(profile,SelectedGaussianProfile):
        raise Refusal('registered G model and selected source profile required')
    b=model.group.base
    if (b.max_live,b.max_ever_born) not in ((1,1),(2,2)) or b.max_births_per_epoch<1:
        raise Refusal('bounded Phase B oracle permits one or two total entities only')
    if b.max_live==2 and order!=1:
        raise Refusal('two-entity interacting group reference requires order-one quadrature')
    if b.site_count!=2 or len(b.field_values)!=2 or model.observation.E!=2 or model.observation.M!=1:
        raise Refusal('bounded two-site two-field two-extent one-dimensional G fixture only')
    if type(order) is not int or not 1<=order<=3:raise Refusal('quadrature order unsupported')
    if not isinstance(epochs,(list,tuple)) or not 1<=len(epochs)<=2:
        raise Refusal('one or two physical epochs; no higher-horizon certificate')
    if len(profile.sensors)!=2 or set(profile.sensors)!=set(model.observation.sensors):
        raise Refusal('two complete declared source profiles required')
    prev=None;ids=frozenset();origins=frozenset()
    for t,ep in enumerate(epochs):
        if not isinstance(ep,SelectedGaussianEpoch) or ep.epoch.epoch!=t:raise Refusal('contiguous zero-based epochs')
        ids,origins=_validated(model,ep,profile,prev,ids,origins)
        prev=ep.epoch
    unit_gauss(order)


def transition_row(model:GaussianGroupBridgeModel,old:BridgeWorld|None,order:int):
    """Probability row on QUADRATURE finite worlds, not exact continuous G.

    Actual normalized B017 field/population/group/site transition, independent
    Beta-quantile W quadrature per survivor or birth, and original extent
    site-specific prior/transition. No model conditional law is replaced with
    uniform/artificial two-path weights.
    """
    model.validate_world(old)
    base=model.group.base
    stub=_base_stub(model.group,None if old is None else old[0])
    frow=base.field_initial if old is None else base.field_transition[old[0][0]]
    next_id=0 if old is None else old[0][1]
    rows=defaultdict(float)
    terms=0
    for field,fp in enumerate(frow):
        if not fp:continue
        for survivors,births,pp in base.population_kernel(stub):
            if not pp:continue
            ids=tuple(sorted(tuple(survivors)+tuple(range(next_id,next_id+births))))
            for event,groups,gp in base.group_kernel(stub,ids):
                if not gp:continue
                choices=[beta_quantiles(model,old,i,order) for i in ids]
                for draws in product(*choices):
                    ws=tuple(x[0] for x in draws);wprob=prod(x[1] for x in draws)
                    spatial=model.group.spatial_kernel(None if old is None else old[0],ids,groups,field,ws)
                    for sites,sp in spatial:
                        core=(field,next_id+births,tuple((i,s,w) for i,s,w in zip(ids,sites,ws)),groups)
                        extent_rows=model.extent_rows(old,core)
                        for ext in product(*(tuple(enumerate(row)) for row in extent_rows)):
                            terms+=1
                            if terms>_MAX_ARCS:raise BudgetExceeded('G quadrature transition cap')
                            modes=tuple(z for z,p in ext)
                            exprob=prod(p for z,p in ext)
                            state=(core,tuple(zip(ids,modes)))
                            rows[state]+=fp*pp*gp*wprob*sp*exprob
    total=fsum(rows.values())
    if abs(total-1)>1e-10:raise NumericInconclusive(f'G quadrature transition normalization {total}')
    if len(rows)>_MAX_WORLDS:raise BudgetExceeded('G quadrature number of worlds cap')
    # Deterministic order independent of hash-table iteration.
    return tuple((state,p) for state,p in sorted(rows.items()) if p>0)


def filter_population(model:GaussianGroupBridgeModel,epochs,profile,order=2):
    """Finite Beta-quantile approximation of posterior G world distribution.

    Transitions integrated once per physical epoch; selected shared sensor
    nuisance integrated once per epoch in Phase A emission. Does not condition
    on a supplied true G path, unlike the previous Phase A release.
    """
    _bounded_model(model,profile,epochs,order)
    prior={None:1.0}
    outcomes=[]
    normalization=1.0
    transition_counts=[]
    for t,ep in enumerate(epochs):
        nxt=defaultdict(float);arcs=0
        for old,p in sorted(prior.items(),key=lambda x:repr(x[0])):
            if not p:continue
            for new,tr in transition_row(model,old,order):
                arcs+=1
                if arcs>_MAX_ARCS:raise BudgetExceeded('G complete filter transition cap')
                observation=selected_epoch_likelihood(model,new,ep,profile,'A')
                nxt[new]+=p*tr*observation
        evidence=fsum(nxt.values())
        if not isfinite(evidence) or evidence<=0:raise NumericInconclusive('zero or invalid G evidence')
        normalization*=evidence
        if not isfinite(normalization) or normalization<=0:raise NumericInconclusive('G total evidence underflow')
        prior={world:value/evidence for world,value in nxt.items() if value>0}
        if len(prior)>_MAX_WORLDS:raise BudgetExceeded('G posterior discrete-state cap')
        if abs(fsum(prior.values())-1)>1e-10:raise NumericInconclusive('G filtering posterior mass')
        alive=fsum(v for w,v in prior.items() if len(w[0][2])>0)
        field1=fsum(v for w,v in prior.items() if w[0][0]==1)
        two=fsum(v for w,v in prior.items() if len(w[0][2])==2)
        grouped=fsum(v for w,v in prior.items() if any(len(group)==2 for group in w[0][3]))
        wt1=fsum(v*w[0][2][0][2][0] for w,v in prior.items() if w[0][2])
        wt2=fsum(v*w[0][2][0][2][1] for w,v in prior.items() if w[0][2])
        outcomes.append({'epoch':t,'incremental_evidence':evidence,'state_count':len(prior),
              'posterior_live_entity':alive,'posterior_two_entities':two,
              'posterior_grouped_pair':grouped,'posterior_field_index_one':field1,
              'posterior_W_means_given_live':[wt1/alive,wt2/alive] if alive>0 else None})
        transition_counts.append(arcs)
    return {'schema':_SCHEMA,'claim':'SOFT_ONLY', 'quadrature_order':order,
         'model_digest':model.model_digest,'profile_digest':digest(profile.to_dict()),
         'observation_digest':digest([x.to_dict() for x in epochs]),
         'epochs':len(epochs),'evidence_density':normalization,'epoch_summaries':outcomes,
         'transition_arcs':transition_counts,
         'G_birth_death_motion_field_group_W_extent_integrated':'FINITE_QUADRATURE_APPROXIMATION',
         'source_B017_prior_exact_continuous_W_integral':False,
         'numerically_certified_quadrature_error':False,
         'field_or_group_real_world_qualification':False,
         'decision':'ABSTAIN_UNQUALIFIED_CONTINUOUS_G_QUADRATURE_AND_SOURCE_PROVENANCE'}


def from_scenario(scenario):
    if not isinstance(scenario,dict) or set(scenario)!={'schema','research_claim','model','profile','epochs','quadrature_order'} or scenario['schema']!='FFBBP_E7_E3G_B_INPUT_V1' or scenario['research_claim']!='SOFT_ONLY':
        raise Refusal('exact Phase B observation-only scenario schema required')
    if type(scenario['quadrature_order']) is not int:raise Refusal('quadrature order integer required')
    return filter_population(GaussianGroupBridgeModel.from_dict(scenario['model']),
         tuple(SelectedGaussianEpoch.from_dict(x) for x in scenario['epochs']),
         SelectedGaussianProfile.from_dict(scenario['profile']),scenario['quadrature_order'])
