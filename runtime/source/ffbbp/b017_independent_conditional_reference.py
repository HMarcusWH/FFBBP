"""Independent *source-law* reconstruction of selected B017 conditional paths.

Re-derives the frozen B017 conditional two-epoch finite-q2 law from model parameters,
without importing the source `transition_row`, `beta_quantiles`, `population_kernel`,
`group_kernel`, `spatial_kernel`, `target_rates`, `selected_epoch_likelihood` or
`_sensor_density`. A distinct recurrence/Janossy decomposition tests the source's
implementation for a *fixed X0 parent* (and optionally for its initial prior).

This is NOT an independent proof that source parameters are physically correct,
nor a Beta inverse quantile error certificate. The full_frozen_finite_q2_joint
function enumerates all 1,153,156 source-model arcs for two frozen cases and
returns supported marginal summaries, not a materialized joint distribution
or a universal continuous-W posterior oracle. The q2 quantiles still use SciPy betaincinv for numerical
compatibility and therefore are not independently certified exact-real values.
PRIVATE / SOFT_ONLY / SYNTHETIC. No operational attribution or hard decisions.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from itertools import product
from math import exp, factorial, fsum, isfinite, log, pi, sqrt
from pathlib import Path
import hashlib
import json
import math

import numpy as np
from scipy.special import betaincinv

from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile

MODEL_DIGEST = 'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE_DIGEST = '4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
PROTOCOL_SHA = 'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
CASE_DIGESTS = {
    'C06_B1_unavailable_unscheduled': 'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
    'C08_B1_shift_minus025': '52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161',
}


def case_from_frozen_protocol(path: str | Path, case_id: str):
    """Refuse any mutated protocol, changed case, or insufficient opportunity lineage."""
    if case_id not in CASE_DIGESTS:
        raise Refusal('unadmitted original-model selected case')
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != PROTOCOL_SHA:
        raise Refusal('original D24R bytes do not match source authority')
    protocol = json.loads(data)
    records = [x for x in protocol['cases'] if x['id'] == case_id]
    if len(records) != 1:
        raise Refusal('case missing or duplicated')
    record = records[0]
    model = GaussianGroupBridgeModel.from_dict(record['model'])
    profile = SelectedGaussianProfile.from_dict(record['profile'])
    epochs = tuple(SelectedGaussianEpoch.from_dict(x) for x in record['epochs'])
    if (model.model_digest, digest(profile.to_dict()), digest([x.to_dict() for x in epochs])) != (MODEL_DIGEST, PROFILE_DIGEST, CASE_DIGESTS[case_id]):
        raise Refusal('frozen scientific identity mismatch')
    if len(epochs) != 2 or [e.epoch.epoch for e in epochs] != [0, 1]:
        raise Refusal('frozen case must have two physical epochs')
    event_ids, raw_origins = set(), set()
    for e in epochs:
        opportunities = e.epoch.opportunities
        if len(opportunities) != 2 or {x.sensor_id for x in opportunities} != {'A', 'B'}:
            raise Refusal('two-sensor source opportunity coverage mismatch')
        for op in opportunities:
            physical_origin = op.raw_origin_sha256 or op.source_sha256
            if (op.event_id in event_ids or physical_origin in raw_origins or
                    op.partition != 'EXPERIMENT' or op.calibration_id not in ('synthetic-not-authenticated','D24R-PREREG-SYNTHETIC')):
                raise Refusal('duplicate source or changed evidence role')
            event_ids.add(op.event_id)
            raw_origins.add(physical_origin)
    return model, profile, epochs


def _softmax_raw(weighted):
    d = fsum(w for _, w in weighted)
    if not isfinite(d) or d <= 0:
        raise Refusal('independent kernel normalization failure')
    return tuple((x, w / d) for x, w in weighted if w > 0)


def _population(base, previous):
    """Direct Bernoulli×truncated-Poisson×Gibbs enumeration, independent of source kernel."""
    old = () if previous is None else previous[0][2]
    old_groups = () if previous is None else previous[0][3]
    next_birth = 0 if previous is None else previous[0][1]
    rows = []
    for alive in product((False, True), repeat=len(old)):
        survivors = tuple(x[0] for x, yes in zip(old, alive) if yes)
        survival_prob = math.prod(base.survival_by_site[x[1]] if yes else 1-base.survival_by_site[x[1]]
                                 for x, yes in zip(old, alive))
        max_births = min(base.max_births_per_epoch, base.max_live-len(survivors), base.max_ever_born-next_birth)
        survived_old_pairs = sum(sum(i in survivors for i in b)*(sum(i in survivors for i in b)-1)//2 for b in old_groups)
        for newborn_count in range(max_births+1):
            n = len(survivors) + newborn_count
            score = survival_prob * base.birth_rate**newborn_count / factorial(newborn_count)
            score *= exp(base.population_coupling * (n*(n-1)//2 + survived_old_pairs))
            if score:
                rows.append(((survivors, newborn_count), score))
    return _softmax_raw(rows)


def _groups(base, previous, ids):
    """Explicit one-/two-entity group split/merge algebra for frozen B017 caps."""
    if len(ids) > 2:
        raise Refusal('independent reference permits at most two living entities')
    old = () if previous is None else previous[0][3]
    pieces = []
    for block in old:
        part = tuple(i for i in block if i in ids)
        if part:
            pieces.append(part)
    accounted = {i for part in pieces for i in part}
    pieces.extend((i,) for i in ids if i not in accounted)
    base_partition = tuple(sorted(tuple(sorted(x)) for x in pieces))
    split = tuple((i,) for i in ids) if len(ids) == 2 and len(base_partition) == 1 else None
    merged = (tuple(ids),) if len(ids) == 2 and len(base_partition) == 2 else None
    stay, splitweight, mergeweight = base.group_event_weights
    weights = defaultdict(float)
    weights[base_partition] += stay
    weights[split if split is not None else base_partition] += splitweight
    weights[merged if merged is not None else base_partition] += mergeweight
    return _softmax_raw([(part, w) for part, w in sorted(weights.items())])


def _quantile_rows(model, previous, entity_id):
    """Q2 nodes, shared numeric primitive only; no independent quantile error certificate."""
    group = model.group
    prev = {} if previous is None else {i:w for i, _, w in previous[0][2]}
    ab = []
    for j in (0, 1):
        alpha, beta = group.beta_initial[j]
        if entity_id in prev:
            alpha += group.persistence[j] * prev[entity_id][j]
            beta += group.persistence[j] * (1-prev[entity_id][j])
        ab.append((alpha, beta))
    roots, weights = np.polynomial.legendre.leggauss(2)
    nodes = tuple((float(r+1)/2,float(w/2)) for r,w in zip(roots,weights))
    rows = []
    for x, y in product(nodes,nodes):
        pair = (float(betaincinv(*ab[0],x[0])), float(betaincinv(*ab[1],y[0])))
        rows.append((pair, x[1]*y[1]))
    return tuple(rows)


def _sites(base, previous, ids, part, field, weights):
    old_sites = {} if previous is None else {i:s for i,s,_ in previous[0][2]}
    potentials = []
    for sites in product(range(base.site_count), repeat=len(ids)):
        likelihood = 1.0
        for i, site, w in zip(ids, sites, weights):
            likelihood *= (base.motion_transition[old_sites[i]][site] if i in old_sites
                           else base.birth_site[site])
            response = sum(x*y for x,y in zip(base.field_values[field],w))
            likelihood *= exp(base.field_motion_gain*response*(2*site/max(1,base.site_count-1)-1))
        for a in range(len(ids)):
            for b in range(a+1,len(ids)):
                if sites[a] == sites[b]:
                    together = any(ids[a] in block and ids[b] in block for block in part)
                    likelihood *= exp(base.group_motion_coupling if together else base.nongroup_motion_coupling)
        potentials.append((sites,likelihood))
    return _softmax_raw(potentials)


def _extents(model, previous, ids, sites):
    old = {} if previous is None else dict(previous[1])
    for choices in product(*[tuple(enumerate(model.extent_transition_by_site[site][old[i]] if i in old
                                                 else model.extent_initial_by_site[site]))
                             for i,site in zip(ids,sites)]):
        yield tuple((i,extent) for i,(extent,_) in zip(ids, choices)), math.prod(prob for _,prob in choices)


def reconstructed_row(model, previous=None):
    """Independent discrete finite-q2 model row, maintaining birth IDs and group/extent states."""
    base = model.group.base
    if (base.max_live,base.max_ever_born,base.site_count,len(base.field_values),model.observation.E,model.observation.M)!=(2,2,2,2,2,1):
        raise Refusal('exact frozen two-site original-model shape required')
    field_probs = base.field_initial if previous is None else base.field_transition[previous[0][0]]
    next_birth = 0 if previous is None else previous[0][1]
    mass = defaultdict(float)
    for field,fp in enumerate(field_probs):
        if not fp: continue
        for (survivors, new_births), pp in _population(base, previous):
            ids = tuple(sorted(survivors + tuple(range(next_birth,next_birth+new_births))))
            w_candidates = [_quantile_rows(model,previous,i) for i in ids]
            for part,gp in _groups(base,previous,ids):
                for drawn in product(*w_candidates):
                    ww = tuple(x[0] for x in drawn)
                    qw = math.prod(x[1] for x in drawn)
                    for sites,sp in _sites(base, previous, ids, part, field, ww):
                        state_core = (field,next_birth+new_births,tuple((i,s,w) for i,s,w in zip(ids,sites,ww)),part)
                        for ext,ep in _extents(model,previous,ids,sites):
                            if ep:
                                mass[(state_core,ext)] += fp*pp*gp*qw*sp*ep
    total = fsum(mass.values())
    if abs(total-1)>1e-11:
        raise Refusal('independent conditional transition is not normalized')
    return mass


def _scalar_gaussian(mark,mean,var):
    if not (var>0 and isfinite(var)):
        raise Refusal('invalid scalar Gaussian parameter')
    return exp(-0.5*(mark-mean)**2/var)/sqrt(2*pi*var)


def _sensor_parts(model, profile, e, state, sign, sid):
    """A distinct marked-Poisson origin expansion rather than source's likelihood routine."""
    opportunity = next(o for o in e.epoch.opportunities if o.sensor_id == sid)
    status = e.status(sid)
    if status == 'UNAVAILABLE':
        return (('UNAVAILABLE',1.0),)
    if status not in ('ACTIVE','SCHEDULED_MISSING'):
        raise Refusal('unsupported observation availability')
    sensor = model.observation.sensors[sid]
    sensor_profile = profile.sensors[sid]
    g = 1 + sign*sensor_profile.relative_count_gain
    if g <= 0:
        raise Refusal('nonpositive shared-nuisance count modulation')
    comps = [('CLUTTER',g*float(sensor['clutter_rate']),float(sensor['clutter_mean'][0]),float(sensor['clutter_covariance'][0][0]))]
    field = state[0][0]
    for ident,site,w in state[0][2]:
        extent = dict(state[1])[ident]
        idx = site*model.observation.E + extent
        response = sum(x*y for x,y in zip(model.group.base.field_values[field],w))
        rate = g*float(sensor['rates'][idx])*exp(model.field_return_gain*response)
        comps.append((f'ENTITY_{ident}',rate,float(sensor['means'][idx][0]),float(sensor['covariances'][idx][0][0])))
    zero = exp(-fsum(rate for _,rate,_,_ in comps))
    if status == 'SCHEDULED_MISSING':
        if opportunity.marks:
            raise Refusal('scheduled missing cannot contain marks')
        p = (1-sensor_profile.report_nonempty)*(1-zero)+(1-sensor_profile.report_empty)*zero
        return (('SCHEDULED_MISSING',p),)
    if len(opportunity.marks)==0:
        return (('OBSERVED_EMPTY',sensor_profile.report_empty*zero),)
    if len(opportunity.marks)!=1 or len(opportunity.marks[0])!=1:
        raise Refusal('independent reference supports one scalar mark only')
    y = opportunity.marks[0][0]
    return tuple((label,sensor_profile.report_nonempty*zero*rate*
                  _scalar_gaussian(y,mu+sign*sensor_profile.mark_bias[0],var))
                 for label,rate,mu,var in comps)


