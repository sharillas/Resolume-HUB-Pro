import urllib.request
import urllib.error

from reso_hub.resolume import parse_rest_composition, check_rest, RestStatus


def test_parse_rest_extracts_name():
    st = parse_rest_composition({"name": {"value": "Show Final"}})
    assert st.online is True
    assert st.composition == "Show Final"


def test_parse_rest_name_plain_string():
    st = parse_rest_composition({"name": "Comp A"})
    assert st.composition == "Comp A"


def test_check_rest_offline_on_timeout(monkeypatch):
    def boom(*a, **k):
        raise urllib.error.URLError("timed out")
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    st = check_rest(timeout=0.1)
    assert st.online is False
    assert "offline" in st.message.lower()
