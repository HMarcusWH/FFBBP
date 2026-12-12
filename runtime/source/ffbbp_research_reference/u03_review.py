"""Local recomputation review; exact batch algebra is a separate check.

This is not external scientific independence or a formal proof assistant. All
scalar certificates are regenerated, rather than trusting caller supplied
endpoints or a self-rehashed manifest.
"""
from .u03_certify import certify, SCHEMA
from .u03_batch_check import check
from ffbbp.p1p2_r80_contract import sha,validate

class Refusal(ValueError):pass

def review(raw,report):
    case=validate(raw)
    if type(report) is not dict or report.get('schema')!=SCHEMA or report.get('source_case_sha256')!=sha(case):
        raise Refusal('U03_REVIEW_SOURCE_OR_SCHEMA')
    for key in ('production_authorized','external_scientific_qualification','full_density_pointwise_certified','physical_sensor_calibration_certified','assumed_upstream_error_radii'):
        if report.get(key) is not False:raise Refusal('U03_REVIEW_FALSE_PROMOTION')
    if report.get('programme_release')!='DENY_FULL_RELEASE':raise Refusal('U03_REVIEW_RELEASE_PROMOTION')
    expected=certify(case,maximum_width=report.get('accepted_max_output_width'))
    if report!=expected:raise Refusal('U03_REVIEW_RECOMPUTATION_MISMATCH')
    rows=[check(row) for row in expected['upstream']['components']]
    return {'status':'PASS_LOCAL_RECOMPUTED_END_TO_END_BOUNDS_AND_EXACT_BATCH_CHECK',
       'source_case_sha256':sha(case),'components':len(rows),'batch_checks':rows,
       'scalar_certificates_regenerated':len(expected['scalar_certificates']),
       'external_independence':False,'programme_release':'DENY_FULL_RELEASE'}
