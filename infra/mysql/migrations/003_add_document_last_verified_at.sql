-- Preserve the date when an authorized reviewer last checked the source metadata.
ALTER TABLE documents
    ADD COLUMN last_verified_at DATE NULL AFTER status;
