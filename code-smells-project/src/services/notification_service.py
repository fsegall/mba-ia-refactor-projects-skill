import logging

logger = logging.getLogger("notifications")


class NotificationService:
    """Simulação de envio de notificações (sem integração real de email/SMS/push).

    Extraído do controller para isolar o side-effect: trocar por um provedor
    real no futuro não deve exigir tocar em pedido_controller.py.
    """

    def notificar_pedido_criado(self, usuario_id, pedido_id):
        logger.info("Pedido %s criado para usuário %s — email/SMS/push enviados", pedido_id, usuario_id)

    def notificar_status_pedido(self, pedido_id, novo_status):
        if novo_status == "aprovado":
            logger.info("Pedido %s aprovado — preparar envio", pedido_id)
        elif novo_status == "cancelado":
            logger.info("Pedido %s cancelado — devolver estoque", pedido_id)
