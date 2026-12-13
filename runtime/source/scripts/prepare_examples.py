"""Generate the supplied deterministic SYNTHETIC fixtures, never secret keys."""
from pathlib import Path
import sys,json,csv,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from ffbbp.model import example_model
from ffbbp.gaussian_model import gaussian_example
from ffbbp.common import write_json
from ffbbp.observations import Scan,write_jsonl,calibrated_csv

def main():
 e=R/'examples';e.mkdir(exist_ok=True)
 for name,model in [('finite_model',example_model()),('gaussian_field_model',example_model(finite=False)),('continuous_model',gaussian_example()),('continuous_finite_field_model',gaussian_example(finite=True))]:write_json(e/(name+'.json'),model.to_dict())
 scans=[Scan(t,float(t),'reference-fixture',f'example-{t}',marks,calibration_id='synthetic-exact-fixture') for t,marks in enumerate([((-.2,),),((.4,),),((-.1,),)])]
 write_jsonl(e/'reference_scans.jsonl',scans)
 with (e/'measurement_input.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=['epoch','event_time','event_id','marks','active','partition','units']);w.writeheader()
  for t,marks in enumerate([[[.0]],[],[[.35],[.55]],[],[[.3]]]):
   w.writerow({'epoch':t,'event_time':10.+t,'event_id':f'csv-{t}','marks':json.dumps(marks),'active':'false' if t==3 else 'true','partition':'EXPERIMENT','units':'synthetic-raw-unit'})
 cal={'id':'synthetic-known-affine-v1','source_id':'synthetic-csv','input_units':'synthetic-raw-unit','output_units':'calibrated','matrix':[[1.2]],'offset':[-.1],'covariance':[[.02]],'clock_offset':-10.,'clock_uncertainty':.01,'max_clock_uncertainty':.05,'source_sha256':hashlib.sha256((e/'measurement_input.csv').read_bytes()).hexdigest(),'partition':'TRAIN'}
 write_json(e/'measurement_calibration.json',cal);write_jsonl(e/'measurement_expected.jsonl',calibrated_csv(e/'measurement_input.csv',cal))
 print('Prepared deterministic synthetic fixtures; no real-world data or secret keys generated.')
if __name__=='__main__':main()
