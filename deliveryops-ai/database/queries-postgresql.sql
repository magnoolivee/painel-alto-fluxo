-- SQL analitico do dashboard (PostgreSQL)
-- 1) Carga aberta por responsavel (GROUP BY + filtro)
SELECT COALESCE(assignee,'sem responsavel') AS responsavel, COUNT(*) AS abertas
FROM demands WHERE status <> 'CONCLUIDO' GROUP BY assignee ORDER BY abertas DESC;
-- 2) Responsaveis sobrecarregados (HAVING)
SELECT assignee, COUNT(*) AS abertas FROM demands
WHERE status <> 'CONCLUIDO' AND assignee IS NOT NULL
GROUP BY assignee HAVING COUNT(*) >= 4;
-- 3) Demandas em fila sobrecarregada (subconsulta correlacionada, usada no backend)
SELECT COUNT(*) FROM demands d WHERE d.status <> 'CONCLUIDO'
AND (SELECT COUNT(*) FROM demands o WHERE o.assignee = d.assignee AND o.status <> 'CONCLUIDO') >= 4;
-- 4) Demandas por sprint e status (JOIN)
SELECT s.name AS sprint, d.status, COUNT(*) AS total
FROM demands d JOIN sprints s ON s.id = d.sprint_id GROUP BY s.name, d.status ORDER BY s.name, d.status;
-- 5) Incidentes criticos abertos ha mais de 3 dias
SELECT id, title, assignee, created_at FROM demands
WHERE type='INCIDENTE' AND priority='CRITICA' AND status <> 'CONCLUIDO'
AND created_at < now() - interval '3 days' ORDER BY created_at;
