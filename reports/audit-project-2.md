================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express ^4.18.2
Files:   3 analyzed | ~170 lines of code

## Summary
CRITICAL: 4 | HIGH: 2 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] Hardcoded Credentials (incluindo chave de produção)
File: utils.js:2-4
Description: `dbPass` e `paymentGatewayKey` (`"pk_live_1234567890abcdef"`) fixos como literais no código-fonte.
Impact: O prefixo `pk_live_` é de uma chave real de gateway de pagamento — qualquer leitor do repositório tem acesso de produção.
Recommendation: Extrair para variável de ambiente (playbook #1). Na prática, nenhuma das duas é consumida por lógica real no projeto — `dbPass` nunca é usado para conectar a um banco real (a conexão é sempre `:memory:`), e `paymentGatewayKey` só era usado na linha de log do finding de exposição de dados abaixo. Removidas como configuração morta junto com a correção desse log, em vez de preservadas como env var sem consumidor real.

### [CRITICAL] Criptografia Falsa
File: utils.js:17-23 (`badCrypto`)
Description: Repete um `base64` 10.000 vezes e corta os 10 primeiros caracteres — não é uma função de hash, é determinística e trivialmente reversível/colidível.
Impact: Senhas armazenadas via `badCrypto` não têm proteção real nenhuma, apesar de parecer que têm.
Recommendation: Usar `bcrypt`/`argon2` com salt (playbook #5).

### [CRITICAL] Exposição de Dado Sensível em Log
File: AppManager.js:45
Description: `console.log` imprime o número completo do cartão de crédito (`cc`) junto com a chave do gateway de pagamento.
Impact: Dado de cartão em log de aplicação é violação direta de qualquer política mínima de proteção de dados de pagamento.
Recommendation: Nunca logar dado de pagamento; se necessário para debug, mascarar (ex: últimos 4 dígitos).

### [CRITICAL] Endpoints Administrativos sem Autenticação
File: AppManager.js:131-137 (`DELETE /api/users/:id`), AppManager.js:80-129 (`GET /api/admin/financial-report`)
Description: Nenhuma das duas rotas sob `/api/admin/` checa identidade de quem chama. A de delete ainda deixa matrículas e pagamentos órfãos (a própria resposta admite isso); a de relatório expõe receita e dados de alunos publicamente.
Impact: Qualquer requisição não autenticada destrói dados (corrompendo integridade referencial) ou lê dados financeiros/pessoais sensíveis.
Recommendation: Middleware de autenticação em todas as rotas `/api/admin/*` (playbook #4) + exclusão em cascata dentro de uma transação para o delete.

### [HIGH] God Class
File: AppManager.js (arquivo inteiro, 142 linhas)
Description: Uma única classe faz init de schema, seed de dados, e implementa as 3 rotas da aplicação (checkout, relatório, delete).
Impact: Impossível testar qualquer rota isoladamente; qualquer mudança arrisca efeito colateral nas outras 2.
Recommendation: Separar em models/controllers/routes por domínio (playbook #3).

### [HIGH] Estado Global Mutável
File: utils.js:9-10 (`globalCache`, `totalRevenue`)
Description: Variáveis de módulo mutáveis e compartilhadas por todas as requisições; `totalRevenue` é exportado mas nunca atualizado em lugar nenhum — código morto que parece estado real.
Impact: Acoplamento invisível entre requisições e risco de corrida de dados sob concorrência.
Recommendation: Remover estado morto; mover cache real para uma camada de service isolada se necessário.

### [MEDIUM] Query N+1 / Pirâmide de Callbacks
File: AppManager.js:80-129 (`GET /api/admin/financial-report`)
Description: Para cada curso, uma query busca matrículas; para cada matrícula, duas queries (usuário e pagamento) rodam em callbacks aninhados — 3 níveis de profundidade.
Impact: Número de queries cresce com cursos × matrículas; o aninhamento de callbacks também torna o fluxo de controle difícil de seguir e de tratar erro corretamente.
Recommendation: Substituir por uma query com `JOIN` entre courses/enrollments/users/payments, agrupada em memória (playbook #8), eliminando o aninhamento.

### [MEDIUM] Escrita Multi-Passo sem Transação
File: AppManager.js:50-61 (fluxo de checkout)
Description: `INSERT` de matrícula, pagamento e log de auditoria são 3 chamadas sequenciais independentes, sem transação.
Impact: Uma falha no meio do fluxo deixa dados inconsistentes (ex: matrícula sem pagamento registrado).
Recommendation: Envolver os 3 inserts numa transação (`BEGIN`/`COMMIT`/`ROLLBACK`) — playbook #9.

### [LOW] Nomenclatura Pobre
File: AppManager.js:29-33 (`u`, `e`, `p`, `cid`, `cc`)
Description: Variáveis de 1-2 letras no handler de checkout, sem relação óbvia com o domínio.
Impact: Dificulta entender o fluxo sem reler a rota inteira a cada vez.
Recommendation: Renomear para `usuario`, `email`, `senha`, `cursoId`, `numeroCartao`.

### [LOW] console.log como Logging
File: AppManager.js (múltiplas linhas) e utils.js:13
Description: Uso de `console.log` como mecanismo de log em vez de uma lib de logging estruturado.
Impact: Sem nível, sem timestamp estruturado, sem como desabilitar seletivamente em produção.
Recommendation: Substituir por um logger (ex: `pino`/`winston`) configurado no composition root.

================================
Total: 10 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
