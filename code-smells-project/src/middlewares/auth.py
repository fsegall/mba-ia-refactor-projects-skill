from functools import wraps

from flask import jsonify, request

from config.settings import ADMIN_API_KEY


def require_admin_key(view_func):
    """Protege rotas administrativas: exige o header X-Admin-Key correto.

    Antes da refatoração, /admin/* não checava identidade nenhuma — qualquer
    requisição HTTP conseguia resetar o banco ou executar SQL arbitrário.
    """

    @wraps(view_func)
    def wrapper(*args, **kwargs):
        chave = request.headers.get("X-Admin-Key")
        if chave != ADMIN_API_KEY:
            return jsonify({"erro": "Acesso administrativo negado"}), 403
        return view_func(*args, **kwargs)

    return wrapper
