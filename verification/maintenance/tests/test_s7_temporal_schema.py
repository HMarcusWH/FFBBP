"""S7-D constructors and validators agree on exact epoch and mask types."""
import pytest

from ffbbp.e7_s7_d_temporal import record, validate, tv_one_epoch, tv_two_epochs
from ffbbp.e7_s7_real_interval import CertificateRefusal


@pytest.mark.parametrize('bad_epoch', [False, 0., True, 1.])
def test_bad_epoch_cannot_shadow_integer_epoch(bad_epoch):
    events = [record(0), record(1)]
    events[int(bad_epoch)]['epoch'] = bad_epoch
    with pytest.raises(CertificateRefusal):
        validate(events)


@pytest.mark.parametrize('fn', [tv_one_epoch, tv_two_epochs])
def test_bad_temporal_mask_is_a_certificate_refusal(fn):
    with pytest.raises(CertificateRefusal):
        fn('independent', 'physical_field', (None, True, True) + (False,)*10)
