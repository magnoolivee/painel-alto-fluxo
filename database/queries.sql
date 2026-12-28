-- Consultas SQL demonstradas no dashboard (a vaga pede: consultas, junções,
-- filtros, agregações, subconsultas e análise de dados)

-- 1) JOIN + filtro: demandas da sprint ativa com responsável
SELECT d.id, d.titulo, d.tipo, d.prioridade, d.status, u.nome AS responsavel, s.nome AS sprint
FROM demandas d
JOIN sprints s ON s.id = d.sprint_id
LEFT JOIN usuarios u ON u.id = d.responsavel_id
WHERE s.status = 'ativa'
ORDER BY CASE d.prioridade WHEN 'critica' THEN 0 WHEN 'alta' THEN 1 WHEN 'media' THEN 2 ELSE 3 END;

-- 2) Agregação GROUP BY: quantas demandas e pontos por status (quadro)
SELECT status, COUNT(*) AS total, SUM(pontos) AS pontos
FROM demandas GROUP BY status;

-- 3) Agregação por responsável: carga de trabalho da equipe
SELECT u.nome, COUNT(d.id) AS demandas, COALESCE(SUM(d.pontos),0) AS pontos
FROM usuarios u LEFT JOIN demandas d ON d.responsavel_id = u.id AND d.status <> 'concluido'
GROUP BY u.nome ORDER BY pontos DESC;

-- 4) Subconsulta: demandas com pontos acima da média (maior esforço)
SELECT titulo, pontos FROM demandas
WHERE pontos > (SELECT AVG(pontos) FROM demandas)
ORDER BY pontos DESC;

-- 5) Subconsulta NOT EXISTS: demandas bloqueadas por dependência não concluída
SELECT d.titulo FROM demandas d
WHERE EXISTS (
  SELECT 1 FROM dependencias dep
  JOIN demandas base ON base.id = dep.depende_de_id
  WHERE dep.demanda_id = d.id AND base.status <> 'concluido'
);

-- 6) Filtro + agregação: incidentes críticos abertos (gestão de incidentes)
SELECT COUNT(*) AS incidentes_criticos_abertos FROM demandas
WHERE tipo = 'incidente' AND prioridade = 'critica' AND status <> 'concluido';

-- 7) Análise: percentual concluído da sprint ativa
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) AS concluidas,
  ROUND(100.0 * SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) / COUNT(*), 1) AS percentual
FROM demandas d JOIN sprints s ON s.id = d.sprint_id
WHERE s.status = 'ativa';
