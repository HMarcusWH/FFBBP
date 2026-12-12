"""E7-S8-C synthetic/conditional paired witness and sub-epoch stability falsifiers.

This is a READ-ONLY additive acceptance gate. Under independent correct physical
stimulus labels, fixed complete paired opportunities, conditional exchangeability,
and a correctly pinned independent witness root, exact conditional-table tests
can provide negative evidence against independent measurements or stationary
within-epoch calibration. NONREJECTION CERTIFIES NEITHER ASSUMPTION.

Cryptographic role separation certifies no real-world physical independence.
No new S5 observation likelihood or new field detection claim is created.
"""
from __future__ import annotations
import base64, binascii, hashlib, math
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from scipy.stats import hypergeom
from .common import Refusal
from .e7_mechanism_reference import sha, canonical
from .e7_s8_b_source_admission import audit_s8b, compare_s8b, _digest, _bitmap, _keys, _hex_digest, SENSORS, ROLES

SCHEMA='FFBBP_E7_S8_C_PAIRED_WITNESS_V1'
TRUST_SCHEMA='FFBBP_E7_S8_C_PINNED_WITNESS_ROOT_V1'
DOMAIN=b'FFBBP.E7.S8C.WITNESS.RECORD.V1\x00'
ALPHA=0.05
MAX_WITNESS_BYTES=4_000_000


def two_sided_conditional_fisher(n:int, a:int, b:int, ab:int)->float:
    """Conservative two-tail hypergeometric test conditional on fixed margins.

    The doubled smaller tail is superuniform under the fixed-margin Fisher
    null. It is not a claim of a calibrated physical-source distribution.
    """
    if any(type(x) is not int for x in (n,a,b,ab)) or n<1 or not 0<=a<=n or not 0<=b<=n or not max(0,a+b-n)<=ab<=min(a,b):
        raise Refusal('S8C invalid exact contingency margins')
    low=float(hypergeom.cdf(ab,n,a,b))
    high=float(hypergeom.sf(ab-1,n,a,b))
    if not all(math.isfinite(x) and -1e-14<=x<=1+1e-14 for x in (low,high)):
        raise Refusal('S8C conditional-tail numerical failure')
    return min(1.0,2.0*min(max(0.0,low),max(0.0,high)))


def _signed_witness(trust, dossier, witness_trust, witness):
    _keys(witness_trust, ('schema','s8b_trust_sha256','schedule_sha256',
                          'witness_key_id','witness_public_key_hex','synthetic_test_only'), 'witness trust')
    if witness_trust['schema']!=TRUST_SCHEMA or type(witness_trust['synthetic_test_only']) is not bool:
        raise Refusal('S8C witness trust schema invalid')
    if witness_trust['s8b_trust_sha256']!=_digest(trust) or witness_trust['schedule_sha256']!=_digest(dossier['schedule']):
        raise Refusal('S8C witness trust does not bind externally pinned source')
    pub=witness_trust['witness_public_key_hex'];kid=witness_trust['witness_key_id']
    if type(pub) is not str or len(pub)!=64 or any(c not in '0123456789abcdef' for c in pub):
        raise Refusal('S8C witness public key invalid')
    if type(kid) is not str or not 1<=len(kid)<=160 or not kid.strip():
        raise Refusal('S8C witness key id invalid')
    if pub in [trust['roles'][role]['public_key_hex'] for role in ROLES] or kid in [trust['roles'][role]['key_id'] for role in ROLES]:
        raise Refusal('S8C witness cannot reuse original source signing role')
    _keys(witness,('schema','run_id','observations_sha256','schedule_sha256',
                   'stimuli_sha256','captures_sha256','design','blocks','signature'), 'witness dossier')
    if witness['schema']!=SCHEMA or witness['run_id']!=dossier['schedule']['run_id'] or \
       witness['observations_sha256']!=dossier['observations_sha256'] or \
       witness['schedule_sha256']!=_digest(dossier['schedule']) or \
       witness['stimuli_sha256']!=_digest(dossier['stimuli']) or \
       witness['captures_sha256']!=_digest(dossier['measurements']):
        raise Refusal('S8C cross-source or observation digest mismatch')
    _keys(witness['design'], ('correct_stimulus_truth_declared','independent_physical_witness_declared',
             'fixed_paired_roster_declared','fixed_two_half_epoch_schedule_declared'), 'witness design')
    if any(type(v) is not bool for v in witness['design'].values()):
        raise Refusal('S8C design flags must be genuine booleans')
    sig=witness['signature']
    if type(sig) is not str or len(sig)>160:
        raise Refusal('S8C witness signature encoding invalid')
    try:
        raw=base64.b64decode(sig,validate=True)
        if len(raw)!=64:raise ValueError('signature length')
        signed={k:v for k,v in witness.items() if k!='signature'}
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(raw,DOMAIN+canonical(signed).encode('utf-8'))
    except (ValueError,binascii.Error,InvalidSignature) as e:
        raise Refusal('S8C witness signature verification failed') from e


