"""D11 conditional likelihood numerical catalog for the frozen E7/E3G T2 q2 world.

All emitted finite-grid W values are held fixed. The law depends on field,
ordered site/W/extent emissions and the source opportunity; group, event and
birth-ordinal labels do not enter its *exact-real* value. Cache exact-real
rational interval once per unordered emission signature, but independently
check the binary64 source output for every distinct ordered signature.

This does not bound the actual two-epoch accumulation, inverse Beta error,
continuous-W bias, or physical sensor calibration. SOFT_ONLY / ABSTAIN.
"""
from __future__ import annotations
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import json
import math
from .common import Refusal, digest
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d4_two_epoch_reference import _admit, fixed_world_any_epoch_binary64_subcertificate
from .e7_e3g_selected_gaussian import selected_epoch_likelihood
from .e7_e3g_d7_second_epoch_certificate import PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256

SCHEMA_INDEX='FFBBP_D11_COMPLETE_T2_Q2_EMISSION_INDEX_V1'
SCHEMA_SHARD='FFBBP_D11_FIXED_W_MARK_ARITHMETIC_SHARD_V1'
SCHEMA_MERGED='FFBBP_D11_FIXED_W_COMPLETE_MARK_ARITHMETIC_COVERAGE_V1'
PINNED_OBSERVATIONS_SHA256='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'
PARENT_STATES=1058
ARCS=1153156


def world_emission_signature(world, unordered=False):
    """Return canonical physical emission signature, excluding irrelevant group/ID.

    Source's selected_epoch_likelihood only consumes the field and
    target_rates (site, W, site-dependent extent), never group label or ID.
    An ordered signature retains source floating summation order, while the
    unordered canonical signature denotes the same EXACT REAL Janossy.
    """
    field=int(world[0][0]); ext=dict(world[1]); ent=world[0][2]
    v=tuple((int(site),tuple(float(x) for x in w),int(ext[i])) for i,site,w in ent)
    if unordered:v=tuple(sorted(v))
    return (field,v)


def recursive_tuple(x):
    if isinstance(x,list):return tuple(recursive_tuple(z) for z in x)
    if isinstance(x,dict):return {k:recursive_tuple(z) for k,z in x.items()}
    return x


