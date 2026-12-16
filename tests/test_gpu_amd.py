from reso_hub import gpu as G


def test_pick_gpu_usage_max():
    assert G.pick_gpu_usage({0: 3.0, 1: 41.0}) == 41.0


def test_pick_gpu_usage_none_when_empty():
    assert G.pick_gpu_usage({}) is None


def test_vram_pct_basic():
    assert round(G.vram_pct(16384, 32768)) == 50


def test_vram_pct_clamps_and_guards():
    assert G.vram_pct(0, 32768) is None
    assert G.vram_pct(1000, 0) is None
    assert G.vram_pct(40000, 32768) == 100.0
