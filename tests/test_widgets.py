from reso_hub.widgets import status_color


def test_status_color_maps_known():
    assert status_color("ok") == "#3FB950"
    assert status_color("warn") == "#D29922"
    assert status_color("error") == "#F85149"


def test_status_color_unknown_defaults_neutral():
    assert status_color("whatever") == "#8B949E"
