"use client";
import { useEffect, useState } from "react";
const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
type Job = { id: string; title: string; company: string; location: string; url: string; expired: boolean };
export default function Dashboard() {
  const [token, setToken] = useState(""); const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [jobs, setJobs] = useState<Job[]>([]); const [msg, setMsg] = useState(""); const [board, setBoard] = useState("");
  const h = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };
  async function login() {
    const r = await fetch(`${API}/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
    if (!r.ok) return setMsg("Login falhou — cadastre-se primeiro ou confira a senha.");
    setToken((await r.json()).access_token); setMsg("Autenticado.");
  }
  async function register() {
    const r = await fetch(`${API}/auth/register`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
    setMsg(r.ok ? "Cadastro feito. Agora faça login." : "Cadastro falhou (e-mail em uso ou senha curta).");
  }
  async function loadJobs() { if (token) setJobs(await (await fetch(`${API}/jobs`, { headers: h })).json()); }
  useEffect(() => { loadJobs(); }, [token]);
  async function sync() {
    const r = await fetch(`${API}/connectors/greenhouse/sync`, { method: "POST", headers: h, body: JSON.stringify({ board_token: board }) });
    setMsg(r.ok ? "Vagas Greenhouse sincronizadas." : "Falha no conector."); loadJobs();
  }
  async function uploadResume(f: File) {
    const fd = new FormData(); fd.append("file", f);
    const r = await fetch(`${API}/resumes`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: fd });
    setMsg(r.ok ? `Currículo importado. Habilidades detectadas: ${(await r.json()).skills.join(", ") || "nenhuma"}` : "Falha no upload (PDF até 5 MB).");
  }
  return (<main className="min-h-screen bg-slate-950 text-slate-100 p-6 max-w-5xl mx-auto">
    <h1 className="text-3xl font-bold text-blue-400">Career Intelligence</h1>
    <p className="text-slate-400 mb-6">Inteligência profissional com dados reais — nenhum número fictício. Compatibilidade explicável, nunca promessa de contratação.</p>
    {!token ? (<section className="bg-slate-900 p-4 rounded-xl grid gap-2 max-w-md">
      <input className="bg-slate-800 p-2 rounded" placeholder="E-mail" value={email} onChange={e => setEmail(e.target.value)} />
      <input className="bg-slate-800 p-2 rounded" type="password" placeholder="Senha (mín. 8)" value={password} onChange={e => setPassword(e.target.value)} />
      <div className="flex gap-2"><button className="bg-blue-600 px-4 py-2 rounded" onClick={login}>Entrar</button>
      <button className="bg-slate-700 px-4 py-2 rounded" onClick={register}>Cadastrar</button></div></section>)
    : (<>
      <section className="bg-slate-900 p-4 rounded-xl mb-4 grid gap-2">
        <label>Currículo (PDF) <input type="file" accept="application/pdf" onChange={e => e.target.files && uploadResume(e.target.files[0])} /></label>
        <div className="flex gap-2"><input className="bg-slate-800 p-2 rounded flex-1" placeholder="Board token público Greenhouse (ex.: empresa)" value={board} onChange={e => setBoard(e.target.value)} />
        <button className="bg-blue-600 px-4 py-2 rounded" onClick={sync}>Sincronizar vagas</button></div>
      </section>
      <h2 className="text-xl font-semibold mb-2">Oportunidades ({jobs.length})</h2>
      <ul className="grid gap-2">{jobs.map(j => (<li key={j.id} className="bg-slate-900 p-3 rounded-xl">
        <b>{j.title}</b> — {j.company} · {j.location} {j.expired && <span className="text-red-400">(expirada)</span>}
        {j.url && <> · <a className="text-blue-400 underline" href={j.url} target="_blank" rel="noreferrer">Candidatar no site oficial</a></>}
      </li>))}</ul>
      <button className="mt-4 text-slate-400 underline" onClick={() => setToken("")}>Sair</button></>)}
    {msg && <p className="mt-4 text-amber-300">{msg}</p>}
  </main>);
}
