# Roteiro de estudo — DeliveryOps AI (explicar na entrevista)

1. **Fluxo inteiro em 30s:** React chama a API REST do Spring Boot; o
   controller valida, o service calcula risco, o JPA grava no PostgreSQL e a
   auditoria registra. Issues do GitHub entram pela integração e viram demanda.
2. **API:** contrato JSON, GET/POST, status 201/404/502, validação com Bean
   Validation, OpenAPI/Swagger gerado do código.
3. **Integração GitHub:** cache com ETag (304 = nada mudou), timeout, fallback
   para cache, idempotência por `external_id` único — importar 2x não duplica.
4. **SQL:** carga por responsável (GROUP BY), sobrecarregado (HAVING),
   fila sobrecarregada (subconsulta correlacionada), JOIN com sprint.
   Arquivo: `database/queries-postgresql.sql`.
5. **IA explicável:** score = regras com peso e motivo em texto; não é LLM
   decidindo sozinho. Humano revisa. Evolução: LLM só para resumir demanda.
6. **Operação:** Docker Compose (app+banco+front), Actuator health, CI no
   GitHub Actions rodando testes a cada push.
7. **O que falta (honesto):** JWT/papéis e deploy em nuvem são a próxima fase;
   hoje a demo roda local sem dado pessoal.
