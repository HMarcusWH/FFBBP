"""Checks that the declared precision and discrete report fields are actually verified."""
from fractions import Fraction as F
import random
import pytest
from ffbbp import dev59_budget as b


def reveal(q,i):
    return b.CellObservation(q.binding,q.target_sha256,i,q.likelihoods[i][0],q.observables[i][0])


def fixed():
    return b.FiniteQuery('case','0'*64,['2/3','1/3'],[(1,1),(1,1)],[(0,0),(1,1)],[1,1])


@pytest.mark.parametrize('bad_steps', (1,64))
def test_grid_must_match_declared_steps(bad_steps):
    q=fixed()
    r=b.allocate([q],reveal,budget=0,steps=65-bad_steps)
    r['steps']=bad_steps
    with pytest.raises(b.AllocationRefusal):
        b.verify_allocation([q],r)


@pytest.mark.parametrize('field', ('evaluated_cells','limits','cache_delta'))
def test_discrete_receipt_fields_are_typed_and_possible(field):
    q=fixed()
    r=b.allocate([q],reveal,budget=1,steps=3)
    if field=='evaluated_cells':
        r[field][0][0]=False
    elif field=='limits':
        r[field]['release_authorized']=0
    else:
        r[field]['evictions']=100000
    with pytest.raises(b.AllocationRefusal):
        b.verify_allocation([q],r)


def test_cut_after_observation_must_have_the_declared_precision():
    q=b.FiniteQuery('case','1'*64,['2/3','1/3'],[(1,1),(1,1)],[(0,1),(0,1)],[1,1])
    # The initial interval can also reveal a changed grid. Preserve it here.
    fine=b.allocate([q],reveal,budget=1,steps=16)
    coarse=b.allocate([q],reveal,budget=1,steps=4)
    for k in ('initial','steps'):
        coarse[k]=fine[k]
    row=coarse['transcript'][0]
    row['width_before']=fine['transcript'][0]['width_before']
    row['certified_width_reduction']=str(F(row['width_before'])-F(row['width_after']))
    assert F(row['width_after'])>F(fine['transcript'][0]['width_after'])
    with pytest.raises(b.AllocationRefusal): b.verify_allocation([q],coarse)


def test_zero_mass_extremes_and_non_grid_intersections():
    rng=random.Random(67)
    for i in range(60):
        q=b.FiniteQuery('case','2'*64,[0,'1/3','2/3'],
                [(1,4),(1,2),(1,10)], [(-8,-8),(-1,1),(0,7)],[1,1,1])
        def oracle(q,j):
            a,c=q.observables[j]
            f,g=q.likelihoods[j]
            return b.CellObservation(q.binding,q.target_sha256,j,
                                     F(rng.randint(f,g)),F(rng.randint(a,c)))
        r=b.allocate([q],oracle,budget=3,steps=1+i%11)
        assert b.verify_allocation([q],r) is True
    for p in ([0,1],[1,0]):
        q=b.FiniteQuery('case','3'*64,p,[(1,1),(1,1)],[(0,0),(1,1)],[1,1])
        assert b.verify_allocation([q],b.allocate([q],reveal,budget=0,steps=2))
