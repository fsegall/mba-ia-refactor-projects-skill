# Playbook de Refatoração

Usado na **Fase 3**. Um padrão de transformação por anti-pattern do catálogo, com exemplo antes/depois. Os exemplos abaixo usam Python ou JS conforme o caso mais ilustrativo, mas o padrão vale para a stack real do projeto sendo refatorado — adapte a sintaxe, não o princípio.

## 1. Hardcoded Credentials → Variável de Ambiente

```python
# Antes
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"

# Depois
import os
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]  # falha explicitamente se não configurado
```
Adicionar `SECRET_KEY=` (sem valor) em `.env.example`. Nunca usar um default silencioso para segredo — se a env var não existir, a aplicação deve falhar ao iniciar, não continuar com um valor fraco.

## 2. SQL Injection → Query Parametrizada

```python
# Antes
cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))

# Depois
cursor.execute("SELECT * FROM produtos WHERE id = ?", (id,))
```
```javascript
// Antes
db.run("INSERT INTO users (name, email) VALUES ('" + name + "', '" + email + "')")

// Depois
db.run("INSERT INTO users (name, email) VALUES (?, ?)", [name, email])
```
O valor nunca entra na string da query — vai como argumento separado, e o driver faz o escape.

## 3. God Class → Separação em Camadas

```
# Antes
app.py           # rotas + SQL direto + regra de negócio, tudo junto

# Depois
src/
├── config/settings.py       # env vars centralizadas
├── models/produto_model.py  # acesso a dados de produto
├── models/usuario_model.py
├── controllers/produto_controller.py  # orquestra caso de uso
├── controllers/pedido_controller.py
├── routes/routes.py          # só mapeia path -> controller
├── middlewares/error_handler.py
└── app.py                    # composition root: monta tudo, não implementa nada
```
Extraia por domínio (produto, usuário, pedido), não por tipo de operação — cada domínio ganha seu model e seu controller.

## 4. Endpoint Administrativo sem Auth → Middleware de Autorização

```python
# Antes
@app.route("/admin/reset-db", methods=["POST"])
def reset_database():
    ...  # qualquer um pode chamar

# Depois
from middlewares.auth import require_role

@app.route("/admin/reset-db", methods=["POST"])
@require_role("admin")
def reset_database():
    ...
```
O decorator/middleware centraliza a checagem — nenhuma rota reimplementa "ver se é admin" na mão.

**Escopo da aplicação — não parar nos exemplos da recomendação**: quando o finding da Fase 2 for o anti-pattern 8 ("Autorização Ausente"), o campo `File` normalmente lista os arquivos de rota inteiros (ex: `todas as rotas em routes/user_routes.py, routes/task_routes.py, routes/report_routes.py`), e a `Recommendation` cita 1-2 exemplos ilustrativos (ex: "deletar categoria, ver relatório de outro usuário") só para dar o sabor do problema — não é a lista exaustiva do que corrigir. Aplicar o decorator apenas às rotas citadas como exemplo e deixar as demais rotas sensíveis dos mesmos arquivos sem checagem é tratar o finding como resolvido quando ele não está. Percorra cada rota de cada arquivo listado em `File` e classifique: puramente pública (login, registro) → sem checagem; ação sobre recurso de outro usuário ou dado agregado/gerencial → `require_role`; ação sobre o próprio recurso (ver/editar o próprio perfil, a própria task) → variante "dono do recurso OU role elevado" do decorator, não só `require_role`.

## 5. Criptografia Falsa → Hash Real com Salt

```python
# Antes
self.password = hashlib.md5(pwd.encode()).hexdigest()

# Depois
from werkzeug.security import generate_password_hash, check_password_hash
self.password = generate_password_hash(pwd)  # salt automático, algoritmo forte (pbkdf2/scrypt)
# e para checar:
check_password_hash(self.password, pwd_tentativa)
```
```javascript
// Antes
function badCrypto(pwd) { /* base64 repetido */ }

// Depois
const bcrypt = require('bcrypt');
const hash = await bcrypt.hash(pwd, 10);  // salt embutido no hash, fator de custo configurável
```

## 6. Dado Sensível na Resposta → Serialização por Allowlist

```python
# Antes
def to_dict(self):
    return {"id": self.id, "name": self.name, "password": self.password, ...}

# Depois
def to_dict(self):
    return {"id": self.id, "name": self.name, "email": self.email, "role": self.role}
    # password nunca entra aqui — nem o hash
```
Regra geral: serialização lista explicitamente os campos que **podem** sair, nunca todos exceto os que não podem — um campo novo e sensível adicionado depois não escapa por padrão.

## 7. Token Forjável → JWT Real

