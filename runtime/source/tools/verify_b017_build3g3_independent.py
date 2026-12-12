#!/usr/bin/env python3
"""Independent structural + exact-rational spatial reviewer for FFBBP Build 3G-3.

Does not import the Build 3G-3 certificate generator. Full reproduction mode
also runs each original-source shard in a fresh process, checking byte parity.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from math import prod, isfinite
from pathlib import Path
import argparse,json,subprocess,sys

SRC=Path(__file__).resolve().parents[1]
if str(SRC) not in sys.path:sys.path.insert(0,str(SRC))
from ffbbp.b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, MODEL, PROFILE, CASE_SHAS
from ffbbp.e7_e3g_population_quadrature import transition_row,beta_quantiles
from ffbbp.continuous_influence import _base_stub
from ffbbp.b017_build3d_binary64_witness import spatial_real_row
from ffbbp.common import Refusal

PARENT='43c5dd4d692d76bc11da53a41a3fea85710debe96c76d9a269dc68703eb19c43'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PROTOCOL='evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
ARCS=1153156;PARENTS=1058;CONTEXTS=4818


def cbytes(o):
    return (json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')


def q(v):
    if type(v) not in (float,int) or not isfinite(v):raise Refusal('invalid dyadic input')
    return F.from_float(float(v))


def _audit_spatial(m,first):
    """Independent 10^32 directed-rational spatial method from historical dev44."""
    b=m.group.base
    seen=set();cls={0:0,1:0,2:0};lo=hi=F(1);maxabs=F(0)
    for old,_ in ((None,1.),*first):
        core=None if old is None else old[0]
        idsold={} if core is None else {i:s for i,s,w in core[2]}
        stub=_base_stub(m.group,core)
        nxt=0 if core is None else core[1]
        qdraws={i:beta_quantiles(m,old,i,2) for i in range(2)}
        for survivors,births,popprob in b.population_kernel(stub):
            if popprob<=0:continue
            ids=tuple(sorted((*survivors,*range(nxt,nxt+births))))
            for group_event,groups,groupprob in b.group_kernel(stub,ids):
                if groupprob<=0:continue
                for draws in product(*(qdraws[i] for i in ids)):
                    ws=tuple(item[0] for item in draws)
                    for field in range(2):
                        spatial_key=(tuple((i,idsold[i]) for i in ids if i in idsold),ids,groups,field,ws)
                        keyhash=sha256(repr(spatial_key).encode()).hexdigest()
                        if keyhash in seen:continue
                        seen.add(keyhash);cls[len(ids)]+=1
                        exact=spatial_real_row(m,core,ids,groups,field,ws)
                        issued=dict(m.group.spatial_kernel(core,ids,groups,field,ws))
                        if set(issued)!=set(exact) or not issued:
                            raise Refusal('independent spatial support differs')
                        for sites,(a,bound) in exact.items():
                            issuedp=q(issued[sites]);
                            if not 0<a<=bound<=1 or issuedp<=0:
                                raise Refusal('invalid independent exact-real spatial interval')
                            lo=min(lo,a/issuedp);hi=max(hi,bound/issuedp)
                            maxabs=max(maxabs,abs(issuedp-a),abs(bound-issuedp))
    if len(seen)!=CONTEXTS or not all(cls.values()):raise Refusal('independent spatial coverage incomplete')
    return seen,lo,hi,maxabs,cls


def _sample_assembly(model,old):
    """Independent Fraction multiplication of source-issued primitives (selected rows)."""
    base=model.group.base;core=None if old is None else old[0]
    stub=_base_stub(model.group,core)
    fp=base.field_initial if old is None else base.field_transition[core[0]]
    birth=0 if core is None else core[1]
    quant={i:beta_quantiles(model,old,i,2) for i in range(2)}
    target=defaultdict(F)
    for field,fprob in enumerate(fp):
        if fprob<=0:continue
        for survivors,news,pp in base.population_kernel(stub):
            if pp<=0:continue
            ids=tuple(sorted((*survivors,*range(birth,birth+news))))
            for event,groups,gprob in base.group_kernel(stub,ids):
                if gprob<=0:continue
                for drawn in product(*(quant[i] for i in ids)):
                    weights=tuple(v[0] for v in drawn)
                    qw=prod(v[1] for v in drawn)  # source-issued quadrature product
                    common=q(fprob)*q(pp)*q(gprob)*q(qw)
                    for sites,sprob in model.group.spatial_kernel(core,ids,groups,field,weights):
                        newcore=(field,birth+news,tuple((i,s,w) for i,s,w in zip(ids,sites,weights)),groups)
                        for ext in product(*(tuple(enumerate(row)) for row in model.extent_rows(old,newcore))):
                            extprob=prod(v for k,v in ext)
                            if extprob<=0:continue
                            newworld=(newcore,tuple(zip(ids,(k for k,v in ext))))
                            target[newworld]+=common*q(sprob)*q(extprob)
    issued=dict(transition_row(model,old,2))
    if set(issued)!=set(target) or len(issued)!=len(target):
        raise Refusal('independent assembled row support differs')
    ratios=[target[w]/q(p) for w,p in issued.items()]
    return min(ratios),max(ratios),len(issued)


def review(root:Path,shard_folder:Path,merged_path:Path,*,replay_all=False):
    root=Path(root);shard_folder=Path(shard_folder);merged_path=Path(merged_path)
    if sha256((root/PROTOCOL).read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('source protocol hash changed')
    _,m,profile,ep=admitted_case(root/PROTOCOL,CASES[0])
    _,m2,profile2,ep2=admitted_case(root/PROTOCOL,CASES[1])
    if (m.model_digest!=MODEL or m2.model_digest!=MODEL
        or profile.to_dict()!=profile2.to_dict() or ep[0].to_dict()!=ep2[0].to_dict()):
        raise Refusal('frozen C06/C08 source drift')
    files=sorted(shard_folder.glob('SHARD_*.json'))
    if len(files)<2:raise Refusal('missing independent shard files')
    shards=[json.loads(p.read_text()) for p in files]
    merged=json.loads(merged_path.read_text())
    if merged.get('schema')!='FFBBP_B017_BUILD3G3_FULL_SUPPORT_MERGED_V1' or merged.get('claim')!='SOFT_ONLY':
        raise Refusal('invalid merged certificate')
    sorted_shards=sorted(shards,key=lambda s:s.get('shard_start_parent',-1))
    cursor=0;tot=0;rows=0;branch=0;context_hashes=set()
    assembly_lo=assembly_hi=spatial_lo=spatial_hi=F(1)
    for sh in sorted_shards:
        st,stop=sh.get('shard_start_parent'),sh.get('shard_stop_parent')
        if (st!=cursor or type(stop)is not int or stop<=st or stop>PARENTS
            or sh.get('initial_and_conditional_rows_checked')!=stop-st+int(st==0)
            or sh.get('frozen_parent_dev48_archive_sha256')!=PARENT
            or sh.get('claim')!='SOFT_ONLY' or sh.get('model_sha256')!=MODEL
            or sh.get('protocol_sha256')!=PROTOCOL_SHA):
            raise Refusal('independent shard chain break')
        context_hashes.update(sh['context_key_hashes'])
        assembly_lo=min(assembly_lo,F(sh['source_transition_vs_exact_assembly_min_ratio']))
        assembly_hi=max(assembly_hi,F(sh['source_transition_vs_exact_assembly_max_ratio']))
        spatial_lo=min(spatial_lo,F(sh['exact_real_spatial_vs_issued_min_ratio']))
        spatial_hi=max(spatial_hi,F(sh['exact_real_spatial_vs_issued_max_ratio']))
        cursor=stop;tot+=sh['conditional_transition_arcs_checked'];rows+=sh['initial_and_conditional_rows_checked']
        branch+=sh['logical_branch_terms']
    if cursor!=PARENTS or tot!=ARCS or rows!=PARENTS+1 or len(context_hashes)!=CONTEXTS:
        raise Refusal('source arc/row/context coverage incomplete')
    if merged['source_conditional_arcs_covered']!=tot or merged['distinct_spatial_contexts_all_support']!=len(context_hashes) or merged['source_logical_branch_terms_checked']!=branch:
        raise Refusal('merged coverage/replay arithmetic mismatch')
    if sha256(cbytes(sorted(context_hashes))).hexdigest()!=merged['spatial_context_key_hash_union_sha256']:
        raise Refusal('source spatial context union digest mismatch')
    if sorted_shards and [sha256(cbytes(s)).hexdigest() for s in sorted_shards]!=merged['shard_receipt_sha256s']:
        raise Refusal('altered original shard evidence')
    lo=(assembly_lo*spatial_lo)**2;hi=(assembly_hi*spatial_hi)**2
    tv=(hi-lo)/(2*lo)
    if lo<=0 or tv<0 or F(merged['two_epoch_hybrid_normalized_path_TV_upper_18dp'])<tv:
        raise Refusal('invalid normalization TV upper bound')
    first=transition_row(m,None,2)
    if len(first)!=PARENTS:raise Refusal('independent first-world support mismatch')
    ctx,older_lo,older_hi,older_error,groups=_audit_spatial(m,first)
    if ctx!=context_hashes:raise Refusal('independent spatial signatures differ')
    # Independent dev44 10^-32 envelopes are deliberately wider than the
    # 2^-144 envelopes. The outward public 18-digit ceilings cover both.
    declared=F(merged['max_source_spatial_abs_error_upper_18dp'])
    if older_error>declared:raise Refusal('spatial published error ceiling unsupported by independent construction')
    oldlo=(assembly_lo*older_lo)**2;oldhi=(assembly_hi*older_hi)**2
    tv_ind=(oldhi-oldlo)/(2*oldlo)
    if tv_ind>F(merged['two_epoch_hybrid_normalized_path_TV_upper_18dp']):
        raise Refusal('published TV ceiling not supported by independent spatial construction')
    samples=[None,*[first[i][0] for i in (0,1,159,160,319,320,479,480,639,640,799,800,874,875,949,950,1057)]]
    for old in samples:
        l,h,n=_sample_assembly(m,old)
        if not assembly_lo<=l<=h<=assembly_hi:
            raise Refusal('sample independently reconstructed assembly outside full-support interval')
    if replay_all:
        for fp in files:
            sh=json.loads(fp.read_text())
            dest=shard_folder/('.REPLAY_'+fp.name)
            cmd=[sys.executable,str(root/'scripts/build3g3_shard.py'),'--root',str(root),
                 '--start',str(sh['shard_start_parent']),'--stop',str(sh['shard_stop_parent']),
                 '--out',str(dest)]
            try:subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=90)
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:raise Refusal('shard source replay failed') from e
            try:
                if dest.read_bytes()!=fp.read_bytes():raise Refusal('shard not byte-identical under cold source replay')
            finally:dest.unlink(missing_ok=True)
    return {'schema':'FFBBP_B017_BUILD3G3_INDEPENDENT_REVIEW_V1',
      'claim':'SOFT_ONLY','frozen_parent_dev48_sha256':PARENT,
      'independent_rational_spatial_contexts':len(ctx),'source_arc_support':tot,
      'independent_old_math_spatial_max_error_18dp':str(older_error),
      'spatial_entity_count_contexts':groups,'sample_assembled_rows':len(samples),
      'independent_old_math_TV_ceiling_supported':True,
      'all_source_shards_replayed_byte_identically':bool(replay_all),
      'full_runtime_accuracy_established':False,
      'continuous_beta_quadrature_certified':False,
      'operational_authorization':False,'decision':'PASS_SCOPED_ONLY'}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=SRC)
    ap.add_argument('--shards',type=Path,required=True)
    ap.add_argument('--merged',type=Path,required=True)
    ap.add_argument('--replay-all',action='store_true')
    args=ap.parse_args()
    print(json.dumps(review(args.source,args.shards,args.merged,replay_all=args.replay_all),sort_keys=True))

if __name__=='__main__':main()
