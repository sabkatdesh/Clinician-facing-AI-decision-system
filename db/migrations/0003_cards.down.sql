-- Drops what 0003 added. It stops while AI-checked cards exist.
do $$
begin
    if exists (select 1 from knowledge.cards where status = 'ai_checked') then
        raise exception 'ai_checked cards exist: retire or delete them before going down';
    end if;
end
$$;

drop trigger cards_doctor_signature on knowledge.cards;
drop function knowledge.require_doctor_signature();

delete from knowledge.card_reviews where decision = 'checked';
alter table knowledge.card_reviews drop constraint card_reviews_ai_never_signs;
alter table knowledge.card_reviews drop constraint card_reviews_decision_check;
alter table knowledge.card_reviews add constraint card_reviews_decision_check
    check (decision in ('approved', 'changes_requested', 'rejected'));
alter table knowledge.card_reviews drop column reviewer_kind, drop column report;

alter table knowledge.card_citations drop constraint card_citations_unique;
alter table knowledge.card_citations
    drop column claim_id, drop column kb_table_id, drop column figure_id, drop column page_label;
alter table knowledge.card_citations add constraint card_citations_card_field_id_section_id_key
    unique (card_field_id, section_id);

drop index knowledge.cards_one_ai_checked;
alter table knowledge.cards drop constraint cards_status_check;
alter table knowledge.cards add constraint cards_status_check
    check (status in ('draft', 'in_review', 'signed', 'retired'));
alter table knowledge.cards drop column format_version, drop column content_hash;

alter table knowledge.diseases drop column slug, drop column name_bn, drop column disease_group, drop column batch;
