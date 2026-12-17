"""Conectores públicos autorizados. Sem scraping, sem credenciais de terceiros."""
import httpx, re, html, time
from .matching import extract_skills
_last={}
def _rate(key, min_interval=2.0):
    t=time.monotonic(); wait=min_interval-(t-_last.get(key,0))
    if wait>0: time.sleep(min(wait,min_interval))
    _last[key]=time.monotonic()
def _clean(s): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",s or ""))).strip()
class GreenhouseConnector:
    """Greenhouse Job Board API pública: GET boards-api.greenhouse.io/v1/boards/{token}/jobs"""
    BASE="https://boards-api.greenhouse.io/v1/boards"
    def __init__(self, client=None): self.client=client or httpx.Client(timeout=20)
    def fetch(self, board_token):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", board_token or ""): raise ValueError("board token inválido")
        _rate("greenhouse")
        r=self.client.get(f"{self.BASE}/{board_token}/jobs",params={"content":"true"})
        r.raise_for_status()
        jobs=[]
        for j in r.json().get("jobs",[]):
            desc=_clean(j.get("content",""))
            jobs.append({"source":"greenhouse","external_id":str(j["id"]),"title":j.get("title",""),
              "company":board_token,"location":(j.get("location") or {}).get("name",""),
              "work_mode":"remote" if "remote" in ((j.get("location") or {}).get("name","").lower()) else "",
              "url":j.get("absolute_url",""),"description":desc[:8000],"requirements":extract_skills(desc)})
        return jobs
class LeverConnector:
    """Preparado para etapa seguinte (Postings API pública). Não ativado na 0.1.0."""
    def fetch(self, company): raise NotImplementedError("Conector Lever: próxima etapa")
class LinkedInConnector:
    """Somente links/direcionamento. Sem scraping; sem uso de API p/ elegibilidade sem autorização escrita."""
    def job_link(self, url):
        if not re.match(r"https://(www\.)?linkedin\.com/jobs/", url or ""): raise ValueError("URL LinkedIn Jobs inválida")
        return {"source":"linkedin_link","url":url,"note":"Candidatura manual no LinkedIn."}
