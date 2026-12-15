"""Hostile read-only scientific report checking, separate from producer."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import pytest
from tools.verify_p2_r3_h_independent import audit, Refuse

ROOT=Path(__file__).resolve().parents[1]
FIX=json.loads((ROOT/'release/P2_R3_H_FROZEN_CASES.json').read_text())
REPORT=json.loads((ROOT/'evidence/P2_R3_H_CAMPAIGN_FROZEN.json').read_text())


def test_independent_information_form_rebuilds_all_cases():
    r=audit(FIX,REPORT)
    assert r['cases']==54 and r['joint_components_recomputed']==528
    assert r['raw_observation_marks_rechecked']==120
    assert r['result']=='PASS_SCOPED_SYNTHETIC_CALCULATION_REVIEW'
    assert 'NO_REAL_SOURCE' in r['scope']

@pytest.mark.parametrize('mutation',[
 lambda p:p.update(schema='FALSE_SCHEMA'),
 lambda p:p.update(claim_ceiling='FULL_RELEASE'),
 lambda p:p.update(fixtures_sha256='f'*64),
 lambda p:p['cases'][0].update(id='OTHER'),
 lambda p:p['cases'][0]['reference'].update(case_sha256='f'*64),
 lambda p:p['cases'][0]['reference'].update(physical_epochs=3),
 lambda p:p['cases'][0]['reference'].update(state_transitions=2),
 lambda p:p['cases'][0]['reference'].update(janossy_density=7.),
 lambda p:p['cases'][0]['reference'].update(log_evidence=3.),
 lambda p:p['cases'][0]['reference'].update(history_probabilities={'00':1.,'01':0.,'10':0.,'11':0.}),
 lambda p:p['cases'][0]['reference'].update(component_count=1),
 lambda p:p['cases'][0]['reference']['components'][0].update(probability=.9),
 lambda p:p['cases'][0]['reference']['components'][0].update(history='11'),
 lambda p:p['cases'][0]['reference']['components'][0].update(latent_mean=[999.]),
 lambda p:p['cases'][0]['reference']['components'][0].update(origin_map={}),
 lambda p:p['cases'][0]['reference'].update(source_sha256=['f'*64]*4),
 lambda p:p['cases'][0]['reference'].update(claim_ceiling='PRODUCTION_APPROVED'),
 lambda p:p['cases'][0]['reference']['smoothing']['epoch0'].update(existence_probability=.99),
 lambda p:p['cases'][0]['reference']['soft_origin_probabilities'].clear(),
 lambda p:p.update(full_programme_qualified=True),
 lambda p:p['cases'][0]['reference'].update(hard_identity='person42'),
 lambda p:p['cases'][0]['reference']['components'][0].update(real_source_admitted=True),
 lambda p:p['cases'][0]['reference'].update(janossy_support='TRUNCATED_NORMALIZED'),
])
def test_independent_reviewer_rejects_semantic_forgery(mutation):
    p=deepcopy(REPORT);mutation(p)
    with pytest.raises((Refuse,ValueError,IndexError,KeyError)):
        audit(FIX,p)
