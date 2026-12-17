-- Career Intelligence 0.1.0 — PostgreSQL / Supabase-compatível
create extension if not exists pgcrypto;
-- pgvector preparado (ativar quando houver embeddings): create extension if not exists vector;
create table users(id uuid primary key default gen_random_uuid(),email text unique not null,password_hash text not null,created_at timestamptz default now());
create table professional_profiles(user_id uuid primary key references users(id) on delete cascade,name text,country text,location text,languages text[] default '{}',education text,experience text,interests text[] default '{}',work_mode_preference text,updated_at timestamptz default now());
create table skills(id uuid primary key default gen_random_uuid(),name text unique not null);
create table profile_skills(user_id uuid references users(id) on delete cascade,skill_id uuid references skills(id),primary key(user_id,skill_id));
create table resumes(id uuid primary key default gen_random_uuid(),user_id uuid not null references users(id) on delete cascade,filename text,storage_path text,created_at timestamptz default now());
create table resume_versions(id uuid primary key default gen_random_uuid(),resume_id uuid not null references resumes(id) on delete cascade,version int not null,extracted_text text,skills text[] default '{}',created_at timestamptz default now(),unique(resume_id,version));
create table job_sources(id uuid primary key default gen_random_uuid(),name text unique not null,kind text,enabled boolean default true);
create table job_listings(id uuid primary key default gen_random_uuid(),source_id uuid references job_sources(id),external_id text,title text not null,company text,location text,work_mode text,url text,description text,expires_at timestamptz,created_at timestamptz default now(),unique(source_id,external_id));
create table job_requirements(job_id uuid references job_listings(id) on delete cascade,skill_id uuid references skills(id),primary key(job_id,skill_id));
create table job_matches(id uuid primary key default gen_random_uuid(),user_id uuid references users(id) on delete cascade,job_id uuid references job_listings(id) on delete cascade,score int check(score between 0 and 100),criteria jsonb,created_at timestamptz default now(),unique(user_id,job_id));
create table applications(id uuid primary key default gen_random_uuid(),user_id uuid not null references users(id) on delete cascade,job_id uuid not null references job_listings(id),status text default 'pending_approval',created_at timestamptz default now(),unique(user_id,job_id));
create table application_approvals(id uuid primary key default gen_random_uuid(),application_id uuid not null references applications(id) on delete cascade,approved_by uuid not null references users(id),approved_at timestamptz default now());
create table agent_runs(id uuid primary key default gen_random_uuid(),user_id uuid references users(id),agent text,status text,detail jsonb,created_at timestamptz default now());
create table notifications(id uuid primary key default gen_random_uuid(),user_id uuid not null references users(id) on delete cascade,message text,read_at timestamptz,created_at timestamptz default now());
create table audit_logs(id uuid primary key default gen_random_uuid(),user_id uuid references users(id),action text,detail text,created_at timestamptz default now());
create index on job_listings(expires_at); create index on applications(user_id); create index on audit_logs(user_id,created_at desc);
