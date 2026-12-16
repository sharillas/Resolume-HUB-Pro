from reso_hub import reso_prefs as P

SAMPLE = """<?xml version='1.0'?>
<preferences>
  <video dmaTextures='1' />
  <osc enabled='1' inputPort='7000' outputPort='7001' />
  <composition fps='60' />
</preferences>
"""


def test_parse_dma_on():
    assert P.parse_prefs_xml(SAMPLE)["dma_textures"] is True


def test_parse_osc_ports():
    d = P.parse_prefs_xml(SAMPLE)
    assert d["osc_in"] == 7000
    assert d["osc_out"] == 7001
    assert d["osc_enabled"] is True


def test_parse_comp_fps():
    assert P.parse_prefs_xml(SAMPLE)["comp_fps"] == 60


def test_parse_dma_off():
    xml = "<preferences><video dmaTextures='0'/></preferences>"
    assert P.parse_prefs_xml(xml)["dma_textures"] is False


def test_parse_missing_returns_none():
    d = P.parse_prefs_xml("<preferences/>")
    assert d["dma_textures"] is None
    assert d["comp_fps"] is None


def test_parse_bad_xml_returns_empty_dict():
    d = P.parse_prefs_xml("not xml <<<")
    assert d["dma_textures"] is None


def test_dma_recommendation_when_off():
    assert "ON" in P.dma_recommendation(False)


def test_dma_recommendation_when_on():
    assert P.dma_recommendation(True) == ""