def _epoch_components(model, profile, epoch, state):
    rho = profile.shared_state_probability
    for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if prior <= 0: continue
        for a,b in product(_sensor_parts(model,profile,epoch,state,sign,'A'),
                           _sensor_parts(model,profile,epoch,state,sign,'B')):
            mass = prior*a[1]*b[1]
            if mass:
                yield (sign,f'A:{a[0]}|B:{b[0]}'),mass


def independent_epoch_likelihood(model,profile,epoch,state):
    return fsum(p for _,p in _epoch_components(model,profile,epoch,state))


def conditional_joint(model,profile,epochs,parent):
    """Full original-model finite-q2 *conditional-on-X0* posterior, all named latent blocks."""
    if len(epochs)!=2:
        raise Refusal('two epochs required')
    old_terms = tuple(_epoch_components(model,profile,epochs[0],parent))
    l0=fsum(v for _,v in old_terms)
    if l0<=0:raise Refusal('positive initial observation likelihood required')
    next_row = reconstructed_row(model,parent)
    total=0.0
    initial_nuisance = defaultdict(float)
    terminal_nuisance = defaultdict(float)
    count = defaultdict(float)
    group_field=defaultdict(float)
    mark_origin=defaultdict(float)
    influence=[0.0,0.0]
    live_mass=0.0
    joint_entries=0
    entries=[]
    for next_state,pred in next_row.items():
        new_terms=tuple(_epoch_components(model,profile,epochs[1],next_state))
        path_obs=fsum(q for _,q in new_terms)
        mass = pred*l0*path_obs
        if not mass:continue
        entries.append(mass)
        total+=mass
        count[len(next_state[0][2])] += mass
        g=(any(len(x)>1 for x in next_state[0][3]),next_state[0][0])
        group_field[g] += mass
        for (sign0,origin0),prior0 in old_terms:
            for (sign1,origin1),prior1 in new_terms:
                piece=pred*prior0*prior1
                initial_nuisance[sign0]+=piece
                terminal_nuisance[sign1]+=piece
                mark_origin[origin1]+=piece
                joint_entries+=1
        for _,_,w in next_state[0][2]:
            influence[0]+=mass*w[0]
            influence[1]+=mass*w[1]
            live_mass+=mass
    z=fsum(entries)
    if not isfinite(z) or z<=0 or abs(z-total)>1e-10:
        raise Refusal('nonpositive conditional posterior normalizer')
    if abs(fsum(count.values())/z-1)>2e-12:
        raise Refusal('conditional posterior not normalized')
    convert=lambda m: {str(k):v/z for k,v in sorted(m.items(),key=lambda x:repr(x[0]))}
    return {'schema':'FFBBP_B017_FROZEN_MODEL_INDEPENDENT_CONDITIONAL_Q2_V1',
            'claim':'SOFT_ONLY','source_model_sha256':MODEL_DIGEST,
            'sampled_or_simplified_generating_law':False,
            'full_source_initial_prior_integrated':False,
            'conditioned_on_exact_initial_world':True,
            'q2_nodes_numerically_independent_of_SciPy':False,
            'complete_continuous_beta_error_certified':False,
            'decision':'ABSTAIN_UNCONDITIONAL_FULL_JOINT_AND_OPERATIONAL',
            'conditional_evidence':z,'conditional_children':len(next_row),
            'joint_sign_origin_terms':joint_entries,
            'terminal_count':convert(count),
            'terminal_group_field':convert(group_field),
            'initial_nuisance':convert(initial_nuisance),
            'terminal_nuisance':convert(terminal_nuisance),
            'terminal_origin':convert(mark_origin),
            'mean_W_given_live': [x/live_mass for x in influence] if live_mass else None}


