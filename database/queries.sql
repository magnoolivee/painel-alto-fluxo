-- Consultas SQL da operação. São as mesmas ideias que alimentam a tela
-- e os relatórios do gestor: junção, filtro, agregação, HAVING,
-- subconsulta, CASE WHEN e função de janela.

-- 1) JOIN + filtro: demandas da sprint ativa com responsável e prazo
SELECT d.id, d.titulo, d.tipo, d.prioridade, d.status, d.prazo,
       u.nome AS responsavel, s.nome AS sprint
FROM demandas d
JOIN sprints s ON s.id = d.sprint_id
LEFT JOIN usuarios u ON u.id = d.responsavel_id
WHERE s.status = 'ativa'
ORDER BY CASE d.prioridade WHEN 'critica' THEN 0 WHEN 'alta' THEN 1
         WHEN 'media' THEN 2 ELSE 3 END, d.prazo;

-- 2) Agregação GROUP BY: quantas demandas e pontos por status (quadro)
SELECT status, COUNT(*) AS total, SUM(pontos) AS pontos
FROM demandas GROUP BY status;

-- 3) Carga da equipe: LEFT JOIN + GROUP BY, quem está com o quê aberto
SELECT u.nome, u.habilidade, u.limite_wip,
       COUNT(d.id) AS demandas_abertas,
       COALESCE(SUM(d.pontos), 0) AS pontos
FROM usuarios u
LEFT JOIN demandas d ON d.responsavel_id = u.id AND d.status <> 'concluido'
GROUP BY u.id, u.nome, u.habilidade, u.limite_wip
ORDER BY demandas_abertas DESC;

-- 4) HAVING: só quem passou do limite de trabalho em andamento (WIP)
SELECT u.nome, COUNT(d.id) AS abertas, u.limite_wip
FROM usuarios u
JOIN demandas d ON d.responsavel_id = u.id AND d.status <> 'concluido'
GROUP BY u.id, u.nome, u.limite_wip
HAVING COUNT(d.id) > u.limite_wip;

-- 5) Subconsulta: demandas com pontos acima da média (maior esforço)
SELECT titulo, pontos FROM demandas
WHERE pontos > (SELECT AVG(pontos) FROM demandas)
ORDER BY pontos DESC;

-- 6) Subconsulta EXISTS: bloqueadas por dependência não concluída
SELECT d.titulo FROM demandas d
WHERE EXISTS (
  SELECT 1 FROM dependencias dep
  JOIN demandas base ON base.id = dep.depende_de_id
  WHERE dep.demanda_id = d.id AND base.status <> 'concluido'
);

-- 7) Fila "atacar primeiro": janela ordena casos abertos pelo score
SELECT posicao, caso_id, empresa, score, urgencia, prazo, responsavel
FROM (
  SELECT ROW_NUMBER() OVER (ORDER BY c.score DESC, c.prazo) AS posicao,
         c.id AS caso_id, cl.razao_social AS empresa, c.score,
         c.urgencia, c.prazo, u.nome AS responsavel
  FROM casos_validacao c
  JOIN demandas d ON d.id = c.demanda_id
  LEFT JOIN clientes cl ON cl.id = c.cliente_id
  LEFT JOIN usuarios u ON u.id = d.responsavel_id
  WHERE d.status <> 'concluido' AND c.concluido_em IS NULL
)
ORDER BY posicao;

-- 8) SLA estourando: caso aberto com prazo vencido ou vencendo hoje
SELECT c.id AS caso_id, cl.razao_social AS empresa, c.urgencia,
       c.prazo, c.score, u.nome AS responsavel
FROM casos_validacao c
JOIN demandas d ON d.id = c.demanda_id
LEFT JOIN clientes cl ON cl.id = c.cliente_id
LEFT JOIN usuarios u ON u.id = d.responsavel_id
WHERE c.concluido_em IS NULL AND c.prazo <= date('now')
ORDER BY c.prazo, c.score DESC;

-- 9) TMO: tempo médio de atendimento (minutos) dos casos concluídos,
--    por analista. É a métrica que a operação acompanha todo dia.
SELECT u.nome AS analista, COUNT(*) AS casos_concluidos,
       ROUND(AVG((julianday(c.concluido_em) - julianday(c.iniciado_em)) * 24 * 60), 1)
         AS tmo_minutos,
       SUM(c.retrabalho) AS retrabalhos
FROM casos_validacao c
JOIN demandas d ON d.id = c.demanda_id
LEFT JOIN usuarios u ON u.id = d.responsavel_id
WHERE c.concluido_em IS NOT NULL
GROUP BY u.nome
ORDER BY tmo_minutos;

-- 10) Gargalo: tempo médio parado em cada etapa do quadro (auditoria)
SELECT h.status_para AS etapa,
       ROUND(AVG((julianday(COALESCE(prox.alterado_em, datetime('now')))
                  - julianday(h.alterado_em)) * 24), 2) AS horas_medias,
       COUNT(*) AS passagens
FROM historico_status h
LEFT JOIN historico_status prox
  ON prox.demanda_id = h.demanda_id
 AND prox.id = (SELECT MIN(id) FROM historico_status
                WHERE demanda_id = h.demanda_id AND id > h.id)
GROUP BY h.status_para
ORDER BY horas_medias DESC;

-- 11) Qualidade da sugestão automática: quantas vezes a pessoa concordou
SELECT COUNT(*) AS decisoes,
       SUM(concordou) AS concordancias,
       ROUND(100.0 * SUM(concordou) / MAX(COUNT(*), 1), 1) AS concordancia_pct
FROM decisoes;

-- 12) Taxa de erro das integrações externas por dia (CASE WHEN no HTTP)
SELECT date(criado_em) AS dia, servico, COUNT(*) AS chamadas,
       SUM(CASE WHEN status_http >= 400 OR status_http = 0 THEN 1 ELSE 0 END) AS erros,
       ROUND(AVG(duracao_ms), 0) AS duracao_media_ms
FROM logs_integracao
GROUP BY date(criado_em), servico
ORDER BY dia DESC, servico;

-- 13) Rastreabilidade: requisito -> demanda -> teste -> entrega
SELECT r.codigo, r.descricao AS requisito, r.versao_atual,
       d.titulo AS demanda, d.status AS status_demanda,
       t.teste, t.entrega, t.status AS status_rastreio
FROM rastreabilidade t
JOIN requisitos r ON r.id = t.requisito_id
JOIN demandas d ON d.id = t.demanda_id
ORDER BY r.codigo;

-- 14) Percentual concluído da sprint ativa (CASE WHEN + JOIN)
SELECT COUNT(*) AS total,
       SUM(CASE WHEN d.status = 'concluido' THEN 1 ELSE 0 END) AS concluidas,
       ROUND(100.0 * SUM(CASE WHEN d.status = 'concluido' THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS percentual
FROM demandas d
JOIN sprints s ON s.id = d.sprint_id
WHERE s.status = 'ativa';

-- 15) Empresa reincidente: abriu caso urgente e nunca teve um concluído
SELECT cl.razao_social
FROM clientes cl
WHERE cl.id IN (SELECT cliente_id FROM casos_validacao WHERE urgencia = 'Alta')
  AND cl.id NOT IN (SELECT cliente_id FROM casos_validacao
                    WHERE concluido_em IS NOT NULL);
