from reso_hub.sysinfo import pct_used, RamInfo, CpuInfo


def test_pct_used_basic():
    assert pct_used(5, 10) == 50.0


def test_pct_used_zero_total():
    assert pct_used(5, 0) == 0.0


def test_dataclasses():
    r = RamInfo(31.9, 8.7, 27.0)
    assert r.total_gib == 31.9 and r.used_gib == 8.7 and r.usage_pct == 27.0
    c = CpuInfo("Intel Core i7-3770", 3.0, 22.0, [1.0, 2.0])
    assert c.name.startswith("Intel") and c.cores == [1.0, 2.0]
