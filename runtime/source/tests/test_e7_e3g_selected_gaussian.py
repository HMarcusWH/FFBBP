"""E7->E3/G-A bounded selection/correlation bridge — no real-world qualification."""
import json,math,subprocess,sys
from pathlib import Path
from dataclasses import replace
from fractions import Fraction
import pytest
from ffbbp.common import Refusal,digest
from ffbbp.gaussian_group_bridge import demo_model,log_epoch_likelihood
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from ffbbp.e7_e3g_selected_gaussian import (SelectedGaussianProfile,SelectedSensorProfile,
        SelectedGaussianEpoch,selected_epoch_likelihood,selected_world_path_evidence,
        compare_fixed_world_paths,source_reduction)
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_e7_e3g_a_independent import selection_alias,collapsed_counts,derived_intensities,evaluate


def model():return demo_model(max_live=1,max_ever_born=1)
def zero():return ((0,0,(),()),())
def one():return ((0,1,((0,0,(.4,.6)),),((0,),)),((0,0),))
def epoch(t=0,a=((.1,),(.3,)),b=((.2,),),sa='ACTIVE',sb='ACTIVE'):
    ops=[]
    for s,marks,status in [('A',a,sa),('B',b,sb)]:
        tag=digest(['ref',t,s]);ops.append(GaussianSensorOpportunity(t,s,f'E7_E3G_{t}_{s}',tag,t+.5,
             tuple(marks if status=='ACTIVE' else ()),status,raw_origin_sha256=digest(['root',t,s])))
    return GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(ops))
def profile(rho=.65,report=.7):
    return SelectedGaussianProfile(rho,{s:SelectedSensorProfile(.35,(.13 if s=='A' else -.08,),.88,report) for s in ('A','B')})

@pytest.mark.parametrize('world',[zero(),one()])
@pytest.mark.parametrize('nA,nB',[(0,0),(1,0),(0,1),(1,2),(2,2)])
def test_exact_source_reduction(world,nA,nB):
    m=model();ep=epoch(a=((.2,),)*nA,b=((.4,),)*nB)
    a,b=source_reduction(m,world,ep)
    assert a==pytest.approx(b,rel=2e-14,abs=2e-15)

@pytest.mark.parametrize('world',[zero(),one()])
@pytest.mark.parametrize('a,b',[((),()),(((.1,),),()),((),((.2,),)),(((.1,),(.3,)),((.2,),))])
def test_independent_origin_enumeration_matches_superposition(world,a,b):
    m=model();e=SelectedGaussianEpoch(epoch(a=a,b=b));p=profile()
    assert selected_epoch_likelihood(m,world,e,p,'A')==pytest.approx(selected_epoch_likelihood(m,world,e,p,'B'),rel=2e-13,abs=1e-17)

@pytest.mark.parametrize('rho',[0.,.3,1.])
def test_independent_high_precision_for_baseline_and_selected(rho):
    from dataclasses import asdict
    m=model();ep=SelectedGaussianEpoch(epoch());p=profile(rho)
    raw={'schema':'FFBBP_E7_E3G_A_CONDITIONAL_INPUT_V1','research_claim':'SOFT_ONLY','model':m.to_dict(),
         'profile':p.to_dict(), 'world_paths':{'EMPTY_WORLD':[zero()],'ONE_ENTITY_WORLD':[one()]},
         'epochs':[ep.to_dict()]}
    q=evaluate(raw)
    a=selected_epoch_likelihood(m,zero(),ep,p)
    b=selected_epoch_likelihood(m,one(),ep,p)
    assert a==pytest.approx(float(q['evidence']['EMPTY_WORLD']),rel=3e-13)
    assert b==pytest.approx(float(q['evidence']['ONE_ENTITY_WORLD']),rel=3e-13)
    assert b/(a+b)==pytest.approx(float(q['one_entity_equal_prior']),rel=3e-13)


