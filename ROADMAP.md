# Roadmap — Painel Alto Fluxo

## Onde está
Expedição distribuída em dias úteis: feriados nacionais por requisição à
BrasilAPI com cache honesto e cadastro manual de feriado local, motor que
dilui demandas pela capacidade das equipes sem alocar em feriado por
padrão, estouro visível em horas, exceção aprovada com custo estimado,
classificação automática com contrato JSON e fallback, score explicável,
quadro de trabalho, sprints em dias úteis com cerimônias registradas,
requisitos versionados com rastreabilidade, relatórios SQL e mapa de
arquitetura ligado às telas e tabelas.

## Próximos passos, em ordem
1. Autenticação com papéis (gestor, operação, leitura) e aprovação de
   exceção amarrada ao usuário logado.
2. A mesma arquitetura em Java/Spring Boot, PostgreSQL e React/TypeScript,
   com testes e Docker Compose.
3. Rotas e janelas de entrega por região, com feriado local por destino.
4. Observabilidade: alerta de estouro antes do prazo e saúde da integração.
5. Deploy em nuvem com banco gerenciado, sem mudar o fluxo da operação.

## Fora de propósito, por enquanto
Kubernetes, mensageria e vários microsserviços. Monolito modular, pequeno
o bastante para ser explicado inteiro e operado sem cerimônia.
