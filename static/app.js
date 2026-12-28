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
const brl = v => Number(v || 0).toLocaleString("pt-BR", {style:"currency", currency:"BRL"});

async function carregar() {
  const [dash, demandas, feriados, sprints, riscos, requisitos, rel, arq, auditoria, logs] =
    await Promise.all(["/api/dashboard","/api/demandas","/api/feriados","/api/sprints",
      "/api/riscos","/api/requisitos","/api/relatorios","/api/arquitetura",
      "/api/auditoria","/api/logs"].map(get));

  const st = dash.feriados_status;
  const ultima = st.ultima_sincronizacao;
  document.querySelector("#fonte-feriados").textContent =
    `Fonte dos feriados: ${st.fonte} · anos ${st.anos_consultados.join(" e ")} · ` +
    (ultima ? `última sincronização ${ultima.criado_em} (HTTP ${ultima.status_http}, ${ultima.duracao_ms} ms)` : "sem sincronização ainda") +
    (st.usando_cache ? " · API caiu: usando cache local" : " · chamada real à API");

  document.querySelector("#cards").innerHTML = [
    [dash.demandas_abertas, "demandas abertas"],
    [dash.comparacao.horas_feriado_evitadas + "h", "horas de feriado evitadas ao diluir"],
    [brl(dash.comparacao.economia_estimada), "economia estimada (conta abaixo)"],
    [dash.horas_em_feriado + "h", "horas em feriado (só exceção aprovada)"],
    [dash.sprint_ativa.dias_uteis ?? "—", "dias úteis da sprint ativa"],
    [dash.estouros.length, "demandas estourando o prazo"],
  ].map(([n,t]) => `<div class="card"><strong>${esc(n)}</strong><span>${esc(t)}</span></div>`).join("");

  document.querySelector("#calendario").innerHTML = dash.calendario.map(dia => `
    <div class="coluna">
      <h3>${esc(dia.data.slice(5))} · ${esc(dia.dia_semana)}</h3>
      <span class="selo ${dia.tipo === "feriado" ? "critica" : dia.tipo === "util" ? "baixa" : "media"}">
        ${dia.tipo === "feriado" ? esc(dia.feriado) : dia.tipo === "util" ? "dia útil" : "fim de semana"}</span>
      <p><strong>${esc(dia.horas_alocadas)}h</strong> alocadas
         ${dia.tipo === "util" ? "de " + esc(dia.capacidade_horas) + "h de capacidade" : ""}</p>
      ${dia.custo_excecao ? `<p>Custo de exceção: ${brl(dia.custo_excecao)}</p>` : ""}
      <div class="barra"><i style="width:${dia.capacidade_horas ? Math.min(100, 100*dia.horas_alocadas/dia.capacidade_horas) : 0}%"></i></div>
    </div>`).join("");
  document.querySelector("#economia").textContent =
    `Comparação aberta: ${dash.comparacao.cenario} cairia ${dash.comparacao.horas_feriado_evitadas}h ` +
    `em feriado/fim de semana. Conta: ${dash.comparacao.conta}.` +
    (dash.estouros.length ? " Estouro: " + dash.estouros.map(e =>
      `${e.titulo} (${e.horas_apos_prazo}h após o prazo — ${e.sugestao})`).join("; ") : " Sem estouro de prazo.");

  document.querySelector("#demandas").innerHTML = demandas.map(d => `
    <article class="caso ${d.prioridade === "critica" && d.status !== "concluido" ? "urgente" : ""}
                            ${d.status === "concluido" ? "concluido" : ""}">
      <div class="score"><b>${d.score}</b><small>score de prioridade</small></div>
      <span class="selo">${esc(d.operacao)}</span><span class="selo ${esc(d.prioridade)}">${esc(d.prioridade)}</span>
      <span class="selo">urgência ${esc(d.urgencia)}</span>
      <span class="selo">sugestão: ${esc(d.proxima_acao.replaceAll("_"," "))}</span>
      <span class="selo">origem: ${esc(d.origem_classificacao)}</span>
      <h3>${esc(d.titulo)}</h3>
      <p>${esc(d.descricao)}</p>
      <small>Esforço ${esc(d.esforco_horas)}h · prazo ${esc(d.prazo)} ·
        equipe: ${esc(d.equipe || "—")} · etapa: ${esc(NOME[d.status])}
        ${d.excecao_feriado_aprovada ? " · exceção de feriado aprovada por " + esc(d.excecao_aprovada_por) : ""}</small>
      <ul>${(d.motivos || []).map(m => `<li>${esc(m)}</li>`).join("")}</ul>
      ${d.status !== "concluido" && !d.excecao_feriado_aprovada
        ? `<button class="secundario" data-excecao="${d.id}">Aprovar exceção em feriado</button>` : ""}
    </article>`).join("");
  document.querySelectorAll("[data-excecao]").forEach(b => b.onclick = async () => {
    const {corpo} = await post(`/api/demandas/${b.dataset.excecao}/excecao-feriado`,
                               {aprovado_por: "Gestor da expedição"});
    document.querySelector("#aviso").textContent =
      `Exceção aprovada e registrada. Horas em feriado agora: ${corpo.horas_em_feriado}h, ` +
      `custo estimado ${brl(corpo.custo_excecao_feriado)}.`;
    carregar();
  });

  document.querySelector("#feriados").innerHTML = feriados
    .filter(f => f.data >= new Date().toISOString().slice(0,10)).slice(0, 12).map(f => `
    <div class="bloco"><strong>${esc(f.data)}</strong> — ${esc(f.nome)}
      <br><small>${esc(f.tipo)} · fonte: ${esc(f.fonte)}</small></div>`).join("");

  document.querySelector("#quadro").innerHTML = COLUNAS.map(col => `
    <div class="coluna"><h3>${NOME[col]}</h3>
    ${demandas.filter(d => d.status === col).map(d => `
      <article class="demanda">
        <span class="selo">${esc(d.tipo)}</span><span class="selo ${esc(d.prioridade)}">${esc(d.prioridade)}</span>
        <strong>${esc(d.titulo)}</strong>
        <small>${esc(d.operacao)} · ${esc(d.esforco_horas)}h · prazo ${esc(d.prazo)}</small>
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
      ${s.dias_uteis} dias úteis · capacidade ${esc(s.capacidade_horas)}h ·
      esforço ${esc(s.esforco_horas)}h</small>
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
  const max = Math.max(1, ...dash.carga_equipe.map(c => c.esforco_aberto));
  document.querySelector("#carga").innerHTML = dash.carga_equipe.map(c => `
    <div class="bloco"><strong>${esc(c.nome)}</strong> — ${esc(c.esforco_aberto)}h abertas,
      capacidade ${esc(c.capacidade_horas_dia)}h/dia útil
      <div class="barra"><i style="width:${100*c.esforco_aberto/max}%"></i></div></div>`).join("");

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

  const tabela = (titulo, html) =>
    `<div class="bloco"><h3>${titulo}</h3>${html || "<p class='nota'>Sem dados ainda.</p>"}</div>`;
  document.querySelector("#relatorios").innerHTML =
    tabela("Carga por dia", rel.carga_por_dia.map(d =>
      `<p>${esc(d.data)} (${esc(d.tipo_dia)}): ${esc(d.horas_alocadas)}h de ${esc(d.capacidade_dia)}h</p>`).join("")) +
    tabela("Em risco de prazo", rel.em_risco_de_prazo.map(d =>
      `<p>${esc(d.titulo)} — ${esc(d.esforco_horas)}h até ${esc(d.prazo)} (score ${d.score})</p>`).join("")) +
    tabela("Equipe acima da capacidade", rel.acima_da_capacidade.map(e =>
      `<p>${esc(e.equipe)}: ${esc(e.esforco)}h abertas, ${esc(e.capacidade_horas_dia)}h/dia</p>`).join("")) +
    tabela("Exceção em feriado", `<p>${rel.horas_feriado_excecao.horas}h em feriado,
      custo estimado ${brl(rel.horas_feriado_excecao.custo)}</p>`) +
    tabela("Integração de feriados", rel.erro_integracoes.map(e =>
      `<p>${esc(e.dia)} · ${esc(e.servico)}: ${e.chamadas} chamadas, ${e.erros} erros,
       ${esc(e.duracao_media_ms)} ms em média</p>`).join("")) +
    tabela("Próximos feriados", rel.proximos_feriados.map(f =>
      `<p>${esc(f.data)} — ${esc(f.nome)} <small>(${esc(f.fonte)})</small></p>`).join(""));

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
    : "<p class='nota'>Nenhuma chamada externa registrada ainda.</p>";
}

document.querySelector("#nova").onsubmit = async e => {
  e.preventDefault();
  const dados = Object.fromEntries(new FormData(e.target));
  dados.esforco_horas = Number(dados.esforco_horas);
  const {corpo} = await post("/api/demandas", dados);
  document.querySelector("#aviso").textContent = corpo.erro ||
    `Demanda ${corpo.id} classificada como ${corpo.classificacao.operacao}/${corpo.classificacao.urgencia} ` +
    `(origem ${corpo.origem_classificacao}), score ${corpo.score} e já distribuída nos dias úteis.`;
  e.target.reset(); carregar();
};
document.querySelector("#novo-feriado").onsubmit = async e => {
  e.preventDefault();
  await post("/api/feriados", Object.fromEntries(new FormData(e.target)));
  e.target.reset(); carregar();
};
document.querySelector("#config-custo").onsubmit = async e => {
  e.preventDefault();
  await post("/api/config", {custo_hora_feriado: Number(new FormData(e.target).get("custo"))});
  carregar();
};
document.querySelector("#nova-cerimonia").onsubmit = async e => {
  e.preventDefault();
  await post("/api/cerimonias", Object.fromEntries(new FormData(e.target)));
  e.target.reset(); carregar();
};
carregar();
