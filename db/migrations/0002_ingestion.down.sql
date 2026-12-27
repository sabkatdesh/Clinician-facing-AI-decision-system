-- Drops what 0002 added. A reload of the book restores the data.
drop index knowledge.chunks_figure;
drop index knowledge.chunks_kb_table;
drop index knowledge.sections_disease_candidate;

alter table knowledge.chunks drop column kb_table_id, drop column figure_id, drop column content_hash;
alter table knowledge.figures
    drop column number, drop column page_label, drop column description_model, drop column needs_review,
    drop column content_hash;
alter table knowledge.kb_tables
    drop column number, drop column page_label, drop column is_dosing, drop column needs_review,
    drop column content_hash;
alter table knowledge.sections
    drop column seq, drop column page_label_start, drop column page_label_end, drop column extra_types,
    drop column section_type_source, drop column disease_candidate;
alter table knowledge.documents drop column pipeline_version, drop column ingested_at;
