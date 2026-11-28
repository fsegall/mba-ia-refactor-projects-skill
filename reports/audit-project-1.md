================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 5 | HIGH: 1 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] God Class / God File
File: models.py:1-315
Description: Um único arquivo concentra todo acesso a dado, SQL e formatação de resposta para 4 domínios (produtos, usuários, pedidos, itens de pedido).
Impact: Impossível testar qualquer domínio isoladamente; qualquer mudança de schema arrisca efeito colateral nos outros 3 domínios.
Recommendation: Separar em `models/produto_model.py`, `models/usuario_model.py`, `models/pedido_model.py` (playbook #3).

### [CRITICAL] SQL Injection / Query Construída por Concatenação
File: models.py:28, 47-50, 68, 92, 109-111, 122-129, 140, 148-151, 279-281, 289-297
Description: Toda função de acesso a dado monta a query concatenando string com input recebido diretamente, sem placeholder — incluindo `login_usuario` (109-111), que compara email/senha dentro da própria query concatenada.
Impact: Qualquer input do usuário pode alterar a query; em `login_usuario` isso abre caminho para bypass de autenticação via injeção.
Recommendation: Trocar toda concatenação por query parametrizada com `?` (playbook #2).

### [CRITICAL] Endpoint Destrutivo/Administrativo sem Autenticação
File: app.py:47-57 (`/admin/reset-db`), app.py:59-78 (`/admin/query`)
Description: `/admin/reset-db` apaga todas as tabelas sem checar quem chamou; `/admin/query` executa qualquer SQL enviado no corpo da requisição, também sem autenticação.
Impact: Qualquer requisição HTTP não autenticada pode ler ou destruir todo o banco de dados.
Recommendation: Middleware/decorator de autorização antes de qualquer rota `/admin/*` (playbook #4).

### [CRITICAL] Hardcoded Credentials
File: app.py:7
Description: `SECRET_KEY` fixa como literal `"minha-chave-super-secreta-123"` no código-fonte.
Impact: Qualquer leitor do repositório (incluindo histórico do git) tem a chave de sessão.
Recommendation: Ler de variável de ambiente, falhar ao iniciar se ausente (playbook #1).

### [CRITICAL] Exposição de Dado Sensível em Resposta
File: controllers.py:128-134 (`listar_usuarios`) + models.py:72-87 (`get_todos_usuarios`); controllers.py:264-292 (`health_check`, linha ~289)
Description: `GET /usuarios` devolve o campo `senha` em texto puro de todos os usuários via `get_todos_usuarios`. Separadamente, `GET /health` republica a própria `SECRET_KEY` da aplicação no corpo da resposta.
Impact: Duas rotas de leitura simples (sem nem precisar de qualquer ataque) expõem credenciais de usuário e da própria aplicação.
Recommendation: Serialização por allowlist de campos (nunca incluir `senha`/`secret_key`) — playbook #6.

### [HIGH] Lógica de Negócio Pesada em Controller
File: controllers.py:208-210
Description: `criar_pedido` simula envio de email/SMS/push via `print()` direto dentro do controller, sem nenhuma abstração de serviço de notificação.
Impact: Side-effect de negócio misturado ao fluxo HTTP — não é testável nem substituível (trocar o canal de notificação exige editar o controller).
Recommendation: Extrair para uma camada de serviço (ex: `services/notification_service.py`), seguindo o princípio de `architecture-guidelines.md` (camada Services).

### [MEDIUM] Query N+1
File: models.py:171-201 (`get_pedidos_usuario`), models.py:203-233 (`get_todos_pedidos`)
Description: Para cada pedido retornado, uma query busca seus itens; para cada item, outra query busca o nome do produto — 1 + N + M queries em vez de 1.
Impact: Número de queries cresce linearmente com o volume de pedidos/itens — degrada performance de forma que só aparece com dados reais em produção.
Recommendation: Substituir por 1 query com `LEFT JOIN` + agrupamento em memória (playbook #8).

### [MEDIUM] Duplicação de Lógica
File: models.py:9-21, 31-40, 302-313
Description: O bloco de construção do dict de produto (`id`, `nome`, `descricao`, `preco`, `estoque`, `categoria`, `ativo`, `criado_em`) é reescrito identicamente em 3 funções diferentes (`get_todos_produtos`, `get_produto_por_id`, `buscar_produtos`).
Impact: Uma mudança de schema (novo campo, campo removido) precisa ser replicada manualmente em 3 lugares — é questão de tempo até um ficar desatualizado.
Recommendation: Extrair uma função única `_serializar_produto(row)` reaproveitada pelas 3.

### [LOW] Magic Numbers
File: models.py:256-262 (`relatorio_vendas`)
Description: Faixas de desconto (10000, 5000, 1000) e percentuais (0.1, 0.05, 0.02) são literais soltos na lógica, sem nome.
Impact: A regra de negócio de desconto fica invisível — não aparece em nenhuma assinatura de função ou constante nomeada.
Recommendation: Extrair para constantes nomeadas (playbook #13).

### [LOW] Nomenclatura/Logging via print()
File: controllers.py (múltiplas linhas, ex: 8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219)
Description: Uso de `print()` espalhado como mecanismo de log/debug em vez de um logger com nível.
Impact: Sem timestamp estruturado, sem nível (info/warning/error), sem como desabilitar seletivamente em produção.
Recommendation: Substituir por `logging` padrão do Python, configurado no composition root.

================================
Total: 10 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
