const COLUNAS = ["backlog", "a_fazer", "fazendo", "revisao", "concluido"];
const NOME = {backlog:"Backlog", a_fazer:"A fazer", fazendo:"Fazendo",
              revisao:"Revisão", concluido:"Concluído"};
const CERIMONIA = {planejamento:"Planejamento", refinamento:"Refinamento",
                   diaria:"Diária", revisao:"Revisão", retrospectiva:"Retrospectiva"};
const CAMADA = {estrategia:"Estratégia", processo:"Processo", dados:"Dados",
                aplicacao:"Aplicação", tecnologia:"Tecnologia"};
const esc = s => String(s ?? "").replace(/[&<>"']/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const get = async url => (await fetch(url)).json();
const post = async (url, dados) => {
  const r = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json"},
                              body: JSON.stringify(dados)});
  return {status: r.status, corpo: await r.json()};
};
let arquiteturaDados = [];

async function carregar() {
  const [demandas, dash, casos, sprints, riscos, requisitos, rel, arq, auditoria, logs] =
    await Promise.all(["/api/demandas","/api/dashboard","/api/casos","/api/sprints",
      "/api/riscos","/api/requisitos","/api/relatorios","/api/arquitetura",
      "/api/auditoria","/api/logs"].map(get));
  arquiteturaDados = arq;

  document.querySelector("#cards").innerHTML = [
    [dash.casos.abertos ?? 0, "casos abertos na fila"],
    [(dash.casos.vencem_hoje ?? 0) + " / " + (dash.casos.vencidos ?? 0), "vencem hoje / vencidos"],
    [dash.casos.tmo_minutos != null ? dash.casos.tmo_minutos + " min" : "—", "TMO médio dos concluídos"],
    [dash.sprint_ativa.percentual + "%", "da sprint ativa concluído"],
    [dash.incidentes_criticos_abertos, "incidentes críticos abertos"],
    [dash.concordancia_sugestao.pct != null ? dash.concordancia_sugestao.pct + "%" : "—",
     "decisões que concordaram com a sugestão"],
  ].map(([n,t]) => `<div class="card"><strong>${esc(n)}</strong><span>${esc(t)}</span></div>`).join("");

  document.querySelector("#fila").innerHTML = casos.map(c => `
    <article class="caso ${c.urgencia === "Alta" && !c.concluido_em ? "urgente" : ""}
                            ${c.concluido_em ? "concluido" : ""}">
      <div class="score"><b>${c.score}</b><small>score de risco</small></div>
      <span class="selo ${esc(c.urgencia)}">urgência ${esc(c.urgencia)}</span>
      <span class="selo">${esc(c.categoria)}</span>
      <span class="selo">sugestão: ${esc(c.proxima_acao.replaceAll("_"," "))}</span>
      <span class="selo">origem: ${esc(c.origem_classificacao)}</span>
      <h3>${esc(c.empresa || "Empresa")} <small>CNPJ ${esc(c.cnpj_mascarado)} ·
        ${esc(c.situacao_cadastral || "")}</small></h3>
      <p>${esc(c.descricao)}</p>
      <small>Prazo ${esc(c.prazo)} (SLA ${c.sla_dias_uteis} dias úteis) ·
        responsável: ${esc(c.responsavel || "sem responsável — fila cheia")} ·
        etapa: ${esc(NOME[c.status] || c.status)}${c.retrabalho ? " · retrabalho x" + c.retrabalho : ""}</small>
      <ul>${c.motivos.map(m => `<li>${esc(m)}</li>`).join("")}</ul>
      ${c.concluido_em ? "<small>Concluído em " + esc(c.concluido_em) + "</small>" : `
        <button data-decisao="aprovar" data-caso="${c.caso_id}">Aprovar</button>
        <button class="secundario" data-decisao="pedir_correcao" data-caso="${c.caso_id}">Pedir correção</button>
        <button class="perigo" data-decisao="rejeitar" data-caso="${c.caso_id}">Rejeitar</button>`}
    </article>`).join("") || "<p class='nota'>Fila vazia.</p>";
  document.querySelectorAll("[data-decisao]").forEach(b => b.onclick = async () => {
    await post(`/api/casos/${b.dataset.caso}/decisao`, {decisao: b.dataset.decisao});
    carregar();
  });

  document.querySelector("#quadro").innerHTML = COLUNAS.map(col => `
    <div class="coluna"><h3>${NOME[col]}</h3>
    ${demandas.filter(d => d.status === col).map(d => `
      <article class="demanda">
        <span class="selo">${esc(d.tipo)}</span><span class="selo ${esc(d.prioridade)}">${esc(d.prioridade)}</span>
        <strong>${esc(d.titulo)}</strong>
        <small>${esc(d.descricao)}</small>
        <small>Aceite: ${esc(d.criterio_aceite)}</small>
        <small>${esc(d.responsavel || "sem responsável")} · ${esc(d.sprint || "sem sprint")} ·
          ${d.pontos} pts${d.prazo ? " · prazo " + esc(d.prazo) : ""}</small>
        ${col !== "concluido" ? `<button data-mover="${d.id}" data-para="${COLUNAS[COLUNAS.indexOf(col)+1]}">Avançar →</button>` : ""}
      </article>`).join("") || "<p class='nota'>Vazio</p>"}
    </div>`).join("");
  document.querySelectorAll("[data-mover]").forEach(b => b.onclick = async () => {
    await fetch("/api/demandas/" + b.dataset.mover, {method:"PATCH",
      headers:{"Content-Type":"application/json"}, body: JSON.stringify({status:b.dataset.para})});
    carregar();
  });

  document.querySelector("#sprints").innerHTML = sprints.map(s => `
    <div class="bloco"><strong>${esc(s.nome)}</strong> <span class="selo">${esc(s.status)}</span>
      <br>Meta: ${esc(s.meta)}<br><small>${esc(s.inicio)} até ${esc(s.fim)} ·
      ${s.concluidas ?? 0}/${s.demandas ?? 0} demandas concluídas</small>
      ${s.cerimonias.map(c => `<p><span class="selo">${esc(CERIMONIA[c.tipo] || c.tipo)}</span>
        ${esc(c.data)} — ${esc(c.decisao)}
        ${c.impedimento ? "<br><small>Impedimento: " + esc(c.impedimento) + "</small>" : ""}</p>`).join("")}
    </div>`).join("");

  document.querySelector("#riscos").innerHTML = riscos.map(r => `
    <div class="bloco"><strong>${esc(r.descricao)}</strong>
      <br><small>Probabilidade ${esc(r.probabilidade)} · impacto ${esc(r.impacto)} · ${esc(r.status)}</small>
      <br>Mitigação: ${esc(r.mitigacao)}</div>`).join("");
  document.querySelector("#bloqueadas").innerHTML = dash.bloqueadas.length
    ? "<p class='nota'>Bloqueadas agora: " + dash.bloqueadas.map(b => esc(b.titulo)).join("; ") + "</p>" : "";

  const max = Math.max(1, ...dash.carga_equipe.map(c => c.demandas));
  document.querySelector("#carga").innerHTML = dash.carga_equipe.map(c => `
    <div class="bloco"><strong>${esc(c.nome)}</strong> (${esc(c.habilidade)}) —
      ${c.demandas} abertas de ${c.limite_wip} no limite, ${c.pontos} pts
      <div class="barra"><i style="width:${100*c.demandas/max}%"></i></div></div>`).join("");

  document.querySelector("#requisitos").innerHTML = requisitos.map(r => `
    <div class="bloco"><strong>${esc(r.codigo)}</strong>
      <span class="selo">${esc(r.tipo.replace("_"," "))}</span>
      <span class="selo">versão ${r.versao_atual}</span>
      <br>${esc(r.descricao)}<br><small>Regra: ${esc(r.regra_negocio)}</small>
      ${r.rastreio.map(t => `<p><small>→ ${esc(t.demanda)} (${esc(t.status_demanda)}) ·
        teste: <code>${esc(t.teste)}</code> · entrega: ${esc(t.entrega || "—")} ·
        ${esc(t.status)}</small></p>`).join("")}
      ${r.versoes.length > 1 ? "<small>Histórico: " +
        r.versoes.map(v => "v" + v.versao + " (" + esc(v.motivo) + ")").join(" · ") + "</small>" : ""}
    </div>`).join("");

  const tabela = (titulo, linhasHtml) =>
    `<div class="bloco"><h3>${titulo}</h3>${linhasHtml || "<p class='nota'>Sem dados ainda.</p>"}</div>`;
  document.querySelector("#relatorios").innerHTML =
    tabela("TMO por analista", rel.tmo_por_analista.map(t =>
      `<p>${esc(t.analista || "sem responsável")}: ${t.casos_concluidos} concluídos,
       TMO ${esc(t.tmo_minutos)} min, retrabalhos ${t.retrabalhos}</p>`).join("")) +
    tabela("Gargalo por etapa", rel.gargalo_por_etapa.map(g =>
      `<p>${esc(NOME[g.etapa] || g.etapa)}: ${esc(g.horas_medias)}h médias
       (${g.passagens} passagens)</p>`).join("")) +
    tabela("SLA estourando", rel.sla_estourando.map(s =>
      `<p>${esc(s.empresa)} — prazo ${esc(s.prazo)}, score ${s.score},
       ${esc(s.responsavel || "sem responsável")}</p>`).join("")) +
    tabela("Integrações externas", rel.erro_integracoes.map(e =>
      `<p>${esc(e.dia)} · ${esc(e.servico)}: ${e.chamadas} chamadas, ${e.erros} erros,
       ${esc(e.duracao_media_ms)} ms em média</p>`).join("")) +
    tabela("Acima do limite de WIP", rel.acima_do_wip.map(a =>
      `<p>${esc(a.nome)}: ${a.abertas} abertas, limite ${a.limite_wip}</p>`).join("")) +
    tabela("Empresa reincidente sem conclusão", rel.reincidentes.map(r =>
      `<p>${esc(r.empresa)}</p>`).join(""));

  document.querySelector("#arquitetura").innerHTML =
    `<div class="camadas">` + arq.map((c, i) =>
      `${i ? '<span class="seta">→</span>' : ""}<button class="camada" data-camada="${i}">${CAMADA[c.camada]}</button>`
    ).join("") + `</div>`;
  const mostrarCamada = i => {
    document.querySelectorAll("[data-camada]").forEach((b, j) =>
      b.classList.toggle("ativa", i === j));
    document.querySelector("#arquitetura-detalhe").innerHTML =
      arq[i].componentes.map(c => `<div class="bloco"><strong>${esc(c.nome)}</strong>
        <br>${esc(c.descricao)}<br><small>Onde aparece: ${esc(c.onde_aparece)}</small></div>`).join("");
  };
  document.querySelectorAll("[data-camada]").forEach(b =>
    b.onclick = () => mostrarCamada(Number(b.dataset.camada)));
  mostrarCamada(1);

  document.querySelector("#auditoria").innerHTML = auditoria.slice(0, 12).map(a =>
    `<p><small>${esc(a.alterado_em)}</small> ${esc(a.titulo)}:
     ${esc(a.status_de || "criada")} → ${esc(a.status_para)} por ${esc(a.alterado_por)}</p>`).join("");
  document.querySelector("#logs").innerHTML = logs.length ? logs.slice(0, 12).map(l =>
    `<p><small>${esc(l.criado_em)}</small> ${esc(l.servico)} · HTTP ${l.status_http} ·
     ${l.duracao_ms} ms<br><small>${esc(l.url)}</small></p>`).join("")
    : "<p class='nota'>Nenhuma chamada externa ainda nesta base. Abra um caso para ver o log nascer.</p>";
}

document.querySelector("#novo-caso").onsubmit = async e => {
  e.preventDefault();
  const dados = Object.fromEntries(new FormData(e.target));
  dados.documento_divergente = !!dados.documento_divergente;
  dados.chave_idempotencia = "web-" + Date.now();
  const {corpo} = await post("/api/casos", dados);
  document.querySelector("#aviso-caso").textContent = corpo.erro || corpo.aviso ||
    `Caso ${corpo.caso_id} na fila: ${corpo.empresa}, score ${corpo.score}, ` +
    `prazo ${corpo.prazo}, responsável ${corpo.responsavel || "a definir"}.`;
  e.target.reset(); carregar();
};
document.querySelector("#nova").onsubmit = async e => {
  e.preventDefault();
  const dados = Object.fromEntries(new FormData(e.target));
  dados.pontos = Number(dados.pontos);
  await post("/api/demandas", dados);
  e.target.reset(); carregar();
};
document.querySelector("#nova-cerimonia").onsubmit = async e => {
  e.preventDefault();
  await post("/api/cerimonias", Object.fromEntries(new FormData(e.target)));
  e.target.reset(); carregar();
};
carregar();
