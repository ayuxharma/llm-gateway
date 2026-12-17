BEGIN;

ALTER TABLE usage_events
    ADD COLUMN cache_status TEXT NOT NULL DEFAULT 'miss'
    CHECK (cache_status IN ('miss', 'exact'));

COMMIT;