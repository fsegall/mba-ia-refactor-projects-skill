from database import get_db
from models.produto_model import decrementar_estoque

STATUS_VALIDOS = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]

FAIXA_DESCONTO_ALTA = 10000
FAIXA_DESCONTO_MEDIA = 5000
FAIXA_DESCONTO_BAIXA = 1000
PERCENTUAL_DESCONTO_ALTO = 0.10
PERCENTUAL_DESCONTO_MEDIO = 0.05
PERCENTUAL_DESCONTO_BAIXO = 0.02


def _agrupar_pedidos_com_itens(rows):
    pedidos = {}
    for row in rows:
        pid = row["pedido_id"]
        if pid not in pedidos:
            pedidos[pid] = {
                "id": pid,
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["produto_id"] is not None:
            pedidos[pid]["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


_PEDIDOS_COM_ITENS_QUERY = """
    SELECT
        p.id AS pedido_id, p.usuario_id, p.status, p.total, p.criado_em,
        ip.produto_id, ip.quantidade, ip.preco_unitario,
        pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = ip.produto_id
"""


def get_pedidos_usuario(usuario_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        _PEDIDOS_COM_ITENS_QUERY + " WHERE p.usuario_id = ? ORDER BY p.id",
        (usuario_id,),
    )
    return _agrupar_pedidos_com_itens(cursor.fetchall())


def get_todos_pedidos():
    db = get_db()
    cursor = db.cursor()
    cursor.execute(_PEDIDOS_COM_ITENS_QUERY + " ORDER BY p.id")
    return _agrupar_pedidos_com_itens(cursor.fetchall())


def criar_pedido(usuario_id, itens):
    db = get_db()
    cursor = db.cursor()

    produtos_por_id = {}
    total = 0
    for item in itens:
        cursor.execute("SELECT * FROM produtos WHERE id = ?", (item["produto_id"],))
        produto = cursor.fetchone()
        if produto is None:
            return {"erro": f"Produto {item['produto_id']} não encontrado"}
        if produto["estoque"] < item["quantidade"]:
            return {"erro": f"Estoque insuficiente para {produto['nome']}"}
        produtos_por_id[item["produto_id"]] = produto
        total += produto["preco"] * item["quantidade"]

    try:
        cursor.execute("BEGIN")
        cursor.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cursor.lastrowid

        for item in itens:
            produto = produtos_por_id[item["produto_id"]]
            cursor.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
            )
            decrementar_estoque(item["produto_id"], item["quantidade"], cursor=cursor)

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"pedido_id": pedido_id, "total": total}


def atualizar_status_pedido(pedido_id, novo_status):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    db.commit()
    return True


def relatorio_vendas():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM pedidos")
    total_pedidos = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(total) FROM pedidos")
    faturamento = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM pedidos WHERE status = 'pendente'")
    pendentes = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM pedidos WHERE status = 'aprovado'")
    aprovados = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM pedidos WHERE status = 'cancelado'")
    cancelados = cursor.fetchone()[0]

    if faturamento > FAIXA_DESCONTO_ALTA:
        desconto = faturamento * PERCENTUAL_DESCONTO_ALTO
    elif faturamento > FAIXA_DESCONTO_MEDIA:
        desconto = faturamento * PERCENTUAL_DESCONTO_MEDIO
    elif faturamento > FAIXA_DESCONTO_BAIXA:
        desconto = faturamento * PERCENTUAL_DESCONTO_BAIXO
    else:
        desconto = 0

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": pendentes,
        "pedidos_aprovados": aprovados,
        "pedidos_cancelados": cancelados,
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
