import importlib
import os
import platform
import subprocess
import urllib.parse
from datetime import timedelta

import psutil
import requests
import tldextract
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)

from core.banco import (
    alternar_visivel,
    autenticar,
    buscar_por_nome,
    buscar_usuario,
    configuracao_do_usuario,
    contar_admins,
    contar_usuarios,
    criar_pasta,
    criar_usuario,
    excluir_app,
    excluir_pasta,
    excluir_usuario,
    iniciar_banco,
    listar_apps,
    listar_pastas,
    listar_usuarios,
    mover_app_para_pasta,
    preparar_senha,
    reordenar_app,
    salvar_app,
    salvar_configuracao,
    salvar_perfil,
)
from core.security import cliente_na_rede_local, csrf_ok, garantir_csrf, recusar
from core.volume_control import get_volume, set_volume

app = Flask(__name__)

OS_ATUAL = platform.system()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WALLPAPER_DIR = os.path.join(BASE_DIR, "static", "uploads", "wallpapers")
MODULOS_PERMITIDOS = ("filebrowser", "settings", "system_monitor")
CAMINHOS_PUBLICOS = {"/entrar", "/registrar", "/conta", "/favicon.gif"}
ROTAS_DA_MAQUINA = ("/system/", "/monitor", "/filebrowser_manager")

os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.permanent_session_lifetime = timedelta(days=30)


def carregar_secret_key():
    caminho = os.path.join(BASE_DIR, "data", "flask_secret_key")
    if os.path.exists(caminho):
        with open(caminho, "rb") as arquivo:
            chave = arquivo.read().strip()
        if chave:
            os.chmod(caminho, 0o600)
            return chave

    chave = os.urandom(32)
    fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as arquivo:
        arquivo.write(chave)
    os.chmod(caminho, 0o600)
    return chave


app.secret_key = carregar_secret_key()
iniciar_banco()

modulos_instalados = []


def carregar_modulos():
    global modulos_instalados
    modulos_instalados = []
    modules_path = os.path.join(os.path.dirname(__file__), "modules")

    if not os.path.exists(modules_path):
        os.makedirs(modules_path)
        return

    for item in os.listdir(modules_path):
        item_path = os.path.join(modules_path, item)
        if not os.path.isdir(item_path) or "__init__.py" not in os.listdir(item_path):
            continue
        if item not in MODULOS_PERMITIDOS:
            print(f"Módulo ignorado (fora da lista permitida): {item}")
            continue
        try:
            module = importlib.import_module(f"modules.{item}")
            if not hasattr(module, "blueprint"):
                continue
            app.register_blueprint(module.blueprint)
            info = {
                "id": item,
                "nome": getattr(module, "MODULE_NAME", item.capitalize()),
                "icone": getattr(module, "MODULE_ICON", "⚙️"),
                "rota": getattr(module, "MAIN_ROUTE", f"/{item}"),
            }
            modulos_instalados.append(info)
            print(f"Módulo [{info['nome']}] carregado.")
        except Exception as erro:
            print(f"Erro ao carregar módulo {item}: {erro}")


carregar_modulos()


def gerar_favicon_url(url_usuario):
    try:
        ext = tldextract.extract(url_usuario)
        dominio = f"{ext.domain}.{ext.suffix}"
        return f"https://www.google.com/s2/favicons?sz=128&domain={dominio}"
    except Exception:
        return "https://cdn-icons-png.flaticon.com/512/124/124015.png"


def url_de_site(valor):
    texto = (valor or "").strip()
    if not texto or len(texto) > 4000:
        return None
    partes = urllib.parse.urlparse(texto)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        return None
    return texto


def icone_de_site(valor, url):
    texto = (valor or "").strip()
    if texto and url_de_site(texto) and len(texto) <= 1000:
        return texto
    return gerar_favicon_url(url)


def usuario_da_sessao():
    usuario_id = session.get("user_id")
    if not usuario_id:
        return None
    usuario = buscar_usuario(usuario_id)
    if usuario is None:
        session.pop("user_id", None)
    return usuario


def entrar_como(usuario):
    session.clear()
    session.permanent = True
    session["user_id"] = usuario["id"]
    garantir_csrf()


def prefs_do_usuario():
    usuario = usuario_da_sessao()
    if usuario is None:
        return configuracao_do_usuario(0)
    return configuracao_do_usuario(usuario["id"])


