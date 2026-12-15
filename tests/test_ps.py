import pytest

from reso_hub.ps import parse_ps_json, ps_quote


def test_empty_returns_empty_list():
    assert parse_ps_json("  \n") == []


def test_single_object_wrapped():
    assert parse_ps_json('{"a":1}') == [{"a": 1}]


def test_list_passthrough():
    assert parse_ps_json('[{"a":1},{"a":2}]') == [{"a": 1}, {"a": 2}]


def test_invalid_raises():
    with pytest.raises(ValueError):
        parse_ps_json("not json")


def test_ps_quote_escapes_apostrophe():
    assert ps_quote("Rede d'Palco") == "'Rede d''Palco'"
