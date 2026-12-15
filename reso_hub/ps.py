"""Helper para correr PowerShell e obter JSON estruturado."""
import json
import subprocess

CREATE_NO_WINDOW = 0x08000000


def parse_ps_json(text):
    """Converte a saida de 'ConvertTo-Json' numa lista de dicts.

    Vazio -> []; objeto unico -> [obj]; lista -> lista; invalido -> ValueError.
    """
    s = (text or "").strip()
    if not s:
        return []
    data = json.loads(s)  # json.JSONDecodeError e subclasse de ValueError
    if isinstance(data, list):
        return data
    return [data]


def ps_quote(s):
    """Envolve em plicas e escapa plicas internas (dialeto PowerShell)."""
    return "'" + str(s).replace("'", "''") + "'"


def run_ps_json(script, timeout=30.0):
    """Corre o script escondido, acrescenta ConvertTo-Json e devolve a lista."""
    full = script + " | ConvertTo-Json -Depth 4 -Compress"
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", full],
        capture_output=True,
        text=True,
        shell=False,
        creationflags=CREATE_NO_WINDOW,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or "").strip())
    return parse_ps_json(result.stdout)
