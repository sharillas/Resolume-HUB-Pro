from reso_hub import autostart as A


def test_build_create_cmd_basic():
    cmd = A.build_create_cmd("Resolume", r"C:\Res\Arena.exe")
    assert cmd[0] == "schtasks"
    assert "/create" in cmd
    assert "ResoHub_Resolume" in cmd[cmd.index("/tn") + 1]
    assert "/sc" in cmd and cmd[cmd.index("/sc") + 1] == "ONLOGON"


def test_build_create_cmd_admin_and_delay():
    cmd = A.build_create_cmd("X", r"C:\a.exe", delay_sec=90, as_admin=True)
    assert "/rl" in cmd and cmd[cmd.index("/rl") + 1] == "HIGHEST"
    assert "/delay" in cmd and cmd[cmd.index("/delay") + 1] == "0001:30"


def test_build_create_cmd_no_delay_no_admin():
    cmd = A.build_create_cmd("X", r"C:\a.exe", delay_sec=0, as_admin=False)
    assert "/rl" not in cmd
    assert "/delay" not in cmd


def test_build_create_cmd_includes_args():
    cmd = A.build_create_cmd("X", r"C:\a.exe", args="-fullscreen")
    tr = cmd[cmd.index("/tr") + 1]
    assert "a.exe" in tr and "-fullscreen" in tr


def test_parse_schtasks_csv_filters_prefix():
    text = (
        '"\\ResoHub_Resolume","N/A","Ready"\n'
        '"\\Microsoft\\Windows\\SomeTask","N/A","Running"\n'
        '"\\ResoHub_Alley","12:00","Disabled"\n'
    )
    rows = A.parse_schtasks_csv(text)
    names = [r["name"] for r in rows]
    assert names == ["Resolume", "Alley"]
    assert rows[1]["status"] == "Disabled"
    assert rows[0]["full_tn"] == "\\ResoHub_Resolume"


def test_parse_schtasks_csv_empty():
    assert A.parse_schtasks_csv("") == []
