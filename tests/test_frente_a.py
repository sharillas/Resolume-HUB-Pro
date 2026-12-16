from reso_hub import gpu as G
from reso_hub import actions as A
from reso_hub.gpu import DisplayInfo


def _disp(gpu, active, monitor="Mon", device="\\\\.\\DISPLAY1"):
    return DisplayInfo(device, gpu, active, False, 1920, 1080, 60, monitor)


def test_display_adapter_status_flags_integrated():
    disps = [
        _disp("AMD Radeon PRO W6800", True, "Projector"),
        _disp("Intel UHD Graphics 770", True, "ControlMon"),
    ]
    st = G.display_adapter_status(disps)
    by_mon = {d["name"]: d["on_integrated"] for d in st}
    assert by_mon["Projector"] is False
    assert by_mon["ControlMon"] is True


def test_display_adapter_status_skips_inactive():
    disps = [_disp("AMD Radeon PRO W6800", False, "Off")]
    assert G.display_adapter_status(disps) == []


def test_fso_is_disabled_true():
    assert A.fso_is_disabled("~ DISABLEDXMAXIMIZEDWINDOWEDMODE")


def test_fso_is_disabled_false():
    assert not A.fso_is_disabled("")
    assert not A.fso_is_disabled(None)
    assert not A.fso_is_disabled("HIGHDPIAWARE")
