import hashlib, hmac, secrets, json, io, os
from fastapi import FastAPI, Depends, HTTPException, Header, UploadFile, File
from pydantic import BaseModel
from .store import Store, uid, now
from .matching import match, extract_skills
from .connectors import GreenhouseConnector

app=FastAPI(title="Career Intelligence API",version="0.1.0")
store=Store(os.getenv("DATABASE_PATH") or None)

class AuthIn(BaseModel):
    email:str; password:str
class ProfileIn(BaseModel):
    name:str=""; country:str=""; location:str=""; languages:list[str]=[]; education:str=""
    experience:str=""; skills:list[str]=[]; interests:list[str]=[]; work_mode_preference:str=""
class JobIn(BaseModel):
    title:str; company:str=""; location:str=""; work_mode:str=""; url:str=""
    description:str=""; requirements:list[str]=[]; expires_at:str|None=None
class GreenhouseIn(BaseModel): board_token:str

def hash_pw(pw,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+"$"+hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(salt),200_000).hex()
def check_pw(pw,stored):
    salt,_=stored.split("$",1); return hmac.compare_digest(hash_pw(pw,salt),stored)
def current_user(authorization:str=Header(default="")):
    token=authorization.removeprefix("Bearer ").strip()
    row=store.one("SELECT user_id FROM sessions WHERE token=?",(token,)) if token else None
    if not row: raise HTTPException(401,"Não autenticado")
    return row["user_id"]

@app.get("/health")
def health(): return {"status":"ok","version":"0.1.0"}
@app.post("/auth/register",status_code=201)
def register(body:AuthIn):
    if "@" not in body.email or len(body.password)<8: raise HTTPException(422,"E-mail válido e senha ≥8 caracteres")
    if store.one("SELECT id FROM users WHERE email=?",(body.email.lower(),)): raise HTTPException(409,"E-mail já cadastrado")
    i=uid(); store.q("INSERT INTO users VALUES(?,?,?,?)",(i,body.email.lower(),hash_pw(body.password),now()))
    store.audit(i,"register"); return {"id":i,"email":body.email.lower()}
@app.post("/auth/login")
def login(body:AuthIn):
    u=store.one("SELECT * FROM users WHERE email=?",(body.email.lower(),))
    if not u or not check_pw(body.password,u["password_hash"]): raise HTTPException(401,"Credenciais inválidas")
    token=secrets.token_urlsafe(32); store.q("INSERT INTO sessions VALUES(?,?,?)",(token,u["id"],now()))
    store.audit(u["id"],"login"); return {"access_token":token,"token_type":"bearer"}
@app.post("/auth/logout")
def logout(user=Depends(current_user),authorization:str=Header(default="")):
    store.q("DELETE FROM sessions WHERE token=?",(authorization.removeprefix("Bearer ").strip(),)); return {"ok":True}
@app.put("/profile")
def put_profile(body:ProfileIn,user=Depends(current_user)):
    store.q("INSERT OR REPLACE INTO professional_profiles VALUES(?,?,?)",(user,body.model_dump_json(),now()))
    store.audit(user,"profile_update"); return body
@app.get("/profile")
def get_profile(user=Depends(current_user)):
    r=store.one("SELECT data FROM professional_profiles WHERE user_id=?",(user,))
    return json.loads(r["data"]) if r else ProfileIn().model_dump()
@app.post("/resumes",status_code=201)
async def upload_resume(file:UploadFile=File(...),user=Depends(current_user)):
    if not (file.filename or "").lower().endswith(".pdf"): raise HTTPException(422,"Somente PDF")
    data=await file.read()
    if len(data)>5_000_000: raise HTTPException(413,"Máx. 5 MB")
    if not data.startswith(b"%PDF"): raise HTTPException(422,"PDF inválido")
    try:
        from pypdf import PdfReader
        text="\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
    except Exception: raise HTTPException(422,"Não foi possível extrair texto do PDF")
    ver=(store.one("SELECT COALESCE(MAX(version),0)+1 v FROM resumes WHERE user_id=?",(user,))["v"])
    i=uid(); skills=extract_skills(text)
    store.q("INSERT INTO resumes VALUES(?,?,?,?,?,?,?)",(i,user,file.filename,ver,text,json.dumps(skills),now()))
    store.audit(user,"resume_upload",file.filename)
    return {"id":i,"version":ver,"skills":skills,"chars":len(text),"note":"Original preservado por versão; nenhum dado inventado."}
