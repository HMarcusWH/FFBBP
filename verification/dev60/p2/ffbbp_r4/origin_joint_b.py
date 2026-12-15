"""Reference B joint origins via independent COMPLETE mark-count convolution.

No call to Reference A's record-index injection, origin coefficients, or
forward/backward messages. For each physical state, generate normalized per-
object target mark-multiset choices, subtract their mark counts from the
observed total, and evaluate independent clutter-count probabilities. Then
integrate the single shared nuisance z across all sensor reports.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from math import factorial, prod
from .model import ABSENT, ModelError, prob
from .reference_b import solve_b, scan_factor_b


def sensor_origin_coefficients_b(world, sensor, marks, h, z, xs):
    """Return per-label multiset signatures and exact target/clutter coefficient."""
    observed = Counter(marks)
    choices_per_label = []
    alphabet = tuple(sensor.clutter)
    for x in xs:
        if x == ABSENT:
            choices_per_label.append(((None,Q(1)),))
        elif sensor.extended is not None:
            choices_per_label.append(tuple((returns, prob(weight)) for
                   (hh,zz,xx,returns),weight in sensor.extended.items()
                   if (hh,zz,xx)==(h,z,x)))
        else:
            d = prob(sensor.detect[h,z,x])
            choices_per_label.append(
                (((),1-d),) + tuple(((k,), d*prob(sensor.emission[h,z,x,k])) for k in alphabet))
    result = defaultdict(lambda: Q(0))
    for picked in product(*choices_per_label):
        signature=tuple(returns for returns,p in picked)
        target_mass=prod((p for returns,p in picked),start=Q(1))
        if not target_mass:continue
        counts=Counter(k for returns in signature if returns is not None for k in returns)
        if any(counts[k]>observed[k] for k in counts):continue
        nuisance_clutter=Q(1)
        for k in alphabet:
            n=observed[k]-counts[k]
            nuisance_clutter*=prob(sensor.clutter[k])**n/factorial(n)
        coefficient=target_mass*nuisance_clutter
        if coefficient:result[signature]+=coefficient
    return dict(result)


def scan_origin_coefficients_b(world, epoch, state):
    h,xs=state
    if not world.state_valid(state):raise ModelError('INVALID_PHYSICAL_STATE')
    posterior=defaultdict(lambda: Q(0))
    observed=sorted((o for o in epoch if o.status=='observed'), key=lambda o:o.sensor)
    for z in world.nuisances:
        base=prob(world.nuisance_prior[z])
        for opp in epoch:
            if opp.status=='scheduled_missing':
                base*=prob(world.sensor(opp.sensor).missing[h,z])
            elif opp.status=='observed':
                base*=1-prob(world.sensor(opp.sensor).missing[h,z])
            elif opp.status!='unavailable':
                raise ModelError('INVALID_OPPORTUNITY_STATUS')
        if not base:continue
        by_sensor=[(o.sensor,sensor_origin_coefficients_b(
            world,world.sensor(o.sensor),o.marks,h,z,xs)) for o in observed]
        combinations=[tuple(item.items()) for name,item in by_sensor]
        for selected in product(*combinations):
            k=tuple((name,sign) for (name,_),(sign,v) in zip(by_sensor,selected))
            mass=base*prod((v for sign,v in selected),start=Q(1))
            if mass:posterior[(z,k)]+=mass
    return dict(posterior)


def epoch_joint_posterior_b(world,epochs):
    sol=solve_b(world,epochs)
    output=[]
    for t,epoch in enumerate(epochs):
        entries={}
        for state,sp in sol['smoothed'][t].items():
            if not sp:continue
            ref=scan_factor_b(world,epoch,state)
            if not ref:raise ModelError('POSITIVE_STATE_ZERO_SCAN_MASS_REFUSE')
            # Independent origin-count convolution, NOT Ref A's record assignment.
            for originkey, mass in scan_origin_coefficients_b(world,epoch,state).items():
                entries[(state,)+originkey]=entries.get((state,)+originkey,Q(0))+sp*mass/ref
        if sum(entries.values(),Q(0))!=1:
            raise ModelError('JOINT_EPOCH_NORMALIZATION_REFUSE')
        output.append(entries)
    return tuple(output)


def history_joint_posterior_b(world, epochs, max_entries=20000):
    if type(max_entries) is not int or max_entries<1:
        raise ModelError('INVALID_JOINT_HISTORY_BUDGET')
    b=solve_b(world,epochs)
    # Cache p(z, full-origin signatures | state, scan).
    probabilities={}
    for t, epoch in enumerate(epochs):
        for state in b['smoothed'][t]:
            norm=scan_factor_b(world,epoch,state)
            if norm==0:continue
            distributions=scan_origin_coefficients_b(world,epoch,state)
            if sum(distributions.values(),Q(0))!=norm:
                raise ModelError('ORIGIN_PARTITION_MASS_REFUSE')
            probabilities[(t,state)]=tuple((k,p/norm) for k,p in distributions.items() if p)
    size=0
    for path,weight in b['paths'].items():
        if not weight:continue
        try:
            choices=[probabilities[t,state] for t,state in enumerate(path)]
        except KeyError as exc:
            raise ModelError('POSITIVE_PATH_ZERO_SCAN_MASS_REFUSE') from exc
        size+=prod(len(c) for c in choices)
        if size>max_entries:
            raise ModelError('JOINT_HISTORY_BUDGET_EXCEEDED')
    result={}
    for path,weight in b['paths'].items():
        if not weight:continue
        cells=(probabilities[t,state] for t,state in enumerate(path))
        for selection in product(*cells):
            origin_path=tuple(key for key,value in selection)
            value=weight*prod((value for key,value in selection),start=Q(1))
            if value:result[(path,origin_path)] = value
    if sum(result.values(),Q(0))!=1 or len(result)>max_entries:
        raise ModelError('JOINT_HISTORY_NORMALIZATION_REFUSE')
    return result
