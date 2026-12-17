# Career Intelligence 0.1.0
Plataforma SaaS de inteligência profissional, descoberta de vagas e gestão inteligente de candidaturas. Orçamento zero: open source + APIs públicas autorizadas.
## Rodar local
Backend: `cd apps/api && python -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --reload` (http://localhost:8000/docs)
Frontend: `cd apps/web && npm install && npm run dev` (http://localhost:3000)
Testes: `cd apps/api && pip install -r requirements.txt -r requirements-test.txt && python -m pytest tests -q`
Banco produção: aplicar `database/migrations/001_foundation.sql` + `database/policies/rls.sql` no PostgreSQL/Supabase. Local dev/test usa SQLite.
## Regras
Sem scraping proibido, sem senhas de terceiros, sem candidatura sem aprovação explícita, sem competências inventadas. Pontuação de compatibilidade não é probabilidade de contratação.
