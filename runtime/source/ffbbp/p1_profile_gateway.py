"""P1 profile router: no implicit model conversion or posterior fusion.

The N29 and D24BB laws have distinct sample spaces, source roles, clocks,
conditional likelihoods, trust levels and databases. One posterior OWNER per
registered profile; using this gateway is not a general H/G/C/O backend.
"""
from __future__ import annotations
from .p1_n29_contract_bridge import P1N29GovernedJournal, PROFILE_KEY
from .p1_d24bb_clock_owner import P1D24BBClockOwner, PROFILE_ID, model_profile

class Refusal(ValueError):pass

PROFILE_CARDS={
  PROFILE_KEY:{'model':'N29_TWO_EPOCH_SYNTHETIC','physical_state_epochs':[0,1],
    'status':'PRIVATE_SOFT_ONLY','source_authentication':'N31_LOCAL_SYNTHETIC_SIGNED',
    'clock':'EXACT_TWO_PHYSICAL_EPOCHS',
    'admitted_competing_models':False},
  PROFILE_ID:{'model':'D24BB_W3_W4_SHARED_DISCRETE_CLOCK',
    'physical_state_epochs':[0,1],'O_report_time':2,'CC_record_time':0.5,
    'status':'PRIVATE_SOFT_ONLY','source_authentication':'LOCAL_HASH_CHAIN_ONLY',
    'clock':'DISCRETE_LATENT_EPOCH_SHARED_2_5_3_5',
    'admitted_competing_models':False},
}

def register():
    # Model source locks enforced by each profile-specific constructor.
    model_profile()
    return {k:dict(v) for k,v in PROFILE_CARDS.items()}

def open_owner(profile_id,path,*,create=False,baseline=None,trust_root=None,
               coordinator_private=None,external_anchor=None):
    if type(profile_id)!=str or profile_id not in PROFILE_CARDS:
        raise Refusal('P1_UNREGISTERED_MODEL_OR_SILENT_CONVERSION')
    if profile_id==PROFILE_KEY:
        if trust_root is None or coordinator_private is None:
            raise Refusal('P1_N29_NEEDS_ITS_ORIGINAL_SIGNING_AUTHORITY')
        if create:
            if baseline is None:raise Refusal('P1_N29_NEW_SOURCE_BASELINE_REQUIRED')
            return P1N29GovernedJournal.initialize(path,baseline,trust_root,coordinator_private)
        if baseline is not None:raise Refusal('P1_N29_BASELINE_ONLY_FOR_INITIALIZATION')
        return P1N29GovernedJournal(path,trust_root,coordinator_private,external_anchor)
    if any(v is not None for v in (baseline,trust_root,coordinator_private,external_anchor)):
        raise Refusal('P1_D24BB_CANNOT_INHERIT_N29_AUTHORITY_OR_MODEL')
    # D24BB journal checks whether an existing source is P1-bound, and creates
    # a new one if absent. A caller can require a brand-new path with create.
    from pathlib import Path
    if create and Path(path).exists():raise Refusal('P1_D24BB_EXISTING_JOURNAL_REQUIRES_REOPEN')
    if not create and not Path(path).exists():raise Refusal('P1_D24BB_MISSING_JOURNAL_REQUIRES_CREATE')
    return P1D24BBClockOwner(path)
