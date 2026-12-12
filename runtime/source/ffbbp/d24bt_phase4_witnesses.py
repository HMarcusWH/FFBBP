"""Frozen original C06/C08, ten predeclared pointwise worlds per case.

The witness set deliberately covers 0/1/2 targets, same/different spatial
sites, joined/split partitions and the C06/C08 absent-versus-marked B law.
It is *not* a replacement for integrating any complete physical history.
"""
from __future__ import annotations
import json
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from .d24bt_phase4_controlled_factors import (
    CASES,CLAIM,Refusal,controlled_spatial,controlled_epoch,fixed_model,S
)
from .e7_e3g_selected_gaussian import selected_epoch_likelihood

SCHEMA='FFBBP_D24BT_PHASE4_POINTWISE_ORIGINAL_FACTORS_V1'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}
NATIVE_GATE='NUMERIC_INCONCLUSIVE'

def _world(field,entities,extent,grouped=False):
    entities=tuple(entities);idx=tuple(x[0] for x in entities)
    if not entities:groups=()
    elif len(entities)==1:groups=((idx[0],),)
    elif grouped:groups=(idx,)
    else:groups=tuple((i,) for i in idx)
    return ((field,len(entities),entities,groups),tuple(zip(idx,extent)))

W0=((1/3,1/4),(0.6,0.4))
W1=((1/4,1/4),(0.5,0.3))

# (witness name, epoch, current world, exact preceding world when t1)
def cases():
    initial_one=_world(0,[(0,0,W0[0])],[0])
    initial_two_group=_world(0,[(0,0,W0[0]),(1,1,W0[1])],[0,1],True)
    initial_two_split=_world(1,[(0,0,W0[0]),(1,1,W0[1])],[0,1],False)
    initial_two_same=_world(1,[(0,0,W0[0]),(1,0,W0[1])],[0,1],True)
    return (
      ('T0_NULL',0,_world(0,[],[]),None),
      ('T1_NULL',1,_world(1,[],[]),_world(0,[],[])),
      ('T0_SINGLE_LEFT',0,initial_one,None),
      ('T1_SINGLE_RIGHT',1,_world(1,[(0,1,W1[0])],[1]),initial_one),
      ('T0_TWO_JOINED',0,initial_two_group,None),
      ('T1_TWO_JOINED',1,_world(1,[(0,1,W1[0]),(1,0,W1[1])],[1,0],True),initial_two_group),
      ('T0_TWO_SPLIT',0,initial_two_split,None),
      ('T1_TWO_SPLIT',1,_world(0,[(0,1,W1[0]),(1,0,W1[1])],[1,0],False),initial_two_split),
      ('T0_TWO_SHARED_SITE',0,initial_two_same,None),
      ('T1_TWO_SHARED_SITE',1,_world(0,[(0,1,W1[0]),(1,1,W1[1])],[1,1],True),initial_two_same),
    )

def canonical(data):
    return (json.dumps(data,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode('utf-8')

def generate(root:Path,case:str):
    root=Path(root);model,pr,epochs=fixed_model(root,case)
    rows=[];max_abs_like=F(0);max_abs_spat=F(0)
    for key,t,world,old in cases():
        model.validate_world(world)
        interval=controlled_epoch(model,pr,epochs[t],world)
        value=float(selected_epoch_likelihood(model,world,epochs[t],pr,'A'))
        row={'key':key,'epoch':t,'target_count':len(world[0][2]),'field':world[0][0],
             'sites':[e[1] for e in world[0][2]],'extents':[e[1] for e in world[1]],
             'partition':[list(g) for g in world[0][3]],
             'selected_source_statuses':{op.sensor_id:epochs[t].status(op.sensor_id) for op in epochs[t].epoch.opportunities},
             'co_timed_Janossy_exact_real_interval':interval.compact(),
             'original_native_Janossy_point_diagnostic':format(value,'.17g')}
        max_abs_like=max(max_abs_like,interval.width())
        if world[0][2]:
            spat,site_rows=controlled_spatial(model,old,world)
            native=next(v for sites,v in model.group.spatial_kernel(None if old is None else old[0],
                  tuple(e[0] for e in world[0][2]),world[0][3],world[0][0],tuple(e[2] for e in world[0][2]))
                  if sites==tuple(e[1] for e in world[0][2]))
            row['joint_spatial_exact_real_interval']=spat.compact()
            row['original_native_spatial_point_diagnostic']=format(native,'.17g')
            row['spatial_row_sum_encloses_1']=sum(v.l for v in site_rows.values())<=S<=sum(v.h for v in site_rows.values())
            if not row['spatial_row_sum_encloses_1']:raise Refusal('spatial normalization not enclosed')
            max_abs_spat=max(max_abs_spat,spat.width())
        else:
            row['joint_spatial_exact_real_interval']=None
            row['spatial_row_sum_encloses_1']=None
        rows.append(row)
    expected_t1_B='UNAVAILABLE' if case.startswith('C06') else 'ACTIVE'
    if len(rows)!=10 or rows[1]['selected_source_statuses']['B']!=expected_t1_B:
        raise Refusal('incorrect frozen source case/status selection')
    return {
      'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'scientific_scope':'CONTROLLED_POINTWISE_BINARY64_LITERAL_EXACT_REAL_SPATIAL_AND_JANOSSY_ONLY',
      'original_native_history_numeric_gate':NATIVE_GATE,
      'original_Wfree_count_TV_upper_unchanged':TV[case],
      'source_protocol_SHA256':sha256((root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()).hexdigest(),
      'reference_precision_bits':160,'witness_count':len(rows),
      'Janossy_witnesses':len(rows),'joint_spatial_witnesses':sum(r['joint_spatial_exact_real_interval'] is not None for r in rows),
      'max_observed_pointwise_Janossy_interval_width_exact':str(max_abs_like),
      'max_observed_pointwise_spatial_interval_width_exact':str(max_abs_spat),
      'witnesses':rows,
      'native_libm_error_bound_proved':False,
      'complete_original_k2_beta_integral_newly_proved':False,
      'original_ten_history_native_error_composed':False,
      'source_factors_uniformly_enclosed_over_all_W':False,
      'original_B001_B068_full_exits_newly_accepted':0,
      'real_source_calibration_actor_or_operational_authority':False,
    }
