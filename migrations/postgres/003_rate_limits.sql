BEGIN;
SET LOCAL search_path TO shopassist, pg_catalog;
CREATE TABLE IF NOT EXISTS request_limits (
 client_hash text PRIMARY KEY,
 window_start bigint NOT NULL,
 hits integer NOT NULL CHECK(hits>0)
);
ALTER TABLE request_limits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON request_limits FROM PUBLIC;
COMMIT;
