-- Preserve the latest amendment date supplied by the metadata review workflow.
ALTER TABLE document_versions
    ADD COLUMN last_amended_at DATE NULL AFTER published_at;