def audit_s8c(records, dossier, trust, witness, witness_trust):
    """Refuse missing/invalid evidence; only test conditional negative witnesses.

    For every (epoch,sensor) complete S8B roster compare instrument correctness
    vs witness correctness within the TWO predetermined time halves, separately
    for stimulus=0 and stimulus=1. A separate Fisher test contrasts the two
    epoch halves for each stream, flagging substantial within-block drift.
    """
    source=audit_s8b(records,dossier,trust)
    base={'claim':'SOFT_ONLY','source_s8b_status':source['status'],
          'physical_truth_certified':False,'real_witness_independence_certified':False,
          'within_epoch_constant_gain_certified':False,'iid_sampling_certified':False,
          'external_key_or_clock_authenticity_certified':False,
          'calibration_support_certified':False,'source_and_witness_hash_authenticated_realworld':False,
          'tested_statistical_assumptions':'FIXED_SCHEDULE_CONDITIONALLY_EXCHANGEABLE_KNOWN_TRUE_STIMULUS_SYNTHETIC_ONLY'}
    if source['status']!='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER':
        return {**base,'status':'ABSTAIN_S8B_SOURCE_NOT_ADMITTED','witness_diagnostics':[],
                'source_reason':source['status']}
    if witness is None or witness_trust is None:
        return {**base,'status':'ABSTAIN_MISSING_PINNED_WITNESS','witness_diagnostics':[]}
    if len(canonical(witness))>MAX_WITNESS_BYTES:
        raise Refusal('S8C witness dossier over bounded size')
    _signed_witness(trust,dossier,witness_trust,witness)
    if not all(witness['design'].values()):
        return {**base,'status':'ABSTAIN_UNSUPPORTED_WITNESS_ASSUMPTIONS','witness_diagnostics':[]}
    blocks=dossier['schedule']['blocks']; stim=dossier['stimuli']['blocks']; cap=dossier['measurements']['blocks']
    if type(witness['blocks']) is not list or len(witness['blocks'])!=len(blocks):
        return {**base,'status':'ABSTAIN_MISSING_PAIRED_WITNESS_BLOCKS','witness_diagnostics':[]}
    witness_blocks={}
    for row in witness['blocks']:
        _keys(row,('epoch','sensor','trials','observed_b64','witness_response_b64'), 'paired witness block')
        key=(row['epoch'],row['sensor'])
        if key in witness_blocks:raise Refusal('S8C duplicate witness block')
        witness_blocks[key]=row
    checked=[];n_epochs=len(records)
    alpha_per=ALPHA/(len(blocks)*6) # 4 conditional-dependence + 2 drift tests per block
    rejection_dependence=[];rejection_drift=[]
    for sc,st,cp in zip(blocks,stim,cap):
        key=(sc['epoch'],sc['sensor']);n=sc['trials']
        if key not in witness_blocks: return {**base,'status':'ABSTAIN_MISSING_PAIRED_WITNESS_BLOCKS','witness_diagnostics':[]}
        wb=witness_blocks[key]
        if (st['epoch'],st['sensor'],st['trials'])!=(key[0],key[1],n) or \
           (cp['epoch'],cp['sensor'],cp['trials'])!=(key[0],key[1],n) or \
           (wb['epoch'],wb['sensor'],wb['trials'])!=(key[0],key[1],n):
            raise Refusal('S8C paired source block identity mismatch')
        truth=_bitmap(st['stimulus_b64'],n,'source truth')
        source_observed=_bitmap(cp['observed_b64'],n,'source observed')
        source_response=_bitmap(cp['response_b64'],n,'source response')
        witness_observed=_bitmap(wb['observed_b64'],n,'witness observed')
        witness_response=_bitmap(wb['witness_response_b64'],n,'witness response')
        allmask=(1<<n)-1
        if n<2000 or n%2 or source_observed!=allmask or witness_observed!=allmask or witness_response&~witness_observed:
            return {**base,'status':'ABSTAIN_UNSUPPORTED_PAIRED_COVERAGE','witness_diagnostics':[]}
        early_mask=(1<<(n//2))-1; late_mask=allmask^early_mask
        src_good=allmask^(truth^source_response);wit_good=allmask^(truth^witness_response)
        # Null 1: both correctness indicators independent CONDITIONAL ON stimulus and each fixed half.
        for half_id,halfmask in enumerate((early_mask,late_mask)):
            for stimulus in (0,1):
                subset=halfmask & (truth if stimulus else (allmask^truth))
                size=subset.bit_count()
                if size<100:
                    return {**base,'status':'ABSTAIN_UNDERPOPULATED_STRATUM','witness_diagnostics':[]}
                a=(subset&src_good).bit_count();b=(subset&wit_good).bit_count()
                ab=(subset&src_good&wit_good).bit_count()
                p=two_sided_conditional_fisher(size,a,b,ab)
                entry={'epoch':key[0],'sensor':key[1],'kind':'PAIR_CONDITIONAL_INDEPENDENCE',
                       'half':half_id,'stimulus':stimulus,'n':size,'a_correct':a,'witness_correct':b,
                       'joint_correct':ab,'pvalue':p,'bonferroni_limit':alpha_per,'flag':p<alpha_per}
                checked.append(entry)
                if entry['flag']:rejection_dependence.append(entry)
        # Null 2: each stream's correctness stable across the two epoch halves.
        for which,correct in (('SOURCE',src_good),('WITNESS',wit_good)):
            first=(early_mask&correct).bit_count();second=(late_mask&correct).bit_count()
            p=two_sided_conditional_fisher(n,first+second,n//2,first)
            entry={'epoch':key[0],'sensor':key[1],'kind':'HALF_EPOCH_STABILITY',
                   'stream':which,'early_correct':first,'late_correct':second,
                   'n_each':n//2,'pvalue':p,'bonferroni_limit':alpha_per,'flag':p<alpha_per}
            checked.append(entry)
            if entry['flag']:rejection_drift.append(entry)
    status='ABSTAIN_CORRELATED_AND_DRIFT_EVIDENCE' if rejection_dependence and rejection_drift else (
        'ABSTAIN_CORRELATED_WITNESS_EVIDENCE' if rejection_dependence else (
        'ABSTAIN_WITHIN_EPOCH_DRIFT_EVIDENCE' if rejection_drift else 'NOT_REJECTED_CONDITIONAL'))
    return {**base,'status':status,'witness_diagnostics':checked,'tests':len(checked),
            'bonferroni_familywise_alpha':ALPHA,'per_test_alpha':alpha_per,
            'correlation_flags':len(rejection_dependence),'drift_flags':len(rejection_drift),
            'signature_consistency_verified':True,
            'sample_selection_and_stability_assumptions_unproven':True,
            'nonrejection_never_certifies_independence_or_stability':True}


def compare_s8c(records,dossier,trust,witness,witness_trust,*,candidate_id='BASE_80'):
    audit=audit_s8c(records,dossier,trust,witness,witness_trust)
    if audit['status']!='NOT_REJECTED_CONDITIONAL':
        return {'status':'E7_S8_C_PAIRED_WITNESS_REFUSAL','claim':'SOFT_ONLY',
                's8c_diagnostic':audit,'s8_conditional_decision':audit['status'],
                'physical_field_class_probability':None,
                'real_sensor_authenticity':'NOT_ESTABLISHED','E3G_mechanism':'NOT_QUALIFIED'}
    parent=compare_s8b(records,dossier,trust,candidate_id=candidate_id)
    return {**parent,'status':'E7_S8_C_CONDITIONAL_NOT_REJECTED',
            's8c_diagnostic':audit,'real_sensor_authenticity':'NOT_ESTABLISHED',
            'witness_model_identified':False,'field_detection_improved':False,
            'E3G_mechanism':'NOT_QUALIFIED','claim':'SOFT_ONLY'}
