const COLUNAS = ["backlog", "a_fazer", "fazendo", "revisao", "concluido"];
const NOME = {backlog:"Backlog", a_fazer:"A fazer", fazendo:"Fazendo", revisao:"Revisão", concluido:"Concluído"};
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const get = async url => (await fetch(url)).json();

async function carregar() {
  const [demandas, dash, sprints, riscos, requisitos, github] = await Promise.all([
    get("/api/demandas"), get("/api/dashboard"), get("/api/sprints"),
    get("/api/riscos"), get("/api/requisitos"), get("/api/github")]);

  document.querySelector("#cards").innerHTML = [
    [demandas.length, "demandas no projeto"],
    [dash.sprint_ativa.percentual + "%", "da sprint ativa concluído"],
    [dash.incidentes_criticos_abertos, "incidentes críticos abertos"],
    [dash.bloqueadas.length, "demandas bloqueadas por dependência"],
  ].map(([n, t]) => `<div class="card"><strong>${esc(n)}</strong><span>${esc(t)}</span></div>`).join("");

  document.querySelector("#quadro").innerHTML = COLUNAS.map(col => `
    <div class="coluna"><h3>${NOME[col]}</h3>
    ${demandas.filter(d => d.status === col).map(d => `
      <article class="demanda">
        <span class="selo">${esc(d.tipo)}</span><span class="selo ${esc(d.prioridade)}">${esc(d.prioridade)}</span>
        <strong>${esc(d.titulo)}</strong>
        <small>${esc(d.descricao)}</small>
        <small>Aceite: ${esc(d.criterio_aceite)}</small>
        <small>${esc(d.responsavel || "sem responsável")} · ${esc(d.sprint || "sem sprint")} · ${d.pontos} pts</small>
        ${col !== "concluido" ? `<button data-mover="${d.id}" data-para="${COLUNAS[COLUNAS.indexOf(col)+1]}">Avançar →</button>` : ""}
      </article>`).join("") || "<p class='nota'>Vazio</p>"}
    </div>`).join("");

  document.querySelectorAll("[data-mover]").forEach(b => b.onclick = async () => {
    await fetch("/api/demandas/" + b.dataset.mover, {method: "PATCH",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify({status: b.dataset.para})});
    carregar();
  });

  document.querySelector("#sprints").innerHTML = sprints.map(s =>
    `<div class="bloco"><strong>${esc(s.nome)}</strong> <span class="selo">${esc(s.status)}</span>
     <br>Meta: ${esc(s.meta)}<br><small>${esc(s.inicio)} até ${esc(s.fim)}</small></div>`).join("");
  document.querySelector("#riscos").innerHTML = riscos.map(r =>
    `<div class="bloco"><strong>${esc(r.descricao)}</strong>
     <br><small>Probabilidade ${esc(r.probabilidade)} · impacto ${esc(r.impacto)} · ${esc(r.status)}</small>
     <br>Mitigação: ${esc(r.mitigacao)}</div>`).join("");
  document.querySelector("#bloqueadas").innerHTML = dash.bloqueadas.length
    ? "<p class='nota'>Bloqueadas agora: " + dash.bloqueadas.map(b => esc(b.titulo)).join("; ") + "</p>" : "";
  document.querySelector("#requisitos").innerHTML = requisitos.map(r =>
    `<div class="bloco"><strong>${esc(r.codigo)}</strong> <span class="selo">${esc(r.tipo.replace("_"," "))}</span>
     <br>${esc(r.descricao)}<br><small>Regra: ${esc(r.regra_negocio)}</small></div>`).join("");
  const max = Math.max(1, ...dash.carga_equipe.map(c => c.pontos));
  document.querySelector("#carga").innerHTML = dash.carga_equipe.map(c =>
    `<div class="bloco"><strong>${esc(c.nome)}</strong> — ${c.demandas} demandas, ${c.pontos} pts
     <div class="barra"><i style="width:${100*c.pontos/max}%"></i></div></div>`).join("");
  document.querySelector("#github").innerHTML = github.aviso
    ? `<div class="bloco">${esc(github.aviso)}</div>`
    : github.repositorios.map(r => `<div class="bloco"><a href="${esc(r.url)}" target="_blank" rel="noreferrer">
        <strong>${esc(r.nome)}</strong></a><br>${esc(r.descricao || "sem descrição")}
        <br><small>${esc(r.linguagem || "")} · atualizado em ${esc((r.atualizado_em||"").slice(0,10))}</small></div>`).join("");
}

document.querySelector("#nova").onsubmit = async e => {
  e.preventDefault();
  const dados = Object.fromEntries(new FormData(e.target));
  dados.pontos = Number(dados.pontos);
  await fetch("/api/demandas", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(dados)});
  e.target.reset(); carregar();
};
carregar();
