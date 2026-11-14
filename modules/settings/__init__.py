from flask import Blueprint

MODULE_NAME = "Aparência"
MODULE_ICON = "🖼️"

blueprint = Blueprint(
    'settings',
    __name__,
    template_folder='templates',
    url_prefix='/settings'
)

from . import routes
