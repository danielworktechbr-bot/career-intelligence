import io, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
from fastapi.testclient import TestClient
from app.main import app
from app.matching import match, extract_skills
from app.connectors import GreenhouseConnector, LinkedInConnector
import httpx, pytest
c=TestClient(app)
def auth(email):
    c.post("/auth/register",json={"email":email,"password":"senha-forte-123"})
    t=c.post("/auth/login",json={"email":email,"password":"senha-forte-123"}).json()["access_token"]
    return {"Authorization":f"Bearer {t}"}
def test_health(): assert c.get("/health").json()["version"]=="0.1.0"
def test_auth_and_route_protection():
    assert c.get("/profile").status_code==401
    h=auth("a@teste.dev"); assert c.get("/profile",headers=h).status_code==200
    assert c.post("/auth/login",json={"email":"a@teste.dev","password":"errada-123"}).status_code==401
def test_user_isolation_and_match():
    h1=auth("b@teste.dev"); h2=auth("c@teste.dev")
    c.put("/profile",headers=h1,json={"name":"B","skills":["python","fastapi"],"experience":"x"*40,"education":"Tecnólogo","languages":["português"],"work_mode_preference":"remote"})
    job=c.post("/jobs",headers=h1,json={"title":"Dev Python","company":"ACME","work_mode":"remote","description":"python fastapi postgresql"}).json()
    assert c.post("/jobs",headers=h1,json={"title":"Dev Python","company":"ACME","description":"python"}).status_code==409  # dedup
    m=c.get(f"/jobs/{job['id']}/match",headers=h1).json()
    assert m["score"]>50 and "postgresql" in m["missing_requirements"] and "não é probabilidade" in m["disclaimer"]
    assert c.get(f"/jobs/{job['id']}/match",headers=h2).status_code==404  # isolamento
def test_resume_pdf():
    h=auth("d@teste.dev")
    from pypdf import PdfWriter
    # PDF mínimo com texto via reportlab não disponível: usa PDF em branco válido + valida fluxo/versão
    w=PdfWriter(); w.add_blank_page(200,200); buf=io.BytesIO(); w.write(buf)
    r=c.post("/resumes",headers=h,files={"file":("cv.pdf",buf.getvalue(),"application/pdf")})
    assert r.status_code==201 and r.json()["version"]==1
    assert c.post("/resumes",headers=h,files={"file":("cv.txt",b"oi","text/plain")}).status_code==422
def test_application_requires_approval():
    h=auth("e@teste.dev")
    job=c.post("/jobs",headers=h,json={"title":"SOC Jr","url":"https://example.com/vaga"}).json()
    a=c.post(f"/applications/{job['id']}",headers=h).json()
    assert a["status"]=="pending_approval"
    assert c.post(f"/applications/{a['id']}/approve",headers=h).json()["status"]=="approved_ready_to_apply"
def test_greenhouse_connector_mocked():
    def handler(req):
        return httpx.Response(200,json={"jobs":[{"id":1,"title":"Backend","location":{"name":"Remote"},"absolute_url":"https://boards.greenhouse.io/x/jobs/1","content":"&lt;p&gt;Python FastAPI&lt;/p&gt;"}]})
    conn=GreenhouseConnector(httpx.Client(transport=httpx.MockTransport(handler)))
    jobs=conn.fetch("acme"); assert jobs[0]["requirements"]==["fastapi","python"] and jobs[0]["work_mode"]=="remote"
    with pytest.raises(ValueError): conn.fetch("../etc")
def test_linkedin_link_only():
    assert LinkedInConnector().job_link("https://www.linkedin.com/jobs/view/123")["source"]=="linkedin_link"
    with pytest.raises(ValueError): LinkedInConnector().job_link("https://evil.example/jobs/1")
def test_matching_unit():
    assert extract_skills("Uso Python e SQL") == ["python","sql"]
    assert match({"skills":[]},{"requirements":["python"]})["score"]<50
