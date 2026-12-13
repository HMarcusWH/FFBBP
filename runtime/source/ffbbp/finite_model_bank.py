"""Explicit, matched-observation, finite H/G mechanism ablation bank.

NO_FIELD_RESPONSE changes declared field-response parameters to zero; it is a
within-family null, not a universal scientific no-field truth. NO_DIRECT_GROUP
changes group-motion coupling, retaining the stochastic group partition as a
nuisance variable. Four-way evidences are normalized only with equal frozen
model priors and identical categorical-count observation measures.
"""
from dataclasses import replace
import math
from scipy.special import logsumexp
from .multisensor_group import FiniteGroupFieldModel,ExactGroupFieldFilter
from .common import Refusal


def make_ablation_bank(model:FiniteGroupFieldModel):
    if not isinstance(model,FiniteGroupFieldModel):raise Refusal('finite H/G model required')
    independent_field=replace(model,
        birth_field_gain=0.,survival_field_gain=0.,motion_field_gain=0.,
        sensors=tuple(replace(s,field_gain=0.) for s in model.sensors),
        model_id=model.model_id+'-NO_FIELD_RESPONSE')
    no_direct_group=replace(model,group_motion_coupling=0.,model_id=model.model_id+'-NO_DIRECT_GROUP_MOTION')
    minimal=replace(independent_field,group_motion_coupling=0.,
        model_id=model.model_id+'-NO_FIELD_RESPONSE_NO_GROUP_MOTION')
    return {'COUPLED':model,'NO_FIELD_RESPONSE':independent_field,
            'NO_DIRECT_GROUP_MOTION':no_direct_group,
            'NO_FIELD_OR_DIRECT_GROUP_MOTION':minimal}


def compare_ablation_bank(model,epochs,algorithm='A'):
    bank=make_ablation_bank(model)
    results={k:ExactGroupFieldFilter(m).run(epochs,algorithm=algorithm) for k,m in bank.items()}
    logs={k:v['log_evidence'] for k,v in results.items()}
    normalizer=float(logsumexp(list(logs.values())))
    return {'status':'FINITE_SOFT_MODEL_COMPARISON_BINARY64','reference_measure':results['COUPLED']['observation_measure'],
            'input_digest':results['COUPLED']['input_digest'],
            'prior':'EXACT_EQUAL_FOUR_MODELS',
            'models':{k:{'model_id':bank[k].model_id,'model_digest':bank[k].model_digest,
                         'log_evidence':logs[k],'posterior_model_probability':math.exp(logs[k]-normalizer)} for k in bank},
            'assurance':{'causal_identification':False,'mechanism_identifiability':False,
                         'scientific_false_alarm_calibration':False,'operational_authorization':False}}
