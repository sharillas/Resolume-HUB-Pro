from reso_hub import edid as E


def _sample_edid():
    b = bytearray(128)
    b[0:8] = bytes([0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00])
    # fabricante "DEL" -> 0x10AC
    b[8] = 0x10
    b[9] = 0xAC
    # product code 0xABCD little-endian
    b[10] = 0xCD
    b[11] = 0xAB
    # bloco de timing preferido no offset 54: 1920x1080
    b[0x38] = 0x80          # hactive low = 1920 & 0xFF
    b[0x3A] = 0x70          # hactive high nibble = 7 -> (7<<8)|0x80 = 1920
    b[0x3B] = 0x38          # vactive low = 1080 & 0xFF
    b[0x3D] = 0x40          # vactive high nibble = 4 -> (4<<8)|0x38 = 1080
    return bytes(b)


def test_parse_manufacturer():
    d = E.parse_edid(_sample_edid())
    assert d["manufacturer"] == "DEL"


def test_parse_preferred_resolution():
    d = E.parse_edid(_sample_edid())
    assert d["width"] == 1920
    assert d["height"] == 1080


def test_parse_product_code():
    d = E.parse_edid(_sample_edid())
    assert d["product_code"] == 0xABCD


def test_parse_invalid_header():
    assert E.parse_edid(b"\x00" * 128) == {}


def test_parse_too_short():
    assert E.parse_edid(b"\x00\xFF") == {}


def test_hex_roundtrip():
    data = _sample_edid()
    h = E.to_hex(data)
    assert E.from_hex(h) == data
