"""Leitura das preferencias do Resolume (Frente B).

O preferences.xml do Resolume vive em %APPDATA%\\Resolume Arena. O esquema
exacto varia entre versoes, por isso o parser e tolerante: recolhe todos os
atributos e associa-os por nome aproximado. As chaves podem ser afinadas
quando apontarmos ao ficheiro real.
"""
import os
import xml.etree.ElementTree as ET


def _harvest(text):
    """Junta todos os atributos de todos os elementos num dict (chaves minusculas)."""
    attrs = {}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return attrs
    for el in root.iter():
        tag = el.tag.lower().rsplit("}", 1)[-1]  # remove namespace
        for k, v in el.attrib.items():
            attrs[f"{tag}.{k.lower()}"] = v
            attrs.setdefault(k.lower(), v)
    return attrs


def _find(attrs, *subs):
    for k, v in attrs.items():
        if all(s in k for s in subs):
            return v
    return None


def _to_bool(v):
    if v is None:
        return None
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def _to_int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def parse_prefs_xml(text):
    a = _harvest(text)
    dma = _find(a, "dma")
    osc_en = _find(a, "osc", "enab")
    return {
        "dma_textures": _to_bool(dma) if dma is not None else None,
        "osc_enabled": _to_bool(osc_en) if osc_en is not None else None,
        "osc_in": _to_int(_find(a, "osc", "in")),
        "osc_out": _to_int(_find(a, "osc", "out")),
        "comp_fps": _to_int(_find(a, "fps")),
    }


def dma_recommendation(dma_on):
    """Recomendacao sobre DMA Textures. Vazio se ja esta ON ou desconhecido."""
    if dma_on is False:
        return ("Ligar DMA Textures ON para melhor performance. E seguro porque a "
                "blindagem fixa o CPU a 100% (senao o CPU baixava a frequencia).")
    return ""


def find_prefs_path():
    """Caminho do preferences.xml (Arena, depois Avenue). '' se nao existir."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return ""
    for folder in ("Resolume Arena", "Resolume Avenue"):
        p = os.path.join(appdata, folder, "preferences.xml")
        if os.path.exists(p):
            return p
    return ""


def read_prefs():
    """Le e interpreta o preferences.xml. ({}, caminho) se nao existir/ilegivel."""
    path = find_prefs_path()
    if not path:
        return {}, ""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    except OSError:
        return {}, path
    return parse_prefs_xml(text), path
