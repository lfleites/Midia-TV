import os
from flask import render_template, jsonify, request, session
from werkzeug.utils import secure_filename
from core.banco import configuracao_do_usuario, salvar_configuracao
from . import blueprint

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'wallpapers')
EXTENSOES_IMAGEM = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}

def _nome_imagem(nome):
    nome = secure_filename(os.path.basename(nome or ''))
    extensao = os.path.splitext(nome)[1].lower()
    if not nome or extensao not in EXTENSOES_IMAGEM:
        return None
    return nome

def _destino_seguro(nome):
    destino = os.path.realpath(os.path.join(UPLOAD_FOLDER, nome))
    raiz = os.path.realpath(UPLOAD_FOLDER)
    if destino != os.path.join(raiz, nome):
        return None
    return destino

def _ler_prefs():
    return configuracao_do_usuario(session.get("user_id"))

def _gravar_prefs(dados):
    salvar_configuracao(session.get("user_id"), dados)

@blueprint.route('/')
def index():
    wallpapers = []
    if os.path.exists(UPLOAD_FOLDER):
        wallpapers = [
            f for f in os.listdir(UPLOAD_FOLDER)
            if os.path.splitext(f)[1].lower() in EXTENSOES_IMAGEM
        ]
    return render_template('settings.html', wallpapers=wallpapers)

@blueprint.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"status": "error"}), 400
    file = request.files['file']
    nome = _nome_imagem(file.filename)
    destino = _destino_seguro(nome) if nome else None
    if not destino:
        return jsonify({"status": "error", "message": "Envie uma imagem png, jpg, jpeg, gif ou webp."}), 400

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    file.save(destino)
    return jsonify({"status": "success", "filename": nome})

@blueprint.route('/api/set-active', methods=['POST'])
def set_active():
    data = request.get_json(silent=True) or {}
    nome = _nome_imagem(data.get('filename'))
    destino = _destino_seguro(nome) if nome else None
    if not destino or not os.path.isfile(destino):
        return jsonify({"status": "error", "message": "Imagem não encontrada."}), 400

    prefs = _ler_prefs()
    prefs['active_wallpaper'] = nome
    _gravar_prefs(prefs)
    return jsonify({"status": "success"})

@blueprint.route('/api/save-widgets', methods=['POST'])
def save_widgets():
    data = request.get_json(silent=True) or {}
    try:
        current_prefs = _ler_prefs()
        current_prefs['show_clock'] = data.get('clock', True)
        current_prefs['show_monitor'] = data.get('monitor', True)
        current_prefs['show_weather'] = data.get('weather', False)
        current_prefs['show_volume'] = data.get('volume', True)

        _gravar_prefs(current_prefs)

        return jsonify({"status": "success", "message": "Configurações salvas!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@blueprint.route('/api/set-city', methods=['POST'])
def set_city():
    data = request.get_json(silent=True) or {}
    try:
        current_prefs = _ler_prefs()
        current_prefs['city'] = data.get('city', 'Sao Paulo')

        _gravar_prefs(current_prefs)

        return jsonify({"status": "success", "message": f"Cidade alterada para {current_prefs['city']}!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
