================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy)
Files:   15 analyzed | ~900 lines de código Python

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] Hardcoded Credentials
File: app.py:13
Description: `SECRET_KEY` fixa como literal `'super-secret-key-123'`.
Impact: Qualquer leitor do repositório tem a chave de sessão/assinatura.
Recommendation: Variável de ambiente, falhar ao iniciar se ausente (playbook #1).

### [CRITICAL] Hash de Senha com MD5 sem Salt
File: models/user.py:27-32 (`set_password`, `check_password`)
Description: Senha é hasheada com `hashlib.md5`, sem salt.
Impact: MD5 é quebrado para senhas — vulnerável a rainbow table e força bruta com hardware comum.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (playbook #5).

### [CRITICAL] Senha (hash) Exposta em Toda Resposta da API
File: models/user.py:16-25 (`to_dict`)
Description: `to_dict` inclui o campo `password` — todo endpoint que serializa um usuário (listagem, criação, login) devolve o hash no JSON.
Impact: Hash de senha nunca deveria sair do backend; ele poder ser capturado em qualquer resposta facilita ataque offline de força bruta contra ele.
Recommendation: Serialização por allowlist sem o campo `password` (playbook #6).

### [CRITICAL] Token de Autenticação Falso e Forjável
File: routes/user_routes.py:210 (`'token': 'fake-jwt-token-' + str(user.id)`)
Description: O "token" devolvido no login é uma string previsível, sem assinatura.
Impact: Qualquer cliente pode montar `fake-jwt-token-1` e se passar pelo usuário 1 — não há verificação real de identidade pós-login.
Recommendation: JWT real assinado com a `SECRET_KEY` (playbook #7).

### [CRITICAL] Credencial SMTP Hardcoded
File: services/notification_service.py:9-10
Description: Usuário e senha de email fixos no código-fonte (`email_password = 'senha123'`).
Impact: Mesma classe de exposição dos outros 2 projetos — qualquer leitor do repositório tem acesso à conta de email usada para notificações.
Recommendation: Variável de ambiente (playbook #1).

### [HIGH] Autorização Ausente (Role Existe mas Nunca é Checado)
File: todas as rotas em routes/task_routes.py, routes/user_routes.py, routes/report_routes.py
Description: O schema tem `role` (`user`/`admin`/`manager`) e `User.is_admin()`, mas nenhuma rota lê esse campo antes de permitir a ação.
Impact: A intenção de controle de acesso existe no modelo de dados mas não existe na prática — qualquer requisição consegue qualquer operação.
Recommendation: Middleware de autorização checando papel antes de ações sensíveis (ex: deletar categoria, ver relatório de outro usuário) — playbook #4.

### [HIGH] Lógica Duplicada e Abstração Existente Ignorada (cálculo de atraso)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/user_routes.py:171-180, vs. models/task.py:50-60 (`Task.is_overdue()`, nunca chamado)
Description: O cálculo de "task atrasada" é reescrito manualmente em 3 lugares diferentes nas rotas, enquanto o método correto já existe no model e nunca é usado.
Impact: Qualquer mudança na regra de "atrasado" precisa ser replicada em 3 lugares — é questão de tempo até um ficar inconsistente com os outros.
Recommendation: Rotas chamam `task.is_overdue()` em vez de reimplementar (playbook #10).

### [HIGH] Uso de API Depreciada
File: models/task.py:15-16, models/category.py:11, models/user.py:14, routes/task_routes.py, routes/user_routes.py, routes/report_routes.py, seed.py (todas as ocorrências de `datetime.utcnow()`)
Description: `datetime.utcnow()` está depreciado desde Python 3.12 em favor de `datetime.now(timezone.utc)` — o primeiro não carrega timezone-info.
Impact: API marcada para remoção futura; o datetime "naive" resultante já é fonte conhecida de bugs de comparação entre datas com e sem timezone.
Recommendation: Substituir por `datetime.now(timezone.utc)` em todos os pontos (playbook #12).

### [MEDIUM] Query N+1
File: routes/report_routes.py:53-68 (`summary_report` — 1 query por usuário), routes/task_routes.py:41-57 (`get_tasks` — 1 query de User + 1 de Category por task)
Description: Loop sobre resultado de uma query disparando outra query por iteração, em vez de agregação/join única.
Impact: Número de queries cresce linearmente com volume de usuários/tasks.
Recommendation: Agregação via SQL (`GROUP BY`) ou `JOIN` + eager loading do SQLAlchemy (`joinedload`) — variação do playbook #8.

### [MEDIUM] Validação Duplicada (Helper Pronto Ignorado)
File: routes/task_routes.py:92-114 (`create_task`), vs. utils/helpers.py:57-108 (`process_task_data`)
Description: A validação de título/status/prioridade/data é reescrita manualmente na rota, idêntica à que já existe pronta em `process_task_data`.
Impact: Duas implementações da mesma regra podem divergir silenciosamente com o tempo.
Recommendation: Rota usa `process_task_data` em vez de reimplementar (playbook #10).

### [LOW] `except:` Genérico
File: routes/task_routes.py:62, routes/task_routes.py:236, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221
Description: Captura qualquer exceção sem distinguir tipo, incluindo bugs de programação.
Impact: Mascara erros reais como se fossem falhas esperadas, dificultando diagnóstico.
Recommendation: Capturar exceções específicas; deixar o inesperado subir para um error handler central (playbook #11).

### [LOW] Constantes Definidas mas Nunca Importadas
File: utils/helpers.py:110-116 (`VALID_STATUSES`, `VALID_ROLES`, `MIN_TITLE_LENGTH`, etc.)
Description: As constantes corretas já existem no lugar certo, mas cada rota redeclara os mesmos valores literais (`'pending'`, `200`, `3`) na própria lógica.
Impact: Duplicação que só existe porque o que já foi extraído não é reaproveitado.
Recommendation: Importar e usar as constantes existentes em vez de repetir os literais (playbook #13).

================================
Total: 12 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
