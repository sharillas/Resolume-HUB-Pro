"""Motor do ecra 'Pronto p/ Show'.

Funcoes puras que recebem leituras ja feitas do sistema e devolvem um
Check (verde/amarelo/vermelho). A GUI junta as leituras e desenha a lista;
o botao 'fix' liga a uma accao existente no hub.
"""
from dataclasses import dataclass

OK = "ok"
WARN = "warn"
FAIL = "fail"
MANUAL = "manual"
NA = "na"


@dataclass
class Check:
    id: str
    label: str
    status: str
    detail: str = ""
    fix: str = ""  # chave de accao que a GUI liga a um botao


def check_power_plan(scheme_name):
    s = (scheme_name or "").lower()
    if any(k in s for k in ("ultimate", "high performance", "desempenho")):
        return Check("power", "Plano de energia", OK, scheme_name or "")
    return Check("power", "Plano de energia", FAIL, scheme_name or "desconhecido", "apply_power")


def check_cpu_min(pct):
    if pct is None:
        return Check("cpu_min", "CPU minimo 100%", NA, "sem leitura")
    if pct >= 100:
        return Check("cpu_min", "CPU minimo 100%", OK, f"{pct}%")
    return Check("cpu_min", "CPU minimo 100%", WARN, f"{pct}%", "apply_power")


def check_hags(enabled):
    if enabled is None:
        return Check("hags", "HAGS desligado", NA)
    if not enabled:
        return Check("hags", "HAGS desligado", OK, "desligado")
    return Check("hags", "HAGS desligado", WARN, "ligado", "disable_hags")


def check_fullscreen_opt(disabled):
    if disabled is None:
        return Check("fso", "Full-Screen Opt off", NA, "sem Resolume instalado para verificar")
    if disabled:
        return Check("fso", "Full-Screen Opt off", OK, "desligada")
    return Check("fso", "Full-Screen Opt off", WARN, "activa", "disable_fso")


def check_high_contrast(enabled):
    if enabled is None:
        return Check("theme", "Tema nao alto-contraste", NA)
    if not enabled:
        return Check("theme", "Tema nao alto-contraste", OK)
    return Check("theme", "Tema nao alto-contraste", WARN,
                 "alto contraste limita a 30 FPS", "fix_theme")


def check_gpu_drives_outputs(displays):
    if not displays:
        return Check("gpu_out", "GPU dedicada a conduzir", NA, "sem displays")
    bad = [d for d in displays if d.get("on_integrated")]
    if bad:
        names = ", ".join(d.get("name", "?") for d in bad)
        return Check("gpu_out", "GPU dedicada a conduzir", FAIL,
                     f"na iGPU: {names}")
    return Check("gpu_out", "GPU dedicada a conduzir", OK)


def check_single_artnet_nic(active_count):
    if active_count is None:
        return Check("nic", "NIC unica p/ ArtNet", NA)
    if active_count <= 1:
        return Check("nic", "NIC unica p/ ArtNet", OK, f"{active_count} activa")
    return Check("nic", "NIC unica p/ ArtNet", WARN,
                 f"{active_count} NICs activas - conflito de broadcast")


def check_content_dxv(nondxv_count):
    if nondxv_count is None:
        return Check("content", "Conteudos todos DXV", NA, "pasta nao definida")
    if nondxv_count == 0:
        return Check("content", "Conteudos todos DXV", OK)
    return Check("content", "Conteudos todos DXV", WARN,
                 f"{nondxv_count} clip(s) nao-DXV")


def summarize(checks):
    statuses = [c.status for c in checks]
    if FAIL in statuses:
        return FAIL
    if WARN in statuses:
        return WARN
    return OK
