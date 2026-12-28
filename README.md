# Painel Alto Fluxo

Projeto acadêmico para praticar desenvolvimento web com um problema de
planejamento: como distribuir demandas pelos dias úteis sem cair em
feriado, com os feriados nacionais consultados por requisição da BrasilAPI. O 
consumo da api é real, mas parte
 da economia mostrada é uma estimativa com dados fictícios.

**Demonstração:** https://magnoolivee.github.io/painel-alto-fluxo/

<img src="docs/demo.svg" alt="Demonstração do Painel Alto Fluxo" width="600">

## Como funciona

1. Os feriados nacionais são consultados por requisição à BrasilAPI.
2. Cada demanda recebe classificação e pontuação de prioridade, com os motivos.
3. O esforço é diluído pelos dias úteis até o prazo, respeitando a
   capacidade de cada equipe.
4. Se não couber, o estouro aparece em horas. Trabalhar em feriado só com
   exceção aprovada, e o custo fica visível.

A economia aparece com a conta do lado: horas de feriado evitadas × custo
da hora, que dá para configurar. Feriado estadual ou local pode ser cadastrado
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
