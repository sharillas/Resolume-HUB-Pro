from reso_hub import network as N
from reso_hub.network import NicInfo


def _nic(name, status, ipv4):
    return NicInfo(name, status, "", "", ipv4, "", "")


def test_active_nic_count_counts_up_with_ip():
    nics = [
        _nic("Ethernet", "Up", "192.168.1.5"),
        _nic("Wi-Fi", "Up", "10.10.100.2"),
        _nic("Ethernet 2", "Disconnected", ""),
        _nic("APIPA", "Up", "169.254.3.4"),
    ]
    assert N.active_nic_count(nics) == 2


def test_active_nic_count_zero():
    assert N.active_nic_count([_nic("x", "Disconnected", "")]) == 0


def test_guess_artnet_nic_prefers_2x():
    nics = [_nic("LAN", "Up", "192.168.1.5"), _nic("ArtNet", "Up", "2.0.0.10")]
    assert N.guess_artnet_nic(nics) == "ArtNet"


def test_guess_artnet_nic_accepts_10x():
    nics = [_nic("LAN", "Up", "192.168.1.5"), _nic("Lights", "Up", "10.0.0.5")]
    assert N.guess_artnet_nic(nics) == "Lights"


def test_guess_artnet_nic_none_when_no_match():
    nics = [_nic("LAN", "Up", "192.168.1.5")]
    assert N.guess_artnet_nic(nics) is None


def test_parse_capture_devices_filters():
    rows = [
        {"Name": "Blackmagic DeckLink Duo 2"},
        {"Name": "AJA Kona 5"},
        {"Name": "Realtek PCIe GbE Family Controller"},
        {"Name": "AJA Corvid 44"},
    ]
    found = N.parse_capture_devices(rows)
    names = [d["name"] for d in found]
    assert "Blackmagic DeckLink Duo 2" in names
    assert "AJA Kona 5" in names
    assert "AJA Corvid 44" in names
    assert all("Realtek" not in n for n in names)


def test_parse_capture_devices_tags_vendor():
    rows = [{"Name": "Blackmagic DeckLink 8K Pro"}, {"Name": "AJA Io 4K"}]
    found = N.parse_capture_devices(rows)
    vendors = {d["name"]: d["vendor"] for d in found}
    assert vendors["Blackmagic DeckLink 8K Pro"] == "Blackmagic"
    assert vendors["AJA Io 4K"] == "AJA"
