# Contrato — Motor de Regras e Integração de Demandas com Auditoria

## Problema
Recebemos solicitações de clientes via API. Precisamos validar o CNPJ na
BrasilAPI, calcular o prazo real descontando fins de semana e feriados
nacionais, classificar a demanda com IA em JSON estruturado, salvar no
banco relacional e auditar tudo: quem mudou o status, quando, e o que cada
integração externa respondeu.

## Regras de negócio
- **RN01** — Cliente com CNPJ inexistente ou situação cadastral diferente de
  ATIVA na Receita não pode abrir demanda; a rejeição grava log de integração.
- **RN02** — Demanda urgente (urgência Alta) tem SLA de 2 dias úteis;
  Média, 5 dias úteis; Baixa, 10 dias úteis. Dia útil exclui sábado,
  domingo e feriado nacional (BrasilAPI `/api/feriados/v1/{ano}`).
- **RN03** — A IA classifica categoria (Bug, Melhoria, Dúvida) e urgência
  (Alta, Média, Baixa) **somente** em JSON estruturado validado; resposta
  fora do contrato é rejeitada e cai para o classificador por regras.
- **RN04** — Toda integração externa grava `logs_integracao` com status
  HTTP, payload e resposta — API externa cai, e o time precisa rastrear se
  o erro foi nosso ou de terceiro.
- **RN05** — Toda mudança de status grava `historico_status` (auditoria:
  quem mudou o quê e quando). Status: ABERTA → EM_ANDAMENTO → CONCLUIDA
  (ou REJEITADA na entrada).

## Critérios de aceite (Gherkin)
```gherkin
Cenário: CNPJ baixado é rejeitado
  Dado que o CNPJ está baixado na Receita
  Quando a BrasilAPI responder situação diferente de ATIVA
  Então o sistema rejeita o cadastro
  E grava log de integração com a resposta

Cenário: SLA urgente pula feriado e fim de semana
  Dado uma demanda urgente aberta na sexta-feira véspera de feriado na segunda
  Quando o prazo de 2 dias úteis for calculado
  Então a previsão cai na quarta-feira

Cenário: IA responde fora do JSON
  Dado que o Gemini retornou texto solto
  Quando a validação do contrato falhar
  Então o sistema usa o classificador por regras
  E a demanda é salva mesmo assim, com a origem da classificação registrada
```
