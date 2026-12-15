"""Singular noise is supported. Small negative variances are still invalid."""
import hashlib
from importlib.metadata import distribution
import json

import numpy as np
import pytest

from ffbbp.common import Refusal, digest
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity
from ffbbp.geometry import SignatureMap
from ffbbp.kalman import filter_smooth
from ffbbp.observations import Scan, calibrated_csv, checked_psd


@pytest.mark.parametrize('scale', [2.**-900, 1., 2.**900])
def test_rank_one_noise_and_one_ulp_perturbations(scale):
    noise = np.ones((3, 3)) * scale
    np.testing.assert_array_equal(checked_psd(noise, 'noise'), noise)
    # Decreasing one diagonal destroys a 2-by-2 principal minor.
    low = noise.copy()
    low[2, 2] = np.nextafter(scale, 0.)
    with pytest.raises(Refusal):
        checked_psd(low, 'noise')
    noise[2, 2] = np.nextafter(scale, np.inf)
    np.testing.assert_array_equal(checked_psd(noise, 'noise'), noise)


@pytest.mark.parametrize('estimate', [-1e-16, 0., 1e-16, np.nan])
def test_eigensolver_roundoff_is_not_a_sign_decision(monkeypatch, estimate):
    monkeypatch.setattr(np.linalg, 'eigvalsh', lambda a: np.array([estimate]))
    checked_psd([[1., 1.], [1., 1.]], 'noise')
    with pytest.raises(Refusal):
        checked_psd([[1., 1.], [1., np.nextafter(1., 0.)]], 'noise')


def test_failed_solver_and_zero_schur_pivot(monkeypatch):
    def fail(_):
        raise np.linalg.LinAlgError
    monkeypatch.setattr(np.linalg, 'eigvalsh', fail)
    checked_psd([[0., 0.], [0., 1.]], 'noise')
    with pytest.raises(Refusal):
        checked_psd([[1., 1., 0.], [1., 1., 1.], [0., 1., 1.]], 'noise')


def test_singular_scan_sensor_and_kalman():
    noise = np.ones((3, 3))
    mark = ((1., 1., 1.),)
    scan = Scan(0, 0., 's', 'a', mark, extra_covariance=noise)
    sensor = GaussianSensorOpportunity(0, 's', 'a', digest('a'), .5, mark,
                                       extra_covariance=tuple(map(tuple, noise)))
    np.testing.assert_array_equal(scan.extra_covariance, sensor.extra_covariance)
    eye = np.eye(3)
    result = filter_smooth(mark, eye, noise, eye, noise, np.zeros(3), eye)
    np.testing.assert_allclose(result['mean'], [[.25]*3])
    np.testing.assert_allclose(result['covariance'][0], noise / 4)


def test_rank_deficient_csv_calibration(tmp_path):
    path = tmp_path / 'input.csv'
    path.write_bytes(b'epoch,event_time,event_id,marks,active,partition,units\n'
                     b'0,1,e,[[2]],true,EXPERIMENT,raw\n')
    calibration = dict(id='frozen', source_id='s', input_units='raw',
                       output_units='adjusted', matrix=[[1.]]*3, offset=[0.]*3,
                       covariance=[[1.]], clock_offset=0., clock_uncertainty=0.,
                       max_clock_uncertainty=0., partition='TRAIN',
                       source_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    scan, = calibrated_csv(path, calibration)
    np.testing.assert_array_equal(scan.extra_covariance, np.ones((3, 3)))


def test_signature_uses_same_admission_rule():
    signature = SignatureMap((0.,)*3, (1.,)*3, tuple(map(tuple, np.eye(3))),
                             (1.,)*3, 5., 'train')
    _, cov = signature.transform([0.]*3, np.ones((3, 3)))
    np.testing.assert_array_equal(cov, np.ones((3, 3)))
    with pytest.raises(Refusal):
        signature.transform([0.]*3, np.diag([1., 1., -1e-20]))


def test_installed_profile_cards_match_all_six_implementations():
    package = distribution('ffbbp-runtime')
    file = package.locate_file('release/P1_REFERENCE_PROFILE_REGISTRY.json')
    profiles = json.loads(file.read_text(encoding='utf-8'))['profiles']
    assert len(profiles) == len({row['profile_key'] for row in profiles}) == 6
    for row in profiles:
        source = package.locate_file(row['implementation_file'])
        assert hashlib.sha256(source.read_bytes()).hexdigest() == row['implementation_sha256']


def test_installed_registry_consumers_and_contract_bundle():
    from ffbbp import p1_n29_contract_bridge as bridge, p1_c2_contracts as contracts
    from ffbbp import p1_c1_six_profile_v2 as parent
    assert bridge._model_profile().model_source_sha256 == bridge.N29_SOURCE_SHA
    file = distribution('ffbbp-runtime').locate_file('release/P1_C1_CAPABILITY_MATRIX_R91_V2.json')
    assert parent.build_matrix() == json.loads(file.read_text(encoding='utf-8'))
    result = contracts.verify_bundle(*contracts.load_frozen_bundle())
    assert result['contract_valid'] and not result['runtime_execution_authorized']
    assert result['decision'] == 'CONTRACT_VALID_RELEASE_DENIED'
