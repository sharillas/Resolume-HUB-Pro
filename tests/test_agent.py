from reso_hub import agent as A


def test_build_stats_url():
    assert A.build_stats_url("10.0.0.5", 8787) == "http://10.0.0.5:8787/stats"


def test_build_stats_url_strips():
    assert A.build_stats_url(" 10.0.0.5 ", 9000) == "http://10.0.0.5:9000/stats"


def test_parse_stats_ok():
    d = A.parse_stats('{"host":"PC1","cpu":{"usage":12}}')
    assert d["host"] == "PC1"
    assert d["cpu"]["usage"] == 12


def test_parse_stats_bad():
    assert A.parse_stats("not json") is None
    assert A.parse_stats("") is None


def test_fmt_stats_line():
    d = {"host": "PC1", "cpu": {"usage": 30, "temp": 55},
         "ram": {"usage": 40}, "gpu": {"name": "W6800", "usage": 10, "mem": 5, "temp": None}}
    s = A.fmt_stats(d)
    assert "PC1" in s and "CPU" in s and "W6800" in s
