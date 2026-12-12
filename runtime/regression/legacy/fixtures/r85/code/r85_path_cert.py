"""R85 finite synthetic full hidden-path posterior with prospective rational enclosures.

This is not an operational detector, tracker, or physical probability model.
Requires SHA-pinned unchanged R83 and R84 predecessor ZIP files.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import hashlib, importlib.util, json, sys, tempfile, zipfile

class Refusal(ValueError):
    pass

FROZEN_PROTOCOL_SHA256 = '1f0fc351aa098d73eadde7562a1bc44b666778f1dd46d23c540a413b7a5a3e54'


def sha256(raw:bytes)->str: return hashlib.sha256(raw).hexdigest()
def fmt(x:Q)->str: return str(x.numerator) if x.denominator==1 else f'{x.numerator}/{x.denominator}'
def _hex64(v):return isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v)


def load_protocol(path):
    raw=Path(path).read_bytes()
    if sha256(raw)!=FROZEN_PROTOCOL_SHA256: raise Refusal('FROZEN_R85_PROTOCOL_DIGEST_MISMATCH')
    try: d=json.loads(raw)
    except (ValueError,UnicodeError) as e:raise Refusal('INVALID_R85_PROTOCOL') from e
    expected={'schema','study','date','synthetic_only','r83_archive_sha256','r83_model_source_sha256',
       'r83_fixture_sha256','r84_archive_sha256','r84_module_source_sha256','r84_frozen_protocol_sha256',
       'modes','precision_main_denominator','precision_stress_denominator','likelihood_abs_error_target',
       'posterior_path_tv_error_target','posterior_min_certified_evidence','approximation',
       'posterior_target','denominator_policy','acceptance','claim_limit','programme'}
    if set(d)!=expected or d['schema']!='FFBBP_R85_FROZEN_SYNTHETIC_PATH_CERTIFICATE_V1' or d['study']!='R85' or d['synthetic_only'] is not True:
        raise Refusal('UNRECOGNIZED_OR_NON_SYNTHETIC_PROTOCOL')
    if d['modes']!=['all_scores','high_only'] or d['precision_main_denominator']!=65536 or d['precision_stress_denominator']!=256:
        raise Refusal('UNSUPPORTED_FROZEN_GRID_OR_MODES')
    if (d['likelihood_abs_error_target'],d['posterior_path_tv_error_target'],d['posterior_min_certified_evidence'])!=('1/1024','1/20','1/1024'):
        raise Refusal('FROZEN_TOLERANCE_MUTATION')
    for k in ('r83_archive_sha256','r83_model_source_sha256','r83_fixture_sha256','r84_archive_sha256','r84_module_source_sha256','r84_frozen_protocol_sha256'):
        if not _hex64(d[k]):raise Refusal('INVALID_HASH_FORMAT')
    if d['posterior_target']!='P((Z_1,Z_2,Z_3) | complete observed joint (A,X)); full eight-path posterior, not merely P(Z_3 | A,X)':
        raise Refusal('WRONG_POSTERIOR_TARGET')
    if d['programme']!='PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE':raise Refusal('RELEASE_MUTATION')
    return d


def _verified_member_archive(archive,digest,members):
    p=Path(archive)
    if not p.is_file() or sha256(p.read_bytes())!=digest:raise Refusal('EXTERNAL_PREDECESSOR_ARCHIVE_MISMATCH')
    with zipfile.ZipFile(p) as z:
        if not set(members).issubset(z.namelist()):raise Refusal('MISSING_PREDECESSOR_MEMBERS')
        return tuple(z.read(k) for k in members)


def _import_verified(source:bytes,name:str):
    with tempfile.TemporaryDirectory(prefix='ffbbp_r85_trusted_') as t:
        path=Path(t)/(name+'.py');path.write_bytes(source)
        spec=importlib.util.spec_from_file_location(name,path)
        if spec is None or spec.loader is None:raise Refusal('BAD_TRUSTED_SOURCE_MODULE')
        mod=importlib.util.module_from_spec(spec)
        sys.modules[name]=mod
        try:spec.loader.exec_module(mod)
        except Exception:
            sys.modules.pop(name,None)
            raise
    return mod


def load_predecessors(r83_zip,r84_zip,proto):
    source,fixture=_verified_member_archive(r83_zip,proto['r83_archive_sha256'],
        ('code/r83_joint_law.py','fixtures/R83_SYNTHETIC_JOINT_LAW.json'))
    if sha256(source)!=proto['r83_model_source_sha256'] or sha256(fixture)!=proto['r83_fixture_sha256']:
        raise Refusal('PREDECESSOR_R83_INTERNAL_DIGEST_MISMATCH')
    approx_source,old_protocol=_verified_member_archive(r84_zip,proto['r84_archive_sha256'],
        ('code/r84_certified_approx.py','fixtures/R84_FROZEN_PROTOCOL.json'))
    if sha256(approx_source)!=proto['r84_module_source_sha256'] or sha256(old_protocol)!=proto['r84_frozen_protocol_sha256']:
        raise Refusal('PREDECESSOR_R84_INTERNAL_DIGEST_MISMATCH')
    r83=_import_verified(source,'r85_verified_r83_'+sha256(source)[:12])
    r84=_import_verified(approx_source,'r85_verified_r84_'+sha256(approx_source)[:12])
    law=r83.R83Law.from_dict(json.loads(fixture))
    if law.epochs!=3 or law.slots!=3:
        raise Refusal('UNSUPPORTED_NON_TINY_SYNTHETIC_LAW')
    return r83,r84,law


def floor_grid(x:Q,m:int)->Q: return Q(x.numerator*m//x.denominator,m)
def ceil_grid(x:Q,m:int)->Q: return -floor_grid(-x,m)
def near_grid(x:Q,m:int)->Q: return floor_grid(x+Q(1,2*m),m)


def exact_path_masses(r83,law,obs,mode,method='a'):
    """A enumerates source origins; B uses polynomial coefficient extraction."""
    r83.obs_check(law,obs,mode)
    if method not in ('a','b'):raise Refusal('UNKNOWN_EXACT_METHOD')
    polys={z:r83.poly_emission(law,z) for z in (0,1)} if method=='b' else None
    emissions={}
    for z in (0,1):
        for item in obs:
            if item is None: e=Q(1)
            elif method=='a':e=r83.direct_emission(law,z,item,mode)
            else:
                poly=polys[z]
                e=poly.get(tuple(item),Q(0)) if mode=='all_scores' else sum((v for (h,l),v in poly.items() if h==item),Q(0))
            emissions[z,repr(item)]=e
    out={}
    for path in product((0,1),repeat=law.epochs):
        w=law.initial_z[path[0]]
        for t,z in enumerate(path):
            if t:w*=law.k_z[path[t-1]][z]
            active=obs[t] is not None
            w*=r83.availability_probability(law,t,z,active,obs[t-1] is not None if t else None)
            w*=emissions[z,repr(obs[t])]
        out[path]=w
    return out


def sharp_box_tv_bound(lower,upper,point):
    """Largest possible total variation to point within a normalized coordinate box.

    TV(p,q)=max_S[p(S)-q(S)]; max p(S) within coordinate box and simplex
    = min(sum upper[S],1-sum lower[complement]). Computes all 2^8 subsets.
    This is exact for the RELAXED posterior box, not a sharp bound for the
    coupled unnormalized interval process.
    """
    n=len(lower)
    if n!=8 or len(upper)!=n or len(point)!=n:raise Refusal('WRONG_PATH_SUPPORT')
    if not all(Q(0)<=lower[i]<=point[i]<=upper[i]<=Q(1) for i in range(n)):
        raise Refusal('INVALID_NORMALIZED_BOX')
    if not sum(lower)<=1<=sum(upper) or sum(point)!=1:
        raise Refusal('NORMALIZED_BOX_INFEASIBLE')
    subset_low=[Q(0)]*(1<<n);subset_up=[Q(0)]*(1<<n);subset_q=[Q(0)]*(1<<n)
    for mask in range(1,1<<n):
        bit=mask&-mask;i=bit.bit_length()-1;prev=mask^bit
        subset_low[mask]=subset_low[prev]+lower[i]
        subset_up[mask]=subset_up[prev]+upper[i]
        subset_q[mask]=subset_q[prev]+point[i]
    all_low=subset_low[-1]
    tv=Q(0)
    for mask in range(1<<n):
        pSmax=min(subset_up[mask],1-(all_low-subset_low[mask]))
        tv=max(tv,pSmax-subset_q[mask])
    if not Q(0)<=tv<=Q(1):raise Refusal('TV_BOUND_RANGE')
    return tv

@dataclass(frozen=True)
class PathCertificate:
    paths:tuple[tuple[int,int,int],...]
    lower:tuple[Q,...]
    upper:tuple[Q,...]
    point:tuple[Q,...]
    evidence_lower:Q
    evidence_upper:Q
    approx_evidence:Q
    likelihood_error_bound:Q
    path_posterior_estimate:tuple[Q,...]|None
    path_posterior_intervals:tuple[tuple[Q,Q],...]|None
    path_tv_bound:Q|None
    likelihood_qualified:bool
    path_posterior_qualified:bool
    reasons:tuple[str,...]
    status:str
    point_l1_envelope:Q
    total_interval_width_envelope:Q


def certified_path(r83,law,obs,mode:str,m:int,like:Q,path_tv:Q,min_evidence:Q):
    r83.obs_check(law,obs,mode)
    if type(m) is not int or m not in (65536,256):raise Refusal('UNSUPPORTED_GRID')
    if (like,path_tv,min_evidence)!=(Q(1,1024),Q(1,20),Q(1,1024)):
        raise Refusal('FROZEN_TOLERANCE_MUTATION')
    if law.epochs!=3 or law.slots!=3:raise Refusal('UNSUPPORTED_LAW_SIZE')
    lo={():Q(1)};hi={():Q(1)};pt={():Q(1)}
    for t,item in enumerate(obs):
        new_lo={};new_hi={};new_pt={}
        active=item is not None
        for path in sorted(lo):
            for z in (0,1):
                prev_z=path[-1] if path else None
                trans=law.initial_z[z] if t==0 else law.k_z[prev_z][z]
                avail=r83.availability_probability(law,t,z,active,obs[t-1] is not None if t else None)
                emission=r83.poly_emission(law,z) if active else None
                if not active: em=Q(1)
                elif mode=='all_scores': em=emission.get(tuple(item),Q(0))
                else: em=sum((v for (h,l),v in emission.items() if h==item),Q(0))
                factor=trans*avail*em
                key=path+(z,)
                new_lo[key]=floor_grid(lo[path]*factor,m)
                new_hi[key]=ceil_grid(hi[path]*factor,m)
                new_pt[key]=near_grid(pt[path]*factor,m)
                if not Q(0)<=new_lo[key]<=new_pt[key]<=new_hi[key]:
                    raise Refusal('POINT_OUTSIDE_CERTIFIED_INTERVAL')
        lo,hi,pt=new_lo,new_hi,new_pt
    paths=tuple(sorted(pt))
    L=tuple(lo[p] for p in paths);U=tuple(hi[p] for p in paths);q=tuple(pt[p] for p in paths)
    dL=sum(L);dU=sum(U);dq=sum(q)
    e_like=max(dq-dL,dU-dq)
    point_env=Q((1<<law.epochs)-1,m) # (2+4+8)/(2M)=7/M
    width_env=Q((1<<(law.epochs+2))-6,m) # t1:2/M, t2:+8/M, t3:+16/M
    if e_like>width_env or dU-dL>width_env:
        raise Refusal('GLOBAL_ARITHMETIC_ENVELOPE_EXCEEDED')
    reasons=[];like_ok=e_like<=like
    if not like_ok: reasons.append('LIKELIHOOD_BOUND_EXCEEDS_FROZEN_TARGET')
    if dL<min_evidence:reasons.append('CERTIFIED_EVIDENCE_LOWER_THAN_FLOOR')
    if dL==0:reasons.append('ZERO_OR_UNCERTAIN_EVIDENCE_DENOMINATOR')
    if dq==0:reasons.append('ZERO_APPROXIMATE_EVIDENCE')
    est=None;intervals=None;bound=None
    if dL>0 and dq>0:
        est=tuple(v/dq for v in q)
        ints=[]
        for i in range(len(paths)):
            othersU=sum(U)-U[i];othersL=sum(L)-L[i]
            denlo=L[i]+othersU;denhi=U[i]+othersL
            lowerp=L[i]/denlo if denlo else Q(0)
            upperp=U[i]/denhi if denhi else Q(1)
            lowerp=max(Q(0),lowerp);upperp=min(Q(1),upperp)
            if not lowerp<=est[i]<=upperp:raise Refusal('ESTIMATOR_OUTSIDE_POSTERIOR_BOX')
            ints.append((lowerp,upperp))
        intervals=tuple(ints)
        bound=sharp_box_tv_bound(tuple(v[0] for v in intervals),tuple(v[1] for v in intervals),est)
        if bound>path_tv:reasons.append('PATH_POSTERIOR_TV_BOUND_EXCEEDS_FROZEN_TARGET')
    post_ok=like_ok and dL>=min_evidence and dq>0 and bound is not None and bound<=path_tv
    return PathCertificate(paths,L,U,q,dL,dU,dq,e_like,est,intervals,bound,like_ok,post_ok,
       tuple(reasons),'PASS_BOTH_TARGETS' if post_ok else 'REFUSE',point_env,width_env)


def verify_certificate(r83,r84,law,obs,mode,cert:PathCertificate):
    exactA=exact_path_masses(r83,law,obs,mode,'a')
    exactB=exact_path_masses(r83,law,obs,mode,'b')
    if exactA!=exactB:raise Refusal('INDEPENDENT_PATH_REFERENCE_MISMATCH')
    evidence=sum(exactA.values(),Q(0))
    if evidence!=r83.reference_a(law,obs,mode) or evidence!=r83.reference_b(law,obs,mode):
        raise Refusal('EXACT_EVIDENCE_DIFFERENT_FROM_R83')
    if not cert.evidence_lower<=evidence<=cert.evidence_upper:raise Refusal('EXACT_EVIDENCE_NOT_ENCLOSED')
    if abs(cert.approx_evidence-evidence)>cert.likelihood_error_bound:raise Refusal('LIKELIHOOD_CERTIFICATE_FALSE')
    point_l1_error=sum((abs(exactA[p]-cert.point[i]) for i,p in enumerate(cert.paths)),Q(0))
    if point_l1_error>cert.point_l1_envelope:
        raise Refusal('PROSPECTIVE_POINT_L1_ENVELOPE_FALSE')
    if any(not(cert.lower[i]<=exactA[p]<=cert.upper[i]) for i,p in enumerate(cert.paths)):
        raise Refusal('PATH_NUMERATOR_NOT_ENCLOSED')
    previous=r84.exact_final_numerators(r83,law,obs,mode)
    marginal=tuple(sum((v for p,v in exactA.items() if p[-1]==z),Q(0)) for z in (0,1))
    if previous!=marginal:raise Refusal('R84_FINAL_STATE_MARGINAL_CONTRADICTION')
    if evidence==0:
        if cert.path_posterior_qualified:raise Refusal('IMPOSSIBLE_HISTORY_PROMOTED')
        return {'exact_evidence':evidence,'actual_like_error':abs(evidence-cert.approx_evidence),
            'exact_path_posterior':None,'actual_path_tv_error':None,'exact_final_state_posterior':None,
            'point_l1_error':point_l1_error}
    exactpath=tuple(exactA[p]/evidence for p in cert.paths)
    if cert.path_posterior_intervals is not None:
        for i in range(len(exactpath)):
            if not cert.path_posterior_intervals[i][0]<=exactpath[i]<=cert.path_posterior_intervals[i][1]:
                raise Refusal('EXACT_PATH_POSTERIOR_OUTSIDE_INTERVAL')
    actual=None
    if cert.path_posterior_estimate is not None:
        actual=sum((abs(exactpath[i]-cert.path_posterior_estimate[i]) for i in range(len(exactpath))),Q(0))/2
        if actual>cert.path_tv_bound:raise Refusal('PATH_TV_BOUND_FALSE')
    final=tuple(v/evidence for v in marginal)
    return {'exact_evidence':evidence,'actual_like_error':abs(evidence-cert.approx_evidence),
        'exact_path_posterior':exactpath,'actual_path_tv_error':actual,'exact_final_state_posterior':final,
        'point_l1_error':point_l1_error}
