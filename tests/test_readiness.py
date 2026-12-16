from reso_hub import readiness as R


def test_power_plan_ok_for_ultimate():
    c = R.check_power_plan("Ultimate Performance")
    assert c.status == R.OK


def test_power_plan_fail_for_balanced():
    c = R.check_power_plan("Balanced")
    assert c.status == R.FAIL
    assert c.fix == "apply_power"


def test_cpu_min_ok_at_100():
    assert R.check_cpu_min(100).status == R.OK


def test_cpu_min_warn_below_100():
    c = R.check_cpu_min(50)
    assert c.status == R.WARN
    assert c.fix == "apply_power"


def test_cpu_min_na_when_unknown():
    assert R.check_cpu_min(None).status == R.NA


def test_hags_ok_when_disabled():
    assert R.check_hags(False).status == R.OK


def test_hags_warn_when_enabled():
    c = R.check_hags(True)
    assert c.status == R.WARN
    assert c.fix == "disable_hags"


def test_fullscreen_opt_ok_when_disabled():
    assert R.check_fullscreen_opt(True).status == R.OK


def test_fullscreen_opt_warn_when_active():
    c = R.check_fullscreen_opt(False)
    assert c.status == R.WARN
    assert c.fix == "disable_fso"


def test_high_contrast_ok_when_off():
    assert R.check_high_contrast(False).status == R.OK


def test_high_contrast_warn_when_on():
    c = R.check_high_contrast(True)
    assert c.status == R.WARN
    assert c.fix == "fix_theme"


def test_gpu_drives_outputs_ok_all_discrete():
    disp = [{"name": "DP-1", "on_integrated": False}, {"name": "DP-2", "on_integrated": False}]
    assert R.check_gpu_drives_outputs(disp).status == R.OK


def test_gpu_drives_outputs_fail_when_on_igpu():
    disp = [{"name": "DP-1", "on_integrated": False}, {"name": "HDMI-mobo", "on_integrated": True}]
    c = R.check_gpu_drives_outputs(disp)
    assert c.status == R.FAIL
    assert "HDMI-mobo" in c.detail


def test_gpu_drives_outputs_na_when_empty():
    assert R.check_gpu_drives_outputs([]).status == R.NA


def test_single_artnet_nic_ok():
    assert R.check_single_artnet_nic(1).status == R.OK


def test_single_artnet_nic_warn_multi():
    c = R.check_single_artnet_nic(2)
    assert c.status == R.WARN


def test_content_dxv_ok_when_zero():
    assert R.check_content_dxv(0).status == R.OK


def test_content_dxv_warn_when_nondxv():
    c = R.check_content_dxv(3)
    assert c.status == R.WARN
    assert "3" in c.detail


def test_content_dxv_na_when_unset():
    assert R.check_content_dxv(None).status == R.NA


def test_summarize_fail_wins():
    checks = [R.Check("a", "A", R.OK), R.Check("b", "B", R.WARN), R.Check("c", "C", R.FAIL)]
    assert R.summarize(checks) == R.FAIL


def test_summarize_warn_when_no_fail():
    checks = [R.Check("a", "A", R.OK), R.Check("b", "B", R.WARN), R.Check("c", "C", R.NA)]
    assert R.summarize(checks) == R.WARN


def test_summarize_ok_when_all_good():
    checks = [R.Check("a", "A", R.OK), R.Check("b", "B", R.NA), R.Check("c", "C", R.MANUAL)]
    assert R.summarize(checks) == R.OK
