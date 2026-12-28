# Painel Alto Fluxo

## Link da página de demonstração
▶ https://magnoolivee.github.io/painel-alto-fluxo/

## O projeto funcionando
<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">

Distribuidora que concentra pedido e expedição em cima do prazo acaba
pagando equipe em feriado e fim de semana. O Painel Alto Fluxo consulta os
feriados nacionais numa API pública, cadastra o feriado local que a API não
conhece e dilui as demandas nos dias úteis respeitando capacidade,
prioridade e prazo — para economizar a hora de feriado sem estourar a
entrega do cliente.

Nasceu da experiência em estoque, expedição e planejamento: mapa do dia,
capacidade real da semana e o custo de deixar tudo para a véspera.

## Como funciona
- **Feriados reais, ao vivo:** chamada à BrasilAPI
  (`/api/feriados/v1/{ano}`) na página pública e no backend, mostrando
  fonte, ano consultado e última sincronização. Cache local só se a API
  cair, com aviso na tela. Feriado estadual/local entra manual, porque a
  API é nacional.
- **Motor de distribuição:** dilui o esforço de cada demanda pelos dias
  úteis até o prazo, pela capacidade diária de cada equipe e pela ordem de
  prioridade. Feriado e fim de semana não recebem alocação por padrão.
- **Estouro visível:** se não couber, aparece em horas após o prazo, com
  sugestão de antecipar, reforçar a equipe ou renegociar o prazo.
- **Exceção com custo:** alocar em feriado só com aprovação humana
  registrada, mostrando o custo estimado pelo parâmetro configurável da
  operação. A economia estimada compara com executar concentrado nos
  últimos dias antes do prazo, com a conta aberta na tela.
- **Classificação automática:** urgência e tipo da demanda (pedido, coleta,
  separação, expedição, entrega) em JSON estruturado validado — IA externa
  opcional, fallback por regras com origem registrada — e score de
  prioridade explicável, com motivos.
- **Quadro de trabalho:** história, tarefa, incidente e melhoria, com
  esforço em horas, prazo, dependências e riscos com mitigação.
- **Sprints em dias úteis:** capacidade real descontando feriado, e
  cerimônias registradas com decisão e impedimento.
- **Requisitos com rastreabilidade:** requisito → demanda → teste →
  entrega, com versão e motivo de cada mudança.
- **Relatórios em SQL e mapa de arquitetura clicável:** carga por dia,
  capacidade x demanda, custo de exceção, risco de prazo e erro de
  integração; estratégia → processo → dados → aplicação → tecnologia.

## Decisões de projeto
- **API real, cache honesto:** nada de lista fixa disfarçada de integração;
  a chamada é ao vivo e o log guarda status HTTP e duração de cada uma.
- **Diluir, não concentrar:** espalhar pelos dias úteis evita o pico da
  véspera e a hora de feriado. Economia é estimativa com cenário declarado.
- **Número vem do banco e do motor:** indicadores calculados em SQL e pela
  distribuição, nunca digitados na tela.
- **Problema antes do código:** requisitos, regras, critérios de aceite e
  arquitetura documentados em `docs/`.

## Como rodar
```bash
python3 app.py
# abrir http://localhost:8000
```
Só Python 3, sem instalar nada. O banco SQLite é criado e populado com dados
fictícios na primeira execução, e os feriados são sincronizados da BrasilAPI.
Testes: `python3 -m unittest discover tests`.
IA externa é opcional: `GEMINI_API_KEY=... python3 app.py`.

O `index.html` da raiz é a demonstração pública: mesmo calendário, motor de
distribuição no navegador e feriados ao vivo da BrasilAPI, com dados fictícios.

## Estrutura
```text
app.py                  backend + API REST + motor de distribuição
static/                 tela do sistema (HTML, CSS tema escuro, JavaScript)
index.html              demonstração pública (GitHub Pages)
database/schema.sql     modelo relacional (FK, CHECK, índices)
database/queries.sql    consultas SQL dos relatórios
docs/                   problema, requisitos, regras e arquitetura
tests/test_app.py       testes do motor, da classificação e do sistema
```

## Evolução
Autenticação com papéis, a mesma arquitetura em Java/Spring Boot,
PostgreSQL e React/TypeScript, e deploy em nuvem — sem mudar o fluxo da
operação. Detalhe em `ROADMAP.md`.

## Tecnologias
Python 3 (biblioteca padrão), SQLite/SQL, HTML, CSS, JavaScript, HTTP/JSON,
BrasilAPI pública de feriados e Gemini opcional com contrato JSON.
