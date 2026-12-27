-- M03b (ADR 0009, 0015): what book ingestion needs to cite, filter and re-load. Additive only.
alter table knowledge.documents
    add column pipeline_version text,
    add column ingested_at timestamptz; -- null = the load is not complete

alter table knowledge.sections
    add column seq integer, -- order in the book
    add column page_label_start text, -- printed page, for citations; page_start and page_end are PDF pages
    add column page_label_end text,
    add column extra_types text[] not null default '{}', -- "Etiology and epidemiology" has two types
    add column section_type_source text check (section_type_source in ('rule', 'llm', 'inherited', 'none')),
    add column disease_candidate text; -- a heading, not a disease yet: M04 maps it to disease_id

alter table knowledge.kb_tables
    add column number text,
    add column page_label text,
    add column is_dosing boolean not null default false,
    add column needs_review boolean not null default false,
    add column content_hash text;

alter table knowledge.figures
    add column number text,
    add column page_label text,
    add column description_model text, -- null = the caption only, no model saw the picture
    add column needs_review boolean not null default false,
    add column content_hash text;

alter table knowledge.chunks
    add column kb_table_id uuid references knowledge.kb_tables (id) on delete cascade,
    add column figure_id uuid references knowledge.figures (id) on delete cascade,
    add column content_hash text;

create index sections_disease_candidate on knowledge.sections (disease_candidate);
create index chunks_kb_table on knowledge.chunks (kb_table_id);
create index chunks_figure on knowledge.chunks (figure_id);
