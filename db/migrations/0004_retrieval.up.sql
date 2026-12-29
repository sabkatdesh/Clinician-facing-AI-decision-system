-- M05b: the card-claim index and the disease-section map that retrieval v2 searches. Additive: 0001-0003 untouched.
create table knowledge.card_index (
    id uuid primary key default gen_random_uuid(),
    card_id uuid not null references knowledge.cards (id) on delete cascade,
    disease_id uuid not null references knowledge.diseases (id) on delete cascade,
    field text not null,
    item_id text not null,
    text text not null check (length(text) > 0),
    embedding extensions.vector(1024) not null,
    embedding_model text not null,
    tsv tsvector generated always as (
        to_tsvector('english'::regconfig, text) || to_tsvector('simple'::regconfig, text)
    ) stored,
    content_hash text not null,
    unique (card_id, field, item_id),
    created_at timestamptz not null default now()
);

create table knowledge.disease_sections (
    disease_id uuid not null references knowledge.diseases (id) on delete cascade,
    section_id uuid not null references knowledge.sections (id) on delete cascade,
    via text not null check (via in ('citation', 'heading', 'mention')),
    primary key (disease_id, section_id),
    created_at timestamptz not null default now()
);

create index card_index_embedding_hnsw on knowledge.card_index
    using hnsw (embedding extensions.vector_cosine_ops) with (m = 16, ef_construction = 64);
create index card_index_tsv_gin on knowledge.card_index using gin (tsv);
create index disease_sections_section on knowledge.disease_sections (section_id);

alter table knowledge.card_index enable row level security;
alter table knowledge.disease_sections enable row level security;
revoke all on knowledge.card_index, knowledge.disease_sections from public, anon, authenticated;
