import { useCallback, useEffect, useState } from 'react';
import { api, Dashboard, Demand } from './api';
const COLUMNS = ['BACKLOG','A_FAZER','FAZENDO','REVISAO','CONCLUIDO'];
const LABEL:Record<string,string> = {BACKLOG:'Backlog',A_FAZER:'A fazer',FAZENDO:'Fazendo',REVISAO:'Revisão',CONCLUIDO:'Concluído'};
export default function App(){
  const [demands,setDemands]=useState<Demand[]>([]);
  const [dash,setDash]=useState<Dashboard|null>(null);
  const [title,setTitle]=useState(''); const [owner,setOwner]=useState('magnoolivee');
  const [repo,setRepo]=useState('sistema-chamados-suporte'); const [msg,setMsg]=useState('');
  const load=useCallback(async()=>{ try{ setDemands(await api.demands()); setDash(await api.dashboard()); }
    catch(e){ setMsg('Backend indisponível: '+(e as Error).message); } },[]);
  useEffect(()=>{ load(); },[load]);
  async function create(){ if(!title.trim()) return;
    await api.create({title,type:'TAREFA',priority:'ALTA',assignee:'Magno',blocked:false});
    setTitle(''); load(); }
  async function importGh(){ try{ const r=await api.importGithub(owner,repo);
    setMsg(`GitHub: ${r.received} recebidas, ${r.created} criadas, ${r.skippedDuplicates} duplicadas ignoradas.`); load();
  }catch(e){ setMsg('Importação falhou: '+(e as Error).message); } }
  return <main>
    <header><h1>DeliveryOps AI</h1>
      <p>Demandas, risco explicável e operação — Java/Spring, PostgreSQL, React e GitHub API. A IA sugere, o humano decide.</p></header>
    {msg && <p className="msg" role="status">{msg}</p>}
    {dash && <section className="cards">
      <article><strong>{dash.open}</strong><span>abertas de {dash.total}</span></article>
      <article><strong>{dash.criticalIncidents}</strong><span>incidentes críticos</span></article>
      <article><strong>{dash.blocked}</strong><span>bloqueadas</span></article>
      <article><strong>{dash.overloadedQueueDemands}</strong><span>em fila sobrecarregada (SQL)</span></article>
    </section>}
    <section className="panel"><h2>Atacar primeiro (score de risco)</h2>
      <ol>{dash?.attackFirst.map(d=><li key={d.id}><b>{d.risk.score} · {d.risk.level}</b> — {d.title}
        <small>{d.risk.reasons.join('; ')}</small></li>)}</ol></section>
    <section className="panel actions">
      <div><input value={title} onChange={e=>setTitle(e.target.value)} placeholder="Nova demanda" aria-label="Nova demanda"/>
        <button onClick={create}>Criar</button></div>
      <div><input value={owner} onChange={e=>setOwner(e.target.value)} aria-label="Dono do repositório"/>
        <input value={repo} onChange={e=>setRepo(e.target.value)} aria-label="Repositório"/>
        <button onClick={importGh}>Importar issues do GitHub</button></div>
    </section>
    <section className="board">{COLUMNS.map(col=><div className="col" key={col}><h3>{LABEL[col]}</h3>
      {demands.filter(d=>d.status===col).map(d=><article className="card" key={d.id}>
        <b>{d.title}</b><small>{d.type} · {d.priority} · {d.assignee ?? 'sem responsável'}{d.blocked?' · bloqueada':''}</small>
        <small>Risco {d.risk.score} ({d.risk.level}): {d.risk.reasons.join('; ')}</small>
        {d.externalUrl && <a href={d.externalUrl} target="_blank" rel="noreferrer">origem no GitHub</a>}
        {col!=='CONCLUIDO' && <button onClick={async()=>{await api.advance(d.id);load();}}>Avançar</button>}
      </article>)}
    </div>)}</section>
  </main>;
}
