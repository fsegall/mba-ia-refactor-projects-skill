# Skill de Auditoria e Refatoração Arquitetural

Este repositório documenta a construção da skill `refactor-arch`: uma skill de Claude Code que analisa, audita e refatora qualquer codebase para o padrão MVC, de forma agnóstica de tecnologia. O enunciado original do desafio está em `INSTRUCTIONS.md`.

## A) Análise Manual

Análise feita antes de escrever a skill, pra entender de fato os problemas que ela precisaria detectar. Severidades seguem a escala do enunciado (CRITICAL / HIGH / MEDIUM / LOW).

### Projeto 1 — `code-smells-project` (Python/Flask, API de E-commerce)

| Severidade | Problema | Local | Por que importa |
|---|---|---|---|
| CRITICAL | SQL Injection generalizado | `models.py` (todas as funções, ex: linhas 28, 47-50, 92, 109-111, 140, 148-151) | Toda query é concatenação de string com input do usuário — qualquer campo (nome, busca, id) permite injetar SQL arbitrário, incluindo no `login_usuario` (bypass de autenticação). |
| CRITICAL | Endpoint de SQL arbitrário sem autenticação | `app.py:59-78` (`/admin/query`) | Aceita qualquer SQL no corpo da requisição e executa direto no banco, sem checar quem está chamando. Equivale a acesso total de leitura/escrita ao banco pra qualquer requisição HTTP. |
| CRITICAL | Credencial hardcoded + exposta via API | `app.py:7` (`SECRET_KEY`) e `controllers.py:289` (`health_check` devolve a mesma secret no JSON) | Chave de sessão fixa no código-fonte, e pior: o próprio endpoint de health check a republica na resposta, tornando-a pública pra quem chamar `/health`. |
| HIGH | Senhas em texto puro | `database.py:31` (coluna `senha`), `models.py:105-120` (`login_usuario` compara texto puro) | Nenhum hash — se o banco for comprometido, todas as senhas são lidas diretamente. |
| MEDIUM | Queries N+1 aninhadas | `models.py:171-201` (`get_pedidos_usuario`) | 1 query de pedidos + 1 query de itens por pedido + 1 query de produto por item — cresce linearmente com o volume de dados em vez de usar `JOIN`. |
| MEDIUM | Lógica de notificação fake dentro do controller | `controllers.py:208-210` (`criar_pedido` usa `print()` simulando envio de email/SMS/push) | Side-effect de negócio (notificação) vive dentro do controller, sem abstração nenhuma — não dá pra testar nem trocar o canal sem tocar na rota. |
| LOW | Magic numbers no cálculo de desconto | `models.py:256-262` (`relatorio_vendas`) | Faixas de desconto (10000, 5000, 1000, 0.1, 0.05, 0.02) soltas no código, sem nome — regra de negócio invisível, difícil de auditar ou mudar. |
| LOW | `print()` como logging | Espalhado em `controllers.py` (ex: linhas 8, 11, 57, 61) | Debug/auditoria via `print` em vez de um logger — sem nível, sem timestamp, sem como desligar em produção. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, "Frankenstein LMS")

