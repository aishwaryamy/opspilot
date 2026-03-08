create table if not exists orgs (
  id uuid primary key,
  name text not null,
  created_at timestamptz not null default now()
);

create table if not exists users (
  id uuid primary key,
  email text not null unique,
  name text,
  created_at timestamptz not null default now()
);

create table if not exists memberships (
  org_id uuid references orgs(id) on delete cascade,
  user_id uuid references users(id) on delete cascade,
  role text not null default 'member',
  created_at timestamptz not null default now(),
  primary key (org_id, user_id)
);

create table if not exists projects (
  id uuid primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  name text not null,
  created_at timestamptz not null default now()
);

create table if not exists documents (
  id uuid primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  project_id uuid references projects(id) on delete set null,
  source text not null,
  title text,
  raw_text text,
  created_at timestamptz not null default now()
);

create table if not exists chunks (
  id uuid primary key,
  document_id uuid not null references documents(id) on delete cascade,
  org_id uuid not null references orgs(id) on delete cascade,
  content text not null,
  token_count int,
  created_at timestamptz not null default now()
);

create index if not exists idx_chunks_org on chunks(org_id);
create index if not exists idx_docs_org on documents(org_id);

create table if not exists conversations (
  id uuid primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  user_id uuid not null references users(id) on delete cascade,
  title text,
  created_at timestamptz not null default now()
);

create table if not exists messages (
  id uuid primary key,
  conversation_id uuid not null references conversations(id) on delete cascade,
  org_id uuid not null references orgs(id) on delete cascade,
  role text not null,
  content text not null,
  tool_name text,
  created_at timestamptz not null default now()
);

create index if not exists idx_messages_conv on messages(conversation_id, created_at);

create table if not exists memories (
  id uuid primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  user_id uuid references users(id) on delete cascade,
  scope text not null,
  key text not null,
  value jsonb not null,
  updated_at timestamptz not null default now()
);

create unique index if not exists uniq_memory
on memories(org_id, user_id, scope, key);

create table if not exists traces (
  id uuid primary key,
  org_id uuid not null references orgs(id) on delete cascade,
  conversation_id uuid references conversations(id) on delete set null,
  name text not null,
  status text not null,
  meta jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_traces_org_time on traces(org_id, created_at desc);
