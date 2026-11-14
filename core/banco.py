import json
import os
import sqlite3
import urllib.parse
from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

APPS_PADRAO = (
    {
        "key": "netflix",
        "nome": "Netflix",
        "url": "https://www.netflix.com",
        "nomes": ("netflix",),
    },
    {
        "key": "crunchyroll",
        "nome": "Crunchyroll",
        "url": "https://www.crunchyroll.com",
        "nomes": ("crunchyroll",),
    },
    {
        "key": "hbo-max",
        "nome": "HBO Max",
        "url": "https://play.hbomax.com",
        "nomes": ("hbo max", "hbomax", "hbo"),
    },
    {
        "key": "disney",
        "nome": "Disney+",
        "url": "https://www.disneyplus.com",
        "nomes": ("disney+", "disney plus"),
    },
    {
        "key": "prime",
        "nome": "Prime Video",
        "url": "https://www.primevideo.com",
        "nomes": ("prime video", "primevideo"),
    },
    {
        "key": "apple-tv",
        "nome": "Apple TV",
        "url": "https://tv.apple.com",
        "nomes": ("apple tv", "apple tv+"),
    },
    {
        "key": "mercado-play",
        "nome": "Mercado Play",
        "url": "https://play.mercadolivre.com.br",
        "nomes": ("mercado play",),
    },
    {
        "key": "pluto",
        "nome": "Pluto TV",
        "url": "https://pluto.tv",
        "nomes": ("pluto tv", "pluto"),
    },
    {
        "key": "youtube",
        "nome": "YouTube",
        "url": "https://www.youtube.com",
        "nomes": ("youtube", "you tube"),
    },
)

CONFIG_PADRAO = {
    "layout": "layout-googletv",
    "icon_size": "grande",
    "active_wallpaper": "",
    "show_clock": True,
    "show_monitor": True,
    "show_weather": False,
    "show_volume": True,
    "city": "Sao Paulo",
}


def caminho_banco():
    return os.environ.get("MIDIA_DB") or os.path.join(BASE_DIR, "data", "midia.db")


def caminho_config_legado():
    return os.environ.get("MIDIA_CONFIG") or os.path.join(BASE_DIR, "config.json")


def caminho_settings_legado():
    return os.environ.get("MIDIA_SETTINGS") or os.path.join(BASE_DIR, "data", "settings.json")