| Severidade | Problema | Local | Por que importa |
|---|---|---|---|
| CRITICAL | Credenciais de produção hardcoded, incluindo chave de gateway de pagamento | `utils.js:2-4` (`dbPass`, `paymentGatewayKey: "pk_live_..."`) | Uma chave `pk_live_` é uma credencial real de um provedor de pagamento — commitada em texto puro no repositório. |
| CRITICAL | "Criptografia" de senha que não criptografa nada | `utils.js:17-23` (`badCrypto`) | Repete um `base64` 10.000 vezes e corta os 10 primeiros caracteres — não é um hash, é determinístico e trivialmente reversível/colidível. Passwords ficam efetivamente sem proteção real. |
| CRITICAL | Número de cartão logado em texto puro | `AppManager.js:45` (`console.log` com `cc` completo) | Dado de cartão de crédito indo pro log da aplicação — violação direta de qualquer política mínima de PCI. |
| CRITICAL | Endpoints `/api/admin/*` sem autenticação | `AppManager.js:131-137` (`DELETE /api/users/:id`), `AppManager.js:80-129` (`GET /api/admin/financial-report`) | Delete sem checar identidade e a própria resposta admite que deixa matrículas/pagamentos órfãos; o relatório financeiro expõe receita e dados de alunos publicamente, sem nenhuma autenticação. |
| HIGH | God Class | `AppManager.js` (arquivo inteiro, 142 linhas) | Uma única classe inicializa o banco, cria o schema, faz seed de dados e implementa as 3 rotas (checkout, relatório financeiro, delete de usuário) — sem Model, sem Controller, sem separação nenhuma. |
| HIGH | Estado global mutável | `utils.js:9-10` (`globalCache`, `totalRevenue`) | Variáveis de módulo mutáveis compartilhadas por todas as requisições; `totalRevenue` inclusive nunca é atualizado em lugar nenhum — código morto that parece estado real. |
| MEDIUM | N+1 / pirâmide de callbacks no relatório financeiro | `AppManager.js:80-129` (`/api/admin/financial-report`) | 3 níveis de callback aninhado (cursos → matrículas → usuário+pagamento) — mesmo padrão N+1 do projeto 1, com a complexidade extra de controle de fluxo assíncrono aninhado. |
| MEDIUM | Ausência de transação no fluxo de checkout | `AppManager.js:50-61` | `INSERT` de matrícula, pagamento e log de auditoria são 3 operações sequenciais sem transação — uma falha no meio deixa dados inconsistentes (matrícula sem pagamento, por exemplo). |
| LOW | Nomes de variável criptografados | `AppManager.js:29-33` (`u`, `e`, `p`, `cid`, `cc`) | `u`/`e`/`p` em vez de `usuario`/`email`/`senha` — dificulta entender o fluxo de checkout sem reler a rota inteira. |
| LOW | `console.log` como logging | Espalhado em `AppManager.js` e `utils.js` | Mesmo problema do projeto 1: sem nível, sem estrutura, sem como desabilitar em produção. |

### Projeto 3 — `task-manager-api` (Python/Flask, já com pastas `routes/models/services/utils`)

| Severidade | Problema | Local | Por que importa |
|---|---|---|---|
| CRITICAL | Hash de senha com MD5 sem salt | `models/user.py:27-32` (`set_password`/`check_password`) | MD5 é criptograficamente quebrado para senhas — sem salt, é vulnerável a rainbow tables; força bruta é trivial com hardware atual. |
| CRITICAL | Senha (hash) devolvida em toda resposta da API | `models/user.py:16-25` (`to_dict` inclui `password`) | Todo endpoint que serializa um usuário (`GET /users`, criação, login) devolve o hash da senha no JSON — não deveria sair do backend nunca. |
| CRITICAL | Token de autenticação falso e forjável | `routes/user_routes.py:210` (`'token': 'fake-jwt-token-' + str(user.id)`) | Não é um JWT real — é só uma string previsível. Qualquer cliente pode montar `fake-jwt-token-1` e se passar pelo usuário 1, caso algo viesse a confiar nesse token. |
| CRITICAL | Credencial SMTP hardcoded | `services/notification_service.py:9-10` | Usuário e senha de email de produção direto no código-fonte, mesmo padrão dos outros 2 projetos. |
| HIGH | Nenhuma rota aplica autorização por papel | Todas as rotas em `routes/*.py` | O schema tem `role` (`user`/`admin`/`manager`) e `User.is_admin()`, mas nenhuma rota verifica token ou papel antes de agir — a distinção de permissão existe só no modelo, nunca é aplicada. |
| HIGH | Lógica de negócio duplicada em 3 lugares (e não usada onde deveria) | `routes/task_routes.py:30-39` e `:171-180`, `routes/user_routes.py:171-180`, vs. `models/task.py:50-60` (`Task.is_overdue()`, nunca chamado) | O cálculo de "atrasado" é reescrito manualmente 3 vezes nas rotas, inconsistentemente, enquanto o método correto já existe no model e é ignorado. |
| MEDIUM | Queries N+1 | `routes/report_routes.py:53-68` (`summary_report` itera usuários e consulta tasks um a um) | Mesmo padrão do projeto 1: uma query por usuário em vez de uma agregação única. |
| MEDIUM | Validação duplicada, inclusive com helper pronto ignorado | `routes/task_routes.py:92-114` reimplementa à mão o que `utils/helpers.py:57-108` (`process_task_data`) já faz | A validação correta já está extraída e testável em um helper, mas as rotas não a usam — duplicação ativa de lógica que deveria vir de um único lugar. |
| LOW | `except:` genérico mascarando erros | Repetido em `routes/task_routes.py` (ex: linha 62, 236) e `routes/report_routes.py` | Captura qualquer exceção sem distinguir o tipo, incluindo bugs reais — torna debugging mais difícil e pode esconder falhas silenciosas. |
| LOW | Constantes definidas mas nunca importadas | `utils/helpers.py:110-116` (`VALID_STATUSES`, `MIN_TITLE_LENGTH`, etc.) | As constantes certas existem no lugar certo, mas cada rota redeclara os mesmos valores (`'pending'`, `3`, `200`) na mão — duplicação que só existe porque o que já foi extraído não é reaproveitado. |

