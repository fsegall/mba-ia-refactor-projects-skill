# Análise de Projeto — Heurísticas de Detecção

Usado na **Fase 1**. Objetivo: produzir o bloco `PHASE 1: PROJECT ANALYSIS` sem perguntar nada ao usuário — tudo deve ser inferível do próprio código.

## 1. Linguagem e Framework

Detecte por arquivos de manifesto, não por extensão de arquivo isolada (extensão sozinha não distingue framework):

| Sinal no repositório | Linguagem | Framework provável |
|---|---|---|
| `requirements.txt` ou `pyproject.toml` contendo `flask` | Python | Flask — ler a versão exata em `requirements.txt` (ex: `Flask==3.1.1`) |
| `requirements.txt` contendo `django` | Python | Django |
| `requirements.txt` contendo `fastapi` | Python | FastAPI |
| `package.json` com `"express"` em `dependencies` | Node.js | Express — ler versão em `package.json` |
| `package.json` com `"next"` | Node.js | Next.js |
| `go.mod` | Go | ler módulo/framework (`gin`, `echo`, etc.) importado nos arquivos `.go` |

Se houver mais de um manifesto (ex: `requirements.txt` e `package.json` no mesmo repo), analise cada subpasta separadamente — pode ser um monorepo.

## 2. Banco de Dados

- `sqlite3.connect(...)` ou `:memory:` → SQLite (anote se é arquivo persistente ou `:memory:` — este último é, por si, um finding de arquitetura: dados não persistem entre reinícios).
- `SQLAlchemy()` / `db.Model` → ORM sobre o banco configurado em `SQLALCHEMY_DATABASE_URI`.
- Strings de conexão com `postgres://`, `mysql://` → banco relacional externo.
- Procure `CREATE TABLE` (raw SQL) para listar as tabelas reais quando não há ORM — não confie em nomes de variável, leia o schema.

## 3. Domínio da Aplicação

Infira pelos nomes de tabelas/entidades e pelas rotas expostas, não pelo nome da pasta do projeto (pode ser genérico ou enganoso):

- Tabelas como `produtos`, `pedidos`, `itens_pedido` → e-commerce.
- `users`, `courses`, `enrollments`, `payments` → plataforma de cursos/LMS com cobrança.
- `tasks`, `categories`, `users` com `priority`/`status` → gerenciador de tarefas.

Resuma o domínio em uma frase curta (ex: "E-commerce API (produtos, pedidos, usuários)") — isso vai direto no resumo da Fase 1.

## 4. Mapeamento de Arquitetura Atual

Classifique em uma das categorias abaixo, baseado em **onde a lógica de fato mora**, não na presença de pastas com nomes bonitos:

- **Monolítica sem camadas**: rotas, SQL e validação no mesmo arquivo (ou em 2-3 arquivos não separados por responsabilidade). Sinal: um arquivo de "models" contém `SELECT`/`INSERT` E formatação de resposta E regra de negócio.
- **Falsa separação**: existem pastas `routes/`, `models/`, `services/` (parece MVC), mas isso não garante que a responsabilidade de cada camada esteja correta — valide se a camada de rota não está fazendo o trabalho do service (ex: validação reimplementada na rota em vez de usar um helper já existente), e se o model expõe campos sensíveis. "Ter pastas certas" não é o mesmo que "arquitetura correta" — não pare a análise na estrutura de diretórios.
- **God Class**: uma única classe/arquivo concentra inicialização de banco, rotas e regra de negócio.

Conte os arquivos de código-fonte reais (ignore `node_modules/`, `venv/`, `.claude/`, `__pycache__/`) para o campo `Source files` do resumo.

## 5. Formato de saída da Fase 1

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework + versão, se encontrada>
Dependencies:  <libs relevantes para a auditoria, ex: driver de banco, lib de crypto>
Domain:        <frase curta do domínio>
Architecture:  <classificação da seção 4 + justificativa de 1 linha>
Source files:  <N> files analyzed
DB tables:     <lista de tabelas, ou "nenhuma / sem persistência detectada">
================================
```