def conectar():
    pasta = os.path.dirname(caminho_banco())
    os.makedirs(pasta, exist_ok=True)
    conn = sqlite3.connect(caminho_banco(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def iniciar_banco():
    with conectar() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL COLLATE NOCASE UNIQUE,
                senha_hash TEXT NOT NULL,
                admin INTEGER NOT NULL DEFAULT 0,
                criado_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS configuracoes (
                usuario_id INTEGER PRIMARY KEY,
                layout TEXT NOT NULL DEFAULT 'layout-googletv',
                icon_size TEXT NOT NULL DEFAULT 'grande',
                active_wallpaper TEXT NOT NULL DEFAULT '',
                show_clock INTEGER NOT NULL DEFAULT 1,
                show_monitor INTEGER NOT NULL DEFAULT 1,
                show_weather INTEGER NOT NULL DEFAULT 0,
                show_volume INTEGER NOT NULL DEFAULT 1,
                city TEXT NOT NULL DEFAULT 'Sao Paulo',
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS apps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                builtin_key TEXT,
                nome TEXT NOT NULL,
                url TEXT NOT NULL,
                icone_url TEXT NOT NULL DEFAULT '',
                categorias TEXT NOT NULL DEFAULT '[]',
                visivel INTEGER NOT NULL DEFAULT 1,
                ordem INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
            );

            CREATE UNIQUE INDEX IF NOT EXISTS idx_app_builtin
            ON apps(usuario_id, builtin_key) WHERE builtin_key IS NOT NULL;

            CREATE TABLE IF NOT EXISTS pastas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                nome TEXT NOT NULL,
                ordem INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS pasta_apps (
                pasta_id INTEGER NOT NULL,
                app_id INTEGER NOT NULL,
                PRIMARY KEY (pasta_id, app_id),
                FOREIGN KEY (pasta_id) REFERENCES pastas(id) ON DELETE CASCADE,
                FOREIGN KEY (app_id) REFERENCES apps(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS meta (
                chave TEXT PRIMARY KEY,
                valor TEXT NOT NULL
            );
            """
        )
    banco = caminho_banco()
    if os.path.exists(banco):
        os.chmod(banco, 0o600)


def contar_usuarios():
    with conectar() as conn:
        return conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]


def _usuario_de(row):
    if row is None:
        return None
    return {
        "id": row["id"],
        "nome": row["nome"],
        "admin": bool(row["admin"]),
    }


def buscar_usuario(usuario_id):
    with conectar() as conn:
        row = conn.execute("SELECT id, nome, admin FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return _usuario_de(row)


def buscar_por_nome(nome):
    with conectar() as conn:
        return conn.execute("SELECT * FROM usuarios WHERE nome = ?", ((nome or "").strip(),)).fetchone()


def listar_usuarios():
    with conectar() as conn:
        rows = conn.execute(
            "SELECT id, nome, admin, senha_hash FROM usuarios ORDER BY nome COLLATE NOCASE, id ASC"
        ).fetchall()
    return [
        {
            "id": row["id"],
            "nome": row["nome"],
            "admin": bool(row["admin"]),
            "tem_senha": bool(row["senha_hash"]),
        }
        for row in rows
    ]


def contar_admins():
    with conectar() as conn:
        return conn.execute("SELECT COUNT(*) FROM usuarios WHERE admin = 1").fetchone()[0]


def nome_valido(nome):
    texto = (nome or "").strip()
    if len(texto) < 3 or len(texto) > 32:
        return None
    permitido = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
    if any(caractere not in permitido for caractere in texto):
        return None
    return texto


def preparar_senha(senha):
    texto = (senha or "").strip()
    if not texto:
        return "", None
    if len(texto) < 8 or len(texto) > 128:
        return None, "Se quiser senha, use de 8 a 128 caracteres. Para entrar só pelo perfil, deixe em branco."
    return generate_password_hash(texto), None


def autenticar(nome, senha):
    row = buscar_por_nome(nome or "")
    if row is None:
        return None
    if not row["senha_hash"]:
        return _usuario_de(row)
    if not check_password_hash(row["senha_hash"], senha or ""):
        return None
    return _usuario_de(row)


def _norm(nome):
    return " ".join((nome or "").casefold().split())


def _icone_padrao(url):
    dominio = urllib.parse.urlparse(url).netloc
    return f"https://www.google.com/s2/favicons?sz=128&domain={dominio}"


def _inserir_configuracao(conn, usuario_id, dados):
    valores = dict(CONFIG_PADRAO)
    valores.update(dados or {})
    conn.execute(
        """
        INSERT INTO configuracoes (
            usuario_id, layout, icon_size, active_wallpaper,
            show_clock, show_monitor, show_weather, show_volume, city
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            usuario_id,
            valores["layout"],
            valores["icon_size"] if valores["icon_size"] in ("pequeno", "normal", "grande") else "grande",
            valores["active_wallpaper"] or "",
            1 if valores["show_clock"] else 0,
            1 if valores["show_monitor"] else 0,
            1 if valores["show_weather"] else 0,
            1 if valores["show_volume"] else 0,
            valores["city"] or "Sao Paulo",
        ),
    )


def _proxima_ordem(conn, usuario_id):
    row = conn.execute("SELECT COALESCE(MAX(ordem), -1) FROM apps WHERE usuario_id = ?", (usuario_id,)).fetchone()
    return row[0] + 1


def garantir_builtins(conn, usuario_id):
    rows = conn.execute(
        "SELECT id, nome, builtin_key FROM apps WHERE usuario_id = ?",
        (usuario_id,),
    ).fetchall()
    por_nome = {}
    chaves = set()
    for row in rows:
        if row["builtin_key"]:
            chaves.add(row["builtin_key"])
            continue
        por_nome.setdefault(_norm(row["nome"]), row["id"])

    for item in APPS_PADRAO:
        if item["key"] in chaves:
            continue
        encontrado = None
        for alias in item["nomes"]:
            encontrado = por_nome.pop(_norm(alias), None)
            if encontrado:
                break
        if encontrado:
            conn.execute(
                "UPDATE apps SET builtin_key = ? WHERE id = ? AND usuario_id = ? AND builtin_key IS NULL",
                (item["key"], encontrado, usuario_id),
            )
            continue
        conn.execute(
            """
            INSERT INTO apps (usuario_id, builtin_key, nome, url, icone_url, categorias, visivel, ordem)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                usuario_id,
                item["key"],
                item["nome"],
                item["url"],
                _icone_padrao(item["url"]),
                json.dumps(["Streaming"]),
                _proxima_ordem(conn, usuario_id),
            ),
        )


def _url_http(valor):
    texto = (valor or "").strip()
    if not texto or len(texto) > 4000:
        return None
    partes = urllib.parse.urlparse(texto)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        return None
    return texto


def importar_config_legado(conn, usuario_id):
    config_path = caminho_config_legado()
    if not os.path.exists(config_path):
        return 0
    with open(config_path, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    prefs = {}
    settings_path = caminho_settings_legado()
    if os.path.exists(settings_path):
        try:
            with open(settings_path, "r", encoding="utf-8") as arquivo:
                carregado = json.load(arquivo)
            if isinstance(carregado, dict):
                prefs = carregado
        except (OSError, json.JSONDecodeError):
            prefs = {}

    ajustes = dados.get("settings") or {}
    campos = {
        "layout": ajustes.get("layout") or CONFIG_PADRAO["layout"],
        "icon_size": ajustes.get("icon_size") or CONFIG_PADRAO["icon_size"],
        "active_wallpaper": prefs.get("active_wallpaper") or "",
        "show_clock": prefs.get("show_clock", True),
        "show_monitor": prefs.get("show_monitor", True),
        "show_weather": prefs.get("show_weather", False),
        "show_volume": prefs.get("show_volume", True),
        "city": prefs.get("city") or "Sao Paulo",
    }
    conn.execute("DELETE FROM configuracoes WHERE usuario_id = ?", (usuario_id,))
    _inserir_configuracao(conn, usuario_id, campos)

    importados = 0
    ids_validos = set()
    for ordem, app in enumerate(dados.get("apps") or []):
        url = _url_http(app.get("url_ou_comando"))
        if not url:
            continue
        app_id = int(app["id"])
        categorias = app.get("categorias") or []
        if not isinstance(categorias, list):
            categorias = []
        conn.execute(
            """
            INSERT INTO apps (id, usuario_id, builtin_key, nome, url, icone_url, categorias, visivel, ordem)
            VALUES (?, ?, NULL, ?, ?, ?, ?, 1, ?)
            """,
            (
                app_id,
                usuario_id,
                (app.get("nome") or "Aplicativo")[:80],
                url,
                (app.get("icone_url") or "")[:1000],
                json.dumps([str(item)[:40] for item in categorias[:8]]),
                ordem,
            ),
        )
        ids_validos.add(app_id)
        importados += 1

    for ordem, pasta in enumerate(dados.get("folders") or []):
        nome = (pasta.get("nome") or "").strip()
        if not nome:
            continue
        pasta_id = int(pasta["id"])
        conn.execute(
            "INSERT INTO pastas (id, usuario_id, nome, ordem) VALUES (?, ?, ?, ?)",
            (pasta_id, usuario_id, nome[:60], ordem),
        )
        for app_id in pasta.get("apps") or []:
            if int(app_id) in ids_validos:
                conn.execute(
                    "INSERT OR IGNORE INTO pasta_apps (pasta_id, app_id) VALUES (?, ?)",
                    (pasta_id, int(app_id)),
                )

    for tabela in ("apps", "pastas"):
        maior = conn.execute(f"SELECT COALESCE(MAX(id), 0) FROM {tabela}").fetchone()[0]
        atual = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = ?", (tabela,)).fetchone()
        if atual is None:
            conn.execute("INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", (tabela, maior))
        elif atual["seq"] < maior:
            conn.execute("UPDATE sqlite_sequence SET seq = ? WHERE name = ?", (maior, tabela))
    conn.execute(
        "INSERT INTO meta (chave, valor) VALUES ('config_importada', '1') "
        "ON CONFLICT(chave) DO UPDATE SET valor = '1'"
    )
    return importados


def criar_usuario(nome, senha, admin=False, importar_legado=False):
    nome_limpo = nome_valido(nome)
    if not nome_limpo:
        return None, "Use um nome com 3 a 32 letras, números, ponto, _ ou -."
    senha_hash, erro = preparar_senha(senha)
    if erro:
        return None, erro

    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if importar_legado and conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] != 0:
            importar_legado = False
            admin = False
        try:
            cursor = conn.execute(
                "INSERT INTO usuarios (nome, senha_hash, admin, criado_em) VALUES (?, ?, ?, ?)",
                (
                    nome_limpo,
                    senha_hash,
                    1 if admin else 0,
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
        except sqlite3.IntegrityError:
            return None, "Esse nome já está em uso."
        usuario_id = cursor.lastrowid
        _inserir_configuracao(conn, usuario_id, CONFIG_PADRAO)
        if importar_legado:
            importar_config_legado(conn, usuario_id)
        garantir_builtins(conn, usuario_id)
        conn.commit()
    return usuario_id, None


def salvar_perfil(usuario_id, nome, senha_hash=None, admin=None):
    nome_limpo = nome_valido(nome)
    if not nome_limpo:
        return "Use um nome com 3 a 32 letras, números, ponto, _ ou -."

    campos = ["nome = ?"]
    valores = [nome_limpo]
    if senha_hash is not None:
        campos.append("senha_hash = ?")
        valores.append(senha_hash)
    if admin is not None:
        campos.append("admin = ?")
        valores.append(1 if admin else 0)
    valores.append(usuario_id)

    with conectar() as conn:
        existe = conn.execute("SELECT id FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        if existe is None:
            return "Perfil não encontrado."
        try:
            conn.execute(
                f"UPDATE usuarios SET {', '.join(campos)} WHERE id = ?",
                valores,
            )
        except sqlite3.IntegrityError:
            return "Esse nome já está em uso."
        conn.commit()
    return None


def excluir_usuario(usuario_id):
    with conectar() as conn:
        conn.execute("BEGIN IMMEDIATE")
        existe = conn.execute("SELECT id FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        if existe is None:
            return False
        conn.execute(
            """
            DELETE FROM pasta_apps
            WHERE pasta_id IN (SELECT id FROM pastas WHERE usuario_id = ?)
               OR app_id IN (SELECT id FROM apps WHERE usuario_id = ?)
            """,
            (usuario_id, usuario_id),
        )
        conn.execute("DELETE FROM pastas WHERE usuario_id = ?", (usuario_id,))
        conn.execute("DELETE FROM apps WHERE usuario_id = ?", (usuario_id,))
        conn.execute("DELETE FROM configuracoes WHERE usuario_id = ?", (usuario_id,))
        conn.execute("DELETE FROM usuarios WHERE id = ?", (usuario_id,))
        conn.commit()
    return True


def configuracao_do_usuario(usuario_id):
    with conectar() as conn:
        row = conn.execute("SELECT * FROM configuracoes WHERE usuario_id = ?", (usuario_id,)).fetchone()
    if row is None:
        return dict(CONFIG_PADRAO)
    return {
        "layout": row["layout"],
        "icon_size": row["icon_size"],
        "active_wallpaper": row["active_wallpaper"],
        "show_clock": bool(row["show_clock"]),
        "show_monitor": bool(row["show_monitor"]),
        "show_weather": bool(row["show_weather"]),
        "show_volume": bool(row["show_volume"]),
        "city": row["city"] or "Sao Paulo",
    }


def salvar_configuracao(usuario_id, dados):
    atual = configuracao_do_usuario(usuario_id)
    for chave in CONFIG_PADRAO:
        if chave in dados:
            atual[chave] = dados[chave]
    if atual["icon_size"] not in ("pequeno", "normal", "grande"):
        atual["icon_size"] = "grande"
    with conectar() as conn:
        conn.execute("DELETE FROM configuracoes WHERE usuario_id = ?", (usuario_id,))
        _inserir_configuracao(conn, usuario_id, atual)
        conn.commit()


def _app_de(row):
    try:
        categorias = json.loads(row["categorias"] or "[]")
    except json.JSONDecodeError:
        categorias = []
    if not isinstance(categorias, list):
        categorias = []
    return {
        "id": row["id"],
        "nome": row["nome"],
        "url_ou_comando": row["url"],
        "icone_url": row["icone_url"],
        "categorias": categorias,
        "visivel": bool(row["visivel"]),
        "builtin_key": row["builtin_key"],
    }


def listar_apps(usuario_id, somente_visiveis=False):
    sql = "SELECT * FROM apps WHERE usuario_id = ?"
    if somente_visiveis:
        sql += " AND visivel = 1"
    sql += " ORDER BY ordem ASC, id ASC"
    with conectar() as conn:
        rows = conn.execute(sql, (usuario_id,)).fetchall()
    return [_app_de(row) for row in rows]


def listar_pastas(usuario_id):
    with conectar() as conn:
        pastas = conn.execute(
            "SELECT id, nome FROM pastas WHERE usuario_id = ? ORDER BY ordem ASC, id ASC",
            (usuario_id,),
        ).fetchall()
        resultado = []
        for pasta in pastas:
            ids = [
                row["app_id"]
                for row in conn.execute(
                    """
                    SELECT pasta_apps.app_id
                    FROM pasta_apps
                    JOIN apps ON apps.id = pasta_apps.app_id
                    WHERE pasta_apps.pasta_id = ? AND apps.usuario_id = ?
                    ORDER BY apps.ordem ASC, apps.id ASC
                    """,
                    (pasta["id"], usuario_id),
                )
            ]
            resultado.append({"id": pasta["id"], "nome": pasta["nome"], "apps": ids})
    return resultado


def salvar_app(usuario_id, app_id, nome, url, icone_url, categorias, visivel):
    nome = (nome or "").strip()[:80]
    if not nome or not url:
        return False
    categorias_json = json.dumps(categorias or ["Geral"])
    with conectar() as conn:
        if app_id:
            row = conn.execute(
                "SELECT id FROM apps WHERE id = ? AND usuario_id = ?",
                (app_id, usuario_id),
            ).fetchone()
            if row is None:
                return False
            conn.execute(
                """
                UPDATE apps
                SET nome = ?, url = ?, icone_url = ?, categorias = ?, visivel = ?
                WHERE id = ? AND usuario_id = ?
                """,
                (nome, url, icone_url, categorias_json, 1 if visivel else 0, app_id, usuario_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO apps (usuario_id, builtin_key, nome, url, icone_url, categorias, visivel, ordem)
                VALUES (?, NULL, ?, ?, ?, ?, ?, ?)
                """,
                (
                    usuario_id,
                    nome,
                    url,
                    icone_url,
                    categorias_json,
                    1 if visivel else 0,
                    _proxima_ordem(conn, usuario_id),
                ),
            )
        conn.commit()
    return True


def excluir_app(usuario_id, app_id):
    with conectar() as conn:
        cursor = conn.execute(
            "DELETE FROM apps WHERE id = ? AND usuario_id = ? AND builtin_key IS NULL",
            (app_id, usuario_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def alternar_visivel(usuario_id, app_id):
    with conectar() as conn:
        row = conn.execute(
            "SELECT visivel FROM apps WHERE id = ? AND usuario_id = ?",
            (app_id, usuario_id),
        ).fetchone()
        if row is None:
            return None
        novo = 0 if row["visivel"] else 1
        conn.execute(
            "UPDATE apps SET visivel = ? WHERE id = ? AND usuario_id = ?",
            (novo, app_id, usuario_id),
        )
        conn.commit()
    return bool(novo)


def reordenar_app(usuario_id, app_id, direcao):
    if direcao not in ("up", "down"):
        return False
    with conectar() as conn:
        rows = conn.execute(
            "SELECT id, ordem FROM apps WHERE usuario_id = ? ORDER BY ordem ASC, id ASC",
            (usuario_id,),
        ).fetchall()
        ids = [row["id"] for row in rows]
        if app_id not in ids:
            return False
        indice = ids.index(app_id)
        if direcao == "up" and indice == 0:
            return True
        if direcao == "down" and indice == len(ids) - 1:
            return True
        vizinho = indice - 1 if direcao == "up" else indice + 1
        ordem_atual = rows[indice]["ordem"]
        ordem_vizinha = rows[vizinho]["ordem"]
        if ordem_atual == ordem_vizinha:
            ordem_vizinha = ordem_atual + (1 if direcao == "down" else -1)
        conn.execute("UPDATE apps SET ordem = ? WHERE id = ?", (ordem_vizinha, rows[indice]["id"]))
        conn.execute("UPDATE apps SET ordem = ? WHERE id = ?", (ordem_atual, rows[vizinho]["id"]))
        conn.commit()
    return True


def criar_pasta(usuario_id, nome):
    nome = (nome or "").strip()
    if not nome or len(nome) > 60:
        return False
    with conectar() as conn:
        ordem = conn.execute(
            "SELECT COALESCE(MAX(ordem), -1) FROM pastas WHERE usuario_id = ?",
            (usuario_id,),
        ).fetchone()[0] + 1
        conn.execute(
            "INSERT INTO pastas (usuario_id, nome, ordem) VALUES (?, ?, ?)",
            (usuario_id, nome, ordem),
        )
        conn.commit()
    return True


def excluir_pasta(usuario_id, pasta_id):
    with conectar() as conn:
        cursor = conn.execute(
            "DELETE FROM pastas WHERE id = ? AND usuario_id = ?",
            (pasta_id, usuario_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def mover_app_para_pasta(usuario_id, app_id, pasta_id):
    with conectar() as conn:
        app = conn.execute(
            "SELECT id FROM apps WHERE id = ? AND usuario_id = ?",
            (app_id, usuario_id),
        ).fetchone()
        if app is None:
            return False
        conn.execute(
            """
            DELETE FROM pasta_apps
            WHERE app_id = ? AND pasta_id IN (SELECT id FROM pastas WHERE usuario_id = ?)
            """,
            (app_id, usuario_id),
        )
        if pasta_id and pasta_id != "none":
            pasta = conn.execute(
                "SELECT id FROM pastas WHERE id = ? AND usuario_id = ?",
                (int(pasta_id), usuario_id),
            ).fetchone()
            if pasta is not None:
                conn.execute(
                    "INSERT OR IGNORE INTO pasta_apps (pasta_id, app_id) VALUES (?, ?)",
                    (pasta["id"], app_id),
                )
        conn.commit()
    return True
