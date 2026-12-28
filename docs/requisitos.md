# Problema, requisitos e regras — Painel Alto Fluxo

## O problema, antes do código
Operação de validação de alto fluxo recebe cadastro o dia inteiro. Sem
sistema, ninguém sabe ao mesmo tempo: qual caso ameaça o prazo, qual tem
risco de documento/empresa, quem está sobrecarregado e quanto tempo cada
atendimento leva. O resultado conhecido de quem viveu a fila: prazo
estoura, retrabalho volta sem registro e a decisão não deixa rastro.

A solução traduz isso num fluxo único: caso entra → empresa é conferida →
prazo é calculado → risco é pontuado com motivos → fila é distribuída →
pessoa decide → tudo fica auditado e medido.

## Requisitos funcionais
- **RF01** Receber caso de validação e conferir a empresa em API pública
  (BrasilAPI, CNPJ). Empresa baixada/inativa não entra na fila; a rejeição
  fica registrada e auditada.
- **RF02** Calcular o prazo em dias úteis, descontando fim de semana e
  feriado nacional (BrasilAPI, feriados do ano).
- **RF03** Classificar o caso (categoria, urgência, próxima ação, motivos)
  em JSON estruturado validado. IA externa é opcional; fora do contrato ou
  sem chave, o classificador por regras assume e a origem fica gravada.
- **RF04** Ordenar a fila por score explicável de risco, prazo e carga.
  Todo ponto do score tem motivo em texto. A automação sugere; a pessoa decide.
- **RF05** Distribuir o caso por habilidade e menor carga, respeitando o
  limite de trabalho em andamento (WIP) de cada pessoa.
- **RF06** Registrar a decisão humana (aprovar, rejeitar, pedir correção)
  e comparar com a sugestão, alimentando o indicador de concordância.
- **RF07** Quadro de trabalho com história, tarefa, incidente e melhoria:
  backlog → a fazer → fazendo → revisão → concluído, com prazo por demanda,
  dependências que sinalizam bloqueio e riscos com mitigação.
- **RF08** Sprints com meta e cronograma, e cerimônias registradas
  (planejamento, refinamento, diária, revisão, retrospectiva) com decisão
  e impedimento ligados à sprint.
- **RF09** Relatórios da operação em SQL: TMO por analista, gargalo por
  etapa, SLA estourando, erro de integração, carga acima do WIP e
  empresa reincidente sem conclusão.
- **RF10** Requisito com versão e rastreabilidade: requisito → demanda →
  teste → entrega, sem apagar a versão anterior.

## Requisitos não funcionais
- **RNF01** Página responsiva, tema escuro, proporcional à tela, legível
  no celular e no PC.
- **RNF02** Backend só com biblioteca padrão do Python: roda sem instalar nada.
- **RNF03** Falha de API externa não derruba o sistema: timeout, log
  mascarado da chamada e caminho de fallback (revalidação ou regras).
- **RNF04** Só dado fictício ou mascarado na demonstração; CNPJ mascarado
  na tela e nos logs.
- **RNF05** Banco relacional com integridade referencial, restrições e
  índices; número do painel calculado em SQL, nunca digitado.
- **RNF06** Entrada do usuário escapada na tela (proteção básica contra XSS)
  e envio repetido do mesmo caso não duplica (chave de idempotência).

## Regras de negócio
- **RN01** Empresa com situação cadastral diferente de ATIVA não entra na
  fila; o caso nasce rejeitado, com auditoria e log da consulta.
- **RN02** SLA por urgência: Alta 2 dias úteis, Média 5, Baixa 10.
  Dia útil exclui sábado, domingo e feriado nacional.
- **RN03** Classificação automática só vale em JSON estruturado validado
  (categoria, urgência, próxima ação e motivos). Fora do contrato, regras assumem.
- **RN04** Score de risco é explicável: urgência, situação da empresa,
  documento divergente, tentativas repetidas, duplicidade, prazo e carga
  somam pontos sempre com motivo legível.
- **RN05** Quem passou do limite de WIP não recebe caso novo.
- **RN06** Pedir correção conta retrabalho e devolve o caso para a fila;
  aprovar/rejeitar conclui e fecha o tempo de atendimento (TMO).
- **RN07** Toda mudança de etapa grava auditoria: quem mudou, de onde
  para onde e quando. Toda integração externa grava log mascarado.
- **RN08** Mudança de requisito cria versão nova com motivo; a anterior
  continua consultável.

## Critérios de aceite (exemplos)
```gherkin
Cenário: empresa baixada é rejeitada
  Dado um caso com CNPJ de empresa baixada
  Quando a consulta cadastral responder a situação
  Então o caso nasce rejeitado e auditado
  E a fila não recebe o caso

Cenário: prazo urgente pula feriado e fim de semana
  Dado um caso urgente aberto na sexta-feira, com feriado na segunda
  Quando o prazo de 2 dias úteis for calculado
  Então a previsão cai na quarta-feira

Cenário: classificação fora do JSON
  Dado que a IA respondeu texto solto
  Quando a validação do contrato falhar
  Então o classificador por regras assume
  E a origem da classificação fica registrada no caso

Cenário: envio repetido não duplica
  Dado um caso já criado com uma chave de idempotência
  Quando o mesmo envio chegar de novo
  Então o sistema devolve o caso existente, sem criar outro
```

## Fluxo do processo
```text
Caso entra -> empresa conferida (API pública) -> classificação e próxima ação
-> prazo em dias úteis -> score com motivos -> distribuição por carga/habilidade
-> pessoa decide (aprova, rejeita ou pede correção) -> auditoria e TMO
-> relatórios: gargalo, SLA, retrabalho e qualidade da sugestão

Entrega do sistema: refinamento -> planejamento da sprint -> diária
-> revisão com a operação -> retrospectiva (cerimônias registradas)
```
