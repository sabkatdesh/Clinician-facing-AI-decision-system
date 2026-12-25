-- M02 (ADR 0009, 0014): the knowledge layers. No patient data ever goes into this schema.
create extension if not exists vector with schema extensions;

create schema knowledge;
revoke all on schema knowledge from public, anon, authenticated;
alter default privileges in schema knowledge revoke all on tables from public, anon, authenticated;

create table knowledge.sources (
    id uuid primary key default gen_random_uuid(),
    slug text not null unique,
    title text not null,
    edition text,
    publisher text,
    license text not null,
    commercial_use boolean not null default false,
    priority smallint not null check (priority between 1 and 100),
    created_at timestamptz not null default now()
);

create table knowledge.documents (
    id uuid primary key default gen_random_uuid(),
    source_id uuid not null references knowledge.sources (id) on delete restrict,
    file_name text not null,
    content_hash text not null,
    page_count integer check (page_count > 0),
    unique (source_id, content_hash),
    created_at timestamptz not null default now()
);

create table knowledge.diseases (
    id uuid primary key default gen_random_uuid(),
    icd11_code text unique,
    name text not null unique,
    synonyms text[] not null default '{}',
    created_at timestamptz not null default now()
);

create table knowledge.sections (
    id uuid primary key default gen_random_uuid(),
    document_id uuid not null references knowledge.documents (id) on delete cascade,
    parent_id uuid,
    path text not null,
    title text not null,
    level smallint not null check (level >= 0),
    ordinal integer not null,
    page_start integer,
    page_end integer,
    section_type text not null default 'other' check (section_type in (
        'definition', 'epidemiology', 'etiology', 'pathophysiology', 'clinical_features', 'physical_examination',
        'diagnosis', 'differential', 'investigation', 'treatment', 'complications', 'prognosis', 'prevention',
        'other')),
    disease_id uuid references knowledge.diseases (id) on delete set null,
    text text not null default '',
    content_hash text not null,
    check (page_end >= page_start),
    check (parent_id <> id),
    unique (id, document_id),
    unique (document_id, path, ordinal),
    foreign key (parent_id, document_id) references knowledge.sections (id, document_id) on delete cascade,
    created_at timestamptz not null default now()
);

create table knowledge.chunks (
    id uuid primary key default gen_random_uuid(),
    section_id uuid not null references knowledge.sections (id) on delete cascade,
    ordinal integer not null,
    contextual_header text not null default '',
    text text not null check (length(text) > 0),
    embedding extensions.vector(1024) not null,
    embedding_model text not null,
    tsv tsvector generated always as (
        setweight(to_tsvector('english', text), 'A') || setweight(to_tsvector('english', contextual_header), 'B')
    ) stored,
    unique (section_id, ordinal),
    created_at timestamptz not null default now()
);

create table knowledge.kb_tables (
    id uuid primary key default gen_random_uuid(),
    section_id uuid not null references knowledge.sections (id) on delete cascade,
    ordinal integer not null,
    caption text not null default '',
    content jsonb not null,
    page integer,
    unique (section_id, ordinal),
    created_at timestamptz not null default now()
);

create table knowledge.figures (
    id uuid primary key default gen_random_uuid(),
    section_id uuid not null references knowledge.sections (id) on delete cascade,
    ordinal integer not null,
    caption text not null default '',
    description text not null,
    page integer,
    unique (section_id, ordinal),
    created_at timestamptz not null default now()
);

create table knowledge.cards (
    id uuid primary key default gen_random_uuid(),
    disease_id uuid not null references knowledge.diseases (id) on delete restrict,
    version integer not null check (version > 0),
    status text not null default 'draft' check (status in ('draft', 'in_review', 'signed', 'retired')),
    updated_at timestamptz not null default now(),
    unique (disease_id, version),
    unique (id, version),
    created_at timestamptz not null default now()
);

create table knowledge.card_fields (
    id uuid primary key default gen_random_uuid(),
    card_id uuid not null references knowledge.cards (id) on delete cascade,
    field text not null,
    value jsonb not null,
    conflict_flag boolean not null default false,
    unique (card_id, field),
    created_at timestamptz not null default now()
);

create table knowledge.card_citations (
    id uuid primary key default gen_random_uuid(),
    card_field_id uuid not null references knowledge.card_fields (id) on delete cascade,
    section_id uuid not null references knowledge.sections (id) on delete restrict,
    page integer,
    quote_hash text,
    unique (card_field_id, section_id),
    created_at timestamptz not null default now()
);

create table knowledge.card_reviews (
    id uuid primary key default gen_random_uuid(),
    card_id uuid not null,
    version integer not null,
    reviewer text not null,
    decision text not null check (decision in ('approved', 'changes_requested', 'rejected')),
    notes text not null default '',
    signed_at timestamptz,
    check (decision <> 'approved' or signed_at is not null),
    foreign key (card_id, version) references knowledge.cards (id, version) on delete restrict,
    created_at timestamptz not null default now()
);

create index chunks_embedding_hnsw on knowledge.chunks
    using hnsw (embedding extensions.vector_cosine_ops) with (m = 16, ef_construction = 64);
create index chunks_tsv_gin on knowledge.chunks using gin (tsv);
create index sections_disease_type on knowledge.sections (disease_id, section_type);
create index sections_type on knowledge.sections (section_type);
create index sections_parent on knowledge.sections (parent_id);
create index card_citations_section on knowledge.card_citations (section_id);
create index card_reviews_card on knowledge.card_reviews (card_id);
create unique index cards_one_signed_per_disease on knowledge.cards (disease_id) where status = 'signed';

create function knowledge.touch_updated_at() returns trigger language plpgsql set search_path = '' as $$
begin
    new.updated_at = now();
    return new;
end $$;
create trigger cards_updated_at before update on knowledge.cards
    for each row execute function knowledge.touch_updated_at();

-- Only the backend's direct `postgres` connection reads these: RLS on with no policies, and no grants.
alter table knowledge.sources enable row level security;
alter table knowledge.documents enable row level security;
alter table knowledge.diseases enable row level security;
alter table knowledge.sections enable row level security;
alter table knowledge.chunks enable row level security;
alter table knowledge.kb_tables enable row level security;
alter table knowledge.figures enable row level security;
alter table knowledge.cards enable row level security;
alter table knowledge.card_fields enable row level security;
alter table knowledge.card_citations enable row level security;
alter table knowledge.card_reviews enable row level security;
revoke all on all tables in schema knowledge from public, anon, authenticated;
