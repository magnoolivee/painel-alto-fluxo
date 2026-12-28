# Painel Alto Fluxo

Distribui pedidos e expedição nos dias úteis, para a equipe não precisar
trabalhar em feriado.

**Demonstração:** https://magnoolivee.github.io/painel-alto-fluxo/

<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">

## Como funciona

1. Os feriados nacionais são consultados ao vivo na BrasilAPI.
2. Cada demanda recebe classificação e pontuação de prioridade, com os motivos.
3. O esforço é diluído pelos dias úteis até o prazo, respeitando a
   capacidade de cada equipe.
4. Se não couber, o estouro aparece em horas. Trabalhar em feriado só com
   exceção aprovada, e o custo fica visível.

A economia é mostrada com a conta aberta: horas de feriado evitadas × custo
da hora, que é configurável. Feriado estadual ou local pode ser cadastrado
manualmente, porque a BrasilAPI cobre só os nacionais.

## Rodar localmente

```bash
python3 app.py                  # http://localhost:8000
python3 -m unittest discover tests
```

Sem instalar nada: Python 3 e SQLite. A classificação usa Gemini quando há
chave configurada e regras locais quando não há, sempre registrando a origem.

## Tecnologias

Python 3 · SQLite/SQL · HTML, CSS e JavaScript · BrasilAPI

Detalhes: [requisitos](docs/requisitos.md) ·
[arquitetura](docs/arquitetura.md) · [roadmap](ROADMAP.md)
