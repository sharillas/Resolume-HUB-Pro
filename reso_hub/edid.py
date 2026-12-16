"""EDID: ler/exportar/forcar/descarregar (Frente C+, estilo Pixera Hub).

- Exportar e parsing funcionam cross-vendor via o EDID que o Windows guarda
  no registo para cada monitor ligado.
- Forcar (load) escreve EDID_OVERRIDE; descarregar (unload) remove-o. Isto so
  tem efeito apos re-enumeracao do monitor (reconectar ou reiniciar o driver/PC).
  Descarregar tudo e o salva-vidas (equivalente ao Ctrl+Alt+U do Pixera).
"""

_HEADER = bytes([0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00])
_ENUM_BASE = r"SYSTEM\CurrentControlSet\Enum\DISPLAY"


def to_hex(data):
    return data.hex().upper()


def from_hex(h):
    return bytes.fromhex(h)


def parse_edid(data):
    """Extrai fabricante, product code e resolucao preferida. {} se invalido."""
    if not data or len(data) < 128 or bytes(data[0:8]) != _HEADER:
        return {}
    man = (data[8] << 8) | data[9]
    letters = "".join(chr(((man >> shift) & 0x1F) + 64) for shift in (10, 5, 0))
    product = data[10] | (data[11] << 8)
    width = ((data[0x3A] & 0xF0) << 4) | data[0x38]
    height = ((data[0x3D] & 0xF0) << 4) | data[0x3B]
    return {"manufacturer": letters, "product_code": product,
            "width": width, "height": height}


def _iter_display_keys(winreg):
    """Gera (monitor_id, instance, device_params_key_path) para cada monitor."""
    try:
        base = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _ENUM_BASE)
    except OSError:
        return
    i = 0
    while True:
        try:
            mon = winreg.EnumKey(base, i)
        except OSError:
            break
        i += 1
        mon_path = _ENUM_BASE + "\\" + mon
        try:
            mk = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, mon_path)
        except OSError:
            continue
        j = 0
        while True:
            try:
                inst = winreg.EnumKey(mk, j)
            except OSError:
                break
            j += 1
            yield mon, inst, f"{mon_path}\\{inst}\\Device Parameters"


def read_connected_instance_ids():
    """Conjunto de (monitor, instancia) atualmente ligados (via PnP). None se falhar."""
    from .ps import run_ps_json
    try:
        rows = run_ps_json("Get-PnpDevice -Class Monitor -PresentOnly -Status OK | "
                           "Select-Object InstanceId")
    except Exception:
        return None
    if isinstance(rows, dict):
        rows = [rows]
    ids = set()
    for r in rows or []:
        parts = (r.get("InstanceId") or "").upper().split("\\")
        if len(parts) >= 3 and parts[0] == "DISPLAY":
            ids.add((parts[1], parts[2]))
    return ids or None


def read_display_edids(connected_only=True):
    """Lista os monitores com o seu EDID (hex) e info interpretada.

    connected_only: so os ligados agora (via PnP); se a deteccao falhar, lista todos.
    """
    import winreg
    connected = read_connected_instance_ids() if connected_only else None
    out = []
    for mon, inst, dp in _iter_display_keys(winreg):
        if connected is not None and (mon.upper(), inst.upper()) not in connected:
            continue
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, dp)
        except OSError:
            continue
        try:
            raw, _ = winreg.QueryValueEx(k, "EDID")
        except OSError:
            winreg.CloseKey(k)
            continue
        has_override = True
        try:
            winreg.QueryValueEx(k, "EDID_OVERRIDE")
        except OSError:
            has_override = False
        winreg.CloseKey(k)
        data = bytes(raw)
        info = parse_edid(data)
        out.append({"monitor": mon, "instance": inst, "params_key": dp,
                    "edid_hex": to_hex(data), "override": has_override, **info})
    return out


_SYNC_HINTS = {
    "quadro sync": "NVIDIA Quadro Sync", "nvidia sync": "NVIDIA Quadro Sync",
    "s400": "AMD FirePro S400", "firepro s400": "AMD FirePro S400",
}


def parse_sync_devices(rows):
    """Deteta placas de sincronismo (NVIDIA Quadro Sync / AMD S400) numa lista PnP."""
    out = []
    for r in rows:
        name = r.get("Name") or r.get("name") or ""
        low = name.lower()
        for hint, label in _SYNC_HINTS.items():
            if hint in low:
                out.append({"name": name, "kind": label})
                break
    return out


def read_sync_devices():
    """Enumera placas de sync via PnP (WMI)."""
    from .ps import run_ps_json
    try:
        rows = run_ps_json("Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match "
                           "'Quadro Sync|NVIDIA Sync|FirePro S400|S400' } | Select-Object Name")
    except Exception:
        rows = []
    if isinstance(rows, dict):
        rows = [rows]
    return parse_sync_devices(rows or [])


def reset_display_config():
    """Limpa as entradas de layout de display do Windows (Reset Displays do Pixera).

    O Windows reconstroi o setup dos monitores no proximo reinicio. Requer admin.
    """
    import winreg
    base = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
    removed = 0
    errors = []
    for sub in ("Configuration", "Connectivity", "ScaleFactors"):
        path = f"{base}\\{sub}"
        try:
            _delete_tree(winreg, winreg.HKEY_LOCAL_MACHINE, path)
            removed += 1
        except OSError as e:
            errors.append(f"{sub}: {e}")
    if errors and removed == 0:
        return False, "; ".join(errors)
    return True, f"{removed} chave(s) de layout limpa(s). Reinicia para o Windows reconstruir os displays."


def _delete_tree(winreg, hive, path):
    """Apaga uma chave de registo e todas as subchaves."""
    try:
        k = winreg.OpenKey(hive, path, 0, winreg.KEY_ALL_ACCESS)
    except FileNotFoundError:
        return
    while True:
        try:
            sub = winreg.EnumKey(k, 0)
        except OSError:
            break
        _delete_tree(winreg, hive, f"{path}\\{sub}")
    winreg.CloseKey(k)
    winreg.DeleteKey(hive, path)


def export_edid(edid_hex, path):
    try:
        with open(path, "wb") as f:
            f.write(from_hex(edid_hex))
        return True, path
    except (OSError, ValueError) as e:
        return False, str(e)


def load_override(params_key, data):
    """Forca um EDID (EDID_OVERRIDE). Requer admin e re-enumeracao para aplicar."""
    import winreg
    try:
        k = winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, params_key, 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(k, "EDID_OVERRIDE", 0, winreg.REG_BINARY, bytes(data))
        winreg.CloseKey(k)
        return True, "EDID forcado (reconecta o monitor ou reinicia para aplicar)."
    except OSError as e:
        return False, str(e)


def unload_all_overrides():
    """Remove EDID_OVERRIDE de todos os monitores (salva-vidas). Devolve (n, erros)."""
    import winreg
    removed = 0
    errors = 0
    for _mon, _inst, dp in _iter_display_keys(winreg):
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, dp, 0, winreg.KEY_SET_VALUE)
        except OSError:
            continue
        try:
            winreg.DeleteValue(k, "EDID_OVERRIDE")
            removed += 1
        except OSError:
            pass
        winreg.CloseKey(k)
    return removed, errors
