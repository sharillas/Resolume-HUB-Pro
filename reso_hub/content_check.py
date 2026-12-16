"""Verificador de conteudos (Frente D).

Marca clips que nao sao DXV, com resolucao diferente da composicao, ou com
audio comprimido embebido. A deteccao usa ffprobe; a conversao para DXV so o
Resolume/Alley faz, por isso aqui so sinalizamos.
"""
import json
import os
import shutil
import subprocess

from .ps import CREATE_NO_WINDOW

DXV_TAGS = {"dxv3", "dxdi", "dxd3", "dxv"}
COMPRESSED_AUDIO = {"aac", "mp3", "ac3", "eac3", "opus", "vorbis", "wma", "mp2"}
VIDEO_EXTS = (".mov", ".mp4", ".avi", ".mkv", ".mxf", ".m4v", ".webm")


def is_dxv(tag):
    return (tag or "").strip().lower() in DXV_TAGS


def classify(info, comp_w=None, comp_h=None):
    """Devolve lista de (chave, descricao) para cada problema do clip."""
    issues = []
    tag = info.get("codec_tag") or ""
    if not is_dxv(tag):
        issues.append(("codec", f"codec {info.get('codec') or tag or '?'} (nao DXV)"))
    if comp_w and comp_h and info.get("width") and info.get("height"):
        if (info["width"], info["height"]) != (comp_w, comp_h):
            issues.append(("resolucao",
                           f"{info['width']}x{info['height']} != {comp_w}x{comp_h}"))
    audio = (info.get("audio_codec") or "").lower()
    if audio in COMPRESSED_AUDIO:
        issues.append(("audio", f"audio {audio} (comprimido)"))
    return issues


def count_problem(reports):
    return sum(1 for r in reports if r.get("issues"))


def parse_ffprobe_json(data):
    """Extrai codec/tag/resolucao do stream de video e o codec de audio."""
    video = None
    audio = None
    for s in data.get("streams", []):
        if s.get("codec_type") == "video" and video is None:
            video = s
        elif s.get("codec_type") == "audio" and audio is None:
            audio = s
    info = {"codec": "", "codec_tag": "", "width": None, "height": None, "audio_codec": None}
    if video:
        info["codec"] = video.get("codec_name") or ""
        info["codec_tag"] = video.get("codec_tag_string") or ""
        info["width"] = video.get("width")
        info["height"] = video.get("height")
    if audio:
        info["audio_codec"] = audio.get("codec_name")
    return info


def find_ffprobe():
    return shutil.which("ffprobe")


def probe_file(path, ffprobe=None):
    exe = ffprobe or find_ffprobe()
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "-v", "quiet", "-print_format", "json",
                            "-show_streams", path],
                           capture_output=True, text=True,
                           creationflags=CREATE_NO_WINDOW, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0 or not r.stdout:
        return None
    try:
        return parse_ffprobe_json(json.loads(r.stdout))
    except (ValueError, KeyError):
        return None


def scan_folder(folder, comp_w=None, comp_h=None, ffprobe=None, exts=VIDEO_EXTS):
    """Varre a pasta e devolve um relatorio por ficheiro de video."""
    reports = []
    try:
        names = sorted(os.listdir(folder))
    except OSError as e:
        return [{"file": "", "info": None, "issues": [("pasta", str(e))]}]
    for name in names:
        if not name.lower().endswith(exts):
            continue
        full = os.path.join(folder, name)
        if not os.path.isfile(full):
            continue
        info = probe_file(full, ffprobe)
        if info is None:
            reports.append({"file": name, "info": None,
                            "issues": [("probe", "sem ffprobe ou leitura falhou")]})
        else:
            reports.append({"file": name, "info": info,
                            "issues": classify(info, comp_w, comp_h)})
    return reports