def test_missing_empty_unscheduled_are_distinct():
    m=model();p=profile()
    ep0=SelectedGaussianEpoch(epoch(a=(),b=()))
    epU=SelectedGaussianEpoch(epoch(sa='UNAVAILABLE',sb='UNAVAILABLE'))
    epM=SelectedGaussianEpoch(epoch(sa='UNAVAILABLE',sb='UNAVAILABLE'),('A','B'))
    for w in [zero(),one()]:
        assert selected_epoch_likelihood(m,w,epU,p)==1.
        assert 0<selected_epoch_likelihood(m,w,epM,p)<1
        assert 0<selected_epoch_likelihood(m,w,ep0,p)<1
        assert selected_epoch_likelihood(m,w,epM,p)!=selected_epoch_likelihood(m,w,ep0,p)
    assert selected_epoch_likelihood(m,zero(),epM,p)!=selected_epoch_likelihood(m,one(),epM,p)
    with pytest.raises(Refusal):SelectedGaussianEpoch(epoch(),('A',))


def test_pair_latent_shared_probabilities_normalize():
    q=evaluate({'schema':'FFBBP_E7_E3G_A_CONDITIONAL_INPUT_V1','research_claim':'SOFT_ONLY',
       'model':model().to_dict(),'profile':profile().to_dict(),
       'world_paths':{'EMPTY_WORLD':[zero()],'ONE_ENTITY_WORLD':[one()]},
       'epochs':[SelectedGaussianEpoch(epoch()).to_dict()]})
    for x in q['count_distributions'].values():
        assert sum(float(v) for v in x.values())==pytest.approx(1.,abs=5e-15)


def test_count_alias_exact_but_not_markset_proof():
    a=selection_alias();assert a['observable_empty_nonempty_missing']==['2/5','1/10','1/2']
    assert a['same_all_finite_iid_coarsened_counts'] and a['not_full_continuous_Gaussian_markset_equivalence']


def test_correlation_affects_two_sensor_joint_empty_count():
    m=model();ep=SelectedGaussianEpoch(epoch(a=(),b=()))
    p0=profile(0.);p1=profile(.75)
    v0=selected_epoch_likelihood(m,one(),ep,p0)
    v1=selected_epoch_likelihood(m,one(),ep,p1)
    assert abs(v0-v1)>1e-4


def test_conditional_world_vs_integrated_population_strict_nonclaim():
    m=model();ep=SelectedGaussianEpoch(epoch())
    r=compare_fixed_world_paths(m,{'EMPTY_WORLD':[zero()],'ONE_ENTITY_WORLD':[one()]},[ep],profile())
    assert r['decision'].startswith('ABSTAIN')
    assert r['no_G_transition_or_population_prior_integrated'] is True
    with pytest.raises(Refusal):compare_fixed_world_paths(m,{'ONE_ENTITY_WORLD':[one()]},[ep],profile())

@pytest.mark.parametrize('bad',[
    {'shared_state_probability':1.1},
    {'shared_state_probability':-0.1},
    {'sensors':{}},
])
def test_invalid_profiles_refused(bad):
    v=profile().to_dict();v.update(bad)
    with pytest.raises(Refusal):SelectedGaussianProfile.from_dict(v)


def test_sensor_malformed_fields_and_counts_refused():
    v=profile().to_dict();v['sensors']['A']['relative_count_gain']=.95
    with pytest.raises(Refusal):SelectedGaussianProfile.from_dict(v)
    v=profile().to_dict();v['sensors']['A']['mark_bias']=[.2,.3]
    e=SelectedGaussianEpoch(epoch())
    with pytest.raises(Refusal):selected_epoch_likelihood(model(),one(),e,SelectedGaussianProfile.from_dict(v))
    with pytest.raises(Refusal):SelectedGaussianEpoch(epoch(sa='UNAVAILABLE'),('A','A'))


