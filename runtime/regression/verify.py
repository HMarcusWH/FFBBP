"""Reconcile selected local outcomes with the frozen R94 plan, without rerunning tests."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import io
import json
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT/'records'
DATA = ROOT/'regression'/'receipts.zip'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def junit(data):
    found = {}
    for c in ET.fromstring(data).iter('testcase'):
        name = c.attrib['classname']+'::'+c.attrib['name']
        require(name not in found, 'duplicate within receipt '+name)
        verdicts = [e for e in c if e.tag in ('error','failure','skipped')]
        require(len(verdicts)<=1, 'multiple outcomes '+name)
        outcome = 'passed'
        detail = ''
        if verdicts:
            elem = verdicts[0]
            outcome = 'failed' if elem.tag=='failure' else elem.tag
            detail = ' '.join(elem.get('message','').split())[:220]
        found[name] = (outcome,detail)
    require(found, 'empty receipt')
    return found


def index(z):
    expected = {}
    groups = json.loads(z.read('history/RUN_PLAN.json'))['groups']
    for group,entry in groups.items():
        for node in entry['expected_node_ids']:
            path,func = node.split('::',1)
            key = path.removesuffix('.py').replace('/','.')+'::'+func
            require(key not in expected, 'duplicate frozen name '+key)
            expected[key] = (group,key)
    require(len(groups)==19 and len(expected)==7879, 'wrong inherited plan')
    for group,n in [('extra_103',103), ('extra_http6',6), ('extra_r93_40',40)]:
        old = junit(z.read('history/'+group+'.xml'))
        require(len(old)==n, group)
        for key,(result,_) in old.items():
            short = key.split('.tests.',1)[-1]
            require(short not in expected and result=='passed', 'additional archive mismatch')
            expected[short] = (group,key)
    require(len(expected)==8028 and len(set(k for g,k in expected.values()))==8028,'identity total')
    return expected


def compile_records(data=DATA, partial=False):
    with zipfile.ZipFile(data) as z:
        names = z.namelist()
        require(len(set(names))==len(names) and not z.testzip(),'receipt archive integrity')
        expected = index(z)
        chosen, compare = {}, {}
        hashes = {k:digest(z.read(k)) for k in names}
        for path in sorted(names):
            if path.startswith('history/'):
                continue
            require(path.startswith(('local/','additional_py313/')) and path.endswith('.xml'),path)
            selected = chosen if path.startswith('local/') else compare
            if path == 'local/corrected_u06b.xml':
                continue
            for key, result in junit(z.read(path)).items():
                require(key in expected and key not in selected, 'unexpected or repeated '+key+' in '+path)
                selected[key] = (*result,path)
        corrected = junit(z.read('local/corrected_u06b.xml'))
        require(len(corrected)==27,'adapter count')
        before = Counter()
        for key, result in corrected.items():
            require(key.startswith('tests.test_u06b_u05_native_bridge::')
                    and chosen[key][2]=='local/slice_rest_04_08.xml','unexpected replacement')
            before[chosen[key][0]] += 1
            chosen[key] = (*result,'local/corrected_u06b.xml')
        legacy = (RECORDS/'legacy109.json').read_bytes()
        hashes['../records/legacy109.json'] = digest(legacy)
        for key,result in json.loads(legacy)['identities'].items():
            require(key in expected and key not in chosen and expected[key][0] in ('extra_103','extra_http6'),
                    'legacy coverage '+key)
            reason = result.get('reason','').strip().splitlines()
            chosen[key] = (result['outcome'],reason[-1] if reason else '', '../records/legacy109.json')
        missing = set(expected)-set(chosen)
        if partial and missing:
            print('remaining',len(missing),Counter(expected[k][0] for k in missing),
                  Counter(k.split('::')[0] for k in missing))
            return
        require(not missing and set(compare)<=set(chosen),'incomplete outcome coverage')
    out = io.StringIO()
    w = csv.writer(out,lineterminator='\n')
    w.writerow(['group','frozen_identity','local_identity','outcome','detail','receipt','py313_outcome','py313_receipt'])
    groups = defaultdict(Counter)
    for k,(g,original) in sorted(expected.items(), key=lambda row:row[1]):
        result, msg, path = chosen[k]
        other, _, alt = compare.get(k,('','',''))
        require(result in ('passed','failed','error','skipped'),'unknown outcome')
        groups[g][result] += 1
        w.writerow([g,original,k,result,msg,path,other,alt])
    body = out.getvalue().encode()
    report = dict(schema='PRIVATE_FFBBP_R94_RECONCILIATION_1', archived_identities=len(expected),
                  scope='Development runs across multiple source snapshots, with selected complete retries',
                  single_candidate_cold_replay=False, inherited_acceptance_transferred=False,
                  release_authorized=False, groups=groups,
                  selected=Counter(row[0] for row in chosen.values()),
                  adapter_before_replacement=before, adapter_after_replacement=Counter(r[0] for r in corrected.values()),
                  separate_python313=Counter(r[0] for r in compare.values()),
                  local_nonpass_matched_on_python313=sorted(
                      k for k,r in compare.items() if r[0]=='passed' and chosen[k][0]!='passed'),
                  csv_sha256=digest(body), archive_sha256=digest(data.read_bytes()), member_hashes=hashes)
    return body,(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()


def verify():
    csv_bytes, summary = compile_records()
    require((RECORDS/'regression.csv').read_bytes()==csv_bytes, 'ledger mismatch')
    require((RECORDS/'regression.json').read_bytes()==summary, 'summary mismatch')
    return json.loads(summary)['selected']


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True))
