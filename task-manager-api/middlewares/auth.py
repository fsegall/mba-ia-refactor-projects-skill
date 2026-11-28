from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import g, jsonify, request

from config import SECRET_KEY

ALGORITHM = "HS256"


def gerar_token(user):
    payload = {
        "user_id": user.id,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def login_required(view_func):
    """Decodifica e valida o JWT real (antes: 'fake-jwt-token-' + id, forjável)."""

    @wraps(view_func)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else None
        if not token:
            return jsonify({"error": "Token ausente"}), 401
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token inválido"}), 401

        g.current_user_id = payload["user_id"]
        g.current_user_role = payload["role"]
        return view_func(*args, **kwargs)

    return wrapper


def require_role(*roles):
    """Exige um papel específico — antes, role existia no model mas nenhuma rota checava."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def checked_view(*args, **kwargs):
            if g.current_user_role not in roles:
                return jsonify({"error": "Permissão insuficiente"}), 403
            return view_func(*args, **kwargs)

        return checked_view

    return decorator
