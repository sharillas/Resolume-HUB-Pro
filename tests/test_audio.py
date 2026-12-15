from reso_hub.audio import AudioDevice


def test_audiodevice_dataclass_fields():
    d = AudioDevice("Speakers", True, "Active")
    assert d.name == "Speakers"
    assert d.is_default is True
    assert d.state == "Active"
