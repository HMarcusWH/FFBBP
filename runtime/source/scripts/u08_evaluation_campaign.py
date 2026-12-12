#!/usr/bin/env python3
"""Reproduce actual native evaluation/parity on the retained MOT17 training views.

No detector is executed. No labels, images or third-party predictions are published.
The output directory must be new; native and data inputs are externally pinned.
"""
from pathlib import Path
import argparse,json,os,subprocess,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Refusal,write_json,digest
from ffbbp.u08_mot_data import CheckedArchive,prepare_mot17,verify_bundle
from ffbbp.u08_native_eval import run_native_job,verify_native


def main():
    p=argparse.ArgumentParser();p.add_argument('--labels',required=True);p.add_argument('--tracks',required=True)
    p.add_argument('--native-archive',required=True);p.add_argument('--out',required=True)
    p.add_argument('--labels-sha',default='0aa79322e91583369f42f17c4d79a0b145380d8732487bba59272048dc82b2b9')
    p.add_argument('--tracks-sha',default='2f072f4ba7e94ea9ba1c562960b390c87ddfb8be99b4a64a549d3be5e7d21e6f')
    a=p.parse_args();out=Path(a.out).resolve();source=Path(__file__).resolve().parents[1]
    if out.exists():raise Refusal('new campaign directory required')
    out.mkdir(parents=True)
    lp=source/'release/U08_TRACKEVAL_SOURCE_LOCK.json';lock=json.loads(lp.read_text())
    labels=CheckedArchive(a.labels,a.labels_sha);tracks=CheckedArchive(a.tracks,a.tracks_sha)
    vendor=CheckedArchive(a.native_archive,lock['archive_sha256'])
    native=out/'native';native.mkdir()
    for rel in lock['members']:
        q=native/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(vendor.read('TrackEval-master/'+rel))
    verify_native(native,lock)
    sequences=sorted(n.split('/')[1] for n in labels.names if n.startswith('train/') and n.endswith('/seqinfo.ini'))
    protocol={'schema':'U08_FROZEN_NATIVE_DEVELOPMENT_PROTOCOL_V1','sequences':sequences,
      'data_kind':'ARCHIVED_THIRD_PARTY_MOT17_OUTPUTS','partition':'TRAIN_DEVELOPMENT',
      'metrics':['HOTA','CLEAR','Identity','Count'],'do_preprocess':True,'identity_threshold':.5,
      'parity_gate':'ALL_NATIVE_METRIC_FIELDS_EXACT_JSON_VALUE_EQUALITY','method_selection_after_results':False,
      'expected_views':21,'expected_physical_sequences':7,'raw_detector_execution':False,
      'new_ffbbp_tracking_performance_claim':False}
    if len(sequences)!=21 or len({s.rsplit('-',1)[0] for s in sequences})!=7:
        raise Refusal('different dataset requires a newly declared study protocol')
    write_json(out/'FROZEN_PROTOCOL.json',protocol)
    bundle=out/'bundle';m=prepare_mot17(labels,tracks,sequences,bundle)
    write_json(out/'INTAKE.json',m)
    r=run_native_job(source,bundle,m['content_digest'],native,lp,out/'adapter',timeout_seconds=300)
    cmd=[sys.executable,'-I','-B',str(source/'ffbbp_research_reference/u08_direct_native.py'),
        '--bundle',str(bundle),'--native',str(native),'--lock',str(lp),'--out',str(out/'direct_metrics.json')]
    write_json(out/'DIRECT_COMMAND.json',{'argv':cmd,'timeout_seconds':300,'direct_original_evaluator_api':True})
    env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    t=time.monotonic();timed_out=False
    with (out/'direct_stdout.txt').open('wb') as so,(out/'direct_stderr.txt').open('wb') as se:
        try:proc=subprocess.run(cmd,cwd=out,env=env,stdout=so,stderr=se,timeout=300);code=proc.returncode
        except subprocess.TimeoutExpired:code=None;timed_out=True
    write_json(out/'DIRECT_TERMINAL.json',{'exit_code':code,'timed_out':timed_out,'elapsed_seconds':time.monotonic()-t})
    if code!=0:raise Refusal('direct native control did not complete')
    direct=json.loads((out/'direct_metrics.json').read_text());equal=direct==r['metrics']
    if not equal:raise Refusal('adapter/native metric discrepancy')
    verify_native(native,lock);verify_bundle(bundle,m['content_digest'])
    combined=r['metrics']['COMBINED_SEQ']['pedestrian']
    copies=[]
    for physical in sorted({s.rsplit('-',1)[0] for s in sequences}):
        group=[x for x in m['sequences'] if x['physical_sequence']==physical]
        copies.append({'physical_sequence':physical,'detector_views':len(group),
          'same_truth_bytes':len({s['hashes']['EVALUATOR_TRUTH'] for s in group})==1,
          'same_reference_track_bytes':len({s['hashes']['REFERENCE_TRACKS'] for s in group})==1})
    accepted={'schema':'U08_NATIVE_MOT17_DEVELOPMENT_PARITY_V1','accepted':equal,
      'source_protocol_digest':digest(protocol),'bundle_digest':m['content_digest'],
      'native_archive_sha256':lock['archive_sha256'],'raw_row_totals':{role:sum(s['rows'][role] for s in m['sequences']) for role in ('PUBLIC_DETECTIONS','EVALUATOR_TRUTH','REFERENCE_TRACKS')},
      'evaluated_views':21,'independent_physical_sequences':7,
      'metadata_frame_total_across_views':sum(s['sequence']['frames'] for s in m['sequences']),
      'physical_frame_total':sum(s['sequence']['frames'] for s in m['sequences'] if s['sequence']['name'].endswith('-SDP')),
      'cross_view_repetition':copies,'all_native_output_values_equal':True,
      'combined_metrics':{'HOTA_mean':sum(combined['HOTA']['HOTA'])/len(combined['HOTA']['HOTA']),
          'IDF1':combined['Identity']['IDF1'],'MOTA':combined['CLEAR']['MOTA'],'Count':combined['Count']},
      'scope':r['scope'],'caveats':['Scores belong to retained third-party outputs, NOT newly run FFBBP tracking.',
        'Adapter parity uses the same native algorithms twice; the separate tiny-case oracle covers only unambiguous synthetic cases.',
        'Training views are development data, not untouched confirmation or external replication.',
        'Sequence-specific rights/calibration and real image/checkpoint execution remain unaccepted.']}
    write_json(out/'ACCEPTANCE.json',accepted);print(json.dumps(accepted,indent=2))

if __name__=='__main__':main()
