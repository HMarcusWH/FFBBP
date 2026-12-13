"""Independent decimal-arithmetic check of frozen D9 emitted-factor witnesses.

NO import of ffbbp; the factors are already emitted source floats. This checks
arithmetic reconstruction, not source factor correctness, Beta, or sensors.
"""
import argparse,json,math,sys
from decimal import Decimal,localcontext
from fractions import Fraction as F
from pathlib import Path

ap=argparse.ArgumentParser()
ap.add_argument('--bundle',required=True)
ap.add_argument('--out',required=True)
a=ap.parse_args()
obj=json.loads(Path(a.bundle).read_text())
if obj.get('schema')!='FFBBP_E7_E3G_D9_ARITHMETIC_WITNESSES_V1' or len(obj.get('witnesses',[]))!=40:
    raise SystemExit('D9 witness bundle requires exactly 40 unique positions')
counts=set();max_rel=F(0);max_dec_rel=Decimal(0)
with localcontext() as ctx:
    ctx.prec=210
    for rec in obj['witnesses']:
        idx=(rec['parent_index'],rec['child_index'])
        if idx in counts:raise SystemExit('duplicate witness')
        counts.add(idx)
        fs=rec['emitted_factors_binary64']
        if not (5<=len(fs)<=7) or any(type(v) is not float or v<=0 or not math.isfinite(v) for v in fs):
            raise SystemExit('invalid source factor record')
        numerator=F(1);decimal=Decimal(1)
        for v in fs:
            numerator*=F.from_float(v)
            decimal*=Decimal.from_float(v)
        if numerator != F(rec['exact_factor_product']):raise SystemExit('independent exact rational mismatch')
        p=F.from_float(rec['source_binary64'])
        delta=abs(p-numerator)
        if delta != F(rec['source_absolute_error']):raise SystemExit('incorrect witness error')
        rel=delta/numerator
        gamma=6*F(1,2**53)/(1-6*F(1,2**53))
        if rel>gamma:raise SystemExit('witness source violates gamma6')
        dec_relative=abs(decimal - Decimal(numerator.numerator)/Decimal(numerator.denominator))/(Decimal(numerator.numerator)/Decimal(numerator.denominator))
        if dec_relative>Decimal('1e-180'):raise SystemExit('decimal reconstruction failed high precision')
        max_rel=max(max_rel,rel);max_dec_rel=max(max_dec_rel,dec_relative)
result={'schema':'FFBBP_E7_E3G_D9_INDEPENDENT_DECIMAL_V1','witnesses_checked':len(counts),
        'all_source_minus_exact_products_within_gamma6':True,
        'decimal_precision_digits':210,'independent_decimal_product_relative_mismatch_upper':str(max_dec_rel),
        'maximum_source_product_relative_error_display':float(max_rel),
        'scientific_scope':'only arithmetic of source-emitted factors',
        'underlying_source_model_or_transcendental_correctness_verified':False,
        'complete_posterior_certified':False,'claim':'SOFT_ONLY','decision':'ABSTAIN'}
Path(a.out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({'independent_witnesses':len(counts),'all_pass':True}))
