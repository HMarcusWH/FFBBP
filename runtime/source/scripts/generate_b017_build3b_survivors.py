"""Generate narrow independent-reviewable dev42 source-model Beta certificates."""
import hashlib,json,sys
from pathlib import Path
from ffbbp.b017_build3b_survivor_quantile import certify_survivors,CASE_SHAS

def generate(root,dest):
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    dest.mkdir(parents=True,exist_ok=True)
    cases=[]
    for cid in CASE_SHAS:
        x=certify_survivors(proto,cid)
        raw=(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
        file=dest/(cid+'_build3b_survivor_beta_certificate.json')
        file.write_bytes(raw)
        cases.append({'case_id':cid,'filename':file.name,'sha256':hashlib.sha256(raw).hexdigest(),
            'verified_coordinate_nodes':len(x['survivor_node_certificates']),
            'minimum_strict_margin_exact':x['minimum_strict_rational_margin']})
    info={'schema':'FFBBP_DEV42_BUILD3B_NUMERIC_EVIDENCE_INDEX_V1','classification':'PRIVATE',
          'claim':'SOFT_ONLY','ancestor_archive_sha256':'7b02817890640332e2f9aab0370424b7c0fd80eb62f7023df5ec1071884ec668',
          'source_integrands_complete':False,'continuous_beta_error_certified':False,
          'full_joint_posterior_TV_certified':False,'operational_claim_authorized':False,'cases':cases}
    (dest/'BUILD3B_EVIDENCE_INDEX.json').write_bytes((json.dumps(info,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())
    return info

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: python scripts/generate_b017_build3b_survivors.py OUTPUT_FOLDER')
    source=Path(__file__).resolve().parents[1]
    print(json.dumps(generate(source,Path(sys.argv[1])),indent=2))
