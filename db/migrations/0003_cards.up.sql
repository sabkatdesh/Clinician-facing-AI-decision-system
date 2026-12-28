-- M04a: what a disease card needs (ADR 0016, 0017). No new table, so RLS and grants from 0001 stay.
alter table knowledge.diseases
    add column slug text unique,
    add column name_bn text,
    add column disease_group text,
    add column batch integer;

alter table knowledge.cards
    add column format_version text,
    add column content_hash text;
alter table knowledge.cards drop constraint cards_status_check;
alter table knowledge.cards add constraint cards_status_check
    check (status in ('draft', 'ai_checked', 'in_review', 'signed', 'retired'));
create unique index cards_one_ai_checked on knowledge.cards (disease_id) where status = 'ai_checked';

alter table knowledge.card_citations
    add column claim_id text not null default '',
    add column kb_table_id uuid references knowledge.kb_tables (id) on delete restrict,
    add column figure_id uuid references knowledge.figures (id) on delete restrict,
    add column page_label text;
alter table knowledge.card_citations drop constraint card_citations_card_field_id_section_id_key;
alter table knowledge.card_citations add constraint card_citations_unique
    unique nulls not distinct (card_field_id, section_id, claim_id, page_label, kb_table_id, figure_id);

alter table knowledge.card_reviews
    add column reviewer_kind text not null default 'doctor' check (reviewer_kind in ('ai', 'doctor')),
    add column report jsonb;
alter table knowledge.card_reviews drop constraint card_reviews_decision_check;
alter table knowledge.card_reviews add constraint card_reviews_decision_check
    check (decision in ('approved', 'changes_requested', 'rejected', 'checked'));
alter table knowledge.card_reviews add constraint card_reviews_ai_never_signs
    check (reviewer_kind <> 'ai' or (decision <> 'approved' and signed_at is null));

create function knowledge.require_doctor_signature() returns trigger
language plpgsql set search_path = '' as $$
begin
    if new.status = 'signed' and not exists (
        select 1 from knowledge.card_reviews r
        where r.card_id = new.id and r.version = new.version
          and r.reviewer_kind = 'doctor' and r.decision = 'approved'
    ) then
        raise exception 'a card is signed only with a doctor''s approval of this version' using errcode = '23514';
    end if;
    return new;
end
$$;
revoke all on function knowledge.require_doctor_signature() from public, anon, authenticated;
create trigger cards_doctor_signature before insert or update on knowledge.cards
    for each row execute function knowledge.require_doctor_signature();
