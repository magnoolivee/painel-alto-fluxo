# Roteiro de estudo — Painel Alto Fluxo

Regra: só afirmar o que você consegue explicar. O que ainda não domina,
diga "estou estudando e já apliquei neste projeto".

## Aprender primeiro, nesta ordem
1. **O problema em 1 minuto:** distribuidora concentra expedição na
   véspera, paga equipe em feriado e estoura prazo. O sistema consulta os
   feriados numa API pública e dilui a demanda nos dias úteis pela
   capacidade das equipes.
2. **O motor de distribuição:** janela de dias úteis até o prazo, meta de
   horas por dia, capacidade por equipe, prioridade alocando primeiro,
   estouro em horas e exceção de feriado só aprovada com custo.
3. **API pública de verdade:** requisição à BrasilAPI de feriados,
   fonte/ano/última sincronização na tela, cache só se a API cair, log com
   status HTTP, e feriado local manual porque a API é nacional.
4. **SQL:** JOIN, GROUP BY, HAVING, subconsulta, CASE WHEN e janela nas
   consultas de `database/queries.sql`, principalmente carga por dia.
5. **Modelagem relacional:** PK, FK, CHECK, UNIQUE e índice; por que
   alocação, feriado, auditoria e log são tabelas separadas.
6. **Requisitos e Scrum:** funcional x não funcional, regra de negócio,
   critério de aceite, rastreabilidade, sprint em dias úteis e cerimônias
   registradas com decisão e impedimento.
7. **Arquitetura e IA responsável:** estratégia → processo → dados →
   aplicação → tecnologia; classificação em JSON validado com fallback e
   score com motivos, pessoa aprovando exceção.

## Como explicar em 1 minuto
"É um projeto acadêmico sobre o custo de concentrar demanda na
véspera do feriado, com dados fictícios. Sistema que consulta os feriados nacionais
numa API pública, cadastra o feriado local manual e dilui pedidos e
expedição nos dias úteis pela capacidade das equipes. Se não couber, ele
mostra o estouro em horas; trabalhar em feriado só como exceção aprovada,
com o custo estimado na tela. A economia compara com executar concentrado
nos últimos dias, com a conta aberta."

## Perguntas prováveis, resposta curta e verdadeira
- **A API é real mesmo?** "É. A página e o backend chamam a BrasilAPI de
  feriados por requisição, mostram fonte, ano e última sincronização, e o log
  guarda o status HTTP de cada chamada. Cache só se a API cair, avisado."
- **E feriado da cidade/estado?** "A API é nacional, então feriado local
  entra manual, com a fonte registrada. Deixo isso honesto na tela."
- **Como a economia é calculada?** "Comparo com executar concentrado nos
  últimos dias antes do prazo: as horas que cairiam em feriado ou fim de
  semana, vezes o custo da hora configurável. É estimativa, conta aberta."
- **E se não couber?** "Aparece o estouro em horas após o prazo, com
  sugestão de antecipar, reforçar ou renegociar. Não escondo em feriado."
- **A IA decide?** "Não. Ela classifica urgência e tipo em JSON validado,
  com fallback por regras. Exceção em feriado só pessoa aprova."
- **Sua experiência real?** "Analista de estoque com WMS, expedição,
  planejamento e estratégia de entrega; antes, backoffice antifraude/KYC
  com automação de fila e TMO reconhecida. ADS e pós-graduando Full Stack."

## Checkpoint antes de avançar
- Rodar o projeto, criar uma demanda e explicar onde as horas caíram.
- Explicar o motor: janela, meta por dia, capacidade e estouro.
- Explicar JOIN, GROUP BY, HAVING e subconsulta com uma consulta do arquivo.
- Mostrar a chamada real de feriados e o que acontece se a API cair.
