from reso_hub.gauge import span_16


def test_span_zero():
    assert span_16(0) == 0


def test_span_full():
    assert span_16(100) == -360 * 16


def test_span_half():
    assert span_16(50) == -180 * 16


def test_span_clamps_over_100():
    assert span_16(150) == -360 * 16


def test_span_clamps_negative():
    assert span_16(-10) == 0
