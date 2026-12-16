from reso_hub import updater as U


def test_parse_version_strips_v():
    assert U.parse_version("v1.0.3") == (1, 0, 3)
    assert U.parse_version("1.2") == (1, 2)
    assert U.parse_version("V2.0.0") == (2, 0, 0)


def test_parse_version_garbage():
    assert U.parse_version("") == (0,)
    assert U.parse_version(None) == (0,)


def test_is_newer_true():
    assert U.is_newer("v1.0.4", "1.0.3") is True
    assert U.is_newer("v1.1.0", "1.0.9") is True
    assert U.is_newer("2.0.0", "1.9.9") is True


def test_is_newer_false_same():
    assert U.is_newer("v1.0.3", "1.0.3") is False


def test_is_newer_false_older():
    assert U.is_newer("v1.0.2", "1.0.3") is False


def test_is_newer_handles_different_lengths():
    assert U.is_newer("v1.0.3", "1.0") is True
    assert U.is_newer("v1.0", "1.0.0") is False


def test_pick_exe_asset():
    assets = [{"name": "notes.txt", "browser_download_url": "u1"},
              {"name": "Resolume_HUB_Pro_v1.0.4.exe", "browser_download_url": "u2"}]
    name, url = U.pick_exe_asset(assets)
    assert name == "Resolume_HUB_Pro_v1.0.4.exe"
    assert url == "u2"


def test_pick_exe_asset_none():
    assert U.pick_exe_asset([{"name": "a.zip", "browser_download_url": "u"}]) == (None, None)
