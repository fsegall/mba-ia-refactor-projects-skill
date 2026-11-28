import os
from dotenv import load_dotenv

load_dotenv()


def _require_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Variável de ambiente obrigatória ausente: {name}")
    return value


SECRET_KEY = _require_env("SECRET_KEY")
SMTP_USER = _require_env("SMTP_USER")
SMTP_PASSWORD = _require_env("SMTP_PASSWORD")
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
