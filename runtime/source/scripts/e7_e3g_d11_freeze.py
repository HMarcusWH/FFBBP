"""Build and replay the D11 complete unique emission arithmetic audit."""
import argparse,json,sys,hashlib
from pathlib import Path
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from ffbbp.e7_e3g_d11_mark_catalog import build_index,audit_shard,merge_shards

ROOT=Path(__file__).resolve().parents[1]
SCENARIO=ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json'

def jsonbytes(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()

def source():
 s=json.loads(SCENARIO.read_text());return (GaussianGroupBridgeModel.from_dict(s['model']),
       SelectedGaussianProfile.from_dict(s['profile']),
       tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs']))

def output(dest,name,obj,replay):
 raw=jsonbytes(obj);p=dest/name
 if replay:
  if not p.exists() or p.read_bytes()!=raw:raise RuntimeError('frozen source mismatch '+str(p))
 else:
  p.write_bytes(raw)
 print(name,'sha256',hashlib.sha256(raw).hexdigest(),flush=True)


def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',choices=['index','shard','merge'],required=True)
 p.add_argument('--out',type=Path,required=True);p.add_argument('--replay',action='store_true')
 p.add_argument('--epoch',type=int);p.add_argument('--start',type=int);p.add_argument('--stop',type=int)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
 model,profile,ep=source()
 if a.stage=='index':
  output(a.out,'D11_ALL_EMISSIONS_INDEX.json',build_index(model,profile,ep),a.replay)
 if a.stage=='shard':
  idx=json.loads((a.out/'D11_ALL_EMISSIONS_INDEX.json').read_text())
  o=audit_shard(model,profile,ep,idx,epoch=a.epoch,start=a.start,stop=a.stop)
  output(a.out,f'D11_MARK_E{a.epoch}_{a.start:04d}_{a.stop:04d}.json',o,a.replay)
 if a.stage=='merge':
  idx=json.loads((a.out/'D11_ALL_EMISSIONS_INDEX.json').read_text())
  parts=[json.loads(z.read_text()) for z in sorted(a.out.glob('D11_MARK_E*.json'))]
  output(a.out,'D11_MARK_ALL_SUPPORT.json',merge_shards(idx,parts),a.replay)

if __name__=='__main__': main()
