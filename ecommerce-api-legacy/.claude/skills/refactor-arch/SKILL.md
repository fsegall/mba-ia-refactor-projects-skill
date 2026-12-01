---
name: refactor-arch
description: Audita e refatora uma codebase para o padrão MVC (Model-View-Controller), agnóstico de linguagem/framework. Use quando o usuário pedir para auditar, analisar segurança/arquitetura, ou refatorar um projeto legado para MVC — ex. "/refactor-arch", "audite esse projeto", "refatora isso para MVC".
---

# Refactor Arch — Auditoria e Refatoração Arquitetural

Esta skill roda em **3 fases sequenciais** sobre o projeto no diretório atual. Cada fase carrega só os arquivos de referência que precisa (`reference/`), não tudo de uma vez.

Nunca pule a pausa de confirmação entre a Fase 2 e a Fase 3 — é um requisito, não uma sugestão.

## Fase 1 — Análise

1. Ler `reference/project-analysis.md`.
2. Inspecionar o projeto no diretório atual: manifesto de dependências, schema/queries de banco, estrutura de pastas, rotas expostas.
3. Contar arquivos de código-fonte reais (ignorar `node_modules/`, `venv/`, `.claude/`, `__pycache__/`, `.git/`).
4. Imprimir o bloco de resumo exatamente no formato definido em `project-analysis.md` seção 5.

Não pedir confirmação nesta fase — ela é só leitura e sempre pode rodar.

## Fase 2 — Auditoria

1. Ler `reference/anti-patterns-catalog.md` e `reference/report-template.md`.
2. Varrer o código real do projeto (todos os arquivos de fonte contados na Fase 1) procurando sinais de cada anti-pattern do catálogo. Ler o conteúdo de cada arquivo-fonte antes de reportar qualquer finding — nunca reportar com base em suposição sobre o que "provavelmente" está no arquivo.
3. Para cada ocorrência real encontrada, montar um finding com: anti-pattern do catálogo, arquivo:linha exatos, descrição específica do trecho real, impacto concreto, recomendação (referenciando o padrão correspondente do `refactoring-playbook.md` quando houver).
4. Gerar o relatório completo no formato de `report-template.md`, ordenado CRITICAL → HIGH → MEDIUM → LOW.
5. Garantir, antes de fechar o relatório:
   - mínimo de 5 findings;
   - pelo menos 1 CRITICAL ou HIGH;
   - verificar explicitamente se há uso de API depreciada (anti-pattern 11 do catálogo) — não é opcional checar, mesmo que o projeto não tenha nenhum.
6. Salvar o relatório em `reports/audit-project-N.md` na raiz do repositório do desafio (não dentro da pasta do projeto individual) — `N` é o número do projeto sendo auditado (1, 2 ou 3, na ordem em que os projetos do desafio são processados).
7. **Parar aqui.** Mostrar o relatório ao usuário e perguntar literalmente:
   ```
   Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
   ```
   Só avançar para a Fase 3 depois de uma confirmação explícita e positiva. Uma resposta negativa ou ausente encerra a execução sem modificar nenhum arquivo.

## Fase 3 — Refatoração

Só executa depois da confirmação da Fase 2.

1. Ler `reference/architecture-guidelines.md` e `reference/refactoring-playbook.md`.
2. Para cada finding do relatório da Fase 2, aplicar o padrão de transformação correspondente do playbook. Se o projeto já tiver alguma separação de camadas (ex: já existe `routes/`/`models/`), ajustar dentro da estrutura existente em vez de recriar tudo do zero — ver nota de uso no final do playbook. Quando o campo `File` de um finding listar um arquivo inteiro de rotas (ou vários), não aplicar o padrão só às 1-2 rotas citadas como exemplo na `Recommendation` — percorrer todas as rotas de cada arquivo listado e decidir, rota por rota, se a checagem se aplica (ver nota de escopo do padrão 4 no playbook).
3. Garantir, ao final, que as 7 regras de migração de `architecture-guidelines.md` foram atendidas para os findings encontrados.
4. **Validar que a aplicação continua funcionando**:
   - Iniciar a aplicação (comando de boot da stack real: `python app.py`, `node src/app.js`, etc.) e confirmar que inicia sem erro.
   - Para cada endpoint que existia antes da refatoração, disparar uma requisição real (`curl`) e confirmar que responde (não necessariamente o mesmo body byte a byte, mas a operação completa com um status code coerente).
   - Encerrar o processo da aplicação ao final do teste.
5. Imprimir o bloco de fechamento:
   ```
   ================================
   PHASE 3: REFACTORING COMPLETE
   ================================
   New Project Structure:
   <árvore de diretórios real resultante>

   Validation
     ✓/✗ Application boots without errors
     ✓/✗ All endpoints respond correctly
     ✓/✗ Zero CRITICAL anti-patterns remaining
   ================================
   ```
6. Se qualquer item de validação falhar, **não** reportar sucesso — corrigir e revalidar antes de considerar a Fase 3 concluída.

## Arquivos de referência

| Arquivo | Usado em | Conteúdo |
|---|---|---|
| `reference/project-analysis.md` | Fase 1 | Heurísticas de detecção de stack/arquitetura |
| `reference/anti-patterns-catalog.md` | Fase 2 | 17 anti-patterns com sinais de detecção e severidade |
| `reference/report-template.md` | Fase 2 | Formato padronizado do relatório de auditoria |
| `reference/architecture-guidelines.md` | Fase 3 | Regras do MVC alvo e critério de "funciona" |
| `reference/refactoring-playbook.md` | Fase 3 | 13 padrões de transformação com antes/depois |
