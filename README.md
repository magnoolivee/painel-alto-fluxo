# Painel Alto Fluxo — Gestão de Demandas

## Link da pagina de demonstração
▶ https://magnoolivee.github.io/painel-alto-fluxo/

## O projeto funcionando
<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">


Sistema web de gestão de demandas no estilo JIRA/Scrum, feito como projeto
de estudo para a vaga **Analista Desenvolvedor de Sistemas (Stefanini
12835743)**. Cada requisito da vaga aparece em uma parte real do projeto.

## Como rodar
```bash
python3 app.py
# abrir http://localhost:8000
```
Sem instalar nada: só Python 3. O banco SQLite é criado e populado sozinho
na primeira execução. Testes: `python3 -m unittest discover tests`.

O `index.html` da raiz é a demonstração pública no GitHub Pages — quadro
Scrum interativo e consumo ao vivo da API do GitHub no navegador.

## O que a página mostra
- Indicadores: total de demandas, % da sprint ativa, incidentes críticos
  abertos e demandas bloqueadas por dependência.
- Quadro Scrum (backlog → a fazer → fazendo → revisão → concluído),
  com criação de demanda e botão para avançar o card.
- Sprints e cerimônias, riscos com mitigação, requisitos e regras de
  negócio, carga da equipe calculada em SQL.
- Integração real com a **API pública do GitHub** (`api.github.com`),
  listando repositórios recentes; se a API falhar, a página avisa e segue.

## Requisito da vaga → onde está no projeto
| Requisito | No projeto |
|---|---|
| JIRA: demandas, histórias, tarefas, incidentes | Tabela `demandas` com `tipo`; quadro na página |
| Projetos: cronograma, prioridades, riscos, dependências, entregas | `sprints` com datas/meta, `prioridade`, tabela `riscos`, tabela `dependencias`, indicador de bloqueios |
| Scrum: cerimônias, sprints, refinamento, diária, retrospectiva | Seção de sprints + fluxo em `docs/requisitos.md` |
| Requisitos funcionais e não funcionais | Tabela `requisitos` + `docs/requisitos.md` (RF/RNF, regras, critério de aceite) |
| Modelagem de dados relacional | `database/schema.sql` (PK, FK, CHECK, relacionamentos) |
| SQL: consultas, junções, filtros, agregações, subconsultas | `database/queries.sql` com 7 consultas comentadas, usadas no dashboard |
| Documentação de sistemas, regras, fluxos, integrações | `docs/requisitos.md` e `docs/arquitetura.md` |
| IA: automação, análise, otimização, decisão | Dashboard de indicadores + demanda de IA de priorização com revisão humana no backlog |
| Arquitetura Corporativa | `docs/arquitetura.md`: estratégia → processos → dados → aplicações → tecnologia |
| Negócio → solução técnica | Problema, fluxo e regras escritos antes do código, em `docs/requisitos.md` |
| Integração com APIs e serviços | `GET /api/github` consome `api.github.com`; API REST própria em JSON |

## Estrutura
```text
app.py                  backend + API REST + integração GitHub
static/                 página web (HTML, CSS tema escuro, JavaScript)
database/schema.sql     modelo relacional
database/queries.sql    consultas SQL demonstradas
docs/requisitos.md      RF, RNF, regras de negócio e fluxo Scrum
docs/arquitetura.md     camadas, integração e Arquitetura Corporativa
tests/test_app.py       testes automatizados
ROTEIRO-ESTUDO.md       o que aprender e como explicar na entrevista
```

## Evolução: DeliveryOps AI
Em `deliveryops-ai/` está a evolução nas tecnologias da empresa e além da
vaga: **Java 17 + Spring Boot, PostgreSQL, React + TypeScript e GitHub API**,
com score de risco explicável, dashboard SQL, auditoria e Docker Compose.
Detalhes e como rodar: `deliveryops-ai/README.md`.

## Tecnologias
Python 3 (biblioteca padrão), SQLite/SQL, HTML, CSS, JavaScript, HTTP/JSON.
A mesma arquitetura em produção usaria MySQL/PostgreSQL, autenticação e
deploy em nuvem sem mudar o desenho.
