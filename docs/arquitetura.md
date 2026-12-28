# Arquitetura e Arquitetura Corporativa

## Visão em camadas
```text
[Navegador: HTML/CSS/JavaScript]
            |  HTTP + JSON (API REST)
[Backend Python: app.py]
      |                 |
[SQLite relacional]  [API pública do GitHub]
 schema.sql           api.github.com (integração)
```

## Como cada camada conversa
1. A página chama `GET /api/demandas`, `/api/dashboard`, `/api/sprints`,
   `/api/riscos`, `/api/requisitos` e `/api/github`.
2. O backend consulta o SQLite com JOIN, GROUP BY e subconsultas
   (ver `database/queries.sql`) e responde JSON.
3. Criar demanda é `POST /api/demandas`; mover no quadro é
   `PATCH /api/demandas/{id}` com o novo status.
4. A integração busca repositórios em `api.github.com/users/{usuario}/repos`;
   se a rede ou a API falhar, devolve aviso e a página segue funcionando.

## Arquitetura Corporativa (estratégia → tecnologia)
- **Estratégia do negócio:** entregar demanda certa, no prazo, com risco visível.
- **Processos:** Scrum (sprint, refinamento, diária, revisão, retrospectiva)
  e gestão de incidentes, riscos e dependências.
- **Dados:** modelo relacional (projetos, sprints, demandas, usuários,
  dependências, riscos, requisitos) como fonte única da verdade.
- **Aplicações:** portal web + API REST + integração externa (GitHub).
- **Tecnologia:** Python, SQLite/SQL, HTML, CSS, JavaScript e HTTP/JSON.
  Em produção, a mesma arquitetura trocaria SQLite por MySQL/PostgreSQL e
  ganharia autenticação, logs e deploy em nuvem, sem mudar o desenho.

## IA aplicada (com responsabilidade)
Próximo passo desenhado no backlog: sugerir prioridade e resumir demandas
com IA a partir do texto, sempre com revisão humana antes de decidir.
É o uso que a vaga pede: automação, análise de dados e apoio à decisão,
sem entregar a decisão para a máquina.
