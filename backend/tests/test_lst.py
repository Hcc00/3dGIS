import numpy as np

from app.algorithms.lst import dn_to_celsius, qa_valid_mask


def test_dn_to_celsius_usgs_example() -> None:
    # USGS 示例：DN 44947 -> 302.63 K -> 29.48 C
    dn = np.array([[44947]], dtype=np.uint16)
    lst = dn_to_celsius(dn)
    expected = 44947 * 0.00341802 + 149.0 - 273.15
    assert abs(lst[0, 0] - expected) < 1e-4


def test_fill_value_zero_becomes_nan() -> None:
    dn = np.array([[0, 10000]], dtype=np.uint16)
    lst = dn_to_celsius(dn)
    assert np.isnan(lst[0, 0])
    assert not np.isnan(lst[0, 1])


def test_qa_valid_mask() -> None:
    # bit3 云 -> 无效；bit6 clear -> 有效
    qa = np.array([[0b1000, 0b1000000]], dtype=np.uint16)
    valid = qa_valid_mask(qa)
    assert valid[0, 0] == False
    assert valid[0, 1] == True
