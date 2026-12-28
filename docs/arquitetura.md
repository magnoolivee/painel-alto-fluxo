# Arquitetura — Painel Alto Fluxo

## Visão em camadas
```text
[Navegador: HTML/CSS/JavaScript]
      |  HTTP + JSON (API REST própria)      |  feriados por requisição (página pública)
[Backend Python: app.py]                     v
      |                    [BrasilAPI pública: /api/feriados/v1/{ano}]
[SQLite relacional]          cache local + log, fallback avisado na tela
 schema.sql
[IA externa opcional: Gemini, só com chave e contrato JSON validado]
```

## Como cada parte conversa
1. A tela chama `GET /api/dashboard`, `/api/demandas`, `/api/distribuicao`,
   `/api/feriados`, `/api/sprints`, `/api/requisitos`, `/api/relatorios`,
   `/api/arquitetura`, `/api/auditoria` e `/api/logs`.
2. Feriados nacionais são consultados de verdade na BrasilAPI, ano atual e
   seguinte, com timeout e log de cada chamada (status HTTP e duração).
   O resultado vira cache local na tabela `feriados`; se a API cair, o
   cache assume e a tela avisa que está usando cache, mostrando fonte, ano
   consultado e última sincronização. Feriado estadual/local entra manual
   (`POST /api/feriados`), porque a API é nacional.
3. O motor de distribuição (`distribuir()` em `app.py`) dilui o esforço de
   cada demanda pelos dias úteis até o prazo, respeitando a capacidade
   diária de cada equipe e a ordem de prioridade. Feriado e fim de semana
   não recebem alocação por padrão; exceção só com aprovação registrada
   (`POST /api/demandas/{id}/excecao-feriado`) e custo calculado pelo
   parâmetro configurável (`POST /api/config`).
4. Nova demanda (`POST /api/demandas`) é classificada em JSON validado —
   operação, urgência e próxima ação — com fallback por regras e origem
   registrada; o score de prioridade nasce com motivos em texto.
5. Mover demanda é `PATCH /api/demandas/{id}`; cerimônia é
   `POST /api/cerimonias`; nova versão de requisito é
   `POST /api/requisitos/{id}/versoes`. Toda mudança grava auditoria.

## Mapa: estratégia → processo → dados → aplicação → tecnologia
O mesmo mapa aparece clicável na tela, vindo da tabela
`componentes_arquitetura` — cada componente aponta onde aparece de verdade.

- **Estratégia:** não pagar feriado à toa. Diluir a demanda nos dias úteis
  protege margem e prazo do cliente. Aparece nos indicadores de economia.
- **Processo:** planejamento de expedição por capacidade e entrega em
  sprints de dias úteis, com cerimônias registradas. Aparece no calendário
  de distribuição e nas tabelas `alocacoes` e `cerimonias`.
- **Dados:** modelo relacional como fonte única da verdade — demandas,
  equipes, feriados, alocações, riscos, dependências, requisitos e
  versões, rastreabilidade, auditoria e logs. Aparece em
  `database/schema.sql` e nas consultas de `database/queries.sql`.
- **Aplicação:** painel web, API REST própria, motor de distribuição e
  classificação com contrato JSON. Aparece em `static/`, nas rotas
  `/api/*` e nas funções `distribuir()` e `classificar()` de `app.py`.
- **Tecnologia:** BrasilAPI de feriados por requisição, com cache local, Python só
  com biblioteca padrão e SQLite. Em produção, o mesmo desenho troca o
  banco por PostgreSQL/MySQL e ganha autenticação e deploy.

## Decisões e por quê
- **API real, cache honesto:** feriado não é lista fixa disfarçada. A
  chamada é uma requisição de verdade, a tela mostra fonte, ano e última sincronização, e o
  cache só entra quando a API cai — avisado.
- **Diluir, não concentrar:** espalhar o esforço pelos dias úteis evita o
  pico da véspera e a hora de feriado. A comparação de economia declara o
  cenário e mostra a conta; custo da hora é parâmetro da operação.
- **Exceção com dono e preço:** trabalhar em feriado às vezes é necessário;
  aqui exige aprovação registrada e mostra o custo antes de acontecer.
- **Estouro visível:** se não couber, aparece em horas após o prazo com
  sugestão de antecipar, reforçar ou renegociar. Problema escondido em
  feriado é o que o sistema existe para evitar.
- **IA com contrato:** resposta fora do JSON validado é descartada e as
  regras assumem, com a origem registrada. Score sempre com motivos.
- **Monolito pequeno e explicável:** um backend, um banco, uma tela e um
  motor que cabe numa função comentada.
