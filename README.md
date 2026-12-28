# Painel Alto Fluxo

## Link da página de demonstração
▶ https://magnoolivee.github.io/painel-alto-fluxo/

## O projeto funcionando
<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">

Operação de alto fluxo perde prazo quando ninguém enxerga, ao mesmo tempo,
prioridade, risco, bloqueio e carga da equipe. O Painel Alto Fluxo organiza
demandas, incidentes e entregas num quadro único, com indicadores calculados
do banco — não digitados na tela.

Nasceu de experiência real em operação de validação e automação de filas:
contar o que entra, medir tempo de atendimento e atacar primeiro o que
ameaça prazo e qualidade.

## Como funciona
- Quadro de trabalho: backlog → a fazer → fazendo → revisão → concluído,
  com criação de demanda e avanço de card.
- Indicadores: total de demandas, avanço da sprint, incidentes críticos
  abertos e itens bloqueados por dependência.
- Sprints, riscos com mitigação, dependências e carga da equipe em SQL.
- Integração real com API pública, com aviso e continuidade quando a API
  externa falha.
- Regra central: automação e IA podem sugerir prioridade; quem decide é
  uma pessoa, e a decisão fica registrada.

## Decisões de projeto
- **Número vem do banco:** dashboard usa consultas SQL (junção, filtro,
  agregação e subconsulta), para o indicador nunca divergir do dado.
- **API externa pode cair:** timeout e tratamento de erro mantêm a página
  de pé e mostram o que aconteceu.
- **Modelo relacional íntegro:** chaves primárias/estrangeiras e restrições
  em `database/schema.sql`; consultas comentadas em `database/queries.sql`.
- **Problema antes do código:** regras, fluxo e arquitetura documentados em
  `docs/`.

## Como rodar
```bash
python3 app.py
# abrir http://localhost:8000
```
Só Python 3, sem instalar nada. O banco SQLite é criado e populado na
primeira execução. Testes: `python3 -m unittest discover tests`.

O `index.html` da raiz é a demonstração pública no GitHub Pages.

## Estrutura
```text
app.py                  backend + API REST + integração externa
static/                 página web (HTML, CSS tema escuro, JavaScript)
database/schema.sql     modelo relacional
database/queries.sql    consultas SQL do dashboard
docs/                   regras, fluxo e arquitetura
tests/test_app.py       testes automatizados
```

## Evolução
Fila de validação com score de risco explicável, SLA em dias úteis,
medição de tempo de atendimento e auditoria de decisões; depois, a mesma
arquitetura em Java/Spring Boot, PostgreSQL e React/TypeScript.

## Tecnologias
Python 3 (biblioteca padrão), SQLite/SQL, HTML, CSS, JavaScript, HTTP/JSON.
