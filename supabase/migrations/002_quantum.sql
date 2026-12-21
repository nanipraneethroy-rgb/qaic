-- SHEI-Q Quantum Upgrade migration (002).
-- Run AFTER supabase/schema.sql in the Supabase SQL editor. Safe to re-run.
-- Keeps all existing tables and columns intact.

-- 1. Geographic zones created by zone decomposition for a recovery plan.
create table if not exists zones (
  id uuid primary key default gen_random_uuid(),
  plan_id uuid references plans(id) on delete cascade,
  vehicle_ids text[] not null default '{}',
  delivery_ids text[] not null default '{}',
  n_qubits integer not null check (n_qubits >= 0),
  created_at timestamptz not null default now()
);

-- 2. Extend solver_runs with quantum metadata and expanded solver values.
alter table solver_runs
  add column if not exists module text not null default 'assignment',
  add column if not exists zone_id uuid references zones(id) on delete set null,
  add column if not exists warm_start boolean not null default false,
  add column if not exists cvar_alpha numeric,
  add column if not exists reps integer,
  add column if not exists optimizer text,
  add column if not exists shots integer,
  add column if not exists circuit_depth integer,
  add column if not exists approx_ratio numeric,
  add column if not exists p_optimal numeric,
  add column if not exists convergence jsonb not null default '[]'::jsonb,
  add column if not exists histogram jsonb not null default '[]'::jsonb,
  add column if not exists circuit_text text,
  add column if not exists qubo_meta jsonb not null default '{}'::jsonb;

-- Replace solver/module check constraints idempotently.
do $$
declare
  c record;
begin
  for c in
    select conname
    from pg_constraint
    where conrelid = 'public.solver_runs'::regclass
      and contype = 'c'
      and (
        pg_get_constraintdef(oid) ~* '\bsolver\b'
        or pg_get_constraintdef(oid) ~* '\bmodule\b'
        or pg_get_constraintdef(oid) ~* '\bcvar_alpha\b'
      )
  loop
    execute format('alter table public.solver_runs drop constraint %I', c.conname);
  end loop;
end $$;

alter table solver_runs
  add constraint solver_runs_solver_check
    check (solver in (
      'greedy', 'bruteforce', 'annealing',
      'qaoa_aer', 'qaoa_noisy', 'qaoa_ibm', 'vqe_aer'
    )),
  add constraint solver_runs_module_check
    check (module in ('assignment', 'charging', 'routing')),
  add constraint solver_runs_cvar_alpha_check
    check (cvar_alpha is null or (cvar_alpha > 0 and cvar_alpha <= 1));

-- 3. Scaling benchmarks across qubit counts, solvers, variants, and trials.
create table if not exists benchmarks (
  id uuid primary key default gen_random_uuid(),
  n_qubits integer not null check (n_qubits > 0),
  solver text not null,
  variant text not null default 'plain',
  trial integer not null default 0 check (trial >= 0),
  objective numeric,
  approx_ratio numeric,
  p_optimal numeric,
  runtime_ms numeric,
  feasible boolean,
  created_at timestamptz not null default now()
);

create index if not exists zones_plan_idx on zones (plan_id);
create index if not exists solver_runs_zone_idx on solver_runs (zone_id);
create index if not exists solver_runs_module_idx on solver_runs (module, created_at desc);
create index if not exists benchmarks_qubits_idx on benchmarks (n_qubits, solver, variant);

-- 4. Public read-only RLS + Realtime on the new tables.
-- The backend writes with the service role key, which bypasses RLS.
do $$
declare
  t text;
begin
  foreach t in array array['zones', 'benchmarks']
  loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists "public read" on public.%I', t);
    execute format('create policy "public read" on public.%I for select to anon, authenticated using (true)', t);
    if not exists (
      select 1 from pg_publication_tables
      where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = t
    ) then
      execute format('alter publication supabase_realtime add table public.%I', t);
    end if;
  end loop;
end $$;
