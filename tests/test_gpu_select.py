from reso_hub.gpu import is_integrated, pick_best_gpu, recommend_driver


def test_integrated_intel():
    assert is_integrated("Intel(R) UHD Graphics 770") is True


def test_discrete_nvidia_not_integrated():
    assert is_integrated("NVIDIA RTX A4000") is False


def test_discrete_amd_pro_not_integrated():
    assert is_integrated("AMD Radeon PRO W6800") is False


def test_pick_best_prefers_discrete_by_vram():
    gpus = [
        {"name": "Intel UHD Graphics", "vram_mb": 128, "integrated": True},
        {"name": "NVIDIA RTX A4000", "vram_mb": 16384, "integrated": False},
        {"name": "NVIDIA GTX 1060", "vram_mb": 6144, "integrated": False},
    ]
    assert pick_best_gpu(gpus)["name"] == "NVIDIA RTX A4000"


def test_pick_best_falls_back_when_only_integrated():
    gpus = [{"name": "Intel UHD", "vram_mb": 128, "integrated": True}]
    assert pick_best_gpu(gpus)["name"] == "Intel UHD"


def test_recommend_driver_nvidia_studio():
    assert "Studio" in recommend_driver("NVIDIA GeForce GTX 1060")


def test_recommend_driver_rtx_a_enterprise():
    assert "Enterprise" in recommend_driver("NVIDIA RTX A4000")


def test_recommend_driver_amd_pro():
    assert "PRO" in recommend_driver("AMD Radeon PRO W6800")
