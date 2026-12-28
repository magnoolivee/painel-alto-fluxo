# Projeto além da vaga — DeliveryOps AI

## Decisão
Evoluir o projeto atual (Gestão de Demandas) para **DeliveryOps AI — Inteligência de Demandas, Risco e Operação**, em vez de começar outro do zero. Ele prova a vaga 12835743 e, além dela, conversa com o posicionamento público da Stefanini: AI-first, dados/analytics, cloud, operações sustentadas (AMS/AIOps), segurança e modernização de aplicações.

Não é produto da Stefanini nem usa marca dela no nome. É projeto de estudo inspirado no tipo de problema que uma consultoria de tecnologia resolve.

## Problema de negócio
Times de sustentação recebem demandas, incidentes e histórias em várias filas. O gestor precisa responder rápido:
- o que está atrasando e por quê;
- onde há risco de estourar prazo/SLA;
- qual demanda atacar primeiro;
- quem está sobrecarregado;
- que decisão a IA sugere — e com qual evidência.

## API pública escolhida: GitHub API
Primária: `api.github.com` (repositórios, issues, pull requests, commits e eventos públicos).
Por quê:
- dado real e vivo para a página pública do post;
- issues/PRs viram demandas/incidentes sem inventar massa de dados;
- permite demonstrar integração de verdade: paginação, cache com ETag, rate limit, timeout, retry e tratamento de erro;
- liga com o GitHub do próprio Magno e com entrega de software.

Secundária (fase 2): BrasilAPI para enriquecer cadastro de cliente/empresa (CEP/CNPJ/bancos) numa fila de validação estilo KYC/backoffice, usando só dados fictícios na demonstração. Isso conecta a experiência AeC/antifraude sem expor dado pessoal.

Descartadas por agora: BCB SGS e IBGE (bons para dados, fracos para fluxo operacional); ViaCEP sozinha (integração rasa demais).

## Stack alinhada à Stefanini — sem fingir senioridade
Evidência pública: vagas oficiais da Stefanini citam Java/Spring Boot, React/TypeScript, APIs REST/OpenAPI, PostgreSQL, Docker, CI/CD (GitHub Actions/Jenkins), mensageria (Kafka/RabbitMQ/SQS), AWS/GCP e agentes de IA/LLM como diferencial; o site institucional posiciona o grupo como AI-first, com nuvem pública/privada/híbrida, dados/analytics, segurança e operações.

Escolha do projeto (o que Magno consegue explicar):
- **Back-end:** Java 17 + Spring Boot (Web, Data JPA, Validation, Actuator), API REST documentada com OpenAPI/Swagger.
- **Banco:** PostgreSQL em produção local via Docker Compose; modelagem relacional e SQL analítico (JOIN, GROUP BY, HAVING, subconsulta, janela simples).
- **Front-end:** React + TypeScript, tema escuro, acessível e proporcional.
- **Integração:** cliente HTTP para GitHub API com cache, ETag, timeout/retry e fallback quando a API cai.
- **IA explicável:** motor de regras de priorização/risco (idade da demanda, prioridade, bloqueio, carga do responsável, incidente crítico) gerando score + motivos legíveis + revisão humana. LLM entra só como fase opcional para resumir demanda, nunca decidindo sozinho.
- **Qualidade:** JUnit/Mockito no back, testes de componente no front, GitHub Actions rodando testes a cada push.
- **Operação:** Docker Compose (app + banco), health check do Actuator, logs estruturados simples e métricas básicas.
- **Segurança/LGPD:** JWT com papéis (gestor/analista/leitura), trilha de auditoria de mudanças de etapa, nenhum dado pessoal real na demo.

Fora do escopo consciente (não simular o que não sabe explicar): Kubernetes, Kafka, microsserviços vários e multi-cloud. Arquitetura é monolito modular bem dividido; a documentação mostra onde cada peça entraria se o volume exigisse.

## Além da vaga: o que cada camada prova
| Camada | Prova |
|---|---|
| Ingestão GitHub API | integração, ETL leve, idempotência, qualidade de dado |
| Score de risco explicável | IA aplicada a decisão, human-in-the-loop, governança |
| SQL analítico no dashboard | dados para decisão, não só CRUD |
| Auditoria + JWT + LGPD | segurança e processo corporativo |
| Docker + CI + testes | DevOps básico e qualidade |
| Actuator/logs/métricas | sustentação/AIOps, pensar operação |
| Docs de requisitos/arquitetura | analista de sistemas: negócio → solução |

## Fases pequenas e explicáveis
1. **MVP publicável:** página estática atual + GitHub API ao vivo (já existe) — link do post.
2. **Back-end Java:** Spring Boot + PostgreSQL + Docker Compose, CRUD de demandas/sprints/riscos e OpenAPI.
3. **Ingestão:** importar issues/PRs de um repositório público, sem duplicar (idempotência), com cache/ETag.
4. **Inteligência:** score de risco com motivos, dashboard SQL e fila “atacar primeiro”.
5. **Operação:** JWT/papéis, auditoria, Actuator, GitHub Actions com testes.
6. **Fase KYC (opcional):** validação cadastral fictícia com BrasilAPI, ligando AeC/antifraude.

Cada fase só entra quando Magno explicar a anterior com as próprias palavras (regra do projeto dele).

## História para entrevista/post
“Eu tinha experiência de backoffice antifraude e automação. Montei uma plataforma que transforma demandas e incidentes em decisão: integra API pública, modela os dados, calcula risco com regras explicáveis e mostra em SQL onde a operação trava. A IA sugere, o humano decide, e tudo fica auditado.”

## Riscos e cuidados
- Rate limit da GitHub API sem token: cache + fallback + mensagem honesta na página.
- Não usar nome/marca Stefanini no produto; citar a vaga só como motivação de estudo no README.
- Não prometer IA/LLM em produção: score é regra explicável; LLM é evolução opcional.
- Manter demo sem dado pessoal; KYC só com massa fictícia.
