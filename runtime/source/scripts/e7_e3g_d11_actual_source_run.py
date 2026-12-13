"""Fresh untouched D4 algorithm result from original D10 parent for parity."""
import json,argparse
from pathlib import Path
from ffbbp.e7_e3g_d4_two_epoch_reference import from_scenario
p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--out',required=True)
a=p.parse_args();j=json.loads(Path(a.scenario).read_text());result=from_scenario(j)
Path(a.out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print('PASS SOURCE D4 q2',result['full_transition_arcs'],result['joint_T2_event_density_binary64'],flush=True)
