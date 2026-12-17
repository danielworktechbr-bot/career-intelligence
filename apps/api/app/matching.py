"""Motor determinístico e explicável. Pontuação NÃO é probabilidade de contratação."""
import re
KNOWN_SKILLS=["python","fastapi","typescript","react","next.js","postgresql","sql","linux","docker","git","aws","azure","siem","osint","redes","segurança","javascript","tailwind","pytest","api rest"]
def extract_skills(text):
    t=(text or "").lower()
    return sorted({s for s in KNOWN_SKILLS if re.search(r"(?<![\w.])"+re.escape(s)+r"(?![\w])",t)})
WEIGHTS={"skills":50,"experience":15,"education":10,"languages":10,"work_mode":15}
def match(profile, job, weights=None):
    w={**WEIGHTS,**(weights or {})}; total=sum(w.values()) or 1
    pskills={s.lower() for s in profile.get("skills",[])}
    req={s.lower() for s in job.get("requirements",[])} or set(extract_skills(job.get("description","")))
    found=sorted(pskills & req); missing=sorted(req-pskills)
    criteria={}
    criteria["skills"]=round(w["skills"]*(len(found)/len(req) if req else 0),1)
    exp=str(profile.get("experience","")).strip(); criteria["experience"]=w["experience"] if len(exp)>30 else (w["experience"]/2 if exp else 0)
    criteria["education"]=w["education"] if str(profile.get("education","")).strip() else 0
    langs={l.lower() for l in profile.get("languages",[])}
    criteria["languages"]=w["languages"] if langs else 0
    pref=str(profile.get("work_mode_preference","")).lower(); mode=str(job.get("work_mode","")).lower()
    criteria["work_mode"]=w["work_mode"] if (not pref or not mode or pref==mode or mode=="remote") else 0
    score=round(100*sum(criteria.values())/total)
    return {"score":score,"criteria":criteria,"weights":w,"strengths":found,"missing_requirements":missing,
      "recommendations":([f"Desenvolver ou evidenciar: {m}" for m in missing] or ["Requisitos identificados cobertos pelo perfil."]),
      "disclaimer":"Pontuação de compatibilidade explicável; não é probabilidade de contratação."}
