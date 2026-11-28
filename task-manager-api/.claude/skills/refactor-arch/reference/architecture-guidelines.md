# Guidelines de Arquitetura — MVC Alvo

Usado na **Fase 3**. Define o padrão-alvo da refatoração, agnóstico de linguagem — os nomes de pasta abaixo são a convenção default; adapte ao idioma/convenção já em uso no projeto quando ela for razoável (ex: `routes/` em vez de `views/` para uma API, já que não há view renderizada).

## Camadas e responsabilidade de cada uma

### Config
Tudo que varia por ambiente (chaves, URLs de banco, portas, flags de debug) vive em um módulo próprio, lido de variável de ambiente (`.env`/`os.environ`/`process.env`), nunca literal no código. Um arquivo `.env.example` (sem valores reais) documenta quais variáveis existem.

### Models
Representam dados e as regras que são intrínsecas ao próprio dado (validação de formato, cálculo derivado de campos do próprio registro, ex: `is_overdue()`). Falam com o banco. **Não** devem:
- conhecer o protocolo HTTP (não recebem `request`, não devolvem `jsonify`/`response`);
- decidir política de acesso (isso é autorização, não regra de dado).

### Views / Routes
Camada mais fina possível: recebe a requisição, extrai/valida o formato básico do input (tipo, presença), chama o Controller, traduz o resultado pra resposta HTTP (status code, corpo). **Não** contém regra de negócio nem acesso direto ao banco.

### Controllers
Orquestra o fluxo de um caso de uso: chama Models/Services na ordem certa, aplica regra de negócio que não é intrínseca a um único dado (ex: "criar pedido" precisa checar estoque de múltiplos produtos, calcular total, e só então persistir). É o lugar certo pra regra de negócio que hoje está espalhada em rotas.

### Services (quando necessário)
Integrações externas ou lógica reutilizável por múltiplos Controllers que não é "dado" nem "fluxo HTTP" — envio de email/notificação, chamada a gateway de pagamento, criptografia. Isolar aqui facilita trocar a implementação (ex: trocar provedor de email) sem tocar no Controller.

### Middlewares / Error Handling
Autenticação, autorização e tratamento de erro **centralizados** — não repetidos em cada rota. Uma função de erro handler única formata toda resposta de erro da API de forma consistente.

## Regras de migração (aplicam-se independente da stack)

1. **Nenhuma credencial literal sobrevive à refatoração** — tudo que hoje é hardcoded vira variável de ambiente, com `.env.example` documentando o nome (sem o valor).
2. **Toda query vira parametrizada** — nenhuma concatenação de string com input do usuário na query final.
3. **Toda resposta de serialização exclui campos sensíveis** (senha/hash/token/secret) — se o campo nunca deveria sair do backend, ele não entra no dict/objeto de resposta.
4. **Autenticação e autorização saem das rotas individuais e vão para um middleware/decorator único**, aplicado onde for necessário — não reimplementado rota por rota.
5. **Toda escrita multi-tabela relacionada vira uma transação** (`BEGIN`/`COMMIT`/`ROLLBACK` ou equivalente do driver/ORM).
6. **Toda query em loop (N+1) vira uma única query com JOIN/agregação**, quando o relacionamento permitir.
7. **A estrutura final deve manter os endpoints públicos idênticos** (mesmo path, método e formato de resposta) — a refatoração é interna; quem consome a API não deve perceber diferença no contrato.

## Validação de "funciona" (ao final da Fase 3)

- A aplicação inicia sem erro (`python app.py` / `node src/app.js` / equivalente) com a nova estrutura.
- Cada endpoint que existia antes da refatoração responde com o mesmo método/path e um status code coerente (não necessariamente idêntico byte a byte, mas a operação tem que funcionar de ponta a ponta).
- Nenhum anti-pattern CRITICAL do relatório da Fase 2 continua presente no código novo.
