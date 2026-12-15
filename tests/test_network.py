from reso_hub.network import parse_nics, NicInfo, build_set_static_ip_cmd


def test_parse_joins_adapter_and_address():
    adapters = [{"Name": "Ethernet", "Status": "Up", "MacAddress": "AA-BB", "LinkSpeed": "1 Gbps"}]
    addrs = [{"InterfaceAlias": "Ethernet", "IPv4Address": "192.168.1.50",
              "PrefixLength": 24, "IPv4DefaultGateway": "192.168.1.1"}]
    nics = parse_nics(adapters, addrs)
    assert nics == [NicInfo("Ethernet", "Up", "AA-BB", "1 Gbps",
                            "192.168.1.50", "255.255.255.0", "192.168.1.1")]


def test_parse_nic_without_ip_shows_blank():
    adapters = [{"Name": "Ethernet 2", "Status": "Disconnected",
                 "MacAddress": "CC-DD", "LinkSpeed": "0 bps"}]
    nic = parse_nics(adapters, [])[0]
    assert nic.ipv4 == "" and nic.mask == "" and nic.gateway == ""


def test_parse_handles_name_with_spaces():
    adapters = [{"Name": "Rede d'Palco", "Status": "Up", "MacAddress": "EE", "LinkSpeed": "1 Gbps"}]
    addrs = [{"InterfaceAlias": "Rede d'Palco", "IPv4Address": "10.0.0.2",
              "PrefixLength": 8, "IPv4DefaultGateway": ""}]
    nic = parse_nics(adapters, addrs)[0]
    assert nic.name == "Rede d'Palco"
    assert nic.ipv4 == "10.0.0.2"
    assert nic.mask == "255.0.0.0"


def test_set_static_ip_cmd_escapes_name():
    cmd = build_set_static_ip_cmd("Rede d'Palco", "10.0.0.2", 8, "10.0.0.1")
    assert "'Rede d''Palco'" in cmd
    assert "-PrefixLength 8" in cmd


def test_parse_picks_real_ip_when_multiple():
    adapters = [{"Name": "Wi-Fi", "Status": "Up", "MacAddress": "6C", "LinkSpeed": "1 Gbps"}]
    addrs = [{"InterfaceAlias": "Wi-Fi",
              "IPv4Address": {"value": ["169.254.14.150", "10.10.100.201"], "Count": 2},
              "PrefixLength": {"value": [16, 24], "Count": 2},
              "IPv4DefaultGateway": "10.10.100.254"}]
    nic = parse_nics(adapters, addrs)[0]
    assert nic.ipv4 == "10.10.100.201"
    assert nic.mask == "255.255.255.0"
    assert nic.gateway == "10.10.100.254"
