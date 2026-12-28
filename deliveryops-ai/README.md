# DeliveryOps AI — Inteligência de Demandas, Risco e Operação

Evolução do Painel Alto Fluxo em Java/Spring Boot, React/TypeScript,
PostgreSQL e APIs REST: a mesma operação de demandas, com score de risco,
auditoria e integração externa tratada como parte do sistema — não como
enfeite.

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
| Qualidade/operação | JUnit/MockMvc, Docker Compose, health check |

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

## Decisões de projeto
- **Risco explicável, não caixa-preta:** o score nasce de regras legíveis e
  devolve os motivos; a fila sugere a ordem, uma pessoa decide.
- **Integração que não duplica nem derruba:** importação idempotente,
  cache com ETag, timeout e fallback — API externa fora do ar vira aviso,
  não tela quebrada.
- **Número vem do banco:** indicadores calculados em SQL sobre o modelo
  relacional, com consultas comentadas em
  `database/queries-postgresql.sql`.
- **Toda mudança deixa rastro:** avançar um card grava evento de auditoria
  com origem e destino.

Fora de propósito, por enquanto: Kubernetes, Kafka e vários
microsserviços. Monolito modular, pequeno o bastante para ser explicado
inteiro e operado sem cerimônia.
