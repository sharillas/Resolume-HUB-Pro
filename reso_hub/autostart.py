"""Entradas de arranque (estilo Pixera Autostart), via Agendador de Tarefas.

Usa o Agendador (schtasks) porque suporta delay e 'como admin' por entrada,
ao contrario da chave Run do registo. As tarefas levam o prefixo ResoHub_.
"""
import csv
import io
import subprocess

from .ps import CREATE_NO_WINDOW

PREFIX = "ResoHub_"


def build_create_cmd(name, command, args="", delay_sec=0, as_admin=False):
    """Constroi o argv do schtasks para criar uma tarefa de arranque (ONLOGON)."""
    tn = PREFIX + name
    tr = f'"{command}"'
    if args:
        tr += " " + args
    cmd = ["schtasks", "/create", "/tn", tn, "/tr", tr, "/sc", "ONLOGON", "/f"]
    if as_admin:
        cmd += ["/rl", "HIGHEST"]
    if delay_sec and delay_sec > 0:
        mm, ss = divmod(int(delay_sec), 60)
        cmd += ["/delay", f"{mm:04d}:{ss:02d}"]
    return cmd


def parse_schtasks_csv(text):
    """Interpreta a saida CSV sem cabecalho do schtasks, so as nossas tarefas."""
    out = []
    reader = csv.reader(io.StringIO(text))
    for row in reader:
        if len(row) < 3:
            continue
        tn = row[0].strip()
        base = tn.split("\\")[-1]
        if not base.startswith(PREFIX):
            continue
        out.append({"name": base[len(PREFIX):], "full_tn": tn,
                    "next_run": row[1].strip(), "status": row[2].strip()})
    return out


def _run(argv, timeout=20):
    try:
        r = subprocess.run(argv, capture_output=True, text=True,
                           creationflags=CREATE_NO_WINDOW, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    if r.returncode != 0:
        return False, (r.stderr or r.stdout or "falha").strip()
    return True, (r.stdout or "OK").strip()


def list_tasks():
    try:
        r = subprocess.run(["schtasks", "/query", "/fo", "CSV", "/nh"],
                           capture_output=True, text=True,
                           creationflags=CREATE_NO_WINDOW, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return []
    if r.returncode != 0:
        return []
    return parse_schtasks_csv(r.stdout or "")


def create_task(name, command, args="", delay_sec=0, as_admin=False):
    return _run(build_create_cmd(name, command, args, delay_sec, as_admin))


def delete_task(full_tn):
    return _run(["schtasks", "/delete", "/tn", full_tn, "/f"])


def run_task(full_tn):
    return _run(["schtasks", "/run", "/tn", full_tn])


def set_enabled(full_tn, enabled):
    flag = "/enable" if enabled else "/disable"
    return _run(["schtasks", "/change", "/tn", full_tn, flag])
