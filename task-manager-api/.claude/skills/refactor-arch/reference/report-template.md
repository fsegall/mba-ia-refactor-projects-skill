# Template do Relatório de Auditoria (Fase 2)

Formato obrigatório da saída da Fase 2. Preencher com dados reais do projeto analisado — nunca deixar um campo de exemplo sem substituir.

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome da pasta do projeto>
Stack:   <linguagem + framework>
Files:   <N> analyzed | ~<N> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [<SEVERIDADE>] <Nome do anti-pattern do catálogo>
File: <caminho/arquivo.ext>:<linha ou intervalo de linhas>
Description: <o que exatamente está errado, em 1-2 frases, específico do código real>
Impact: <consequência concreta — não genérica>
Recommendation: <o que fazer, referenciando o padrão de transformação do playbook quando aplicável>

<... um bloco por finding, ordenado CRITICAL → HIGH → MEDIUM → LOW ...>

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Regras de preenchimento

1. **Ordenação obrigatória**: CRITICAL primeiro, depois HIGH, MEDIUM, LOW. Dentro da mesma severidade, ordem de aparição no código é suficiente.
2. **Arquivo e linha exatos**: sempre o caminho real relativo à raiz do projeto, e o número de linha real (não aproximado) de onde o problema está. Se o problema se espalha por um intervalo, usar `arquivo:inicio-fim`.
3. **Mínimo de findings**: pelo menos 5 (critério de aceite do desafio). Se a varredura encontrar menos de 5, revisar com mais atenção antes de fechar o relatório — projetos legados raramente têm só 4 problemas reais.
4. **Nunca inventar um finding** para bater o mínimo — cada um precisa ser um trecho real, citável, do projeto que está sendo auditado.
5. **A pausa do final é obrigatória e literal**: a Fase 2 termina esperando resposta humana (`[y/n]`) antes de qualquer arquivo ser modificado. Não prosseguir para a Fase 3 sem essa confirmação explícita.
6. **Salvar o relatório**: a saída completa deste template (sem o prompt `[y/n]` respondido) deve ser persistida em `reports/audit-project-N.md` na raiz do repositório do desafio, não dentro do projeto individual.
