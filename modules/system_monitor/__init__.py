from flask import Blueprint
# modules/system_monitor/__init__.py
MODULE_NAME = "Status do Sistema"
MODULE_ICON = "📊"
MAIN_ROUTE = "/monitor/admin/status"
# Criamos o blueprint que o app.py vai ler
blueprint = Blueprint('system_monitor', __name__, template_folder='templates', url_prefix='/monitor')
from . import routes
