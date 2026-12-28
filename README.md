# Painel Alto Fluxo

## Link da página de demonstração
▶ https://magnoolivee.github.io/painel-alto-fluxo/

## O projeto funcionando
<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">

Operação de validação de alto fluxo perde prazo e qualidade quando ninguém
enxerga, ao mesmo tempo, risco, prazo e carga da equipe. O Painel Alto Fluxo
recebe o caso, confere a empresa em API pública, calcula o prazo em dias
úteis com feriados, ordena a fila por um score de risco explicável e deixa a
decisão com a pessoa — com auditoria de cada passo.

Nasceu de experiência real em operação de validação e automação de filas:
contar o que entra, medir tempo de atendimento e atacar primeiro o caso que
ameaça prazo e cliente.

## Como funciona
- **Fila de validação:** caso entra com CNPJ e descrição; a empresa é
  conferida na BrasilAPI (empresa baixada não entra na fila), feriados
  nacionais entram no cálculo do prazo e a classificação automática sugere
  categoria, urgência e próxima ação em JSON validado — sem chave de IA ou
  fora do contrato, regras assumem e a origem fica registrada.
- **Score explicável:** urgência, situação da empresa, documento divergente,
  tentativas, duplicidade, prazo e carga somam pontos sempre com motivo em
  texto. A fila "atacar primeiro" é ordenada por ele.
- **Decisão humana com feedback:** aprovar, rejeitar ou pedir correção
  (retrabalho contado) fecha o tempo de atendimento e alimenta o indicador
  de concordância com a sugestão.
- **Quadro de trabalho:** história, tarefa, incidente e melhoria, com prazo,
  dependências que sinalizam bloqueio, riscos com mitigação e distribuição
  por habilidade e carga respeitando limite de WIP.
- **Sprints e cerimônias registradas:** planejamento, refinamento, diária,
  revisão e retrospectiva com decisão e impedimento ligados à sprint.
- **Requisitos com rastreabilidade:** requisito → demanda → teste → entrega,
  com versão e motivo de cada mudança.
- **Relatórios em SQL:** TMO por analista, gargalo por etapa, SLA
  estourando, erro de integração, carga acima do WIP e reincidência.
- **Mapa de arquitetura clicável:** estratégia → processo → dados →
  aplicação → tecnologia, cada camada apontando onde aparece no sistema.

## Decisões de projeto
- **API externa pode cair:** timeout, log mascarado de cada chamada e
  fallback (revalidação ou regras) mantêm o sistema de pé.
- **IA com contrato, não texto solto:** resposta fora do JSON validado é
  descartada; a automação sugere, a pessoa decide.
- **Número vem do banco:** indicadores e relatórios são consultas SQL
  (junção, agregação, HAVING, subconsulta, janela) sobre o modelo
  relacional — nunca digitados na tela.
- **Envio repetido não duplica:** chave de idempotência na abertura do caso.
- **Problema antes do código:** requisitos, regras, critérios de aceite e
  arquitetura documentados em `docs/`.

## Como rodar
```bash
python3 app.py
# abrir http://localhost:8000
```
Só Python 3, sem instalar nada. O banco SQLite é criado e populado com dados
fictícios na primeira execução. Testes: `python3 -m unittest discover tests`.
IA externa é opcional: `GEMINI_API_KEY=... python3 app.py`.

O `index.html` da raiz é a demonstração pública: mesma fila, quadro, mapa e
consulta ao vivo à BrasilAPI, com dados fictícios no navegador.

## Estrutura
```text
app.py                  backend + API REST + integração + classificação
static/                 tela do sistema (HTML, CSS tema escuro, JavaScript)
index.html              demonstração pública (GitHub Pages)
database/schema.sql     modelo relacional (FK, CHECK, índices)
database/queries.sql    consultas SQL dos relatórios
docs/                   problema, requisitos, regras e arquitetura
tests/test_app.py       testes automatizados
motor-regras/           motor de validação que deu origem à fila atual
deliveryops-ai/         evolução em Java/Spring, PostgreSQL e React/TypeScript
```

## Evolução
A mesma arquitetura em Java/Spring Boot, PostgreSQL e React/TypeScript está
em `deliveryops-ai/`; autenticação com papéis e deploy em nuvem são o passo
seguinte, sem mudar o fluxo da operação.

## Tecnologias
Python 3 (biblioteca padrão), SQLite/SQL, HTML, CSS, JavaScript, HTTP/JSON,
BrasilAPI pública e Gemini opcional com contrato JSON.