**Observação geral que motivou o catálogo da skill**: os mesmos padrões se repetem nos 3 projetos, apesar de stacks diferentes (Flask monolítico, Express "God Class", Flask parcialmente organizado) — credencial hardcoded aparece nos 3; N+1 aparece em 2; lógica de negócio no lugar errado aparece nos 3 de formas diferentes (controller fazendo "notificação", rota fazendo validação, rota fazendo relatório). Isso confirma que vale a pena um catálogo agnóstico de stack em vez de um catálogo específico de Flask ou Express.

## B) Construção da Skill

**Estrutura**: `SKILL.md` (orquestrador, ~130 linhas) + `reference/` com 5 arquivos, cada um cobrindo exatamente uma das 5 áreas de conhecimento exigidas pelo enunciado: `project-analysis.md` (heurísticas da Fase 1), `anti-patterns-catalog.md` (17 anti-patterns), `report-template.md` (formato da Fase 2), `architecture-guidelines.md` (regras do MVC alvo), `refactoring-playbook.md` (13 padrões de transformação com antes/depois). O `SKILL.md` não duplica o conteúdo de nenhum arquivo de referência — só diz *quando* ler cada um e a ordem das 3 fases, seguindo a convenção de progressive disclosure estudada no Módulo 04 do curso (skill curta e roteadora, detalhe pesado fica em `reference/`, só carregado quando a fase correspondente precisa).

**Por que 17 anti-patterns e 13 padrões de transformação (acima do mínimo de 8)**: a análise manual (seção A) mostrou os mesmos poucos problemas (credencial hardcoded, N+1, lógica no lugar errado) se repetindo nos 3 projetos de formas ligeiramente diferentes. Em vez de um catálogo mínimo genérico, o catálogo foi construído *a partir* dos achados reais da análise manual, generalizados — cada anti-pattern do catálogo tem pelo menos uma ocorrência real confirmada em algum dos 3 projetos. A detecção de API depreciada (exigência explícita do enunciado) é o anti-pattern #11, grounded num caso real e verificável hoje: `datetime.utcnow()` nos dois projetos Flask, depreciado desde Python 3.12.

**Como garanti que é agnóstica de tecnologia**: nenhum arquivo de referência menciona Flask/Express/Python/Node como pré-condição — os sinais de detecção são descritos por *padrão sintático* (concatenação de string em query, literal atribuído a variável chamada `secret`/`password`, variável de módulo mutável), não por API específica de um framework. O único lugar com exemplos de código por linguagem é o `refactoring-playbook.md`, e mesmo ali cada padrão é apresentado como princípio + exemplo (não "é assim que se faz em Flask").

**Desafio real encontrado durante a construção**: o projeto 3 (`task-manager-api`) já tem pastas `routes/models/services/utils`, o que poderia fazer a skill concluir erroneamente "arquitetura já está OK" só por existirem as pastas certas. Por isso `project-analysis.md` seção 4 define explicitamente uma categoria de "falsa separação" — pastas com nome de camada que não garantem que a responsabilidade de cada camada esteja correta — e `refactoring-playbook.md` fecha com uma nota dizendo que projetos parcialmente organizados pedem ajuste pontual dentro da estrutura existente, não reestruturação completa.

