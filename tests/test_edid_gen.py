from reso_hub import edid_gen, edid


def test_cvt_rb_v1_1920x1080_60_anchor():
    t = edid_gen.cvt_rb_v1(1920, 1080, 60)
    assert t["h_total"] == 2080
    assert t["h_blank"] == 160
    assert t["h_sync"] == 32
    assert t["h_front"] == 48
    assert t["v_total"] == 1111
    # ancora conhecida: 1920x1080@60 CVT-RB v1 = 138.50 MHz
    assert t["pixel_clock_hz"] == 138_500_000


def test_cvt_rb_v1_2560x1440_60_anchor():
    t = edid_gen.cvt_rb_v1(2560, 1440, 60)
    # ancora conhecida: 2560x1440@60 CVT-RB v1 = 241.50 MHz
    assert t["pixel_clock_hz"] == 241_500_000


def test_cvt_rb_v1_2304x1152_50_led():
    t = edid_gen.cvt_rb_v1(2304, 1152, 50)
    assert t["h_total"] == 2464
    assert t["v_total"] == 1180
    assert t["pixel_clock_hz"] == 145_250_000
    # vblank reparte-se em front(3) + sync + back
    assert t["v_front"] == 3
    assert t["v_front"] + t["v_sync"] + t["v_back"] == t["v_blank"]


def test_base_block_length_without_cta():
    b = edid_gen.build_edid(2304, 1152, 50, with_cta=False)
    assert len(b) == 128


def test_with_cta_is_256_bytes():
    b = edid_gen.build_edid(2304, 1152, 50, with_cta=True)
    assert len(b) == 256


def test_header_present():
    b = edid_gen.build_edid(2304, 1152, 50)
    assert bytes(b[0:8]) == bytes([0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00])


def test_base_checksum_zero():
    b = edid_gen.build_edid(2304, 1152, 50, with_cta=False)
    assert sum(b[0:128]) % 256 == 0


def test_cta_checksum_zero():
    b = edid_gen.build_edid(2304, 1152, 50, with_cta=True)
    assert sum(b[128:256]) % 256 == 0


def test_extension_flag_set_with_cta():
    assert edid_gen.build_edid(2304, 1152, 50, with_cta=True)[126] == 1
    assert edid_gen.build_edid(2304, 1152, 50, with_cta=False)[126] == 0


def test_cta_block_tag_and_revision():
    b = edid_gen.build_edid(2304, 1152, 50, with_cta=True)
    assert b[128] == 0x02
    assert b[129] == 0x03


def test_roundtrip_manufacturer_product_resolution():
    b = edid_gen.build_edid(2304, 1152, 50, mfg="NGT", product=7)
    info = edid.parse_edid(b)
    assert info["manufacturer"] == "NGT"
    assert info["product_code"] == 7
    assert info["width"] == 2304
    assert info["height"] == 1152


def test_roundtrip_via_hex_helpers():
    b = edid_gen.build_edid(1920, 1080, 60)
    h = edid.to_hex(b)
    assert edid.parse_edid(edid.from_hex(h))["width"] == 1920


def test_monitor_name_in_base_block():
    b = edid_gen.build_edid(2304, 1152, 50, name="NGT-LED")
    assert b"NGT-LED" in bytes(b[54:126])


def test_mfg_must_be_three_letters():
    import pytest
    with pytest.raises(ValueError):
        edid_gen.build_edid(2304, 1152, 50, mfg="NG")
