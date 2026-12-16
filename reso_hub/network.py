"""Leitores e acoes de rede (Get-NetAdapter / Get-NetIPConfiguration)."""
import subprocess
from dataclasses import dataclass

from .actions import ActionResult
from .ps import CREATE_NO_WINDOW, ps_quote, run_ps_json


@dataclass
class NicInfo:
    name: str
    status: str
    mac: str
    speed: str
    ipv4: str
    mask: str
    gateway: str


def prefix_to_mask(prefix):
    """Converte PrefixLength (0-32) em mascara pontilhada."""
    try:
        p = int(prefix)
    except (TypeError, ValueError):
        return ""
    if p < 0 or p > 32:
        return ""
    bits = (0xFFFFFFFF << (32 - p)) & 0xFFFFFFFF if p else 0
    return ".".join(str((bits >> s) & 0xFF) for s in (24, 16, 8, 0))


def _as_list(v):
    """Normaliza um campo PowerShell que pode vir escalar, lista ou {'value':[...]}."""
    if isinstance(v, dict) and "value" in v:
        v = v["value"]
    if isinstance(v, list):
        return v
    return [] if v in (None, "") else [v]


def _pick_ipv4(ip_val, prefix_val):
    """Escolhe o IPv4 real (nao-APIPA) e o prefixo alinhado por indice."""
    ips = _as_list(ip_val)
    prefixes = _as_list(prefix_val)
    if not ips:
        return "", None
    idx = 0
    for i, ip in enumerate(ips):
        if isinstance(ip, str) and not ip.startswith("169.254."):
            idx = i
            break
    ip = ips[idx]
    if idx < len(prefixes):
        prefix = prefixes[idx]
    else:
        prefix = prefixes[0] if prefixes else None
    return ip, prefix


def parse_nics(adapters, addrs):
    """Junta Get-NetAdapter com Get-NetIPConfiguration (ambos listas de dict)."""
    by_alias = {}
    for a in addrs:
        alias = a.get("InterfaceAlias")
        if alias and alias not in by_alias:
            by_alias[alias] = a
    out = []
    for ad in adapters:
        name = ad.get("Name", "")
        addr = by_alias.get(name, {})
        ipv4, prefix = _pick_ipv4(addr.get("IPv4Address"), addr.get("PrefixLength"))
        mask = prefix_to_mask(prefix) if ipv4 else ""
        gw_list = _as_list(addr.get("IPv4DefaultGateway"))
        gateway = gw_list[0] if gw_list else ""
        out.append(NicInfo(name, ad.get("Status", ""), ad.get("MacAddress", ""),
                           ad.get("LinkSpeed", ""), ipv4, mask, gateway))
    return out


def _nic_active(nic):
    return (str(getattr(nic, "status", "")).lower() == "up"
            and bool(nic.ipv4) and not nic.ipv4.startswith("169.254."))


def active_nic_count(nics):
    """Quantas NICs estao ativas com IPv4 real (nao-APIPA)."""
    return sum(1 for n in nics if _nic_active(n))


def guess_artnet_nic(nics):
    """Heuristica: a NIC do ArtNet usa gama 2.x ou 10.x. None se nao houver."""
    for n in nics:
        if _nic_active(n) and (n.ipv4.startswith("2.") or n.ipv4.startswith("10.")):
            return n.name
    return None


_CAPTURE_HINTS = {
    "decklink": "Blackmagic", "blackmagic": "Blackmagic",
    "aja": "AJA", "kona": "AJA", "corvid": "AJA", "io 4k": "AJA", "io4k": "AJA",
}


def parse_capture_devices(rows):
    """Deteta placas de captura/saida SDI (Decklink/AJA) numa lista de PnP."""
    out = []
    for r in rows:
        name = r.get("Name") or r.get("name") or ""
        low = name.lower()
        for hint, vendor in _CAPTURE_HINTS.items():
            if hint in low:
                out.append({"name": name, "vendor": vendor})
                break
    return out


def read_capture_devices():
    """Enumera placas Decklink/AJA via PnP (WMI)."""
    try:
        rows = run_ps_json("Get-CimInstance Win32_PnPEntity | "
                           "Where-Object { $_.Name -match 'DeckLink|Blackmagic|AJA|Kona|Corvid' } | "
                           "Select-Object Name")
    except Exception:
        rows = []
    if isinstance(rows, dict):
        rows = [rows]
    return parse_capture_devices(rows or [])


def build_set_static_ip_cmd(nic, ip, prefix, gateway):
    q = ps_quote(nic)
    cmd = ("$ErrorActionPreference='Stop'; "
           f"Remove-NetIPAddress -InterfaceAlias {q} -Confirm:$false -ErrorAction SilentlyContinue; "
           f"Remove-NetRoute -InterfaceAlias {q} -Confirm:$false -ErrorAction SilentlyContinue; "
           f"New-NetIPAddress -InterfaceAlias {q} -IPAddress {ps_quote(ip)} -PrefixLength {int(prefix)}")
    if gateway:
        cmd += f" -DefaultGateway {ps_quote(gateway)}"
    return cmd


def build_set_dhcp_cmd(nic):
    q = ps_quote(nic)
    return (f"Set-NetIPInterface -InterfaceAlias {q} -Dhcp Enabled; "
            f"Set-DnsClientServerAddress -InterfaceAlias {q} -ResetServerAddresses")


def _run_ps(cmd):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           capture_output=True, text=True, shell=False,
                           creationflags=CREATE_NO_WINDOW, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return ActionResult(False, f"Falha: {e}")
    if r.returncode != 0:
        return ActionResult(False, (r.stderr or "falha").strip())
    return ActionResult(True, "OK")


def read_nics():
    adapters = run_ps_json("Get-NetAdapter | Select-Object Name,Status,MacAddress,LinkSpeed")
    addrs = run_ps_json(
        "Get-NetIPConfiguration | Select-Object InterfaceAlias,"
        "@{N='IPv4Address';E={$_.IPv4Address.IPAddress}},"
        "@{N='PrefixLength';E={$_.IPv4Address.PrefixLength}},"
        "@{N='IPv4DefaultGateway';E={$_.IPv4DefaultGateway.NextHop}}")
    return parse_nics(adapters, addrs)


def set_static_ip(nic, ip, mask_prefix, gateway):
    res = _run_ps(build_set_static_ip_cmd(nic, ip, mask_prefix, gateway))
    return ActionResult(res.ok, f"IP estatico aplicado a {nic}" if res.ok else res.message)


def set_dhcp(nic):
    res = _run_ps(build_set_dhcp_cmd(nic))
    return ActionResult(res.ok, f"DHCP ativado em {nic}" if res.ok else res.message)
