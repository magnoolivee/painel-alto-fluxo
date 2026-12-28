# Painel Alto Fluxo

Distribuidora que concentra expedição em cima do prazo paga equipe em
feriado. Este sistema dilui as demandas nos dias úteis para evitar isso.

## Demonstração
▶ https://magnoolivee.github.io/painel-alto-fluxo/

<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">

## Como funciona
- Feriados nacionais ao vivo da BrasilAPI, com fonte e última sincronização
- Feriado local manual, porque a API é nacional
- Motor dilui cada demanda nos dias úteis, pela capacidade das equipes
- Se não couber, mostra o estouro em horas — não esconde em feriado
- Trabalhar em feriado só como exceção aprovada, com custo visível

## O que ele mostra
- Economia estimada com a conta aberta (horas evitadas × custo configurável)
- Classificação automática com score de prioridade e motivos
- Quadro de trabalho, sprints em dias úteis e cerimônias registradas
- Requisitos versionados com rastreabilidade e relatórios em SQL
- Mapa de arquitetura ligado às telas e tabelas

## Como rodar
```bash
python3 app.py   # http://localhost:8000, sem instalar nada
python3 -m unittest discover tests
```

## Tecnologias
Python 3 · SQLite/SQL · HTML/CSS/JavaScript · BrasilAPI · Gemini opcional

Detalhe técnico: [docs/requisitos.md](docs/requisitos.md) ·
[docs/arquitetura.md](docs/arquitetura.md) · [ROADMAP.md](ROADMAP.md)
