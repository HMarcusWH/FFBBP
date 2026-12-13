import collections, csv, hashlib, importlib.util, json, os, pathlib, shutil, subprocess, tempfile
ROOT=pathlib.Path('/tmp/ffbbp-merge57.ksdzdy')
OUT=pathlib.Path('/workspace/scratch/0b3aa0e37f20/dev54-evidence/final-custody40-clean')
PYTHON='/workspace/scratch/0b3aa0e37f20/ffbbp-extended-env/bin/python'
spec=importlib.util.spec_from_file_location('sweep',ROOT/'verification/diagnostics/dev54_regression.py'); sweep=importlib.util.module_from_spec(spec); spec.loader.exec_module(sweep)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
OUT.mkdir(mode=0o700)
source_map=sweep.inventory(ROOT/'runtime/source')
assert sweep.sha(sweep.canonical(source_map))=='f5588a1f23e77f02dc4f63edf3e12bae2b250401db161346d5f316e755595c0c'
expected=[r for r in sweep.historical() if r['test_identity'].startswith('r93_overlay.tests.test_r93_custody::')]
assert len(expected)==40
source_test=ROOT/'runtime/regression/test_r93_custody.py'
assert sha(source_test)=='ddf3b467f375239523d66f3ad3ba79dd8a6991cf38d113c4d12018571dad434d'
fixtures={
 'R83_SYNTHETIC_JOINT_LAW.json':ROOT/'runtime/regression/legacy/fixtures/r90/external/r83/fixtures/R83_SYNTHETIC_JOINT_LAW.json',
 'R88_FROZEN_PROTOCOL.json':ROOT/'runtime/regression/legacy/fixtures/r90/external/r88/fixtures/R88_FROZEN_PROTOCOL.json',
}
profile=json.loads((OUT.parent/'final-sweep/report.json').read_bytes())['environment']
with tempfile.TemporaryDirectory(prefix='ffbbp-custody40-') as tmp:
 stage=pathlib.Path(tmp); source=stage/'source'; shutil.copytree(ROOT/'runtime/source',source,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.pytest_cache'))
 assert sweep.inventory(source)==source_map
 test=stage/'r93_overlay/tests/test_r93_custody.py'; test.parent.mkdir(parents=True); shutil.copyfile(source_test,test)
 ref=stage/'reference'; ref.mkdir()
 for name,path in fixtures.items(): shutil.copyfile(path,ref/name)
 helper=stage/'dev54_collection_plugin.py'; helper.write_text(sweep.PLUGIN)
 env=sweep.child_environment(source,stage,OUT/'collection.json')
 env.update(FFBBP_R93_ROOT=str(source),FFBBP_R93_REFERENCE=str(ref))
 for name,value in profile['dispatch_environment'].items():
  if value is not None: env[name]=value
  else: env.pop(name,None)
 argv=[PYTHON,'-B','-m','pytest','-p','no:cacheprovider','-p','dev54_collection_plugin','--rootdir=.','--tb=short','-q','--junitxml='+str(OUT/'tests.xml'),'--basetemp='+str(stage/'pytest-temp'),'r93_overlay/tests/test_r93_custody.py','-W','error']
 with (OUT/'pytest.log').open('xb') as log:
  result=subprocess.run(argv,cwd=stage,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=180)
 unchanged=sweep.inventory(source)==source_map and sha(test)==sha(source_test) and all(sha(ref/name)==sha(path) for name,path in fixtures.items())
collected=json.loads((OUT/'collection.json').read_bytes())
found=sweep.junit((OUT/'tests.xml').read_bytes())
assert collected['collection_errors']==0
assert {r['identity'] for r in collected['collected']}=={r['test_identity'] for r in expected}==set(found)
assert len(collected['collected'])==len(found)==40
counts=dict(collections.Counter(r['outcome'] for r in found.values()))
(OUT/'source-manifest.json').write_bytes(sweep.canonical(source_map))
(OUT/'identities.json').write_bytes(sweep.canonical([{'identity':r['test_identity'],'frozen_identity_sha256':r['frozen_identity_sha256'],'outcome':found[r['test_identity']]['outcome']} for r in expected]))
record={
 'schema':'FFBBP_DEV54_CURRENT_SOURCE_CUSTODY40_V1',
 'status':'PASS_CURRENT_SOURCE_ONLY' if result.returncode==0 and counts=={'passed':40} and unchanged else 'FAIL',
 'source_sha256':sweep.sha(sweep.canonical(source_map)), 'source_files':len(source_map),
 'source_unchanged_after_tests':unchanged,
 'test_path':source_test.relative_to(ROOT).as_posix(), 'test_sha256':sha(source_test),
 'fixture_sha256':{path.relative_to(ROOT).as_posix():sha(path) for path in fixtures.values()},
 'r8_identities_sha256':sha(ROOT/'runtime/evidence/r8/identities.csv'),
 'runner_helper_sha256':sha(ROOT/'verification/diagnostics/dev54_regression.py'),
 'invocation_script_sha256':sha(pathlib.Path(__file__)),
 'counts':counts,'collected':len(collected['collected']),'executed':len(found),'exit_code':result.returncode,
 'python':'3.12.16','pytest_version':profile['packages']['pytest'],'cryptography_version':profile['packages']['cryptography'],
 'command':[PYTHON,'-B','-m','pytest','-p','no:cacheprovider','-p','dev54_collection_plugin','--rootdir=.','--tb=short','-q','--junitxml=<evidence>/tests.xml','--basetemp=<disposable-stage>/pytest-temp','r93_overlay/tests/test_r93_custody.py','-W','error'],
 'context':'Isolated current source, exact unmodified custody test body, two original fixture files; ephemeral journals and signing keys destroyed with temporary test tree.',
 'publication_excludes':['temporary test journals','private signing keys'],
 'source_sweep_overlay_count_changed':False,'original_8028_requalification':False,'strict_guest_receipt':False,'host_qualification':False,'independent_acceptance':False,'release_authorized':False,
 'evidence_sha256':{p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file()},
}
(OUT/'report.json').write_bytes(sweep.canonical(record)); print(json.dumps({k:record[k] for k in ('status','counts','source_sha256','source_unchanged_after_tests','exit_code')},indent=2))
raise SystemExit(result.returncode)
