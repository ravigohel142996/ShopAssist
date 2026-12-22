BEGIN;
SET LOCAL search_path TO shopassist, pg_catalog;
CREATE TABLE IF NOT EXISTS conversation_sessions (
 conversation_id text PRIMARY KEY REFERENCES conversations(id) ON DELETE CASCADE,
 session_hash text NOT NULL,
 expires_at bigint NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON conversation_sessions(expires_at);
ALTER TABLE conversation_sessions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON conversation_sessions FROM PUBLIC;
COMMIT;
