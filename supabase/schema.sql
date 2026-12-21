-- SHEI-Q schema. Paste into the Supabase SQL editor. Safe to re-run.
-- Units: battery_soc / battery_soh are percent (0-100); priority 1 = most urgent.
-- vehicles, deliveries and charging_stations use readable text ids (EV-1, D-1, CS-1).

create table if not exists vehicles (
  id text primary key,
  name text not null,
  lat double precision not null,
  lng double precision not null,
  battery_soc numeric not null check (battery_soc between 0 and 100),
  battery_soh numeric not null default 100 check (battery_soh between 0 and 100),
  capacity_kwh numeric not null check (capacity_kwh > 0),
  load_kg numeric not null default 0 check (load_kg >= 0),
  status text not null default 'idle' check (status in ('idle','delivering','charging','stranded')),
  updated_at timestamptz not null default now()
);

create table if not exists deliveries (
  id text primary key,
  dest_lat double precision not null,
  dest_lng double precision not null,
  weight_kg numeric not null check (weight_kg > 0),
  deadline_min integer not null check (deadline_min > 0),
  priority integer not null default 2 check (priority between 1 and 3),
  assigned_vehicle text references vehicles(id) on delete set null,
  status text not null default 'pending' check (status in ('pending','assigned','delivered','failed'))
);

create table if not exists charging_stations (
  id text primary key,
  name text not null,
  lat double precision not null,
  lng double precision not null,
  total_chargers integer not null check (total_chargers >= 0),
  free_chargers integer not null check (free_chargers >= 0),
  rate_kw numeric not null check (rate_kw > 0),
  wait_min numeric not null default 0 check (wait_min >= 0)
);

create table if not exists disruptions (
  id uuid primary key default gen_random_uuid(),
  type text not null check (type in ('traffic','breakdown','station_outage')),
  target_id text not null,
  payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists plans (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('original','recovery')),
  disruption_id uuid references disruptions(id) on delete cascade,
  assignments jsonb not null default '[]'::jsonb,
  v2v_transfers jsonb not null default '[]'::jsonb,
  charging jsonb not null default '[]'::jsonb,
  total_energy_kwh numeric,
  late_deliveries integer not null default 0,
  feasible boolean not null default true,
  created_at timestamptz not null default now()
);

-- plan_id is null for benchmark runs that are not tied to a plan.
create table if not exists solver_runs (
  id uuid primary key default gen_random_uuid(),
  plan_id uuid references plans(id) on delete set null,
  solver text not null check (solver in ('greedy','bruteforce','qaoa_aer','qaoa_ibm')),
  n_vehicles integer,
  n_qubits integer,
  status text not null default 'queued' check (status in ('queued','running','done','failed')),
  objective numeric,
  runtime_ms numeric,
  feasible boolean,
  optimality_gap numeric,
  backend_name text,
  ibm_job_id text,
  created_at timestamptz not null default now()
);

create table if not exists agent_logs (
  id bigint generated always as identity primary key,
  agent text not null,
  activity text not null,
  decision text,
  created_at timestamptz not null default now()
);

create index if not exists solver_runs_created_idx on solver_runs (created_at desc);
create index if not exists agent_logs_created_idx on agent_logs (created_at desc);

-- Public read-only RLS + Realtime on every table.
-- The backend writes with the service role key, which bypasses RLS.
do $$
declare
  t text;
begin
  foreach t in array array['vehicles','deliveries','charging_stations','disruptions','plans','solver_runs','agent_logs']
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
