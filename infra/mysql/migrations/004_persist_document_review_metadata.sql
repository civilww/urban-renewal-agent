-- Persist human-review metadata so vector eligibility is auditable in MySQL.
-- Existing rows intentionally default to untrusted values and require an explicit approved re-sync.
ALTER TABLE documents
    ADD COLUMN review_status VARCHAR(32) NOT NULL DEFAULT 'unreviewed' AFTER status,
    ADD COLUMN evidence_layer VARCHAR(64) NOT NULL DEFAULT 'unclassified' AFTER review_status,
    ADD INDEX idx_documents_vector_eligibility (status, review_status, evidence_layer, city);