def destino_de_entrada():
    if contar_usuarios() == 0:
        return "criar_conta"
    return "entrar"


@app.before_request
def proteger_rotas():
    caminho = request.path
    if caminho.startswith("/static"):
        return None

    if request.method == "POST" and not csrf_ok():
        return recusar(caminho, "Recarregue a página para continuar.")

    if caminho not in CAMINHOS_PUBLICOS and not caminho.startswith("/static"):
        if usuario_da_sessao() is None:
            if caminho.startswith(("/api/", "/settings/api", "/monitor/api")):
                return jsonify({"status": "error", "message": "Entre na sua conta."}), 401
            return redirect(url_for(destino_de_entrada()))

    rota_da_maquina = caminho.startswith(ROTAS_DA_MAQUINA) or (
        caminho == "/api/volume" and request.method == "POST"
    )
    if rota_da_maquina and not cliente_na_rede_local():
        return recusar(caminho, "Permitido apenas na rede local.")
    return None


@app.route("/conta", methods=["GET", "POST"])
def criar_conta():
    if contar_usuarios() != 0:
        return redirect(url_for("entrar"))
    if request.method == "POST":
        usuario_id, erro = criar_usuario(
            request.form.get("nome"),
            request.form.get("senha"),
            admin=True,
            importar_legado=True,
        )
        if erro:
            flash(erro, "danger")
            return redirect(url_for("criar_conta"))
        entrar_como(buscar_usuario(usuario_id))
        flash("Conta criada. Os aplicativos deste computador ficaram nesta lista.", "success")
        return redirect(url_for("index"))
    return render_template(
        "conta.html",
        modo="criar",
        titulo="Criar a primeira conta",
        botao="Criar conta e entrar",
        texto="Esta conta fica com os aplicativos que já estão neste computador. A senha é opcional: em branco, o perfil entra com um toque.",
    )


@app.route("/entrar", methods=["GET", "POST"])
def entrar():
    if contar_usuarios() == 0:
        return redirect(url_for("criar_conta"))
    if usuario_da_sessao() is not None and request.method == "GET":
        return redirect(url_for("index"))
    if request.method == "POST":
        usuario = autenticar(request.form.get("nome"), request.form.get("senha"))
        if usuario is None:
            if buscar_por_nome(request.form.get("nome")) is None:
                flash("Perfil não encontrado.", "danger")
            else:
                flash("Senha incorreta.", "danger")
            return redirect(url_for("entrar"))
        entrar_como(usuario)
        return redirect(url_for("index"))
    return render_template(
        "conta.html",
        modo="entrar",
        titulo="Quem está usando?",
        botao="Entrar",
        texto="Toque no perfil para entrar. Se o perfil tiver senha, digite só a senha.",
        perfis=listar_usuarios(),
    )


@app.route("/registrar", methods=["GET", "POST"])
def registrar():
    if contar_usuarios() == 0:
        return redirect(url_for("criar_conta"))
    if request.method == "POST":
        usuario_id, erro = criar_usuario(
            request.form.get("nome"),
            request.form.get("senha"),
            admin=False,
            importar_legado=False,
        )
        if erro:
            flash(erro, "danger")
            return redirect(url_for("registrar"))
        entrar_como(buscar_usuario(usuario_id))
        flash("Conta criada com os aplicativos padrão.", "success")
        return redirect(url_for("index"))
    return render_template(
        "conta.html",
        modo="registrar",
        titulo="Criar conta",
        botao="Criar minha lista",
        texto="A senha é opcional. Sem senha, o perfil entra com um toque. A lista começa com os aplicativos padrão e não copia a de outra conta.",
    )


EXTENSOES_WALLPAPER = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def listar_wallpapers():
    if not os.path.isdir(WALLPAPER_DIR):
        return []
    return sorted(
        nome
        for nome in os.listdir(WALLPAPER_DIR)
        if os.path.splitext(nome)[1].lower() in EXTENSOES_WALLPAPER
    )


def _pode_alterar_perfil(ator, alvo):
    return ator is not None and alvo is not None and (ator["admin"] or ator["id"] == alvo["id"])


@app.route("/perfis")
def perfis():
    lista = []
    for perfil in listar_usuarios():
        item = dict(perfil)
        item["config"] = configuracao_do_usuario(perfil["id"])
        lista.append(item)
    return render_template("perfis.html", perfis=lista, wallpapers=listar_wallpapers())


