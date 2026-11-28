import logging

from flask import jsonify

logger = logging.getLogger("errors")


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"erro": "Recurso não encontrado"}), 404

    @app.errorhandler(Exception)
    def unhandled_exception(e):
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno"}), 500
