# Arquitetura
apps/web (Next.js/React/TS/Tailwind) → apps/api (FastAPI/Pydantic) → PostgreSQL (Supabase-compatível, RLS, pgvector preparado).
connectors/ (Greenhouse ativo; Lever próximo; LinkedIn só links), intelligence/ (matching determinístico), agents/ (futuro, com aprovação humana), database/ (migrations+policies), infrastructure/ (Docker).