```python
# Antes
return {"token": "fake-jwt-token-" + str(user.id)}

# Depois
import jwt
token = jwt.encode({"user_id": user.id, "exp": ...}, app.config["SECRET_KEY"], algorithm="HS256")
return {"token": token}
# e toda rota protegida valida com jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
```
A assinatura garante que o token não pode ser forjado sem conhecer a `SECRET_KEY` do servidor.

## 8. N+1 → JOIN + Agrupamento em Memória

```python
# Antes: 1 query + N queries de item + M queries de produto
for pedido in pedidos:
    itens = query("SELECT * FROM itens_pedido WHERE pedido_id = ?", pedido.id)
    for item in itens:
        produto = query("SELECT nome FROM produtos WHERE id = ?", item.produto_id)

# Depois: 1 query com JOIN, agrupamento em Python (sem nova query)
rows = query("""
    SELECT p.id AS pedido_id, ip.produto_id, ip.quantidade, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = ip.produto_id
    WHERE p.usuario_id = ?
""", usuario_id)
pedidos = {}
for row in rows:
    pedidos.setdefault(row["pedido_id"], []).append(row)
```

## 9. Escrita Multi-Passo sem Transação → Transação Explícita

```javascript
// Antes: 3 INSERTs sequenciais independentes
db.run("INSERT INTO enrollments ...", cb1)
db.run("INSERT INTO payments ...", cb2)
db.run("INSERT INTO audit_logs ...", cb3)

// Depois: tudo ou nada
db.serialize(() => {
    db.run("BEGIN TRANSACTION");
    db.run("INSERT INTO enrollments ...");
    db.run("INSERT INTO payments ...");
    db.run("INSERT INTO audit_logs ...");
    db.run("COMMIT");
    // em caso de erro em qualquer passo: db.run("ROLLBACK")
});
```

## 10. Duplicação / Abstração Ignorada → Reaproveitar o que já existe

```python
# Antes: rota reimplementa a validação que já existe em utils/helpers.py
if len(data['title']) < 3: ...
if data['priority'] < 1 or data['priority'] > 5: ...

# Depois: usa o helper já escrito
from utils.helpers import process_task_data
result, error = process_task_data(data)
if error:
    return jsonify({"error": error}), 400
```
Antes de criar qualquer lógica nova durante a refatoração, procure se ela já existe em outro arquivo — a duplicação em legado quase sempre é "uma versão foi esquecida", não "faltava escrever".

## 11. Tratamento de Erro Genérico → Específico e Centralizado

```python
# Antes
try:
    ...
except:
    return jsonify({"error": "Erro interno"}), 500

# Depois
try:
    ...
except ValueError as e:
    return jsonify({"error": f"Dado inválido: {e}"}), 400
except KeyError as e:
    return jsonify({"error": f"Campo obrigatório ausente: {e}"}), 400
# erros não previstos sobem para o error handler central (middlewares/error_handler.py),
# que loga a stack trace real e só então devolve uma mensagem genérica ao cliente
```

## 12. API Depreciada → Equivalente Moderno

```python
# Antes (depreciado desde Python 3.12)
from datetime import datetime
timestamp = datetime.utcnow()

# Depois
from datetime import datetime, timezone
timestamp = datetime.now(timezone.utc)  # carrega timezone-info explicitamente
```

## 13. Magic Numbers → Constantes Nomeadas

```python
# Antes
if faturamento > 10000:
    desconto = faturamento * 0.1
elif faturamento > 5000:
    desconto = faturamento * 0.05

# Depois
FAIXA_DESCONTO_ALTA = 10000
FAIXA_DESCONTO_MEDIA = 5000
PERCENTUAL_DESCONTO_ALTO = 0.10
PERCENTUAL_DESCONTO_MEDIO = 0.05

if faturamento > FAIXA_DESCONTO_ALTA:
    desconto = faturamento * PERCENTUAL_DESCONTO_ALTO
elif faturamento > FAIXA_DESCONTO_MEDIA:
    desconto = faturamento * PERCENTUAL_DESCONTO_MEDIO
```

---

**Nota de uso na Fase 3**: aplique apenas os padrões cujo anti-pattern correspondente foi de fato encontrado no relatório da Fase 2 daquele projeto — não force uma transformação que não tem achado correspondente. Em projetos já parcialmente organizados (ex: que já têm `routes/`/`models/`), a Fase 3 pode ser um ajuste pontual (aplicar os padrões 1, 2, 5, 6, 7, 11, 12 dentro da estrutura já existente) em vez de uma reestruturação completa de diretórios — adapte o escopo da mudança ao que o projeto já tem.
