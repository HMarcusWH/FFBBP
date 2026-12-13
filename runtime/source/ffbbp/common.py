"""Deterministic serialization and explicit resource/numeric refusal contracts."""
from __future__ import annotations
import dataclasses, hashlib, json, math, time
from pathlib import Path
from sys import float_info
from typing import Any
import numpy as np

class Refusal(ValueError):
    """A request violates a declared model/data/security contract."""
class BudgetExceeded(Refusal):
    """No completed calculation: this is not a negative scientific result."""
class NumericInconclusive(Refusal):
    """No finite, positive normalized evidence can be returned."""
class ZeroLikelihood(NumericInconclusive):
    """Zero support under the represented model, distinct from numeric failure."""

def plain(value:Any)->Any:
    if dataclasses.is_dataclass(value): return plain(dataclasses.asdict(value))
    if isinstance(value,np.ndarray): return value.tolist()
    if isinstance(value,np.generic): return value.item()
    if isinstance(value,dict): return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)): return [plain(v) for v in value]
    return value

def canonical(value:Any)->bytes:
    return json.dumps(plain(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def digest(value:Any)->str: return hashlib.sha256(canonical(value)).hexdigest()

def write_json(path:str|Path,value:Any):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_bytes(json.dumps(plain(value),indent=2,sort_keys=True,allow_nan=False).encode()+b'\n');tmp.replace(path)

@dataclasses.dataclass(frozen=True)
class Budget:
    max_hypotheses:int|None=48
    max_associations:int=100000
    max_paths:int=100000
    max_field_paths:int=10000
    max_tracks:int=256
    max_reference_terms:int=2000000
    timeout_seconds:float=120.0
    history_lag:int|None=4
    def __post_init__(self):
        for n in ('max_associations','max_paths','max_field_paths','max_reference_terms','max_tracks'):
            if type(getattr(self,n)) is not int or getattr(self,n)<1: raise Refusal(n)
        for n in ('max_hypotheses','history_lag'):
            v=getattr(self,n)
            if v is not None and (type(v) is not int or v<1): raise Refusal(n)
        # bool is an int subclass. A flag must never select a one-second budget.
        if (type(self.timeout_seconds) not in (int, float)
                or not 0 < self.timeout_seconds <= float_info.max):
            raise Refusal('timeout_seconds')

class WorkMeter:
    def __init__(self,maximum:int,seconds:float):
        self.maximum=maximum;self.used=0;self.deadline=time.monotonic()+seconds
    def tick(self,amount:int=1):
        self.used+=amount
        if self.used>self.maximum:raise BudgetExceeded(f'work limit {self.maximum} exceeded')
        if time.monotonic()>self.deadline:raise BudgetExceeded('wall-clock budget exceeded')

def normalized(a,name='probability'):
    a = np.asarray(a, float)
    if not a.size or not np.all(np.isfinite(a)) or np.any(a < 0):
        raise NumericInconclusive(name)
    largest = float(a.max())
    if largest == 0:
        raise NumericInconclusive(name)
    # Retain the original rounding for ordinary inputs. Scale before the
    # reduction whenever the sum of finite weights could overflow.
    with np.errstate(under='ignore'):
        if largest >= float_info.max / a.size:
            a = a / largest
        probabilities = a / float(a.sum())
    if not math.isclose(float(probabilities.sum()), 1.0, rel_tol=0, abs_tol=1e-12):
        raise NumericInconclusive(name)
    return probabilities

def check_rows(a,name):
    if not np.all(np.isfinite(a)) or np.any(a<0) or not np.allclose(np.sum(a,axis=-1),1,atol=1e-12,rtol=0):
        raise Refusal(f'{name}: nonnegative rows must sum to one')
