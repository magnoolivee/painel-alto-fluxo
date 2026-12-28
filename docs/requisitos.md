# Requisitos, regras de negócio e fluxo

## Problema do negócio
Demandas chegam por vários canais, ninguém sabe prioridade, prazo, dono nem
o que está bloqueado. A solução traduz isso em um quadro único com sprint,
riscos e indicadores.

## Requisitos funcionais
- **RF01** Cadastrar demanda (história, tarefa, incidente ou melhoria) com
  título, descrição, critério de aceite, prioridade, pontos e responsável.
- **RF02** Mover demanda no quadro Scrum: backlog → a fazer → fazendo →
  revisão → concluído.
- **RF03** Dashboard da sprint ativa com agregações SQL (totais, pontos,
  percentual concluído, incidentes críticos, bloqueios).
- **RF04** Registrar riscos com probabilidade, impacto e mitigação.
- **RF05** Registrar dependências entre demandas e sinalizar bloqueios.
- **RF06** Consumir a API pública do GitHub e listar repositórios recentes.

## Requisitos não funcionais
- **RNF01** Página responsiva, tema escuro, legível no celular e no PC.
- **RNF02** Backend sem dependências externas (só Python padrão), fácil de rodar.
- **RNF03** Banco relacional com integridade referencial (FK ativas).
- **RNF04** Falha da API externa não quebra a página: mostra aviso.
- **RNF05** Entrada do usuário escapada na tela (proteção básica contra XSS).

## Regras de negócio
1. Toda demanda nasce no backlog e tem tipo e prioridade.
2. Incidente crítico aberto aparece no indicador principal até concluir.
3. Demanda com dependência não concluída é considerada bloqueada.
4. Percentual da sprint é calculado do banco, nunca digitado.
5. IA pode sugerir prioridade, mas quem decide é uma pessoa (revisão humana).

## Fluxo do processo
```text
Negócio pede -> Analista levanta requisito -> Refinamento (critério de aceite)
-> Planejamento da sprint (prioridade, pontos, dependências, riscos)
-> Diária (o que fiz, o que farei, bloqueios) -> Desenvolvimento
-> Revisão com o negócio -> Concluído -> Retrospectiva (melhorar o processo)
```