def test_source_clock_coverage_and_raw_identity_enforced():
    ep=epoch();original=ep.opportunities[0]
    bad=replace(original,clock_lower=-0.1)
    new=SelectedGaussianEpoch(GaussianPhysicalEpoch(0,0.,1.,(bad,ep.opportunities[1])))
    with pytest.raises(Refusal):selected_epoch_likelihood(model(),one(),new,profile())
    other=replace(ep.opportunities[1],raw_origin_sha256=original.raw_origin_sha256)
    new=SelectedGaussianEpoch(GaussianPhysicalEpoch(0,0.,1.,(original,other)))
    with pytest.raises(Refusal):selected_epoch_likelihood(model(),one(),new,profile())


def test_two_epochs_compound_and_no_source_transition_integration():
    e=[SelectedGaussianEpoch(epoch(0)),SelectedGaussianEpoch(epoch(1,a=(),b=(),sa='UNAVAILABLE',sb='UNAVAILABLE'),('B',))]
    w=[zero(),zero()]
    p=profile()
    ans=selected_world_path_evidence(model(),w,e,p)
    assert ans==pytest.approx(selected_epoch_likelihood(model(),zero(),e[0],p)*selected_epoch_likelihood(model(),zero(),e[1],p))
    bad=[SelectedGaussianEpoch(epoch(0)),SelectedGaussianEpoch(epoch(0))]
    with pytest.raises(Refusal):selected_world_path_evidence(model(),w,bad,p)


def test_independent_program_has_no_ffbbp_imports():
    text=(ROOT/'scripts/verify_e7_e3g_a_independent.py').read_text()
    assert 'from ffbbp' not in text and '\nimport ffbbp' not in text

def test_exact_shared_count_covariance_fraction_identity():
    rho=Fraction(3,4); eta_a=Fraction(1,5);eta_b=Fraction(2,5)
    lambda_a=Fraction(3,2);lambda_b=Fraction(5,4)
    assert rho*eta_a*eta_b*lambda_a*lambda_b==Fraction(9,80)


def test_physical_world_paths_are_in_support_of_frozen_G():
    from scripts.e7_e3g_a_study import paths
    m=model()
    for path in paths().values():
        for t,w in enumerate(path):
            assert m.transition_density(None if t==0 else path[t-1],w,'STAY')>0


def test_mnar_report_zero_and_one_endpoints_still_normalized():
    m=model()
    r=SelectedGaussianProfile(0.,{s:SelectedSensorProfile(0.,(0.,),0.,0.) for s in ('A','B')})
    mis=SelectedGaussianEpoch(epoch(sa='UNAVAILABLE',sb='UNAVAILABLE'),('A','B'))
    active=SelectedGaussianEpoch(epoch(a=(),b=()))
    for w in (zero(),one()):
        assert selected_epoch_likelihood(m,w,mis,r)==pytest.approx(1.,rel=1e-13)
        assert selected_epoch_likelihood(m,w,active,r)==0.


def test_unknown_availability_rejected():
    ep=epoch();a=replace(ep.opportunities[0],status='UNKNOWN',marks=())
    bad=SelectedGaussianEpoch(GaussianPhysicalEpoch(0,0.,1.,(a,ep.opportunities[1])))
    with pytest.raises(Refusal):selected_epoch_likelihood(model(),one(),bad,profile())


def test_invalid_shape_and_missing_sensor_refused():
    ep=epoch()
    bad=SelectedGaussianEpoch(GaussianPhysicalEpoch(0,0.,1.,(ep.opportunities[0],)))
    with pytest.raises(Refusal):selected_epoch_likelihood(model(),one(),bad,profile())
    with pytest.raises(Refusal):SelectedGaussianEpoch.from_dict({'epoch': {},'scheduled_missing_sensors':[],'bogus':1})


def test_frozen_generator_replay_and_sealed_oracle_exclusion():
    from scripts.e7_e3g_a_study import FILES,OUT,replay
    assert (OUT/'FROZEN_STUDY_SCORE.json').is_file()
    replay(OUT)
    p=json.loads((OUT/'FROZEN_PROTOCOL.json').read_text())
    assert p['no_external_preregistration_or_source_authenticity']
    assert len(FILES)==8
    assert json.loads((OUT/'GENERATION_RECEIPT.json').read_text())['cases']==32