@app.route("/perfis/criar", methods=["POST"])
def criar_perfil():
    eu = usuario_da_sessao()
    if eu is None:
        return redirect(url_for("entrar"))
    admin = bool(eu["admin"] and request.form.get("admin") == "1")
    _, erro = criar_usuario(
        request.form.get("nome"),
        request.form.get("senha"),
        admin=admin,
        importar_legado=False,
    )
    if erro:
        flash(erro, "danger")
    else:
        flash("Perfil criado. A lista começa com os aplicativos padrão.", "success")
    return redirect(url_for("perfis"))


@app.route("/perfis/<int:usuario_id>/salvar", methods=["POST"])
def salvar_perfil_web(usuario_id):
    eu = usuario_da_sessao()
    alvo = buscar_usuario(usuario_id)
    if not _pode_alterar_perfil(eu, alvo):
        flash("Você não pode alterar este perfil.", "danger")
        return redirect(url_for("perfis"))

    senha_texto = (request.form.get("senha") or "").strip()
    if senha_texto:
        senha_hash, erro = preparar_senha(senha_texto)
        if erro:
            flash(erro, "danger")
            return redirect(url_for("perfis"))
    elif request.form.get("remover_senha") == "1":
        senha_hash = ""
    else:
        senha_hash = None

    wallpaper = request.form.get("active_wallpaper") or ""
    if wallpaper and wallpaper not in set(listar_wallpapers()):
        flash("Papel de parede não encontrado.", "danger")
        return redirect(url_for("perfis"))

    if eu["admin"]:
        novo_admin = request.form.get("admin") == "1"
        if alvo["admin"] and not novo_admin and contar_admins() <= 1:
            flash("Mantenha pelo menos um administrador da máquina.", "danger")
            return redirect(url_for("perfis"))
    else:
        novo_admin = None

    erro = salvar_perfil(usuario_id, request.form.get("nome"), senha_hash=senha_hash, admin=novo_admin)
    if erro:
        flash(erro, "danger")
        return redirect(url_for("perfis"))

    cidade = (request.form.get("city") or "").strip()[:80] or "Sao Paulo"
    salvar_configuracao(
        usuario_id,
        {
            "icon_size": request.form.get("icon_size", "grande"),
            "active_wallpaper": wallpaper,
            "city": cidade,
            "show_clock": request.form.get("show_clock") == "1",
            "show_monitor": request.form.get("show_monitor") == "1",
            "show_weather": request.form.get("show_weather") == "1",
            "show_volume": request.form.get("show_volume") == "1",
        },
    )
    flash("Perfil atualizado.", "success")
    return redirect(url_for("perfis"))


@app.route("/perfis/<int:usuario_id>/excluir", methods=["POST"])
def excluir_perfil(usuario_id):
    eu = usuario_da_sessao()
    if eu is None or not eu["admin"]:
        flash("Somente um administrador pode excluir um perfil.", "danger")
        return redirect(url_for("perfis"))
    if eu["id"] == usuario_id:
        flash("Para apagar o seu perfil, entre com outro administrador.", "danger")
        return redirect(url_for("perfis"))
    alvo = buscar_usuario(usuario_id)
    if alvo is None:
        flash("Perfil não encontrado.", "danger")
        return redirect(url_for("perfis"))
    if alvo["admin"] and contar_admins() <= 1:
        flash("Mantenha pelo menos um administrador da máquina.", "danger")
        return redirect(url_for("perfis"))
    excluir_usuario(usuario_id)
    flash(f"Perfil {alvo['nome']} excluído.", "success")
    return redirect(url_for("perfis"))


@app.route("/sair", methods=["POST"])
def sair():
    session.clear()
    return redirect(url_for("entrar"))


