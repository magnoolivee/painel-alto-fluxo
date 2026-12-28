export type Demand = { id:number; title:string; description?:string; type:string; status:string;
  priority:string; assignee?:string; sprint?:string; blocked:boolean; source?:string; externalUrl?:string;
  risk:{ score:number; level:string; reasons:string[] } };
export type Dashboard = { total:number; open:number; criticalIncidents:number; blocked:number;
  overloadedQueueDemands:number; byStatus:{STATUS?:string;status?:string;TOTAL?:number;total?:number}[];
  loadByAssignee:{ASSIGNEE?:string;assignee?:string;TOTAL?:number;total?:number}[]; attackFirst:Demand[] };
const API = import.meta.env.VITE_API_URL ?? '';
async function req<T>(path:string, init?:RequestInit):Promise<T>{
  const r = await fetch(API+path,{headers:{'Content-Type':'application/json'},...init});
  if(!r.ok) throw new Error((await r.json().catch(()=>({}))).error ?? ('HTTP '+r.status));
  return r.json();
}
export const api = {
  demands:()=>req<Demand[]>('/api/demands'),
  dashboard:()=>req<Dashboard>('/api/dashboard'),
  create:(body:object)=>req<Demand>('/api/demands',{method:'POST',body:JSON.stringify(body)}),
  advance:(id:number)=>req<Demand>(`/api/demands/${id}/advance`,{method:'POST'}),
  importGithub:(owner:string,repo:string)=>req<{received:number;created:number;skippedDuplicates:number}>(
    `/api/github/import?owner=${encodeURIComponent(owner)}&repo=${encodeURIComponent(repo)}`,{method:'POST'}),
};