def full_frozen_finite_q2_joint(model, profile, epochs, *, max_arcs=1153156):
    """Enumerate the entire two-epoch frozen original B017 q2 physical history.

    Independent from source transition_row and selected_epoch_likelihood. Unlike the
    conditional reference, both X0 and X1 are integrated. This *is* a full finite
    q2 source-model posterior on the admitted C06/C08 support, NOT a continuous-W
    reference, validated real-world law, or a globally certified numeric result.
    """
    if model.model_digest!=MODEL_DIGEST or digest(profile.to_dict())!=PROFILE_DIGEST:
        raise Refusal('not the frozen original B017 model/profile')
    if len(epochs)!=2 or digest([ep.to_dict() for ep in epochs]) not in CASE_DIGESTS.values():
        raise Refusal('not the admitted original D24R C06/C08 observation case')
    if max_arcs != 1153156:
        raise Refusal('unapproved original finite-q2 computational support')
    prior = reconstructed_row(model)
    if len(prior)!=1058:
        raise Refusal('original model prior cardinality/support not recovered')

    emission_caches=[{},{}]
    def emission(time,world):
        core,ex=world
        exmap=dict(ex)
        key=(core[0],tuple((ident,site,w,exmap[ident]) for ident,site,w in core[2]))
        cache=emission_caches[time]
        if key not in cache:
            terms=tuple(_epoch_components(model,profile,epochs[time],world))
            like=fsum(p for _,p in terms)
            if not isfinite(like) or like<=0:raise Refusal('nonpositive source emission')
            bysign=defaultdict(float);byorigin=defaultdict(float)
            for (u,origin),prob in terms:
                bysign[u]+=prob
                byorigin[origin]+=prob
            cache[key]=(like,{k:v/like for k,v in bysign.items()},
                             {k:v/like for k,v in byorigin.items()})
        return cache[key]

    mass_chunks=[]
    field_groups=defaultdict(float)
    terminal_counts=defaultdict(float)
    initial_counts=defaultdict(float)
    count_history=defaultdict(float)
    nuisance0=defaultdict(float);nuisance1=defaultdict(float)
    mark_origins=defaultdict(float)
    wsum=[0.0,0.0];living_weight=0.0
    arcs=0
    for old,p0 in prior.items():
        l0,sign0,_=emission(0,old)
        row = reconstructed_row(model,old)
        arc_masses=[]
        for new,tr in row.items():
            arcs+=1
            if arcs>max_arcs:raise Refusal('too many original physical arcs')
            l1,sign1,orig1=emission(1,new)
            mass=p0*l0*tr*l1
            if not isfinite(mass) or mass<=0:
                raise Refusal('nonfinite/zero original-model path probability')
            arc_masses.append(mass)
            n0=len(old[0][2]);n1=len(new[0][2])
            terminal_counts[n1]+=mass
            initial_counts[n0]+=mass
            count_history[(n0,n1)]+=mass
            field_groups[(any(len(b)>1 for b in new[0][3]),new[0][0])]+=mass
            for sign,p in sign0.items():nuisance0[sign]+=mass*p
            for sign,p in sign1.items():nuisance1[sign]+=mass*p
            for origin,p in orig1.items():mark_origins[origin]+=mass*p
            for ident,site,w in new[0][2]:
                wsum[0]+=mass*w[0];wsum[1]+=mass*w[1];living_weight+=mass
        mass_chunks.append(fsum(arc_masses))
    if arcs!=max_arcs:raise Refusal('incomplete source physical arc support')
    evidence=fsum(mass_chunks)
    if evidence<=0 or not isfinite(evidence):raise Refusal('invalid normalizer')
    def normalized(d):return {str(k):v/evidence for k,v in sorted(d.items(),key=lambda x:repr(x[0]))}
    output={
        'schema':'FFBBP_B017_ORIGINAL_FULL_FINITE_Q2_INDEPENDENT_REFERENCE_V1',
        'claim':'SOFT_ONLY',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([e.to_dict() for e in epochs]),
        'source_protocol_sha256':PROTOCOL_SHA,
        'full_original_two_epoch_finite_q2_support':True,
        'independently_recomputed_structural_and_Janossy_factor_paths':True,
        'shared_quantile_numeric_primitive': 'scipy.special.betaincinv',
        'q2_nodes_numeric_error_certified':False,
        'complete_continuous_beta_error_certified':False,
        'external_calibration_validated':False,
        'operational_claim_permitted':False,
        'decision':'SOFT_ONLY_SOURCE_CONDITIONAL_FINITE_Q2_ONLY',
        'initial_states':len(prior),'transition_arcs':arcs,
        'source_model_evidence':evidence,
        'terminal_count':normalized(terminal_counts),
        'initial_count':normalized(initial_counts),
        'count_transition':normalized(count_history),
        'terminal_group_field':normalized(field_groups),
        'nuisance_u0':normalized(nuisance0),
        'nuisance_u1':normalized(nuisance1),
        'terminal_origin':normalized(mark_origins),
        'mean_terminal_response_weight_per_living_entity':[x/living_weight for x in wsum],
        'independent_emission_cache_rows':[len(a) for a in emission_caches],
    }
    for field in ('terminal_count','initial_count','terminal_group_field','nuisance_u0','nuisance_u1','terminal_origin'):
        if abs(fsum(output[field].values())-1)>2e-10:
            raise Refusal('unnormalized '+field)
    return output
