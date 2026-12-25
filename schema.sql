create table if not exists public.events (
  id          bigint generated always as identity primary key,
  dedup_key   text not null unique,
  venue_id    text not null,
  title       text not null,
  date        date not null,
  time        text,
  price       text,
  age_limit   text,
  event_type  text not null check (event_type in ('music','art')),
  source      text not null,
  source_url  text,
  source_urls jsonb not null default '[]',
  is_demo     boolean not null default false,
  updated_at  timestamptz not null default now()
);
create index if not exists events_date on public.events (date);

create table if not exists public.social_posts (
  source_url text primary key,
  payload    jsonb not null,
  status     text not null,
  detail     text,
  updated_at timestamptz not null default now()
);

-- RLS on with no policies: only the backend (service key) can read or write.
alter table public.events enable row level security;
alter table public.social_posts enable row level security;
