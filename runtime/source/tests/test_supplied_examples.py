from pathlib import Path
import json
import jsonschema
import numpy as np
import pytest
from ffbbp.cli import load_model,main
from ffbbp.observations import load_jsonl,calibrated_csv
from ffbbp.reference import integrate_finite
from ffbbp.common import Budget
R=Path(__file__).parents[1]

@pytest.mark.parametrize('name',['finite_model','gaussian_field_model','continuous_model','continuous_finite_field_model'])
def test_supplied_model_loads(name):
 m=load_model(R/'examples'/f'{name}.json');assert m.K>0;assert m.M>0


def test_supplied_scan_schema():
 schema=json.loads((R/'schemas/scan.schema.json').read_text())
 for file in ['reference_scans.jsonl','measurement_expected.jsonl']:
  for scan in load_jsonl(R/'examples'/file):jsonschema.validate(json.loads(json.dumps(scan.to_dict())),schema)
 with pytest.raises(jsonschema.ValidationError):jsonschema.validate({'epoch':0,'event_time':0,'source_id':'s','event_id':'e','marks':[[1.]],'active':False},schema)


def test_supplied_calibrated_csv(tmp_path):
 cal=json.loads((R/'examples/measurement_calibration.json').read_text());scans=calibrated_csv(R/'examples/measurement_input.csv',cal)
 assert [s.to_dict() for s in scans]==[s.to_dict() for s in load_jsonl(R/'examples/measurement_expected.jsonl')]
 assert main(['adapt-csv','--input',str(R/'examples/measurement_input.csv'),'--calibration',str(R/'examples/measurement_calibration.json'),'--out',str(tmp_path/'observations.jsonl')])==0
 assert main(['infer','--model',str(R/'examples/gaussian_field_model.json'),'--observations',str(tmp_path/'observations.jsonl'),'--particles','6','--out',str(tmp_path/'result')])==0


def test_supplied_reference_agrees():
 model=load_model(R/'examples/finite_model.json');ss=load_jsonl(R/'examples/reference_scans.jsonl');b=Budget(max_hypotheses=None,history_lag=None)
 a=integrate_finite(model,ss,'A',b);bb=integrate_finite(model,ss,'B',b)
 assert a['log_evidence']==pytest.approx(bb['log_evidence'],abs=1e-11)
 assert np.array(a['field_mean'])==pytest.approx(np.array(bb['field_mean']),abs=1e-11)
