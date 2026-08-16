-- MySQL 8.0+ schema. Run only against the isolated urban_renewal_agent database.

CREATE TABLE documents (
    id CHAR(36) PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    document_type VARCHAR(64) NOT NULL,
    city VARCHAR(128) NOT NULL,
    issuer VARCHAR(255) NULL,
    document_number VARCHAR(128) NULL,
    source_url VARCHAR(2048) NULL,
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_documents_scope (city, document_type, status),
    INDEX idx_documents_issuer_number (issuer, document_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE document_versions (
    id CHAR(36) PRIMARY KEY,
    document_id CHAR(36) NOT NULL,
    file_name VARCHAR(512) NOT NULL,
    file_hash CHAR(64) NOT NULL,
    mime_type VARCHAR(128) NOT NULL,
    published_at DATE NULL,
    effective_from DATE NULL,
    effective_to DATE NULL,
    imported_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_document_versions_document
        FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    UNIQUE KEY uq_document_version_hash (document_id, file_hash),
    INDEX idx_document_versions_effective (effective_from, effective_to)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE document_sections (
    id CHAR(36) PRIMARY KEY,
    document_version_id CHAR(36) NOT NULL,
    ordinal INT NOT NULL,
    heading VARCHAR(1000) NULL,
    page_number INT NULL,
    clause_label VARCHAR(255) NULL,
    CONSTRAINT fk_document_sections_version
        FOREIGN KEY (document_version_id) REFERENCES document_versions(id) ON DELETE CASCADE,
    UNIQUE KEY uq_section_ordinal (document_version_id, ordinal)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE document_chunks (
    id CHAR(36) PRIMARY KEY,
    document_version_id CHAR(36) NOT NULL,
    section_id CHAR(36) NULL,
    ordinal INT NOT NULL,
    content LONGTEXT NOT NULL,
    char_start INT NOT NULL,
    char_end INT NOT NULL,
    CONSTRAINT fk_document_chunks_version
        FOREIGN KEY (document_version_id) REFERENCES document_versions(id) ON DELETE CASCADE,
    CONSTRAINT fk_document_chunks_section
        FOREIGN KEY (section_id) REFERENCES document_sections(id) ON DELETE SET NULL,
    UNIQUE KEY uq_chunk_ordinal (document_version_id, ordinal),
    FULLTEXT KEY ft_document_chunks_content (content) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE knowledge_cards (
    id CHAR(36) PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    question_patterns JSON NOT NULL,
    answer TEXT NOT NULL,
    formula VARCHAR(1000) NULL,
    unit VARCHAR(128) NULL,
    scope_city VARCHAR(128) NULL,
    scope_condition TEXT NULL,
    status VARCHAR(32) NOT NULL,
    verified_at DATE NOT NULL,
    source_document_id CHAR(36) NOT NULL,
    source_location VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_knowledge_cards_source_document
        FOREIGN KEY (source_document_id) REFERENCES documents(id),
    INDEX idx_knowledge_cards_scope (scope_city, status),
    FULLTEXT KEY ft_knowledge_cards_text (title, answer) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE citations (
    id CHAR(36) PRIMARY KEY,
    knowledge_card_id CHAR(36) NULL,
    document_chunk_id CHAR(36) NOT NULL,
    claim TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_citations_knowledge_card
        FOREIGN KEY (knowledge_card_id) REFERENCES knowledge_cards(id) ON DELETE CASCADE,
    CONSTRAINT fk_citations_document_chunk
        FOREIGN KEY (document_chunk_id) REFERENCES document_chunks(id) ON DELETE CASCADE,
    CHECK (knowledge_card_id IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE ingestion_runs (
    id CHAR(36) PRIMARY KEY,
    document_version_id CHAR(36) NULL,
    status VARCHAR(32) NOT NULL,
    parser_name VARCHAR(128) NOT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP NULL,
    error_message TEXT NULL,
    CONSTRAINT fk_ingestion_runs_version
        FOREIGN KEY (document_version_id) REFERENCES document_versions(id) ON DELETE SET NULL,
    INDEX idx_ingestion_runs_status (status, started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE query_audits (
    id CHAR(36) PRIMARY KEY,
    question TEXT NOT NULL,
    query_kind VARCHAR(32) NOT NULL,
    retrieval_mode VARCHAR(32) NOT NULL,
    response_status VARCHAR(32) NOT NULL,
    cached BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_query_audits_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
