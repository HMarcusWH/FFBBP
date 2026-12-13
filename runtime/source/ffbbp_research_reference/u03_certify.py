"""U03 end-to-end selected-quantity bounds for bounded R8.0 fixtures.

The original R8.4 report remains conditional. This new report establishes its
upstream premises from u03_upstream, and uses individual R8.3 count certificates
with exact source-law offset/exposure and Lipschitz projection transport.
"""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
import hashlib
from ffbbp import p1p2_r80_contract as C
from ffbbp_research_reference import u03_upstream as U
from ffbbp_research_reference import p1p2_r83_interval_count as R83
from ffbbp_research_reference import p1p2_r84_mixture_bounds as R84

I=R84.I
SCHEMA='FFBBP_U03_R841_END_TO_END_SELECTED_QUANTITIES_V1'
MAX_WIDTH=0.001
MESHES=(8192,16384,32768)
PARENT_NUMERICAL_SHA={'ffbbp_research_reference/p1p2_r83_interval_count.py': 'bf295ed522c0fb4a6a41a7e1d809e58e79df57cbeda6a4aa7165fd61c7544eb7', 'ffbbp_research_reference/p1p2_r84_mixture_bounds.py': 'bcc4be8eee8ad7c326fde258613d8d943363fc338303cfe9b3db3163e6e052db'}

class Refusal(ValueError):pass

def _interval(x):return I.bounds(x['lo'],x['hi'])
def _width(x):return Q(x.u-x.l,R84.S)