@app.route("/api/weather")
def get_weather():
    prefs = prefs_do_usuario()
    cidade = prefs.get("city", "Sao Paulo") or "Sao Paulo"

    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={cidade}&count=1&language=pt&format=json"
        geo_res = requests.get(geo_url, timeout=8).json()

        if not geo_res.get("results"):
            return jsonify({"temp": "--", "desc": "Cidade não encontrada", "icon": "❓", "city": cidade})

        lat = geo_res["results"][0]["latitude"]
        lon = geo_res["results"][0]["longitude"]
        weather_url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}&current=temperature_2m,is_day,weather_code&timezone=auto"
        )
        w_res = requests.get(weather_url, timeout=8).json()
        current = w_res["current"]
        temp = f"{round(current['temperature_2m'])}°C"
        is_day = current["is_day"]
        code = current["weather_code"]

        icon = "☁️"
        desc = "Nublado"
        if code == 0:
            icon = "☀️" if is_day else "🌙"
            desc = "Céu Limpo"
        elif code in [1, 2, 3]:
            icon = "🌤️" if is_day else "☁️"
            desc = "Parcialmente Nublado"
        elif code in [45, 48]:
            icon = "🌫️"
            desc = "Nevoeiro"
        elif code in [51, 53, 55, 61, 63, 65]:
            icon = "🌧️"
            desc = "Chuva"
        elif code in [95, 96, 99]:
            icon = "⛈️"
            desc = "Tempestade"

        return jsonify({"temp": temp, "desc": desc, "icon": icon, "city": cidade})
    except Exception as erro:
        print(f"Erro clima: {erro}")
        return jsonify({"temp": "err", "desc": "Erro", "icon": "⚠️", "city": cidade})


@app.route("/api/sys-stats")
def sys_stats():
    try:
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent
        return jsonify({"cpu": cpu, "ram": ram})
    except Exception as erro:
        return jsonify({"cpu": 0, "ram": 0, "error": str(erro)})


def _montar_home(usuario_id):
    apps = listar_apps(usuario_id)
    visiveis = [app for app in apps if app["visivel"] and url_de_site(app["url_ou_comando"])]
    por_id = {app["id"]: app for app in visiveis}
    pastas_com_apps = []
    ids_em_pastas = set()

    for pasta in listar_pastas(usuario_id):
        itens = []
        for app_id in pasta["apps"]:
            app = por_id.get(app_id)
            if app is None:
                continue
            itens.append(
                {
                    "id": app["id"],
                    "nome": app["nome"],
                    "icone_url": app["icone_url"],
                    "url_ou_comando": app["url_ou_comando"],
                }
            )
            ids_em_pastas.add(app_id)
        if itens:
            pastas_com_apps.append({"nome": pasta["nome"], "apps": itens})

    soltos = [app for app in visiveis if app["id"] not in ids_em_pastas]
    return soltos, pastas_com_apps, visiveis


@app.route("/")
def index():
    usuario = usuario_da_sessao()
    prefs = configuracao_do_usuario(usuario["id"])
    tamanhos = {"pequeno": "icon-small", "normal": "icon-normal", "grande": "icon-large"}
    icon_class = tamanhos.get(prefs.get("icon_size"), "icon-large")
    apps_soltos, pastas, visiveis = _montar_home(usuario["id"])
    papel = os.path.basename(prefs.get("active_wallpaper") or "")
    if not papel or not os.path.isfile(os.path.join(WALLPAPER_DIR, papel)):
        papel = ""

    return render_template(
        "index.html",
        apps_soltos=apps_soltos,
        pastas=pastas,
        icon_class=icon_class,
        apps=visiveis,
        layout=prefs.get("layout") or "layout-googletv",
        wallpaper=papel,
        show_clock=prefs.get("show_clock", True),
        show_monitor=prefs.get("show_monitor", True),
        show_weather=prefs.get("show_weather", False),
        show_volume=prefs.get("show_volume", True),
        pode_desligar=bool(usuario["admin"] and cliente_na_rede_local()),
        local_url=f"http://{platform.node()}.local:5000",
    )


@app.route("/admin")
def admin():
    usuario = usuario_da_sessao()
    prefs = configuracao_do_usuario(usuario["id"])
    return render_template(
        "admin.html",
        apps=listar_apps(usuario["id"]),
        folders=listar_pastas(usuario["id"]),
        icon_size=prefs.get("icon_size", "grande"),
        modulos=modulos_instalados,
    )


@app.route("/admin/add", methods=["POST"])
def add_shortcut():
    usuario = usuario_da_sessao()
    url = url_de_site(request.form.get("url"))
    nome = (request.form.get("nome") or "").strip()
    app_id = request.form.get("app_id")
    if not nome or not url or len(nome) > 80:
        flash("Informe o nome e um endereço http ou https.", "danger")
        return redirect(url_for("admin"))

    categorias_raw = request.form.get("categoria", "Geral")
    lista_categorias = [c.strip()[:40] for c in categorias_raw.split(",") if c.strip()][:8]
    salvo = salvar_app(
        usuario["id"],
        int(app_id) if app_id else None,
        nome,
        url,
        icone_de_site(request.form.get("icone"), url),
        lista_categorias or ["Geral"],
        "visivel" in request.form,
    )
    if not salvo:
        flash("Não foi possível salvar o aplicativo.", "danger")
    elif app_id:
        flash("Aplicativo atualizado.", "success")
    else:
        flash("Aplicativo adicionado.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/visivel/<int:app_id>", methods=["POST"])
