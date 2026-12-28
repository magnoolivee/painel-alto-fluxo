# Problema, requisitos e regras — Painel Alto Fluxo

## O problema, antes do código
Distribuidora vive de prazo: pedido entra, coleta, separa, expede e entrega.
Quando o planejamento ignora feriado, a demanda concentra na véspera e na
volta do feriado — e a conta aparece como hora extra, equipe trabalhando em
feriado e cliente esperando. Quem trabalha com estoque e expedição conhece
o filme: o mapa do dia sai na mão, a capacidade real da semana ninguém soma
e o estouro só aparece quando já estourou.

A solução: consultar os feriados nacionais numa API pública, cadastrar o
feriado local que a API não conhece e diluir as demandas nos dias úteis
respeitando capacidade das equipes, prioridade e prazo. Se não couber, o
sistema mostra o estouro em horas e sugere antecipar ou reforçar — em vez
de esconder o problema empurrando trabalho para o feriado.

## Requisitos funcionais
- **RF01** Consultar feriados nacionais na BrasilAPI
  (`/api/feriados/v1/{ano}`), por requisição, mostrando fonte, ano consultado e
  status da última sincronização. Cache local só se a API cair, com aviso
  na tela de que está usando cache.
- **RF02** Cadastrar feriado estadual/local manualmente, porque a API
  pública é nacional. A fonte de cada feriado fica registrada.
- **RF03** Diluir demandas nos dias úteis respeitando capacidade das
  equipes, prioridade e prazo. Nunca alocar em feriado ou fim de semana
  por padrão.
- **RF04** Mostrar o estouro quando não couber, em horas após o prazo, e
  sugerir antecipar, reforçar a equipe ou renegociar o prazo.
- **RF05** Alocação em feriado só como exceção aprovada por humano, com
  quem aprovou registrado e custo estimado visível. O custo da hora em
  feriado é parâmetro configurável da operação.
- **RF06** Classificar urgência e tipo da demanda (pedido, coleta,
  separação, expedição, entrega) em JSON estruturado validado. IA externa
  é opcional; fora do contrato ou sem chave, regras assumem e a origem
  fica registrada. Score de prioridade explicável, com motivos.
- **RF07** Quadro de trabalho com história, tarefa, incidente e melhoria,
  esforço em horas, prazo, dependências que sinalizam bloqueio e riscos
  com mitigação.
- **RF08** Sprints planejadas em dias úteis — capacidade real descontando
  feriado e fim de semana — e cerimônias registradas (planejamento,
  refinamento, diária, revisão, retrospectiva) com decisão e impedimento.
- **RF09** Relatórios em SQL: carga por dia, capacidade x demanda, custo
  de exceção, demandas em risco de prazo, erro de integração e próximos
  feriados.
- **RF10** Requisito com versão e rastreabilidade: requisito → demanda →
  teste → entrega, sem apagar a versão anterior.

## Requisitos não funcionais
- **RNF01** Página responsiva, tema escuro, proporcional à tela, legível
  no celular e no PC.
- **RNF02** Backend só com biblioteca padrão do Python: roda sem instalar nada.
- **RNF03** Falha da API de feriados não derruba o sistema: timeout, log
  da chamada com status HTTP real e cache local avisado na tela.
- **RNF04** Banco relacional com integridade referencial, restrições e
  índices; número do painel calculado em SQL ou pelo motor, nunca digitado.
- **RNF05** Economia é estimativa com a conta aberta: cenário de comparação
  declarado e custo da hora configurável, nunca salário presumido.
- **RNF06** Entrada do usuário escapada na tela (proteção básica contra XSS).

## Regras de negócio
- **RN01** Dia útil é segunda a sexta que não é feriado conhecido
  (nacional da API ou local manual).
- **RN02** A distribuição dilui o esforço pelos dias úteis até o prazo,
  respeitando a capacidade diária de cada equipe; prioridade maior aloca
  primeiro.
- **RN03** Feriado e fim de semana não recebem alocação por padrão.
  Exceção em feriado exige aprovação humana registrada e mostra o custo.
- **RN04** Se não couber até o prazo, o excesso aparece como estouro em
  horas após o prazo, com sugestão — nunca escondido em feriado.
- **RN05** A economia estimada compara com o cenário de executar
  concentrado nos últimos dias antes do prazo, ignorando feriado: horas
  que cairiam em feriado/fim de semana x custo configurável da hora.
- **RN06** Classificação automática só vale em JSON estruturado validado;
  fora do contrato, regras assumem e a origem fica registrada.
- **RN07** Toda mudança de etapa grava auditoria; toda chamada à API de
  feriados grava log com status HTTP e duração.
- **RN08** Mudança de requisito cria versão nova com motivo; a anterior
  continua consultável.

## Critérios de aceite (exemplos)
```gherkin
Cenário: feriado nacional fora da distribuição
  Dado um feriado nacional retornado pela BrasilAPI
  Quando o motor distribuir as demandas da semana
  Então nenhuma hora é alocada nesse dia
  E o calendário mostra o nome do feriado e a fonte

Cenário: API de feriados fora do ar
  Dado que a BrasilAPI não respondeu
  Quando a tela carregar
  Então o sistema usa o cache local
  E avisa na tela que está usando cache, com o status da última sincronização

Cenário: demanda não cabe até o prazo
  Dado esforço maior que a capacidade dos dias úteis até o prazo
  Quando o motor distribuir
  Então o estouro aparece em horas após o prazo
  E a sugestão é antecipar, reforçar ou renegociar

Cenário: exceção em feriado
  Dado uma demanda que só fecha trabalhando no feriado
  Quando uma pessoa aprovar a exceção registrando o nome
  Então a alocação em feriado aparece com o custo estimado
```

## Fluxo do processo
```text
Feriados consultados (API pública + cadastro local)
-> demanda entra e é classificada -> score de prioridade com motivos
-> motor dilui nos dias úteis pela capacidade das equipes
-> calendário mostra carga, feriado e estouro -> pessoa ajusta ou aprova exceção
-> relatórios: carga, custo evitado, risco de prazo e erro de integração

Entrega do sistema: refinamento -> planejamento da sprint em dias úteis
-> diária -> revisão com a operação -> retrospectiva (cerimônias registradas)
```
