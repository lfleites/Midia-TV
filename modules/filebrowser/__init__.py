import os
import platform
import subprocess
import time

import psutil
from flask import Blueprint, render_template

MODULE_NAME = "Gestor de Arquivos"
MODULE_ICON = "📂"
MAIN_ROUTE = "/filebrowser_manager"
PORTA_FB = 8081

blueprint = Blueprint(
    "filebrowser",
    __name__,
    template_folder="templates",
    url_prefix=MAIN_ROUTE,
)

OS_TYPE = platform.system()
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def get_bin_path():
    if OS_TYPE == "Windows":
        return os.path.join(os.path.dirname(__file__), "bin", "win", "filebrowser.exe")
    return os.path.join(os.path.dirname(__file__), "bin", "linux", "filebrowser")


def escopo_para(username, scope_atual, raiz):
    """Admin vê a raiz do projeto. Os demais ficam dentro de users/."""
    if username == "admin":
        return "."

    texto = (scope_atual or "").replace("\\", "/")
    if texto == "/users" or texto.startswith("/users/"):
        return texto.rstrip("/") or "/users"

    pos = texto.find("/users/")
    if pos != -1:
        return texto[pos:].rstrip("/") or "/users"

    if "/" in username or ".." in username or not username:
        raise ValueError("usuário inválido")

    os.makedirs(os.path.join(raiz, "users", username), exist_ok=True)
    return "/users/" + username


def _executar(args):
    return subprocess.run(args, check=True, capture_output=True, text=True)


def listar_usuarios(bin_path, db_path):
    resultado = _executar([bin_path, "users", "ls", "-d", db_path])
    usuarios = []
    for linha in resultado.stdout.splitlines():
        partes = linha.split()
        if len(partes) < 3 or not partes[0].isdigit():
            continue
        usuarios.append((partes[1], partes[2]))
    return usuarios


def aplicar_politica(bin_path, db_path, raiz):
    """Grava no banco a raiz do projeto, sem cadastro público e sem shell."""
    os.makedirs(os.path.join(raiz, "users"), exist_ok=True)
    _executar([
        bin_path, "config", "set", "-d", db_path,
        "--signup=false",
        "--create-user-dir=false",
        "--disable-exec",
        "-r", raiz,
        "--scope", "/users",
        "--perm.admin=false",
        "--perm.execute=false",
        "--perm.share=false",
    ])

    for username, scope_atual in listar_usuarios(bin_path, db_path):
        scope = escopo_para(username, scope_atual, raiz)
        admin = username == "admin"
        _executar([
            bin_path, "users", "update", username, "-d", db_path,
            "--scope", scope,
            "--perm.admin=true" if admin else "--perm.admin=false",
            "--perm.execute=false",
            "--perm.share=false",
        ])


def encerrar_instancia_anterior(bin_path, db_path):
    alvos = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            cmd = proc.info["cmdline"] or []
        except (psutil.Error, OSError):
            continue
        if not cmd or proc.pid == os.getpid():
            continue
        linha = " ".join(cmd)
        if os.path.basename(bin_path) in os.path.basename(cmd[0]) and db_path in linha:
            alvos.append(proc)

    for proc in alvos:
        try:
            proc.terminate()
        except psutil.Error:
            pass

    _, vivos = psutil.wait_procs(alvos, timeout=5)
    for proc in vivos:
        try:
            proc.kill()
        except psutil.Error:
            pass


def iniciar_servico():
    if os.environ.get("MIDIA_TV_SKIP_FILEBROWSER") == "1":
        return
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        return

    bin_path = get_bin_path()
    db_dir = os.path.join(BASE_DIR, "data")
    os.makedirs(db_dir, exist_ok=True)
    db_path = os.path.join(db_dir, "filebrowser.db")
    raiz = BASE_DIR

    if not os.path.isfile(bin_path):
        print(f"Binário do File Browser não encontrado em: {bin_path}")
        return
    if OS_TYPE != "Windows" and not os.access(bin_path, os.X_OK):
        print(f"Binário do File Browser sem permissão de execução: {bin_path}")
        return

    encerrar_instancia_anterior(bin_path, db_path)

    ultimo_erro = None
    for _ in range(5):
        try:
            aplicar_politica(bin_path, db_path, raiz)
            ultimo_erro = None
            break
        except (subprocess.CalledProcessError, OSError, ValueError) as erro:
            ultimo_erro = erro
            time.sleep(0.4)

    if ultimo_erro is not None:
        detalhe = getattr(ultimo_erro, "stderr", "") or str(ultimo_erro)
        print(f"Não foi possível aplicar a política do File Browser: {detalhe.strip()[:400]}")

    cmd = [
        bin_path,
        "-r", raiz,
        "-p", str(PORTA_FB),
        "-d", db_path,
        "--address", "0.0.0.0",
        "--disable-exec",
    ]

    try:
        if OS_TYPE == "Windows":
            subprocess.Popen(cmd, creationflags=0x00000008 | 0x00000200, close_fds=True)
        else:
            subprocess.Popen(
                cmd,
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        print(f"File Browser na pasta do projeto, porta {PORTA_FB}")
    except OSError as erro:
        print(f"Falha ao subir o File Browser: {erro}")


iniciar_servico()


@blueprint.route("/")
def filebrowser_page():
    return render_template("filebrowser_info.html", porta=PORTA_FB)
