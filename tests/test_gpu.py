from reso_hub.gpu import parse_nvidia_smi_csv, GpuInfo


def test_parse_one_gpu():
    rows = parse_nvidia_smi_csv("NVIDIA RTX A4000, 552.44, 41, 7, P8\n")
    assert rows == [GpuInfo("NVIDIA RTX A4000", "552.44", 41, 7, "P8")]


def test_parse_na_values_become_none():
    rows = parse_nvidia_smi_csv("NVIDIA GTX 1060, 472.12, [N/A], [Not Supported], P0\n")
    assert rows == [GpuInfo("NVIDIA GTX 1060", "472.12", None, None, "P0")]


def test_parse_multiple_gpus():
    text = "GPU A, 1.0, 40, 10, P8\nGPU B, 2.0, 50, 20, P2\n"
    rows = parse_nvidia_smi_csv(text)
    assert len(rows) == 2
    assert rows[1] == GpuInfo("GPU B", "2.0", 50, 20, "P2")


def test_empty_csv_returns_empty():
    assert parse_nvidia_smi_csv("\n  \n") == []