@app.get("/resumes")
def list_resumes(user=Depends(current_user)):
    return [dict(r) for r in store.all("SELECT id,filename,version,skills,created_at FROM resumes WHERE user_id=? ORDER BY version",(user,))]
def _job_dict(r):
    d=dict(r); d["requirements"]=json.loads(d.get("requirements") or "[]"); return d
@app.post("/jobs",status_code=201)
def create_job(body:JobIn,user=Depends(current_user)):
    ext=hashlib.sha256((body.title+body.company+body.url).encode()).hexdigest()[:32]
    if store.one("SELECT id FROM job_listings WHERE source='manual' AND external_id=?",(ext,)):
        raise HTTPException(409,"Vaga duplicada")
    i=uid(); req=body.requirements or extract_skills(body.description)
    store.q("INSERT INTO job_listings VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
      (i,user,"manual",ext,body.title,body.company,body.location,body.work_mode,body.url,body.description,json.dumps(req),body.expires_at,now()))
    return {"id":i,"requirements":req}
@app.get("/jobs")
def list_jobs(user=Depends(current_user)):
    rows=store.all("SELECT * FROM job_listings WHERE user_id=? OR user_id IS NULL ORDER BY created_at DESC",(user,))
    out=[]
    for r in rows:
        d=_job_dict(r); d["expired"]=bool(d.get("expires_at") and d["expires_at"]<now()); out.append(d)
    return out
@app.post("/connectors/greenhouse/sync")
def sync_greenhouse(body:GreenhouseIn,user=Depends(current_user)):
    try: jobs=GreenhouseConnector().fetch(body.board_token)
    except Exception as e: raise HTTPException(502,f"Falha no conector Greenhouse: {e}")
    created=updated=0
    for j in jobs:
        ex=store.one("SELECT id FROM job_listings WHERE source='greenhouse' AND external_id=?",(j["external_id"],))
        if ex:
            store.q("UPDATE job_listings SET title=?,location=?,url=?,description=?,requirements=? WHERE id=?",
              (j["title"],j["location"],j["url"],j["description"],json.dumps(j["requirements"]),ex["id"])); updated+=1
        else:
            store.q("INSERT INTO job_listings VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (uid(),None,"greenhouse",j["external_id"],j["title"],j["company"],j["location"],j["work_mode"],j["url"],j["description"],json.dumps(j["requirements"]),None,now())); created+=1
    store.audit(user,"greenhouse_sync",body.board_token)
    return {"created":created,"updated":updated,"source":"greenhouse"}
@app.get("/jobs/{job_id}/match")
def job_match(job_id:str,user=Depends(current_user)):
    r=store.one("SELECT * FROM job_listings WHERE id=? AND (user_id=? OR user_id IS NULL)",(job_id,user))
    if not r: raise HTTPException(404,"Vaga não encontrada")
    return match(get_profile(user),_job_dict(r))
@app.post("/applications/{job_id}",status_code=201)
def apply(job_id:str,user=Depends(current_user)):
    """Registra intenção. NUNCA envia candidatura sem aprovação explícita separada."""
    r=store.one("SELECT url FROM job_listings WHERE id=?",(job_id,))
    if not r: raise HTTPException(404,"Vaga não encontrada")
    i=uid(); store.q("INSERT INTO applications VALUES(?,?,?,?,?,?)",(i,user,job_id,"pending_approval",0,now()))
    return {"id":i,"status":"pending_approval","apply_url":r["url"],"note":"Envio só após aprovação explícita do usuário."}
@app.post("/applications/{app_id}/approve")
def approve(app_id:str,user=Depends(current_user)):
    r=store.one("SELECT * FROM applications WHERE id=? AND user_id=?",(app_id,user))
    if not r: raise HTTPException(404,"Candidatura não encontrada")
    store.q("UPDATE applications SET approved=1,status='approved_ready_to_apply' WHERE id=?",(app_id,))
    store.audit(user,"application_approved",app_id)
    return {"id":app_id,"status":"approved_ready_to_apply","note":"Use o link oficial da vaga para concluir."}
@app.get("/activity")
def activity(user=Depends(current_user)):
    return [dict(r) for r in store.all("SELECT action,detail,created_at FROM audit_logs WHERE user_id=? ORDER BY created_at DESC LIMIT 50",(user,))]
