# DeliveryOps AI — Inteligência de Demandas, Risco e Operação

Evolução do projeto Gestão de Demandas, nas tecnologias que a Stefanini usa
nas vagas oficiais (Java/Spring Boot, React/TypeScript, PostgreSQL, APIs
REST) e além do que a vaga **Analista Desenvolvedor de Sistemas (12835743)**
pede. Projeto de estudo, sem marca da empresa.

**Problema:** gestor de sustentação precisa saber o que atrasa, onde há risco
de SLA, o que atacar primeiro e quem está sobrecarregado — com a IA sugerindo
e mostrando o motivo. **A IA sugere, o humano decide, tudo fica auditado.**

## Stack
| Camada | Tecnologia |
|---|---|
| Back-end | Java 17 + Spring Boot 3 (Web, Data JPA, Validation, Actuator), OpenAPI/Swagger |
| Banco | PostgreSQL 16 (Docker Compose), SQL analítico no dashboard |
| Front-end | React 18 + TypeScript + Vite, tema escuro |
| Integração | GitHub API pública (`api.github.com`) com cache ETag, timeout e fallback |
| IA explicável | Score de risco por regras transparentes + motivos legíveis |
| Qualidade/operação | JUnit/MockMvc, GitHub Actions, Docker Compose, health check |

## Como rodar
```bash
docker compose up --build
# front: http://localhost:5173   back: http://localhost:8080
# Swagger: http://localhost:8080/swagger-ui.html
# health:  http://localhost:8080/actuator/health
```
Sem Docker: suba um PostgreSQL local (`deliveryops`/`deliveryops`), depois
`cd backend && mvn spring-boot:run` e `cd frontend && npm install && npm run dev`.
Testes do back (H2 em memória): `cd backend && mvn test`.

## O que funciona
- Quadro Scrum (backlog → concluído), criar demanda e avançar card, com
  trilha de auditoria de cada mudança (`GET /api/audit`).
- Dashboard: abertas, incidentes críticos, bloqueadas e demandas em fila
  sobrecarregada — calculado com SQL (GROUP BY, subconsulta correlacionada;
  consultas comentadas em `database/queries-postgresql.sql`).
- **Score de risco explicável** por demanda: prioridade, incidente, bloqueio,
  idade e carga do responsável geram score 0–100 + motivos em texto. Fila
  "atacar primeiro" ordenada pelo score.
- **Importação da GitHub API**: issues/PRs de um repositório público viram
  demandas/incidentes, sem duplicar (idempotência por `external_id` único),
  com cache ETag contra rate limit e fallback para o cache se a API cair.

## API
| Método | Rota | Faz |
|---|---|---|
| GET | `/api/demands` | lista demandas com risco |
| POST | `/api/demands` | cria demanda (validação Bean Validation) |
| POST | `/api/demands/{id}/advance` | avança etapa + auditoria |
| GET | `/api/dashboard` | indicadores SQL + atacar primeiro |
| POST | `/api/github/import?owner=&repo=` | importa issues/PRs sem duplicar |
| GET | `/api/audit` | últimas 20 mudanças |

## Vaga → onde está (e o além)
JIRA/Scrum → quadro + sprints · requisitos/documentação → `../docs/` ·
modelagem → entidades JPA com PK/FK/unique · SQL sólido → dashboard +
`database/queries-postgresql.sql` · IA → score explicável com revisão humana ·
Arquitetura Corporativa → `../docs/arquitetura.md` · APIs (diferencial) →
REST própria documentada + consumo real da GitHub API.
**Além da vaga:** stack da empresa, Docker/CI, Actuator, auditoria,
idempotência e cache de integração — pensar operação, não só CRUD.

Fora de propósito: Kubernetes, Kafka e microsserviços vários. Monolito
modular que o autor consegue explicar inteiro.
