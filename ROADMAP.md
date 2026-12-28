# Roadmap — Painel Alto Fluxo

## Onde está
Fila de validação funcionando em Python padrão + SQLite: empresa conferida
em API pública, prazo em dias úteis com feriados, classificação automática
com contrato JSON e fallback por regras, score de risco explicável,
distribuição por habilidade/carga com limite de WIP, decisão humana com
feedback, auditoria, relatórios SQL de operação, sprints com cerimônias
registradas, requisitos versionados com rastreabilidade e mapa de
arquitetura ligado às telas e tabelas reais.

## Próximos passos, em ordem
1. Autenticação com papéis (gestor, analista, leitura) e trilha de quem
   decidiu o quê já preparada na auditoria.
2. A mesma arquitetura em Java/Spring Boot, PostgreSQL e React/TypeScript
   (`deliveryops-ai/`), com testes e Docker Compose.
3. Observabilidade: métricas de integração e fila, alertas de SLA e
   saúde do serviço.
4. Resumo automático do caso para o analista, sempre como sugestão
   revisável — nunca decisão automática.
5. Deploy em nuvem com banco gerenciado, sem mudar o fluxo da operação.

## Fora de propósito, por enquanto
Kubernetes, mensageria e vários microsserviços. Monolito modular, pequeno
o bastante para ser explicado inteiro e operado sem cerimônia. Cada passo
só entra quando o anterior estiver entendido e demonstrável.
