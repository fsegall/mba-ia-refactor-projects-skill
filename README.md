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

## C) Resultados

*(preenchido após a execução da skill nos 3 projetos)*

## D) Como Executar

*(preenchido após a implementação da skill)*
