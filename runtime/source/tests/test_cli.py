import json,subprocess,sys
from pathlib import Path
from ffbbp.cli import main

def test_cli_demo_and_infer(tmp_path):
 out=tmp_path/'demo';assert main(['demo','--family','continuous','--steps','3','--particles','6','--out',str(out)])==0
 assert (out/'posterior.json').is_file();target=tmp_path/'replayed'
 assert main(['infer','--model',str(out/'model.json'),'--observations',str(out/'observations.jsonl'),'--particles','6','--out',str(target)])==0
 assert json.loads((out/'posterior.json').read_text())==json.loads((target/'posterior.json').read_text())

def test_cli_finite_reference(tmp_path):
 out=tmp_path/'demo';assert main(['demo','--family','finite-state','--engine','finite','--steps','2','--hypotheses','0','--out',str(out)])==0
 assert main(['reference','--model',str(out/'model.json'),'--observations',str(out/'observations.jsonl'),'--out',str(tmp_path/'ref.json')])==0

def test_cli_bad_input(tmp_path):
 assert main(['infer','--model',str(tmp_path/'missing'),'--observations','none','--out',str(tmp_path/'out')])==2
