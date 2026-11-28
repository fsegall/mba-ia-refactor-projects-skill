# Catálogo de Anti-Patterns

Usado na **Fase 2**. Para cada item: o que é, sinais de detecção concretos (não "código ruim" — algo buscável/observável), e a severidade padrão. A severidade padrão pode subir se o impacto concreto no projeto for maior (ex: um magic number numa fórmula de desconto financeiro pode subir de LOW pra MEDIUM).

Escala (do enunciado do desafio): **CRITICAL** > **HIGH** > **MEDIUM** > **LOW**.

## 1. [CRITICAL] Hardcoded Credentials

**Sinais**: literais de string atribuídos a variáveis/chaves com nomes como `password`, `secret`, `key`, `token`, `api_key`, `pass`, `pwd` — especialmente em arquivos de configuração (`config.py`, `utils.js`, `settings.py`) ou no topo de um `app.py`/entry point. Prefixos reais de provedor (`pk_live_`, `sk_live_`, `AKIA`) são sinal inequívoco de credencial real, não fictícia.

**Por que é CRITICAL**: qualquer um com acesso ao repositório (incluindo histórico do git) tem a credencial. Se for uma chave de produção, o impacto é imediato e externo ao próprio código.

## 2. [CRITICAL] SQL Injection / Query Construída por Concatenação

**Sinais**: `"SELECT ... " + variavel`, f-strings/template strings montando SQL com `${var}` ou `${}`, `%s` manual sem placeholder de driver. Em SQL parametrizado correto, o valor nunca toca a string da query — vai como argumento separado (`cursor.execute(query, (valor,))` ou `db.run(query, [valor])`).

**Por que é CRITICAL**: qualquer input do usuário que chega numa query concatenada pode alterar a query em si — de leitura indevida a bypass de autenticação a destruição de dados.

## 3. [CRITICAL] God Class / God File

**Sinais**: um único arquivo ou classe responsável por múltiplas responsabilidades que deveriam estar em camadas diferentes — inicialização de banco + definição de rotas + regra de negócio + formatação de resposta no mesmo lugar. Medida prática: se remover esse arquivo, a aplicação inteira para de funcionar, e você não consegue testar nenhuma parte isoladamente.

**Por que é CRITICAL**: impede teste unitário, impede reuso, qualquer mudança pequena arrisca efeito colateral em tudo.

## 4. [CRITICAL] Endpoint Destrutivo ou Administrativo sem Autenticação

**Sinais**: rotas que executam SQL arbitrário, resetam/deletam dados em massa, ou expõem operação administrativa, sem nenhuma verificação de identidade/permissão antes de executar. Procure por rotas com `admin` no path, ou qualquer rota com método `DELETE`/`POST` que afete múltiplos registros de uma vez.

**Por que é CRITICAL**: qualquer requisição HTTP não autenticada pode destruir ou exfiltrar dados.

## 5. [CRITICAL] Criptografia Falsa ou Quebrada

**Sinais**: funções próprias que dizem "hash"/"crypto"/"encrypt" mas usam só `base64`, concatenação ou repetição de string (não são funções de hash real); uso de `MD5`/`SHA1` sozinhos (sem salt, sem fator de custo) para senha — hash rápido e sem salt é quebrável por rainbow table/força bruta com hardware comum.

**Por que é CRITICAL**: a aplicação *parece* proteger a senha mas não protege de fato — falsa sensação de segurança é pior que a ausência completa, porque ninguém vai revisar o que parece já estar tratado.

## 6. [CRITICAL] Exposição de Dado Sensível em Resposta ou Log

**Sinais**: serialização de objeto (`to_dict`, `jsonify`) que inclui campo de senha/hash/token/secret; `console.log`/`print` imprimindo dado de cartão, senha ou secret key; endpoint de "health check" ou "debug" devolvendo configuração interna.

**Por que é CRITICAL**: mesmo com hash forte, um hash de senha não deveria circular livremente — e dado de cartão em log é uma violação direta de qualquer compliance (PCI, LGPD).

## 7. [CRITICAL] Autenticação Falsa / Token Forjável

**Sinais**: "token" retornado no login que é uma string previsível (ex: `"token-" + id`, concatenação simples), sem assinatura criptográfica verificável — contraste com um JWT real, que tem 3 partes (`header.payload.signature`) e a assinatura é verificada no servidor a cada requisição.

**Por que é CRITICAL**: qualquer cliente pode forjar o token de qualquer usuário sem saber a senha, caso algum endpoint futuro venha a confiar nele.

## 8. [HIGH] Autorização Ausente (Role Existe mas Nunca é Checado)

**Sinais**: schema/model tem campo de papel (`role`, `is_admin`) e até método auxiliar (`is_admin()`), mas nenhuma rota de fato lê esse campo antes de permitir a ação — toda rota trata todo usuário autenticado (ou nem isso) como tendo acesso total.

**Por que é HIGH**: a intenção de controle de acesso existe no modelo de dados, mas não existe na prática — abre a porta pra qualquer usuário fazer qualquer coisa.

