import {useEffect, useState} from 'react';
import {Activity, AlertTriangle, CheckCircle2, Database, Play, RefreshCw, ShieldCheck, Building2} from 'lucide-react';
import {api, TENANT} from './api';

type Tab = 'dashboard'|'runs'|'exceptions'|'configuration';

export default function App(){
  const [tab,setTab]=useState<Tab>('dashboard');
  const [summary,setSummary]=useState<any>({runs:0,matched:0,exceptions:0,open_exceptions:0,match_rate:0});
  const [runs,setRuns]=useState<any[]>([]);
  const [exceptions,setExceptions]=useState<any[]>([]);
  const [defs,setDefs]=useState<any[]>([]);
  const [sources,setSources]=useState<any[]>([]);
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState('');

  async function load(){
    setLoading(true); setError('');
    try{
      const [s,r,e,d,so]=await Promise.all([api.summary(),api.runs(),api.exceptions(),api.definitions(),api.sources()]);
      setSummary(s);setRuns(r);setExceptions(e);setDefs(d);setSources(so);
    }catch(err:any){setError(err.message)}finally{setLoading(false)}
  }
  useEffect(()=>{load()},[]);

  async function execute(id:number){ await api.execute(id); await load(); }
  async function resolve(id:number){
    const note = window.prompt('Resolution note'); if(!note) return;
    await api.resolveException(id,note); await load();
  }

  return <div className="app">
    <aside>
      <div className="brand"><ShieldCheck size={28}/><div><b>GlobalRecon</b><small>Reconciliation as a Service</small></div></div>
      <nav>
        <button className={tab==='dashboard'?'active':''} onClick={()=>setTab('dashboard')}><Activity/>Dashboard</button>
        <button className={tab==='runs'?'active':''} onClick={()=>setTab('runs')}><Play/>Runs</button>
        <button className={tab==='exceptions'?'active':''} onClick={()=>setTab('exceptions')}><AlertTriangle/>Exceptions</button>
        <button className={tab==='configuration'?'active':''} onClick={()=>setTab('configuration')}><Database/>Configuration</button>
      </nav>
      <div className="tenant"><Building2 size={16}/><span><small>Tenant</small>{TENANT}</span></div>
    </aside>
    <main>
      <header><div><h1>{title(tab)}</h1><p>Global, multi-tenant financial reconciliation control plane</p></div><button className="refresh" onClick={load}><RefreshCw size={16}/>{loading?'Loading...':'Refresh'}</button></header>
      {error && <div className="error">{error}</div>}
      {tab==='dashboard' && <Dashboard s={summary} runs={runs}/>} 
      {tab==='runs' && <Runs rows={runs} execute={execute}/>} 
      {tab==='exceptions' && <Exceptions rows={exceptions} resolve={resolve}/>} 
      {tab==='configuration' && <Configuration defs={defs} sources={sources}/>} 
    </main>
  </div>
}

function title(t:Tab){return ({dashboard:'Executive Dashboard',runs:'Reconciliation Runs',exceptions:'Exception Workbench',configuration:'Platform Configuration'} as any)[t]}

function Dashboard({s,runs}:{s:any,runs:any[]}){
  return <>
    <section className="cards">
      <Card label="Match Rate" value={`${s.match_rate}%`} icon={<CheckCircle2/>}/>
      <Card label="Matched" value={s.matched} icon={<CheckCircle2/>}/>
      <Card label="Open Exceptions" value={s.open_exceptions} icon={<AlertTriangle/>}/>
      <Card label="Runs" value={s.runs} icon={<Activity/>}/>
    </section>
    <section className="panel"><div className="panel-head"><div><h2>Recent runs</h2><p>Latest reconciliation activity for the current tenant</p></div></div><Runs rows={runs.slice(0,6)} compact/></section>
  </>
}

function Card({label,value,icon}:{label:string,value:any,icon:any}){return <div className="card"><div className="card-icon">{icon}</div><span>{label}</span><strong>{value}</strong></div>}

function Runs({rows,execute,compact=false}:{rows:any[],execute?:(id:number)=>void,compact?:boolean}){
  return <div className={compact?'':'panel'}><div className="table-wrap"><table><thead><tr><th>Run</th><th>Definition</th><th>Business date</th><th>Status</th><th>Matched</th><th>Exceptions</th>{!compact&&<th/>}</tr></thead><tbody>{rows.map(r=><tr key={r.id}><td>#{r.id}</td><td>{r.recon_definition_id}</td><td>{r.business_date}</td><td><span className={`status ${r.status.toLowerCase()}`}>{r.status}</span></td><td>{r.matched_count}</td><td>{r.exception_count}</td>{!compact&&<td><button className="small" onClick={()=>execute?.(r.id)}>Execute</button></td>}</tr>)}{!rows.length&&<tr><td colSpan={7}>No runs. Seed the demo from the backend.</td></tr>}</tbody></table></div></div>
}

function Exceptions({rows,resolve}:{rows:any[],resolve:(id:number)=>void}){
 return <div className="panel"><div className="table-wrap"><table><thead><tr><th>ID</th><th>Run</th><th>Side</th><th>Reason</th><th>Severity</th><th>Status</th><th>AI assistance</th><th/></tr></thead><tbody>{rows.map(x=><tr key={x.id}><td>#{x.id}</td><td>#{x.recon_run_id}</td><td>{x.side}</td><td>{x.reason_code}</td><td><span className={`sev ${x.severity.toLowerCase()}`}>{x.severity}</span></td><td>{x.status}</td><td className="explain">{x.ai_explanation}</td><td>{x.status==='OPEN'&&<button className="small" onClick={()=>resolve(x.id)}>Resolve</button>}</td></tr>)}</tbody></table></div></div>
}

function Configuration({defs,sources}:{defs:any[],sources:any[]}){
 return <div className="grid2"><section className="panel"><div className="panel-head"><h2>Sources</h2></div>{sources.map(s=><div className="list" key={s.id}><div><b>{s.code}</b><span>{s.name}</span></div><em>{s.source_type}</em></div>)}</section><section className="panel"><div className="panel-head"><h2>Recon definitions</h2></div>{defs.map(d=><div className="list" key={d.id}><div><b>{d.name}</b><span>v{d.version} · {d.left_source_id} → {d.right_source_id}</span></div><em>{d.enabled?'Enabled':'Disabled'}</em></div>)}</section></div>
}
