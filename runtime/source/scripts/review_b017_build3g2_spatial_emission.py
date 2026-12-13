#!/usr/bin/env python3
"""Independent scoped reviewer for B017 3G-2 emissions.

Independent from the NEW fast fixed-point interval builder: checks original
source-emission hex digest on EVERY 23,374 source-order representative, uses
OLDER exact-rational Build3D evaluator on deterministic signed samples,
verifies the normalization inequality from inherited exact-dyadic evidence.
A sampled independent math replay is NOT independently checking every new
fast interval arithmetic instruction. All claims stay private/soft-only.
"""
from __future__ import annotations
import json,sys,hashlib,math
from pathlib import Path
from fractions import Fraction as Q

class ReviewRefusal(Exception):pass

def pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ReviewRefusal('duplicate key')
        out[k]=v
    return out

def read_json(path):
    raw=Path(path).read_bytes()
    try:v=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s: (_ for _ in ()).throw(ReviewRefusal('nonfinite')))
    except (ValueError,TypeError,ReviewRefusal) as e:raise ReviewRefusal('malformed JSON') from e
    if raw!=(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode():
        raise ReviewRefusal('noncanonical or rewritten certificate')
    return v

def canon(v):return (json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

def dceil(x:Q,places=24):
    k=(x.numerator*10**places+x.denominator-1)//x.denominator
    return f'{k//10**places}.{k%10**places:0{places}d}'

def run(root,cert_path=None):
    root=Path(root)
    sys.path.insert(0,str(root))
    from ffbbp.b017_build3_source_bounds import admitted_case
    from ffbbp.e7_e3g_d11_mark_catalog import recursive_tuple,world_emission_signature
    from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
    from ffbbp.b017_build3d_binary64_witness import source_real_emission,spatial_real_row
    from ffbbp.e7_e3g_population_quadrature import transition_row

    path=Path(cert_path) if cert_path else root/'evidence/b017_build3g2_stage/BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json'
    cert=read_json(path)
    if cert.get('schema')!='FFBBP_B017_BUILD3G2_SOURCE_SPATIAL_SENSOR_AUDIT_V1' or cert.get('classification')!='PRIVATE' or cert.get('claim')!='SOFT_ONLY':raise ReviewRefusal('status/schema promotion')
    if (cert.get('protocol_sha256')!='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
        or cert.get('model_sha256')!='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
        or cert.get('profile_sha256')!='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
        or cert.get('parent_dev47_archive_sha256')!='c3fc146014de7da7c9ad16831b4f1b6485e2ef950d582eac38e7a571e1e7d201'
        or cert.get('case_observations_sha256')!={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a','C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}):
        raise ReviewRefusal('frozen parent/model/observation mismatch')
    for field,rel in (('source_signature_index_file_sha256','evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json'),
                      ('inherited_emitted_path_certificate_file_sha256','evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json'),
                      ('inherited_source_row_certificate_file_sha256','evidence/b017_build3f_stage/BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json')):
        if cert.get(field)!=hashlib.sha256((root/rel).read_bytes()).hexdigest():raise ReviewRefusal('inherited evidence file changed')
    for flag in ('continuous_beta_quadrature_accuracy_established','source_transition_assembly_completely_certified','all_spatial_source_rows_certified_by_this_build','complete_global_posterior_accuracy_established','independent_real_domain_field_detection_established','github_or_lean_used'):
        if cert.get(flag) is not False:raise ReviewRefusal('unsupported claim '+flag)
    if cert.get('complete_emission_signature_support_checked') is not True:raise ReviewRefusal('global signature coverage unproved')
    cases=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
    e=cert['emission_rows']
    if len(e)!=3 or [(x['case_id'],x['epoch']) for x in e]!=[(cases[0],0),(cases[0],1),(cases[1],1)]:raise ReviewRefusal('unexpected source cases')
    if [x['issued_source_signatures'] for x in e]!=[546,10914,10914] or not all(x['entire_epoch_source_order_covered'] for x in e):raise ReviewRefusal('coverage count changed')
    if [x['includes_marks'] for x in e]!=[False,False,True]:raise ReviewRefusal('marked vs unavailable confusion')
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    original={cid:admitted_case(protocol,cid) for cid in cases}
    index=read_json(root/'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json') if False else json.loads((root/'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json').read_bytes())
    known=index.pop('index_content_sha256',None)
    index_core=json.dumps(index,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
    if hashlib.sha256(index_core).hexdigest()!=known or index['source_order_counts']!=[546,10914] or index['parents']!=1058 or index['arcs']!=1153156:raise ReviewRefusal('frozen enumeration index modified')
    full_replayed=0;sampled=0
    for record in e:
        cid,ep=record['case_id'],record['epoch']
        _,model,profile,epochs=original[cid]
        srcsha=hashlib.sha256();max_source=Q(0)
        entries=index['entries'][ep]
        probes={0,1,2,len(entries)//4,len(entries)//2,(3*len(entries))//4,len(entries)-3,len(entries)-2,len(entries)-1}
        for ri,entry in enumerate(entries):
            for raw in entry['source_order_representative_worlds']:
                world=recursive_tuple(raw)
                if json.dumps(world_emission_signature(world,True),separators=(',',':'))!=entry['signature']:
                    raise ReviewRefusal('source signature changed')
                value=selected_epoch_likelihood(model,world,epochs[ep],profile,'A')
                srcsha.update(canon([ri,world,value.hex()]))
                max_source=max(max_source,Q.from_float(value));full_replayed+=1
                if ri in probes:
                    lo,hi=source_real_emission(model,profile,epochs[ep],world)
                    err=max(abs(Q.from_float(value)-lo),abs(Q.from_float(value)-hi))
                    if err>Q(record['max_issued_vs_ideal_real_abs_error_exact']):
                        raise ReviewRefusal('independent exact rational witness exceeds claimed ceiling')
                    sampled+=1
        if srcsha.hexdigest()!=record['source_hex_digest'] or max_source!=Q(record['max_issued_source_emission_exact']):
            raise ReviewRefusal('source-issued float digest/max changed')
        if dceil(Q(record['max_issued_vs_ideal_real_abs_error_exact']))!=record['max_issued_vs_ideal_real_abs_error_up_24dp']:
            raise ReviewRefusal('outward emission bound display false')
        if Q(record['max_issued_vs_ideal_real_abs_error_exact'])<0:raise ReviewRefusal('negative claimed bound')
    # A second, older independent exact-rational spatial implementation.
    _,model,profile,epochs=original[cases[0]]
    first=transition_row(model,None,2)
    criteria=[lambda core:len(core[2])==0,
              lambda core:len(core[2])==1 and core[0]==0,
              lambda core:len(core[2])==1 and core[0]==1,
              lambda core:len(core[2])==2 and any(len(x)==2 for x in core[3]),
              lambda core:len(core[2])==2 and all(len(x)==1 for x in core[3])]
    spatial=cert['spatial_probe']
    if spatial.get('all_spatial_source_rows_covered') is not False or spatial.get('spatial_source_components_checked')!=26:raise ReviewRefusal('spatial scope promotion')
    max_spatial=Q(0);n=0;dg=hashlib.sha256()
    for pred in criteria:
        found=next(((i,w) for i,(w,p) in enumerate(first) if pred(w[0])),None)
        if found is None:raise ReviewRefusal('missing spatial stratum')
        index,w=found;core=w[0]
        ids=tuple(i for i,s,ww in core[2]); weights=tuple(ww for i,s,ww in core[2])
        for field in (0,1):
            out=spatial_real_row(model,None,ids,core[3],field,weights)
            actual=dict(model.group.spatial_kernel(None,ids,core[3],field,weights))
            if set(out)!=set(actual):raise ReviewRefusal('spatial support mutated')
            for sites,(lo,hi) in out.items():
                err=max(abs(Q.from_float(actual[sites])-lo),abs(Q.from_float(actual[sites])-hi))
                max_spatial=max(max_spatial,err);n+=1
    if n!=26 or max_spatial>Q(spatial['maximum_absolute_spatial_ideal_real_error_up_24dp']):
        raise ReviewRefusal('spatial independent rational witness exceeds bound')
    # Exact normalization transport, independent from new Builder.
    old3e=json.load(open(root/'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json'))
    old3f=json.load(open(root/'evidence/b017_build3f_stage/BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json'))
    cap=Q(old3f['emitted_initial_row_mass_as_exact_dyadic'])*Q(old3f['emitted_conditional_row_mass_max_exact'])
    for r in cert.get('emission_only_indexed_posterior_transport',[]):
        cid=r['case_id'];e0=e[0];e1=next(x for x in e if x['case_id']==cid and x['epoch']==1)
        floor=Q(next(x for x in old3e['cases'] if x['case_id']==cid)['exact_source_factor_product_evidence'])
        delta=cap*(Q(e0['max_issued_vs_ideal_real_abs_error_exact'])*Q(e1['max_issued_source_emission_exact'])+Q(e1['max_issued_vs_ideal_real_abs_error_exact'])*Q(e0['max_ideal_emission_upper_up_to_grid']))
        if not 0<=delta<floor:raise ReviewRefusal('positive denominator assumption fails')
        if (Q(r['source_issued_factor_evidence_exact'])!=floor or Q(r['path_prior_kernel_total_mass_cap_exact'])!=cap or Q(r['path_unnormalized_L1_emission_error_exact'])!=delta or dceil(delta/floor)!=r['emission_only_indexed_source_vs_exact_real_posterior_TV_upper_24dp']):
            raise ReviewRefusal('normalization transport recomposition invalid')
    if len(cert['emission_only_indexed_posterior_transport'])!=2:raise ReviewRefusal('posterior comparison incomplete')
    return {'result':'PASS','scope':'EXHAUSTIVE_SOURCE_FLOAT_REPLAY_AND_INDEPENDENT_SELECTED_EXACT_REAL_INTERVALS',
            'source_order_emissions_replayed':full_replayed,'independent_exact_real_emission_witnesses':sampled,
            'independent_spatial_witnesses':n,'full_independent_exact_real_emission_replay':False,
            'continuous_beta_quadrature_error_established':False}

if __name__=='__main__':
    try:print(json.dumps(run(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None),sort_keys=True))
    except Exception as e:
        print('BUILD3G2_INDEPENDENT_REFUSAL:',repr(e),file=sys.stderr)
        raise SystemExit(1)