**Decisão explícita sobre Controllers no projeto 3**: diferente dos projetos 1 e 2 (onde criei uma camada `controllers/` separada de `routes/`), no projeto 3 mantive o padrão que já existia — Flask Blueprint com a lógica direto em `routes/*.py`, sem introduzir uma camada `controllers/` nova. Só corrigi o que estava errado dentro dela (segurança, duplicação, N+1), sem reestruturar o que já funcionava. Isso é uma decisão, não uma lacuna — o enunciado autoriza explicitamente "ajuste pontual" pra este projeto, e `routes/*.py` como Blueprint já cumpre o papel de "roteamento + fluxo da aplicação" simultaneamente, do jeito que o próprio time que montou o projeto original escolheu.

## C) Resultados

### Resumo dos relatórios de auditoria

| Projeto | Stack | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|---|
| 1 — code-smells-project | Python/Flask | 5 | 1 | 2 | 2 | 10 |
| 2 — ecommerce-api-legacy | Node.js/Express | 4 | 2 | 2 | 2 | 10 |
| 3 — task-manager-api | Python/Flask (parcialmente organizado) | 5 | 3 | 2 | 2 | 12 |

Relatórios completos em [`reports/audit-project-1.md`](reports/audit-project-1.md), [`reports/audit-project-2.md`](reports/audit-project-2.md), [`reports/audit-project-3.md`](reports/audit-project-3.md).

### Comparação antes/depois

**Projeto 1** — de 4 arquivos planos (`app.py`/`controllers.py`/`models.py`/`database.py`, SQL concatenado, 2 endpoints admin sem auth) para `src/` com `config/models/controllers/routes/middlewares/services` por domínio (produto/usuário/pedido), tudo parametrizado, auth por API key nos admins.

**Projeto 2** — de uma única `AppManager.js` (142 linhas, God Class) para `src/` com `models/controllers/routes/middlewares/services`, autenticação de verdade no lugar de `badCrypto()`, checkout e delete em transação.

**Projeto 3** — as pastas `routes/models/services/utils` já existiam; o que mudou foi o que vive dentro delas: token falso → JWT real com `middlewares/auth.py` novo, MD5 → hash seguro, validação duplicada → reaproveita `process_task_data`, N+1 → eliminado reaproveitando dados já buscados.

### Checklist de validação (preenchido para os 3 projetos)

```markdown
### Fase 1 — Análise
- [x] Linguagem detectada corretamente (Python/Flask nos projetos 1 e 3, Node/Express no 2)
- [x] Framework detectado corretamente (com versão exata lida do manifesto)
- [x] Domínio da aplicação descrito corretamente (e-commerce, LMS/cursos, task manager)
- [x] Número de arquivos analisados condiz com a realidade (4, 3 e 15 respectivamente)

### Fase 2 — Auditoria
- [x] Relatório segue o template definido em reference/report-template.md
- [x] Cada finding tem arquivo e linhas exatos
- [x] Findings ordenados por severidade (CRITICAL → LOW)
- [x] Mínimo de 5 findings identificados (10, 10 e 12)
- [x] Detecção de API deprecated incluída (checada nos 3; encontrada nos projetos 2 e 3)
- [x] Skill pausou e pediu confirmação explícita antes da Fase 3 nos 3 projetos

### Fase 3 — Refatoração
- [x] Estrutura de diretórios segue MVC (completa nos projetos 1 e 2; ajuste pontual no 3, que já tinha as pastas)
- [x] Configuração extraída para módulo próprio, sem hardcoded, nos 3 projetos
- [x] Models abstraem dados; Controllers concentram o fluxo
- [x] Error handling centralizado nos 3 (error_handler/errorHandler/Exception handler do Flask)
- [x] Entry point claro (src/app.py, src/app.js, app.py)
- [x] Aplicação inicia sem erro nos 3 (confirmado via boot real, não só leitura de código)
- [x] Endpoints originais respondem corretamente nos 3 (confirmado via curl real em cada rota)
```

### Logs reais de validação (Fase 3)

**Projeto 1** — login com hash + bloqueio de admin sem chave:
```
POST /login {"email":"admin@loja.com","senha":"admin123"} -> 200 Login OK
POST /admin/reset-db (sem X-Admin-Key) -> 403
GET /usuarios -> sem campo "senha" em nenhum registro
```

