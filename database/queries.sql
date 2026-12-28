-- Consultas SQL da operação de expedição. Alimentam a tela e os
-- relatórios do gestor: junção, filtro, agregação, HAVING, subconsulta,
-- CASE WHEN e função de janela.

-- 1) Carga por dia: horas alocadas x capacidade, marcando feriado
SELECT a.data,
       CASE WHEN f.id IS NOT NULL THEN 'feriado: ' || f.nome
            WHEN CAST(strftime('%w', a.data) AS INTEGER) IN (0,6) THEN 'fim de semana'
            ELSE 'dia útil' END AS tipo_dia,
       ROUND(SUM(a.horas), 1) AS horas_alocadas,
       (SELECT ROUND(SUM(capacidade_horas_dia), 1) FROM equipes) AS capacidade_dia,
       ROUND(SUM(a.custo_estimado), 2) AS custo_excecao
FROM alocacoes a
LEFT JOIN feriados f ON f.data = a.data
GROUP BY a.data
ORDER BY a.data;

-- 2) Carga por equipe: demanda aberta, esforço e capacidade diária
SELECT e.nome AS equipe, e.capacidade_horas_dia,
       COUNT(d.id) AS demandas_abertas,
       COALESCE(ROUND(SUM(d.esforco_horas), 1), 0) AS esforco_aberto_horas
FROM equipes e
LEFT JOIN demandas d ON d.equipe_id = e.id AND d.status <> 'concluido'
GROUP BY e.id, e.nome, e.capacidade_horas_dia
ORDER BY esforco_aberto_horas DESC;

-- 3) HAVING: equipe com esforço aberto acima de 3 dias de capacidade
SELECT e.nome AS equipe, ROUND(SUM(d.esforco_horas), 1) AS esforco,
       e.capacidade_horas_dia
FROM equipes e
JOIN demandas d ON d.equipe_id = e.id AND d.status <> 'concluido'
GROUP BY e.id, e.nome, e.capacidade_horas_dia
HAVING SUM(d.esforco_horas) > e.capacidade_horas_dia * 3;

-- 4) Demandas em risco de prazo: esforço maior que a capacidade até o prazo
--    (subconsulta de capacidade, feriado/fim de semana fora da conta no motor)
SELECT d.titulo, d.prioridade, d.esforco_horas, d.prazo, e.nome AS equipe,
       (SELECT ROUND(SUM(capacidade_horas_dia), 1) FROM equipes) AS capacidade_total_dia
FROM demandas d
LEFT JOIN equipes e ON e.id = d.equipe_id
WHERE d.status <> 'concluido' AND d.prazo <= date('now', '+3 days')
ORDER BY d.prazo, d.score DESC;

-- 5) Horas em feriado (só exceção aprovada) e custo estimado
SELECT COUNT(*) AS alocacoes_em_feriado,
       COALESCE(ROUND(SUM(horas), 1), 0) AS horas_em_feriado,
       COALESCE(ROUND(SUM(custo_estimado), 2), 0) AS custo_estimado
FROM alocacoes
WHERE em_feriado = 1;

-- 6) Fila por score com posição (função de janela)
SELECT posicao, titulo, operacao, prioridade, esforco_horas, prazo, score
FROM (
  SELECT ROW_NUMBER() OVER (ORDER BY score DESC, prazo) AS posicao,
         titulo, operacao, prioridade, esforco_horas, prazo, score
  FROM demandas
  WHERE status <> 'concluido'
)
ORDER BY posicao;

-- 7) Bloqueadas por dependência não concluída (subconsulta EXISTS)
SELECT d.titulo FROM demandas d
WHERE EXISTS (
  SELECT 1 FROM dependencias dep
  JOIN demandas base ON base.id = dep.depende_de_id
  WHERE dep.demanda_id = d.id AND base.status <> 'concluido'
);

-- 8) Esforço acima da média (subconsulta)
SELECT titulo, esforco_horas FROM demandas
WHERE esforco_horas > (SELECT AVG(esforco_horas) FROM demandas)
ORDER BY esforco_horas DESC;

-- 9) Sprint: capacidade real em dias úteis descontando feriado
SELECT s.nome, s.inicio, s.fim, s.status,
       COUNT(d.id) AS demandas,
       SUM(CASE WHEN d.status = 'concluido' THEN 1 ELSE 0 END) AS concluidas,
       COALESCE(ROUND(SUM(d.esforco_horas), 1), 0) AS esforco_horas
FROM sprints s
LEFT JOIN demandas d ON d.sprint_id = s.id
GROUP BY s.id
ORDER BY s.inicio;

-- 10) Taxa de erro das integrações por dia (CASE WHEN no status HTTP)
SELECT date(criado_em) AS dia, servico, COUNT(*) AS chamadas,
       SUM(CASE WHEN status_http >= 400 OR status_http = 0 THEN 1 ELSE 0 END) AS erros,
       ROUND(AVG(duracao_ms), 0) AS duracao_media_ms
FROM logs_integracao
GROUP BY date(criado_em), servico
ORDER BY dia DESC, servico;

-- 11) Rastreabilidade: requisito -> demanda -> teste -> entrega
SELECT r.codigo, r.descricao AS requisito, r.versao_atual,
       d.titulo AS demanda, d.status AS status_demanda,
       t.teste, t.entrega, t.status AS status_rastreio
FROM rastreabilidade t
JOIN requisitos r ON r.id = t.requisito_id
JOIN demandas d ON d.id = t.demanda_id
ORDER BY r.codigo;

-- 12) Próximos feriados conhecidos (API nacional + cadastro manual)
SELECT data, nome, tipo, fonte FROM feriados
WHERE data >= date('now')
ORDER BY data
LIMIT 10;
