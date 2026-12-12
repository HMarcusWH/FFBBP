"""R90 additive sixth *synthetic* model gateway. Existing v4/C1 remain byte-identical.

R90 uses its own native 3-epoch mathematical law and SQLite journal, and never
relables N29/D24/R81 as equivalent. Its new profile is a versioned candidate,
not a production, public, real-source, security-qualified H/G/C/O admission.
"""
from __future__ import annotations
from . import p1_product_gateway_v4 as previous
from .r90_native_owner import R90NativeOwner, PROFILE_ID, CONTRACT_SHA, Refusal


def register():
    cards=previous.register()
    if PROFILE_ID in cards:raise Refusal('R90_DUPLICATE_PROFILE')
    cards[PROFILE_ID]={
       'schema':'FFBBP_R90_PROFILE_GATEWAY_V5_CANDIDATE',
       'profile_id':PROFILE_ID,
       'model':'R83_EQUIVALENT_EXACT_THREE_EPOCH_BINARY_MARKOV_INFORMATIVE_AVAILABILITY',
       'model_contract_sha256':CONTRACT_SHA,
       'physical_state_epochs':[0,1,2],
       'observation_measure':'SYNTHETIC_JOINT_AVAILABLE_AND_HIGH_LOW_OR_CENSORED_MARKS',
       'source_class':'SYNTHETIC_ONLY',
       'native_database':'SEPARATE_R90_SQLITE3_JOURNAL',
       'profile_dependencies':'NO_POSTERIOR_FUSION_WITH_EXISTING_FIVE',
       'numerical_scheme':'EXACT_RATIONAL_ONLY_NO_NATIVE_APPROXIMATION_CERTIFIER',
       'candidate_not_product':True,
       'real_source_accepted':False,
       'external_custody_accepted':False,
       'full_changed_source_regression_accepted':False,
       'release':'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE',
    }
    return cards


def open_owner(profile_id,path,*,create=False,fixture_path=None,source_protocol_path=None,
               expected_fixture_sha256=None,expected_source_protocol_sha256=None,
               mode=None,**legacy):
    if type(profile_id) is not str or profile_id not in register():raise Refusal('R90_UNREGISTERED_PROFILE')
    if profile_id!=PROFILE_ID:
        if any(x is not None for x in (fixture_path,source_protocol_path,expected_fixture_sha256,
                                       expected_source_protocol_sha256,mode)):
            raise Refusal('R90_MODEL_ARGUMENTS_CANNOT_TRANSFER_TO_EXISTING_PROFILE')
        return previous.open_owner(profile_id,path,create=create,**legacy)
    if legacy or None in (fixture_path,source_protocol_path,expected_fixture_sha256,expected_source_protocol_sha256,mode):
        raise Refusal('R90_SOURCE_AND_MODEL_PINS_REQUIRED_NO_INHERITED_AUTHORITY')
    return R90NativeOwner(path,fixture_path=fixture_path,source_protocol_path=source_protocol_path,
        mode=mode,create=create,expected_fixture_sha256=expected_fixture_sha256,
        expected_source_protocol_sha256=expected_source_protocol_sha256)