**Projeto 2** — relatório financeiro protegido + exclusão em cascata:
```
GET /api/admin/financial-report (sem header) -> 403
DELETE /api/users/1 (com X-Admin-Key) -> {"msg":"Usuário e dados relacionados removidos com sucesso"}
GET /api/admin/financial-report (depois do delete) -> revenue recalculado sem o usuário removido, nenhum dado órfão
```

**Projeto 3** — JWT real + autorização por papel + N+1 resolvido:
```
POST /login (joão, admin) -> token JWT real (3 segmentos, não mais "fake-jwt-token-1")
DELETE /users/3 (token de usuário comum) -> 403
DELETE /users/3 (token admin) -> 200, e GET /reports/summary logo depois mostra
  total_tasks caindo de 10 para 7 (as 3 tasks do usuário deletado saíram em cascata)
```

### Observações sobre o comportamento em stacks diferentes

A mesma skill, copiada sem nenhuma alteração, funcionou nos 3 projetos — mas o **tipo** de trabalho na Fase 3 foi diferente em cada um: reestruturação completa de diretórios nos projetos 1 e 2 (que não tinham camada nenhuma), e correção pontual dentro de pastas já existentes no projeto 3. Isso confirma, na prática, a nota de uso que o próprio `refactoring-playbook.md` registra no final — a skill precisou se adaptar ao nível de organização de cada projeto, não aplicar o mesmo grau de reestruturação em todos. Os anti-patterns de segurança (credencial hardcoded, crypto falsa/fraca, dado sensível exposto) apareceram nos 3, independente de stack ou nível de organização — reforça que "ter as pastas certas" e "não ter vulnerabilidade" são eixos independentes.

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) instalado e autenticado (ferramenta usada nesta entrega; a skill também funciona em Gemini CLI/Codex adaptando o path/comando de invocação).
- Python 3.10+ (projetos 1 e 3) e Node.js 18+ (projeto 2).

### Comandos por projeto

```bash
# Projeto 1 — code-smells-project
cd code-smells-project
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
cp .env.example .env   # preencher SECRET_KEY e ADMIN_API_KEY
claude "/refactor-arch"   # ou: já está refatorado — python src/app.py

# Projeto 2 — ecommerce-api-legacy
cd ../ecommerce-api-legacy
npm install
cp .env.example .env   # preencher ADMIN_API_KEY
claude "/refactor-arch"   # ou: já está refatorado — node src/app.js

# Projeto 3 — task-manager-api
cd ../task-manager-api
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
cp .env.example .env   # preencher SECRET_KEY, SMTP_USER, SMTP_PASSWORD
python seed.py   # popula dados de teste
claude "/refactor-arch"   # ou: já está refatorado — python app.py
```

### Como validar que a refatoração funcionou

Cada projeto já está no estado pós-Fase 3 commitado neste repositório — rodar o comando de boot de cada um (acima) e conferir:
- Sobe sem erro.
- `GET /` ou `/health` responde.
- Os endpoints originais de cada enunciado (listados nos relatórios de auditoria) respondem, incluindo os casos de erro esperados (403 sem credencial admin, 401 sem token, 400 em validação).

Para rodar a skill do zero num projeto ainda não refatorado (ex: revertendo para o backup), usar `claude "/refactor-arch"` dentro da pasta do projeto — a skill detecta a stack automaticamente, audita, pede confirmação, e só então refatora.

### Nota sobre como esta entrega foi efetivamente executada

A skill foi autorada e as 3 fases foram executadas na mesma sessão de Claude Code, seguindo literalmente o `SKILL.md` e os arquivos de `reference/` recém-criados — em vez de invocar `claude "/refactor-arch"` como um comando novo (uma skill de projeto criada na sessão atual não é recarregada automaticamente no meio da mesma sessão). O resultado é equivalente ao que `claude "/refactor-arch"` produziria num terminal novo, já que o conteúdo lido e seguido foi exatamente esses mesmos arquivos: Fase 1 (análise real do código), Fase 2 (auditoria real salva em `reports/`, com pausa e confirmação humana explícita antes de tocar em qualquer arquivo — documentado na conversa desta entrega), Fase 3 (refatoração real, validada com boot + `curl` em cada endpoint, não apenas descrita).
