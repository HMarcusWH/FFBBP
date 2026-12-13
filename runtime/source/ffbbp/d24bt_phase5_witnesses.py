"""Phase5 exact-real all-W boxes for the ten frozen original structural states.

These boxes contain all values of the original continuous response coordinates
but ONLY in the ten named original physical/observation/extent configurations
inherited from Phase4; they are not a complete original-history integration.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
import json
from .d24bt_phase5_allw_factors import (
 frozen, allw_epoch, allw_spatial, elementary_rn64_shadow_caps, CLAIM,SCHEMA,TV,
)
from .d24bt_phase4_witnesses import cases
from .d24bt_phase4_controlled_factors import controlled_epoch,controlled_spatial,S,Refusal

NATIVE_GATE='NUMERIC_INCONCLUSIVE'
PROTO_SHA='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'


def canonical(x):
    return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()


def generate(root,case):
    root=Path(root);model,profile,epochs=frozen(root,case)
    if sha256((root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()).hexdigest()!=PROTO_SHA:
        raise Refusal('original D24R preregistered protocol hash changed')
    rows=[];max_width_epoch=F(0);max_width_spatial=F(0)
    for key,t,world,old in cases():
        a=allw_epoch(model,profile,epochs[t],world)
        z=controlled_epoch(model,profile,epochs[t],world)
        if not a.l<=z.l<=z.h<=a.h:
            raise Refusal('exact-real Phase4 pointwise certificate excluded by all-W box')
        rec={'key':key,'epoch':t,'field':world[0][0],'target_count':len(world[0][2]),
             'sites':[e[1] for e in world[0][2]],'extents':[e[1] for e in world[1]],
             'group_partition':[list(part) for part in world[0][3]],
             'all_W_response_domain':'[0,1]^(2*target_count) closed source envelope',
             'original_case_sensor_statuses':{op.sensor_id:epochs[t].status(op.sensor_id) for op in epochs[t].epoch.opportunities},
             'controlled_all_W_Janossy_lower_exact':str(F(a.l,S)),
             'controlled_all_W_Janossy_upper_exact':str(F(a.h,S)),
             'phase4_pointwise_witness_contained':True}
        max_width_epoch=max(max_width_epoch,a.width())
        if world[0][2]:
            b,sp=allw_spatial(model,old,world)
            p,_=controlled_spatial(model,old,world)
            if not b.l<=p.l<=p.h<=b.h:raise Refusal('phase4 spatial point excluded by all-W box')
            rec['controlled_all_W_spatial_lower_exact']=str(F(b.l,S))
            rec['controlled_all_W_spatial_upper_exact']=str(F(b.h,S))
            rec['joint_spatial_row_sum_encloses_one']=sum(r.l for r in sp.values())<=S<=sum(r.h for r in sp.values())
            if not rec['joint_spatial_row_sum_encloses_one']:raise Refusal('bad normalized spatial enclosure')
            max_width_spatial=max(max_width_spatial,b.width())
        else:
            rec['controlled_all_W_spatial_lower_exact']=None
            rec['controlled_all_W_spatial_upper_exact']=None
            rec['joint_spatial_row_sum_encloses_one']=None
        rows.append(rec)
    if len(rows)!=10:raise Refusal('expected complete named phase4 structural witness catalog')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','classification':'PRIVATE',
       'case':case,'original_protocol_sha256':PROTO_SHA,
       'original_source_native_gate':NATIVE_GATE,
       'TV_original_Wfree_upper_unchanged':TV[case],
       'witness_structural_worlds':10,'witness_Janossy_W_box_enclosures':10,
       'witness_spatial_W_box_enclosures':8,
       'W_domain':'CLOSED_[0,1]_BOX_CONTAINING_EVERY_ORIGINAL_CONTINUOUS_(0,1)_COORDINATE',
       'W_boxes_all_fields_covered_for_these_ten_structural_worlds':True,
       'complete_ten_original_history_factors_integrated':False,
       'all_possible_frozen_structural_worlds_covered':False,
       'source_native_math_fsum_or_exp_rounding_certified':False,
       'source_native_beta_ppf_or_child_W_formation_certified':False,
       'original_full_native_history_numeric_certified':False,
       'real_world_sensor_or_rights_or_operational_admission':False,
       'new_original_B001_B068_full_acceptances':0,
       'max_all_W_Janossy_enclosure_width_exact':str(max_width_epoch),
       'max_all_W_spatial_enclosure_width_exact':str(max_width_spatial),
       'RN64_elementary_two_product_one_sum_SHADOW_caps':elementary_rn64_shadow_caps(model,profile),
       'selected_structural_witnesses':rows}
