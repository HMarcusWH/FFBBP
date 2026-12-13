"""Compare the repaired scalar laws and four integrated cases with 80-digit references."""
import json
import math
from pathlib import Path
import sys

import mpmath as mp

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'runtime/source'))
from ffbbp.u07_count_laws import CountFactor, log_count_interval
from ffbbp.u07_joint_reference import COModel, solve
from ffbbp.u07_operator_laws import OperatorFactor, student_log_interval


def nb(mu):
    # Negative binomial with dispersion 2 and inclusive lower count 2.
    q = mu / (2 + mu)
    return q*q*(3 - 2*q)


def integrated_nb(exposure):
    variance = mp.mpf(1e-6)
    def density(z):
        return nb(exposure*mp.exp(mp.sqrt(variance)*z))*mp.exp(-z*z/2)/mp.sqrt(2*mp.pi)
    # The omitted mass is at most erfc(24/sqrt(2)), below 10^-126.
    value = mp.quad(density, [-24, -12, -6, 0, 6, 12, 24])
    upper = 3 * exposure**2 * mp.exp(2 * variance) / 4
    if not upper - exposure**3 * mp.exp(9 * variance / 2) <= value <= upper:
        raise ArithmeticError('lognormal moment bounds')
    return value


def t5(width):
    def density(t):
        return 8/(3*mp.pi*mp.sqrt(5))*(1+t*t/5)**(-3)
    value = mp.quad(density, [0, width])
    if not width*density(width) <= value <= width*density(0):
        raise ArithmeticError('monotone density bounds')
    return value


def compare(estimate, reference):
    error = float(estimate / reference - 1)
    if not math.isfinite(error) or abs(error) > 5e-13:
        raise ArithmeticError('relative probability error above 5e-13')
    return error


def run():
    scalar, integrated = [], []
    with mp.workdps(80):
        for k in range(6, 20):
            for m in (5, 3, 2, 1):
                x = float(f'{m}e-{k}')
                scalar.append(compare(math.exp(log_count_interval(2, None, x, 2.)), nb(mp.mpf(x))))
                scalar.append(compare(math.exp(student_log_interval(0., x, 0., 1., 5.)), t5(mp.mpf(x))))
        for law, value in [('NB', 3e-16), ('NB', 1e-8), ('t5', 1e-16), ('t5', 1e-8)]:
            if law == 'NB':
                factor = CountFactor('x', 0, 0, 'A', exposure=value, lower=2, upper=None)
                variance, reference = 1e-6, integrated_nb(mp.mpf(value))
            else:
                factor = OperatorFactor('y', 0, (0.,), ((0.,),), event='INTERVAL',
                                        reading=None, lower=0., upper=value)
                variance, reference = 1., t5(mp.mpf(value))
            result = solve(COModel((0.,), ((variance,),), ('x',), (factor,)))
            estimate = mp.exp(result['numerical_summary']['log_evidence_estimate'])
            integrated.append(dict(law=law, input=value, estimate=mp.nstr(estimate, 24),
                                   reference=mp.nstr(reference, 24),
                                   relative_error=compare(estimate, reference)))
    return dict(reference_digits=80, scalar_inputs=len(scalar),
                maximum_absolute_relative_error_scalar=max(map(abs, scalar)),
                integrated=integrated, certified_total_error=False, release_authorized=False)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
