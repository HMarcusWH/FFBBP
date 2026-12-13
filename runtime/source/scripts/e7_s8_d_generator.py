"""Test-only S8-D separately scripted visible signed-source vs oracle fixtures.

All signing seeds are publicly reproducible and are NOT external source roots.
Never supply oracle-only regime/gain labels to the audit code.
"""
from __future__ import annotations
import copy
from scripts.e7_s8_b_synthetic_generator import all_unavailable_records,build_synthetic_signed

REGIMES=('COMPLETE_IN_SUPPORT','WEAK_COMPLETE','OUTCOME_SELECTED_FAILURES',
         'ARBITRARY_MISSING','SIGNED_COLLUSIVE_FALSE_PHYSICAL',
         'TAMPERED_AFTER_SIGN','MISSING_PINNED_TRUST')

def synthetic_case(index:int,regime:str):
    if type(index) is not int or index<0 or regime not in REGIMES:
        raise ValueError('unsupported synthetic fixture')
    records=all_unavailable_records(2)
    kwargs={'run_id':f'S8D_TEST_CASE_{index:03}', 'n':1200,
            'correct_numerator':8,'correct_denominator':10}
    if regime in ('WEAK_COMPLETE','OUTCOME_SELECTED_FAILURES'):
        kwargs['correct_numerator']=4
    if regime=='OUTCOME_SELECTED_FAILURES':
        kwargs['missing_style']='drop_failures'
    if regime=='ARBITRARY_MISSING':
        kwargs['missing_style']='drop_every_seventh'
    trust,dossier=build_synthetic_signed(records,**kwargs)
    if regime=='TAMPERED_AFTER_SIGN':
        # Deliberately break capture signature, not a selected statistical sample.
        dossier=copy.deepcopy(dossier)
        dossier['measurements']['blocks'][0]['response_b64']='AAAA' + dossier['measurements']['blocks'][0]['response_b64'][4:]
    if regime=='MISSING_PINNED_TRUST':
        trust=None
    public={'case_id':f'S8D_{index:03}', 'records':records,
            'signed_source':dossier,'source_trust':trust}
    hidden={'case_id':public['case_id'], 'regime':regime,
            'actual_physical_source_authenticated':False,
            'oracle_only_healthy_correctness': '0.4' if regime=='SIGNED_COLLUSIVE_FALSE_PHYSICAL' else None,
            'no_independent_physical_ground_truth':True}
    return public,hidden
