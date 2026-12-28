-- Prova de fogo do SQL: 5 consultas que o gestor pede na segunda de manhã

-- 1) Ranking de clientes com mais demandas abertas no mês
SELECT c.razao_social, COUNT(*) AS demandas_abertas
FROM demandas d
JOIN clientes c ON c.id = d.cliente_id
WHERE d.status IN ('ABERTA','EM_ANDAMENTO')
  AND strftime('%Y-%m', d.data_abertura) = strftime('%Y-%m','now')
GROUP BY c.razao_social
ORDER BY demandas_abertas DESC;

-- 2) Taxa de erro das integrações externas por dia (CASE WHEN no status HTTP)
SELECT date(criado_em) AS dia,
       COUNT(*) AS chamadas,
       SUM(CASE WHEN status_http >= 400 OR status_http = 0 THEN 1 ELSE 0 END) AS erros,
       ROUND(100.0 * SUM(CASE WHEN status_http >= 400 OR status_http = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS taxa_erro_pct
FROM logs_integracao
GROUP BY date(criado_em)
ORDER BY dia DESC;

-- 3) Tempo médio (horas) que uma demanda fica parada em cada status
SELECT h.status_para AS status,
       ROUND(AVG((julianday(COALESCE(prox.alterado_em, CURRENT_TIMESTAMP)) - julianday(h.alterado_em)) * 24), 2) AS horas_medias
FROM historico_status h
LEFT JOIN historico_status prox
       ON prox.demanda_id = h.demanda_id
      AND prox.id = (SELECT MIN(id) FROM historico_status WHERE demanda_id = h.demanda_id AND id > h.id)
JOIN demandas d ON d.id = h.demanda_id
GROUP BY h.status_para
ORDER BY horas_medias DESC;

-- 4) Demandas estourando o prazo de entrega hoje (ou já estouradas e abertas)
SELECT d.id, c.razao_social, d.categoria, d.urgencia, d.data_previsao_entrega
FROM demandas d
JOIN clientes c ON c.id = d.cliente_id
WHERE d.status IN ('ABERTA','EM_ANDAMENTO')
  AND d.data_previsao_entrega <= date('now')
ORDER BY d.data_previsao_entrega;

-- 5) Clientes que abriram demanda urgente mas nunca tiveram uma concluída
SELECT c.razao_social
FROM clientes c
WHERE c.id IN (SELECT cliente_id FROM demandas WHERE urgencia = 'Alta')
  AND c.id NOT IN (SELECT cliente_id FROM demandas WHERE status = 'CONCLUIDA');