def _json_bytes(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()


def _key(x):return _json_bytes(x).decode()


def _check_identity(model,profile,epochs):
    _admit(model,profile,epochs,2)
    if model.model_digest!=PINNED_MODEL_SHA256 or digest(profile.to_dict())!=PINNED_PROFILE_SHA256 or digest([e.to_dict() for e in epochs])!=PINNED_OBSERVATIONS_SHA256:
        raise Refusal('D11 requires exact frozen model/profile/observation bytes/semantics')


def build_index(model,profile,epochs):
    """Exhaustively traverse source first and second epoch, without truncation.

    Index records every distinct exact-real (unordered) physical emission,
    and each distinct source-order variant that can change rounded arithmetic.
    """
    _check_identity(model,profile,epochs)
    first=transition_row(model,None,2)
    if len(first)!=PARENT_STATES:raise Refusal('D11 frozen first-world support mismatch')
    buckets=[defaultdict(dict),defaultdict(dict)];arcs=0
    def add(epoch,world):
        c=_key(world_emission_signature(world,True))
        o=_key(world_emission_signature(world,False))
        if o not in buckets[epoch][c]:buckets[epoch][c][o]=world
    for old,_ in first:
        add(0,old)
        row=transition_row(model,old,2)
        arcs+=len(row)
        if arcs>ARCS:raise Refusal('D11 unsupported extra transition arc')
        for child,_ in row:add(1,child)
    if arcs!=ARCS:raise Refusal('D11 incomplete transition support')
    entries=[]
    for ep,bucket in enumerate(buckets):
        records=[]
        for k,variants in sorted(bucket.items()):
            records.append({'signature':k,
                 'source_order_representative_worlds':[w for _,w in sorted(variants.items())]})
        entries.append(records)
    result={'schema':SCHEMA_INDEX,'claim':'SOFT_ONLY','decision':'ABSTAIN',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([e.to_dict() for e in epochs]),
        'quadrature_order':2,'physical_epochs':2,'parents':len(first),'arcs':arcs,
        'signature_counts':[len(x) for x in entries],
        'source_order_counts':[sum(len(v) for v in b.values()) for b in buckets],
        'entries':entries,'complete_all_emission_support':True,
        'exact_real_signature_order_invariance_from_nonnegative_Poisson_origin_sum':True,
        'source_binary64_order_variants_not_silently_collapsed':True,
        'quantile_error_included':False,'source_fsum_accumulation_error_included':False}
    result['index_content_sha256']=hashlib.sha256(_json_bytes({k:v for k,v in result.items() if k!='index_content_sha256'})).hexdigest()
    return result


def _validate_index(index):
    if not isinstance(index,dict) or index.get('schema')!=SCHEMA_INDEX or index.get('claim')!='SOFT_ONLY' or index.get('decision')!='ABSTAIN':
        raise Refusal('D11 valid soft index required')
    sha=index.get('index_content_sha256')
    if sha!=hashlib.sha256(_json_bytes({k:v for k,v in index.items() if k!='index_content_sha256'})).hexdigest():
        raise Refusal('D11 index hash mismatch')
    if index.get('parents')!=PARENT_STATES or index.get('arcs')!=ARCS or index.get('complete_all_emission_support') is not True:
        raise Refusal('D11 incomplete emission index')
    if index.get('model_sha256')!=PINNED_MODEL_SHA256 or index.get('profile_sha256')!=PINNED_PROFILE_SHA256 or index.get('observations_sha256')!=PINNED_OBSERVATIONS_SHA256:
        raise Refusal('D11 mixed scientific sources')
    if len(index.get('entries',[]))!=2 or index['signature_counts']!=[len(x) for x in index['entries']]:
        raise Refusal('D11 index size mismatch')


def audit_shard(model,profile,epochs,index,*,epoch,start,stop,max_per_shard=1024):
    _check_identity(model,profile,epochs);_validate_index(index)
    if type(epoch)is not int or epoch not in (0,1) or any(type(x)is not int for x in (start,stop,max_per_shard)) or not (0<=start<stop<=len(index['entries'][epoch]) and stop-start<=max_per_shard<=1024):
        raise Refusal('D11 shard position/budget invalid')
    entries=index['entries'][epoch][start:stop]
    worst=F(0);upper=F(0);support_count=0;variants=0
    digest_obj=hashlib.sha256()
    for rec in entries:
        signature=json.loads(rec['signature'])
        worlds=rec['source_order_representative_worlds']
        if not worlds:raise Refusal('D11 empty signature class')
        canon=tuple(recursive_tuple(signature))
        rep=recursive_tuple(worlds[0]);
        if world_emission_signature(rep,True)!=canon:
            raise Refusal('D11 changed canonical physical signature')
        check=fixed_world_any_epoch_binary64_subcertificate(model,epochs[epoch],profile,rep)
        l=F(check['true_fixed_binary_W_density_lower_exact'])
        h=F(check['true_fixed_binary_W_density_upper_exact'])
        if l<0 or h<l:raise Refusal('D11 malformed exact-real Janossy reference interval')
        cls_worst=F(0); orders=set()
        for val in worlds:
            w=recursive_tuple(val)
            if world_emission_signature(w,True)!=canon:raise Refusal('D11 mixed exact-real emission aliases')
            order=world_emission_signature(w,False)
            if order in orders:raise Refusal('D11 duplicate rounded order variant')
            orders.add(order)
            p=selected_epoch_likelihood(model,w,epochs[epoch],profile,'A')
            if not math.isfinite(p) or p<0:raise Refusal('D11 invalid source binary64 likelihood')
            fp=F.from_float(p)
            er=max(abs(fp-l),abs(fp-h))
            if er>F(1,10**9):raise Refusal('D11 emitted mark likelihood exceeds strict rational error scope')
            cls_worst=max(cls_worst,er)
            variants+=1
        worst=max(worst,cls_worst);upper=max(upper,h);support_count+=1
        digest_obj.update(_json_bytes({'signature':rec['signature'], 'lower':str(l),'upper':str(h),
                    'max_source_error_exact':str(cls_worst),'order_variants':len(orders)}))
        digest_obj.update(b'\n')
    return {'schema':SCHEMA_SHARD,'claim':'SOFT_ONLY','decision':'ABSTAIN',
          'index_content_sha256':index['index_content_sha256'],
          'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
          'observations_sha256':digest([e.to_dict() for e in epochs]),
          'epoch':epoch,'start':start,'stop':stop,
          'canonical_emissions_certified':support_count,'source_order_variants_checked':variants,
          'rational_interval_and_binary64_comparison_ledger_sha256':digest_obj.hexdigest(),
          'max_source_likelihood_absolute_error_upper_exact':str(worst),
          'max_exact_real_likelihood_upper_exact':str(upper),
          'W_nodes_held_fixed_binary_rational':True,
          'full_source_observation_likelihood_numerical_error_certified_on_frozen_grid':False,
          'source_evidence_fsum_certified':False,
          'continuous_W_bias_certified':False}


def merge_shards(index,parts):
    _validate_index(index)
    if type(parts)is not list or not parts:raise Refusal('D11 nonempty shards required')
    all_s=[];lims=[];samples=[];maxerror=[];maxvalue=[]
    for ep in (0,1):
        selected=sorted((p for p in parts if p.get('epoch')==ep),key=lambda p:p.get('start',-1))
        if not selected:raise Refusal('D11 missing epoch')
        cursor=0;cnt=var=0;w=F(0);u=F(0)
        for p in selected:
            if p.get('schema')!=SCHEMA_SHARD or p.get('claim')!='SOFT_ONLY' or p.get('decision')!='ABSTAIN' or p.get('index_content_sha256')!=index['index_content_sha256'] or p.get('model_sha256')!=index['model_sha256'] or p.get('profile_sha256')!=index['profile_sha256'] or p.get('observations_sha256')!=index['observations_sha256']:
                raise Refusal('D11 inconsistent shard identity or claim')
            if p.get('start')!=cursor or not (p.get('stop')>cursor):raise Refusal('D11 missing/overlap shard interval')
            if p.get('canonical_emissions_certified')!=p['stop']-p['start'] or not isinstance(p.get('rational_interval_and_binary64_comparison_ledger_sha256'),str) or len(p['rational_interval_and_binary64_comparison_ledger_sha256'])!=64:
                raise Refusal('D11 incomplete shard science ledger')
            if any(p.get(k) is not False for k in ('full_source_observation_likelihood_numerical_error_certified_on_frozen_grid','source_evidence_fsum_certified','continuous_W_bias_certified')):
                raise Refusal('D11 unearned certificate promotion')
            e=F(p['max_source_likelihood_absolute_error_upper_exact'])
            u0=F(p['max_exact_real_likelihood_upper_exact'])
            if not (0<=e<F(1,10**9) and 0<u0<100):raise Refusal('D11 error/likelihood budget invalid')
            w=max(w,e);u=max(u,u0);cnt+=p['canonical_emissions_certified'];var+=p['source_order_variants_checked']
            cursor=p['stop'];lims.append([ep,p['start'],p['stop']]);all_s.append(p)
        if cursor!=index['signature_counts'][ep] or var!=index['source_order_counts'][ep]:
            raise Refusal('D11 incomplete complete-input/canonical/order coverage')
        samples.append((cnt,var));maxerror.append(w);maxvalue.append(u)
    return {'schema':SCHEMA_MERGED,'claim':'SOFT_ONLY','decision':'ABSTAIN',
        'index_content_sha256':index['index_content_sha256'],
        'model_sha256':index['model_sha256'],'profile_sha256':index['profile_sha256'],
        'observations_sha256':index['observations_sha256'],
        'epochs':2,'parents':PARENT_STATES,'arcs':ARCS,
        'all_source_emission_signatures_covered':True,
        'canonical_count_per_epoch':[x[0] for x in samples],
        'binary64_order_signature_count_per_epoch':[x[1] for x in samples],
        'maximum_source_likelihood_absolute_error_exact_per_epoch':[str(x) for x in maxerror],
        'maximum_exact_real_likelihood_upper_exact_per_epoch':[str(x) for x in maxvalue],
        'first_epoch_mark_numeric_included':True,'second_epoch_mark_numeric_included':True,
        'source_likelihood_float_emitted_as_exact_rational_for_composition':True,
        'actual_binary64_evidence_fsum_rounding_included':False,
        'inverse_beta_node_perturbation_included':False,
        'continuous_W_integration_bias_included':False,
        'full_source_posterior_certified':False,
        'shard_count':len(all_s),'shard_intervals':lims,
        'shard_sha256s':[hashlib.sha256(_json_bytes(x)).hexdigest() for x in all_s]}
