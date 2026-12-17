-- Row Level Security: isolamento por usuário (Supabase: auth.uid())
alter table professional_profiles enable row level security;
alter table resumes enable row level security;
alter table job_matches enable row level security;
alter table applications enable row level security;
alter table notifications enable row level security;
alter table audit_logs enable row level security;
create policy own_profile on professional_profiles using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy own_resumes on resumes using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy own_matches on job_matches using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy own_applications on applications using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy own_notifications on notifications using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy own_audit on audit_logs using(user_id=auth.uid());
-- job_listings: leitura pública de vagas de fontes públicas; escrita só via backend (service role)
alter table job_listings enable row level security;
create policy public_jobs_read on job_listings for select using(true);