def alternar_visibilidade(app_id):
    estado = alternar_visivel(usuario_da_sessao()["id"], app_id)
    if estado is None:
        flash("Aplicativo não encontrado.", "danger")
    return redirect(url_for("admin"))


@app.route("/admin/folder/delete/<int:folder_id>", methods=["POST"])
def delete_folder(folder_id):
    if excluir_pasta(usuario_da_sessao()["id"], folder_id):
        flash("Pasta removida. Os aplicativos continuam na lista.", "warning")
    return redirect(url_for("admin"))


@app.route("/admin/reorder/<int:app_id>/<direction>", methods=["POST"])
def reorder_app(app_id, direction):
    reordenar_app(usuario_da_sessao()["id"], app_id, direction)
    return redirect(url_for("admin"))


@app.route("/admin/settings", methods=["POST"])
def save_settings():
    tamanho = request.form.get("icon_size", "grande")
    salvar_configuracao(usuario_da_sessao()["id"], {"icon_size": tamanho})
    flash("Tamanho dos ícones atualizado.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/folder/add", methods=["POST"])
def add_folder():
    if criar_pasta(usuario_da_sessao()["id"], request.form.get("nome_pasta")):
        flash("Pasta criada.", "success")
    else:
        flash("Informe um nome de pasta.", "danger")
    return redirect(url_for("admin"))


@app.route("/admin/folder/move_app", methods=["POST"])
def move_app_to_folder():
    try:
        app_id = int(request.form.get("app_id"))
    except (TypeError, ValueError):
        return redirect(url_for("admin"))
    mover_app_para_pasta(usuario_da_sessao()["id"], app_id, request.form.get("folder_id"))
    flash("Organização atualizada.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/delete/<int:app_id>", methods=["POST"])
def delete_shortcut(app_id):
    if excluir_app(usuario_da_sessao()["id"], app_id):
        flash("Aplicativo removido.", "success")
    else:
        flash("Aplicativo padrão não pode ser removido. Você pode ocultá-lo.", "warning")
    return redirect(url_for("admin"))


@app.route("/system/<action>", methods=["POST"])
def system_action(action):
    usuario = usuario_da_sessao()
    if not usuario or not usuario["admin"]:
        return "Somente o administrador da máquina pode fazer isso.", 403

    if action == "shutdown":
        comando = ["shutdown", "/s", "/t", "1"] if OS_ATUAL == "Windows" else ["systemctl", "poweroff"]
        subprocess.Popen(comando)
    elif action == "reboot":
        comando = ["shutdown", "/r", "/t", "1"] if OS_ATUAL == "Windows" else ["systemctl", "reboot"]
        subprocess.Popen(comando)
    elif action == "update":
        if OS_ATUAL != "Windows":
            subprocess.Popen(["x-terminal-emulator", "-e", "sudo apt update && sudo apt upgrade -y"])
            flash("Verificando atualizações no terminal...", "info")
    else:
        return "Ação desconhecida", 404

    return redirect(url_for("index"))


@app.context_processor
def inject_system_info():
    hostname = platform.node()
    return {
        "os_name": platform.system(),
        "os_release": platform.release(),
        "node_name": hostname,
        "local_url": f"http://{hostname}.local:5000",
        "csrf_token": garantir_csrf(),
        "usuario": usuario_da_sessao(),
    }


@app.context_processor
def inject_modules():
    return dict(modulos_sidebar=modulos_instalados)


@app.route("/favicon.gif")
def favicon_gif():
    return send_from_directory(
        os.path.join(app.root_path, "static"),
        "favicon.gif",
        mimetype="image/gif",
    )


@app.route("/api/volume", methods=["GET", "POST"])
def api_volume():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        try:
            set_volume(data.get("level", 50))
        except (TypeError, ValueError):
            return jsonify({"status": "error"}), 400
        return jsonify({"status": "success"})
    return jsonify({"level": get_volume()})


@app.errorhandler(413)
def arquivo_grande(_erro):
    return jsonify({"status": "error", "message": "Arquivo grande demais."}), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
