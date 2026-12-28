# Roteiro de estudo — Painel Alto Fluxo

Regra: só afirmar o que você consegue explicar. O que ainda não domina,
diga "estou estudando e já apliquei neste projeto".

## Aprender primeiro, nesta ordem
1. **O fluxo inteiro em 1 minuto:** caso entra → empresa conferida na
   BrasilAPI → classificação sugere categoria, urgência e próxima ação →
   prazo em dias úteis com feriado → score com motivos ordena a fila →
   distribuição por carga/habilidade → pessoa decide → auditoria e TMO.
2. **SQL:** SELECT, WHERE, JOIN, GROUP BY, HAVING, COUNT/SUM/AVG,
   subconsulta e janela. Treine nas consultas de `database/queries.sql`
   até explicar cada uma, principalmente TMO e gargalo.
3. **Modelagem relacional:** tabela, chave primária/estrangeira, CHECK,
   UNIQUE e índice. Por que auditoria, log e rastreabilidade são tabelas
   separadas, e não colunas soltas.
4. **API REST e integração:** endpoint, GET/POST/PATCH, JSON, timeout,
   log mascarado, fallback e idempotência. O que acontece quando a
   BrasilAPI cai ou a IA responde fora do contrato.
5. **Requisitos:** funcional x não funcional, regra de negócio, critério
   de aceite, versão de requisito e rastreabilidade até o teste.
6. **Scrum e gestão:** história, tarefa, incidente, sprint, cerimônias
   registradas, prioridade, risco, dependência, WIP e prazo por demanda.
7. **Arquitetura e IA responsável:** estratégia → processo → dados →
   aplicação → tecnologia; score explicável e sugestão com revisão humana.

## Como explicar em 1 minuto
"Trabalhei em operação de validação de cadastro e criei automação para
medir fila e tempo de atendimento. Transformei esse problema num sistema:
o caso entra, a empresa é conferida em API pública, o prazo é calculado em
dias úteis com feriados, um score com motivos ordena a fila, a classificação
automática sugere a próxima ação em JSON validado e a pessoa decide, com
auditoria e relatórios em SQL de TMO, gargalo e retrabalho."

## Perguntas prováveis, resposta curta e verdadeira
- **Já usou ferramenta de quadro tipo Jira?** "Não profissionalmente.
  Estudei o conceito e reproduzi história, tarefa, incidente, sprint,
  cerimônias e quadro neste projeto."
- **Como o prazo é calculado?** "Dias úteis por urgência, pulando fim de
  semana e feriado nacional consultado na BrasilAPI. Tem teste disso."
- **E se a API externa cair?** "Timeout e log da chamada; o caso entra
  pendente de revalidação e a classificação cai para regras. Nada quebra."
- **A IA decide?** "Não. Ela sugere em JSON validado, com motivos. A pessoa
  aprova, rejeita ou pede correção, e a concordância vira indicador."
- **Como sabe onde a fila trava?** "Auditoria de cada mudança de etapa;
  o relatório de gargalo calcula o tempo médio parado em cada uma."
- **Sua experiência real?** "Dois anos de backoffice antifraude/KYC na AeC
  para o Nubank, com aplicação web de contagem de jobs e TMO reconhecida;
  ADS, pós-graduando Full Stack, JavaScript, Node, MySQL e GitHub."

## Checkpoint antes de avançar
- Rodar o projeto, abrir um caso e decidir falando o que acontece em cada passo.
- Explicar JOIN, GROUP BY, HAVING e subconsulta com uma consulta do arquivo.
- Explicar o score ponto a ponto, sem olhar a tela.
- Ler `docs/requisitos.md` e `docs/arquitetura.md` em voz alta uma vez.
