# Roteiro de estudo — explicar o projeto na entrevista Stefanini

Regra: só afirmar o que você consegue explicar. O que ainda não domina,
diga "estou estudando e já apliquei neste projeto de estudo".

## Aprender primeiro (nesta ordem)
1. **SQL** — SELECT, WHERE, JOIN, GROUP BY, COUNT/SUM/AVG e subconsulta.
   Treine nas 7 consultas de `database/queries.sql` até explicar cada uma.
2. **Scrum** — papéis (PO, Scrum Master, time), sprint, backlog, refinamento,
   planejamento, diária, revisão e retrospectiva, em uma frase cada.
3. **Requisitos** — funcional x não funcional, regra de negócio e critério
   de aceite, usando `docs/requisitos.md` como exemplo.
4. **API REST e integração** — o que é endpoint, GET/POST/PATCH, JSON e como
   o projeto consome `api.github.com` tratando falha sem quebrar a página.
5. **Modelagem relacional** — tabela, chave primária, chave estrangeira e
   por que dependência entre demandas é uma tabela separada.
6. **JIRA e gestão** — história, tarefa, incidente, prioridade, risco
   (probabilidade x impacto) e dependência, com exemplo do quadro.
7. **Arquitetura Corporativa e IA** — estratégia, processos, dados,
   aplicações e tecnologia; IA apoiando decisão com revisão humana.

## Como explicar em 1 minuto
"Montei um sistema de gestão de demandas estilo JIRA/Scrum para estudar os
requisitos da vaga. A página mostra o quadro da sprint, riscos, requisitos
e indicadores calculados com SQL em banco relacional. O backend é Python
com API REST em JSON e integra com a API pública do GitHub. Documentei
requisitos funcionais e não funcionais, regras de negócio, fluxo Scrum e a
arquitetura ligando estratégia do negócio até a tecnologia."

## Perguntas prováveis e resposta curta verdadeira
- **Você já usou JIRA?** "Não profissionalmente. Estudei o conceito e
  reproduzi histórias, tarefas, incidentes, sprint e quadro neste projeto."
- **Como calcula o percentual da sprint?** "Com SQL: conto as demandas da
  sprint ativa e quantas estão concluídas, usando JOIN e agregação."
- **O que é requisito não funcional?** "Qualidade do sistema, como
  responsivo, rápido e não quebrar se a API externa falhar. Está no RNF01 a RNF04."
- **Como trata risco?** "Registro probabilidade, impacto e mitigação; por
  exemplo, API fora do ar tem cache e aviso ao usuário."
- **Onde entra IA?** "No apoio à decisão: sugerir prioridade e resumir
  demanda, sempre com revisão humana. Uso IA no dia a dia desde 2023 e
  criei automação validada na AeC."
- **Sua experiência real?** "Dois anos de backoffice antifraude/KYC na AeC
  para o Nubank, com aplicação web de contagem de jobs e TMO reconhecida;
  ADS, pós-graduando Full Stack, JavaScript, Node, MySQL, GitHub e cursos DIO."

## Antes da entrevista
- Rodar o projeto, criar uma demanda e avançar o card falando o que acontece.
- Abrir `database/queries.sql` e explicar JOIN, GROUP BY e subconsulta.
- Ler `docs/requisitos.md` e `docs/arquitetura.md` em voz alta uma vez.