def certify(raw, *, maximum_width=MAX_WIDTH):
    if type(maximum_width) is not float or not (0<maximum_width<=MAX_WIDTH):
        raise Refusal('U03_WIDTH_CONTRACT')
    root=Path(__file__).resolve().parents[1]
    for name,pin in PARENT_NUMERICAL_SHA.items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=pin:
            raise Refusal('U03_PARENT_NUMERICAL_SOURCE_CHANGED')
    case=C.validate(raw);up=U.enclose(case);cache={};certificates=[];out=[];attempted_nodes=0;failures=[]
    cf=case['c'];tilted=cf['status']=='ACTIVE' and cf['exposure']>0
    for row in up['components']:
        n=len(row['coordinates']);m=[_interval(x) for x in row['mean_base']]
        P=[[_interval(x) for x in line] for line in row['covariance_base']]
        a=_interval(row['precount_mass']);sel=[0,1,2,3,4,n-1]
        if tilted:
            b=[I.x(0) for _ in range(n)]
            b[1]=I.x(cf['field_gain']);b[2]=I.x(cf['nuisance_gain']);b[-1]=I.x(cf['operator_gain'])
            mu=sum((b[j]*m[j] for j in range(n)),I.x(0))
            vvec=[sum((P[i][j]*b[j] for j in range(n)),I.x(0)) for i in range(n)]
            v=sum((b[i]*vvec[i] for i in range(n)),I.x(0))
            args={'mu':float(Q(row['count_projection']['mu'])),
                  'variance':float(Q(row['count_projection']['variance'])),
                  'exposure':float(cf['exposure']),'log_rate':float(cf['log_rate']),
                  'field_offset':float(cf['pair_log_rate_gain']) if row['paired_report_origins'] else 0.0,
                  'count':cf['count']}
            if args['variance']<=0:raise Refusal('U03_DEGENERATE_COUNT_PROJECTION_NOT_ADMITTED')
            key=C.sha(args)
            if key not in cache:
                for mesh in MESHES:
                    attempted_nodes+=mesh+1
                    if attempted_nodes>3670208:raise Refusal('U03_SCALAR_ATTEMPT_BUDGET')
                    try:
                        cert=R83.integrate(**args,N=mesh,dps=55,tail_T=10,max_normalized_width=0.0001)
                        break
                    except R83.Refusal as exc:
                        failures.append({'input_sha256':key,'mesh':mesh,'reason':str(exc)})
                        if str(exc)!='R83_CERTIFIED_WIDTH_OVER_GATE' or mesh==MESHES[-1]:raise
                cache[key]=cert;certificates.append({'input_sha256':key,'certificate':cert})
            cert=cache[key]
            # The exact μ,v are inside m/P projection boxes. The source offset,
            # exposure, gains and count are pinned to their exact input values.
            for name in ('exposure','log_rate','field_offset'):
                if cert['input_hex'][name]!=args[name].hex():raise Refusal('U03_SCALAR_SOURCE_PARAMETER_MISMATCH')
            M0,M1,M2=R84._r83_upstream_robust_moments(cert,mu,v)
            t1=M1/M0;t2=M2/M0;direction=[x/v.sqrt() for x in vvec]
            if (t2-t1*t1).l<=0:raise Refusal('U03_TILTED_VARIANCE_POSITIVITY')
            mean=[m[j]+direction[j]*t1 for j in sel]
            second=[[P[i][j]+m[i]*m[j]+(m[i]*direction[j]+direction[i]*m[j])*t1+
                     direction[i]*direction[j]*(t2-1) for j in sel] for i in sel]
            mass=a*M0
        else:
            # Unavailable/missing C has identity state likelihood; its reporting
            # probability is already in the upstream mass. E=0,N=0 also identity.
            key=None;mass=a;mean=[m[j] for j in sel]
            second=[[P[i][j]+m[i]*m[j] for j in sel] for i in sel]
        out.append((row,mass,mean,second,key))
    Z=sum((r[1] for r in out),I.x(0))
    if Z.l<=0:raise Refusal('U03_NONPOSITIVE_EVIDENCE')
    w=[r[1]/Z for r in out]
    mean=[sum((w[k]*r[2][j] for k,r in enumerate(out)),I.x(0)) for j in range(6)]
    second=[[sum((w[k]*r[3][i][j] for k,r in enumerate(out)),I.x(0)) for j in range(6)] for i in range(6)]
    cov=[[second[i][j]-mean[i]*mean[j] for j in range(6)] for i in range(6)]
    if any(cov[i][i].l<=0 for i in range(6)):raise Refusal('U03_VARIANCE_LOWER_BOUND')
    sumw=sum(w,I.x(0))
    if not (sumw.l<=R84.S<=sumw.u):raise Refusal('U03_MIXTURE_NORMALIZATION')
    values=[Z,*w,*[r[1] for r in out],*[_interval(r[0]['precount_mass']) for r in out],*mean,*[x for row in cov for x in row]]
    width=max(_width(x) for x in values)
    if width>Q.from_float(maximum_width):raise Refusal('U03_FINAL_WIDTH_GATE')
    final_nodes=sum(v['N']+1 for v in cache.values())
    if final_nodes>2097216 or len(cache)>64:raise Refusal('U03_SCALAR_FINAL_WORK_BUDGET')
    return {'schema':SCHEMA,'qualification':'END_TO_END_DECLARED_QUANTITIES_NUMERICAL_ENCLOSURE',
        'source_case_sha256':up['source_case_sha256'],'model_identity':up['model_identity'],
        'observation_identity':up['observation_identity'],'profile_id':C.PROFILE_ID,
        'input_semantics':up['input_semantics'],'parent_numerical_source_sha256':PARENT_NUMERICAL_SHA,
        'upstream_origin_mass_certified':True,'upstream_gaussian_conditioning_certified':True,
        'assumed_upstream_error_radii':False,
        'arithmetic_assumptions':['Python arbitrary precision integer/Fraction arithmetic',
           'R83 mpmath.iv outward rounding and inherited Simpson/tail proof'],
        'full_density_pointwise_certified':False,'physical_sensor_calibration_certified':False,
        'external_scientific_qualification':False,'production_authorized':False,'programme_release':'DENY_FULL_RELEASE',
        'upstream':up,'scalar_certificates':certificates,'component_count':len(out),
        'components':[{'id':row['id'],'paired_report_origins':row['paired_report_origins'],
            'scalar_input_sha256':key,'precount_mass':_interval(row['precount_mass']).report(),
            'count_adjusted_mass':mass.report(),'posterior_probability':w[k].report(),
            'common_mean':[x.report() for x in cm]} for k,(row,mass,cm,_,key) in enumerate(out)],
        'common_coordinates':['F0','F1','Z','B0','B1','Q_OPERATOR_E1'],
        'evidence_density':Z.report(),'common_posterior_mean':[x.report() for x in mean],
        'common_posterior_covariance':[[x.report() for x in row] for row in cov],
        'max_output_width_exact':str(width),'max_output_width':float(width),
        'accepted_max_output_width':maximum_width,
        'work':{'origins':len(out),'unique_scalar_certificates':len(cache),'final_mesh_nodes':final_nodes,
                'attempted_mesh_nodes':attempted_nodes,'scalar_refinement_refusals':failures}}
