from reso_hub import content_check as C


def test_is_dxv_true_variants():
    assert C.is_dxv("DXV3")
    assert C.is_dxv("dxdi")
    assert C.is_dxv(" DXD3 ")


def test_is_dxv_false():
    assert not C.is_dxv("h264")
    assert not C.is_dxv("avc1")
    assert not C.is_dxv("")
    assert not C.is_dxv(None)


def test_classify_clean_dxv():
    info = {"codec": "dxv", "codec_tag": "DXV3", "width": 1920, "height": 1080, "audio_codec": None}
    assert C.classify(info, 1920, 1080) == []


def test_classify_flags_non_dxv():
    info = {"codec": "h264", "codec_tag": "avc1", "width": 1920, "height": 1080, "audio_codec": None}
    issues = C.classify(info, 1920, 1080)
    assert any(k == "codec" for k, _ in issues)


def test_classify_flags_resolution():
    info = {"codec": "dxv", "codec_tag": "DXV3", "width": 1280, "height": 720, "audio_codec": None}
    issues = C.classify(info, 1920, 1080)
    assert any(k == "resolucao" for k, _ in issues)


def test_classify_flags_compressed_audio():
    info = {"codec": "dxv", "codec_tag": "DXV3", "width": 1920, "height": 1080, "audio_codec": "aac"}
    issues = C.classify(info, 1920, 1080)
    assert any(k == "audio" for k, _ in issues)


def test_classify_no_comp_skips_resolution():
    info = {"codec": "dxv", "codec_tag": "DXV3", "width": 1280, "height": 720, "audio_codec": None}
    assert C.classify(info) == []


def test_count_problem():
    reports = [
        {"file": "a.mov", "issues": []},
        {"file": "b.mp4", "issues": [("codec", "x")]},
        {"file": "c.mov", "issues": [("audio", "y")]},
    ]
    assert C.count_problem(reports) == 2


def test_parse_ffprobe_json_picks_streams():
    data = {
        "streams": [
            {"codec_type": "video", "codec_name": "dxv", "codec_tag_string": "DXV3",
             "width": 1920, "height": 1080},
            {"codec_type": "audio", "codec_name": "pcm_s16le"},
        ]
    }
    info = C.parse_ffprobe_json(data)
    assert info["codec_tag"] == "DXV3"
    assert info["width"] == 1920
    assert info["height"] == 1080
    assert info["audio_codec"] == "pcm_s16le"
