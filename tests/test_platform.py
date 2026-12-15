from reso_hub.platform_info import cpu_has_igpu, fmt_size_gb


def test_igpu_intel_desktop_true():
    assert cpu_has_igpu("Intel(R) Core(TM) i7-3770 CPU @ 3.40GHz") is True


def test_igpu_intel_f_suffix_false():
    assert cpu_has_igpu("Intel(R) Core(TM) i7-9700F CPU @ 3.00GHz") is False


def test_igpu_xeon_false():
    assert cpu_has_igpu("Intel(R) Xeon(R) W-2295 CPU") is False


def test_igpu_amd_apu_true():
    assert cpu_has_igpu("AMD Ryzen 7 5700G with Radeon Graphics") is True


def test_igpu_amd_cpu_false():
    assert cpu_has_igpu("AMD Ryzen 9 5950X 16-Core Processor") is False


def test_fmt_size():
    assert fmt_size_gb(500107862016) == "466 GB"
    assert fmt_size_gb(None) == "—"