## 9. [HIGH] Lógica de Negócio Pesada em Controller/Rota

**Sinais**: handler de rota com múltiplos níveis de `if`/loop implementando regra de negócio (cálculo, agregação, decisão) em vez de delegar a uma camada de model/service; o mesmo cálculo aparecendo duplicado em mais de um handler.

**Por que é HIGH**: a rota deveria só traduzir HTTP ⇄ chamada de negócio; regra de negócio presa na rota não é testável sem simular uma requisição HTTP inteira, e tende a duplicar.

## 10. [HIGH] Estado Global Mutável

**Sinais**: variável no nível do módulo (fora de função/classe) que é lida e escrita por múltiplos handlers de requisição (`let cache = {}`, `global x`), especialmente se mais de um processo/worker puder rodar simultaneamente.

**Por que é HIGH**: cria acoplamento invisível entre requisições não relacionadas e corrida de dados sob concorrência; também dificulta teste (estado "vaza" entre testes).

## 11. [HIGH] Uso de API Depreciada

**Sinais concretos por stack**:
- **Python**: `datetime.utcnow()` / `datetime.utcfromtimestamp()` — depreciados desde Python 3.12 em favor de `datetime.now(timezone.utc)` (o deprecado não carrega timezone-info, o que já foi fonte de bugs reais de comparação de datas).
- **Node.js**: `new Buffer(...)` (depreciado desde Node 6, usar `Buffer.from(...)`/`Buffer.alloc(...)`); callbacks do módulo `fs`/`sqlite3` quando existe a variante `*.promises`/driver assíncrono moderno disponível.
- **Geral**: qualquer dependência no manifesto (`requirements.txt`/`package.json`) com uma major version antiga o suficiente para constar como "end of life" na documentação oficial do projeto.

**Por que é HIGH**: API depreciada tende a ser removida em uma versão futura (quebra silenciosa) e frequentemente já carrega um defeito conhecido que motivou a depreciação.

## 12. [MEDIUM] Query N+1

**Sinais**: um loop (`for`) sobre o resultado de uma query, onde o corpo do loop dispara **outra** query por iteração (busca de relacionado um a um) em vez de um `JOIN` ou uma query de agregação.

**Por que é MEDIUM**: funciona corretamente, mas o número de queries cresce linearmente (ou peor) com o volume de dados — degrada performance de forma que só aparece em produção com dados reais.

## 13. [MEDIUM] Escrita Multi-Passo sem Transação

**Sinais**: duas ou mais operações de escrita (`INSERT`/`UPDATE`) em tabelas relacionadas, executadas como chamadas sequenciais independentes, sem `BEGIN`/`COMMIT` (ou equivalente do driver/ORM) envolvendo todas.

**Por que é MEDIUM**: uma falha entre as escritas deixa o banco em estado parcialmente consistente (ex: pagamento registrado sem a matrícula correspondente).

## 14. [MEDIUM] Duplicação de Lógica / Abstração Existente Ignorada

**Sinais**: o mesmo cálculo ou validação aparece copiado em 2+ lugares, especialmente quando já existe uma função/método pronto pra isso em outro arquivo (método de model nunca chamado, helper de validação ignorado por uma rota que reimplementa a mesma checagem na mão).

**Por que é MEDIUM**: duplicação significa que uma correção futura precisa lembrar de todos os lugares copiados — é questão de tempo até um deles ficar desatualizado.

## 15. [MEDIUM] Tratamento de Erro Genérico

**Sinais**: `except:` sem tipo (Python) ou `catch(e)` que sempre devolve a mesma mensagem genérica, escondendo a causa real do erro (incluindo erros de programação, não só falhas esperadas).

**Por que é MEDIUM**: mascara bugs reais como se fossem falhas esperadas, dificultando diagnóstico — no limite, pode engolir até interrupção intencional do processo.

## 16. [LOW] Magic Numbers

**Sinais**: literais numéricos com significado de negócio (limites, percentuais, faixas) soltos direto na lógica, sem nome que explique o que representam.

**Por que é LOW**: não quebra nada sozinho, mas torna a regra de negócio invisível — ninguém descobre a faixa de desconto lendo o nome de uma função, só lendo o número dentro dela.

## 17. [LOW] Nomenclatura Pobre / Logging via print/console.log

**Sinais**: nomes de variável de 1-2 letras sem contexto (`u`, `e`, `cc`) em funções não triviais; `print`/`console.log` usado no lugar de um logger com nível e estrutura.

**Por que é LOW**: não causa bug, mas aumenta o custo de leitura e torna observabilidade em produção mais pobre (não dá pra filtrar por nível ou desligar seletivamente).

---

**Nota de uso na Fase 2**: cada finding reportado deve citar pelo menos um destes 17 itens pelo nome (ex: "[CRITICAL] Hardcoded Credentials"), e apontar arquivo+linha exatos encontrados no projeto real sendo auditado — nunca copie os exemplos deste catálogo como se fossem o achado.
