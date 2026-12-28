# Motor de Regras e Integração de Demandas com Auditoria

Este motor foi o primeiro passo da fila de validação e hoje está incorporado ao Painel Alto Fluxo (app.py na raiz), com score, distribuição e relatórios. Ele continua aqui como módulo de estudo do fluxo original.

Solicitação de cliente não deveria entrar na fila sem validação: este motor
confere o cadastro, calcula o prazo real em dias úteis, classifica a
demanda e grava cada passo para auditoria.

## Fluxo
1. Recebe CNPJ + descrição do problema.
2. **BrasilAPI** valida a empresa (`/api/cnpj/v1/{cnpj}`) e busca feriados
   (`/api/feriados/v1/{ano}`) para calcular o SLA em dias úteis reais.
3. **Gemini** classifica categoria/urgência em **JSON estruturado validado**
   (sem chave ou fora do contrato, cai para classificador por regras).
4. Salva no banco relacional, grava `logs_integracao` e `historico_status`.

## Estrutura
- `docs/contrato.md` — problema, regras RN01–RN05, critérios Gherkin
- `database/schema.sql` — clientes, demandas, historico_status, logs_integracao
- `database/relatorios.sql` — 5 consultas de gestor (GROUP BY, CASE WHEN, JOIN, subconsulta)
- `app.py` — back-end Python só com biblioteca padrão + tela simples
- `tests/test_motor.py` — SLA com feriado, contrato JSON, SQL executando

## Rodar
```bash
python3 app.py            # http://localhost:8000
GEMINI_API_KEY=... python3 app.py   # opcional: classificação via Gemini
python3 -m unittest discover tests
```

## Decisões de produção
- Tabela `logs_integracao` porque API externa cai e o time precisa rastrear
  se o erro foi nosso ou de terceiro.
- IA forçada a responder JSON estruturado com validação, para não quebrar a
  inserção no banco; fora do contrato, fallback por regras.
- Feriados na regra de negócio para o cálculo de SLA não furar.
