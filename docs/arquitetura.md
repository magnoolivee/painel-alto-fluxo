# Arquitetura — Painel Alto Fluxo

## Visão em camadas
```text
[Navegador: HTML/CSS/JavaScript]
            |  HTTP + JSON (API REST própria)
[Backend Python: app.py]
      |                    |
[SQLite relacional]   [BrasilAPI pública]
 schema.sql            CNPJ + feriados (integração com log e fallback)
      |
[IA externa opcional: Gemini, só com chave e contrato JSON validado]
```

## Como cada parte conversa
1. A tela chama `GET /api/casos`, `/api/dashboard`, `/api/demandas`,
   `/api/sprints`, `/api/requisitos`, `/api/relatorios`, `/api/arquitetura`,
   `/api/auditoria` e `/api/logs`.
2. Abrir caso é `POST /api/casos`: confere a empresa na BrasilAPI, classifica,
   calcula prazo em dias úteis com feriados, pontua o risco com motivos,
   distribui por habilidade/carga e grava auditoria. A mesma chave de
   idempotência enviada de novo devolve o caso existente, sem duplicar.
3. Decidir é `POST /api/casos/{id}/decisao`: a decisão humana vira feedback
   comparável com a sugestão, move o quadro e fecha o TMO.
4. Mover demanda é `PATCH /api/demandas/{id}`; cerimônia é
   `POST /api/cerimonias`; nova versão de requisito é
   `POST /api/requisitos/{id}/versoes`.
5. Toda chamada externa passa por um único caminho com timeout e log
   mascarado (`logs_integracao`): API fora do ar vira caso pendente de
   revalidação ou classificação por regras, nunca tela quebrada.

## Mapa: estratégia → processo → dados → aplicação → tecnologia
O mesmo mapa aparece clicável na tela, vindo da tabela
`componentes_arquitetura` — cada componente aponta onde aparece de verdade.

- **Estratégia:** prazo e qualidade sem perder o cliente. Validar rápido
  sem aprovar cadastro errado; risco e SLA visíveis para decidir.
  Aparece nos indicadores do topo.
- **Processo:** fila de validação com decisão humana e entrega em sprints
  com cerimônias registradas (decisão e impedimento). Aparece na fila,
  no quadro e nas tabelas `casos_validacao` e `cerimonias`.
- **Dados:** modelo relacional como fonte única da verdade — casos,
  demandas, dependências, riscos, requisitos e versões, rastreabilidade,
  auditoria, decisões e logs. Aparece em `database/schema.sql` e nas
  consultas de `database/queries.sql` que alimentam os relatórios.
- **Aplicação:** painel web, API REST própria e classificação automática
  com contrato JSON. Aparece em `static/`, nas rotas `/api/*` e na
  função `classificar()` de `app.py`.
- **Tecnologia:** BrasilAPI pública para empresa e feriados, Python só com
  biblioteca padrão e SQLite. Em produção, o mesmo desenho troca o banco
  por PostgreSQL/MySQL e ganha autenticação e deploy, sem mudar o fluxo.

## Decisões e por quê
- **Log de integração sempre:** API externa cai; o time precisa rastrear se
  o erro foi nosso ou de terceiro, com duração e status HTTP.
- **IA com contrato, não texto solto:** resposta fora do JSON validado é
  descartada e o classificador por regras assume, com a origem registrada.
  A sugestão nunca decide sozinha: a pessoa aprova, rejeita ou pede correção,
  e a concordância vira indicador.
- **Score explicável:** cada ponto tem motivo em texto. Fila ordenada por
  caixa-preta ninguém confia nem consegue defender.
- **Feriado na regra de prazo:** SLA contado em dia corrido fura na
  primeira semana com feriado; dia útil de verdade evita a promessa errada.
- **Dado fictício/mascarado:** demonstração não expõe documento de ninguém;
  CNPJ aparece mascarado na tela e nos logs.
- **Monolito pequeno e explicável:** um backend, um banco, uma tela.
  Evolução em Java/Spring Boot, PostgreSQL e React/TypeScript está em
  `deliveryops-ai/`, como próximo passo do mesmo desenho.
