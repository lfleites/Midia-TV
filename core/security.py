import ipaddress
import secrets

from flask import jsonify, request, session


def cliente_na_rede_local():
    """True para localhost e para redes privadas. Ignora X-Forwarded-For de propósito."""
    ip = request.remote_addr or ""
    try:
        endereco = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return endereco.is_private or endereco.is_loopback or endereco.is_link_local


def garantir_csrf():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def csrf_ok():
    enviado = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    if not enviado:
        corpo = request.get_json(silent=True)
        if isinstance(corpo, dict):
            enviado = corpo.get("csrf_token")
    token = session.get("csrf_token")
    return bool(enviado and token and secrets.compare_digest(str(enviado), str(token)))


def recusar(caminho, mensagem):
    if (
        caminho.startswith("/api/")
        or caminho.startswith("/settings/api")
        or caminho.startswith("/monitor/api")
    ):
        return jsonify({"status": "error", "message": mensagem}), 403
    return mensagem, 403
