CREATE TABLE IF NOT EXISTS installs (id BLOB PRIMARY KEY, day TEXT);
CREATE TABLE IF NOT EXISTS activity (id BLOB, day TEXT, version TEXT, PRIMARY KEY(id, day));
CREATE TABLE IF NOT EXISTS diagnostics (
    id BLOB, day TEXT, event TEXT, version TEXT, PRIMARY KEY(id, day, event, version)
);
CREATE INDEX IF NOT EXISTS activity_day ON activity(day);
CREATE INDEX IF NOT EXISTS diagnostics_day ON diagnostics(day);

DROP VIEW IF EXISTS usage_stats;
CREATE VIEW usage_stats AS
WITH recent AS (
    SELECT id, count(CASE WHEN day >= date('now', '-6 days') THEN 1 END) AS week
    FROM activity WHERE day BETWEEN date('now', '-29 days') AND date('now') GROUP BY id
)
SELECT date('now') AS through_utc,
    (SELECT count(*) FROM installs) AS reporting_installations,
    (SELECT count(*) FROM installs WHERE day >= date('now', '-29 days')) AS new_30d,
    count(*) AS active_30d, count(CASE WHEN week > 0 THEN 1 END) AS active_7d,
    count(CASE WHEN week >= 2 THEN 1 END) AS active_2_or_more_days_7d
FROM recent;

CREATE VIEW IF NOT EXISTS diagnostic_stats AS
SELECT version, event, count(DISTINCT id) AS installations_30d, count(*) AS installation_days_30d
FROM diagnostics WHERE day BETWEEN date('now', '-29 days') AND date('now')
GROUP BY version, event;

CREATE VIEW IF NOT EXISTS release_stats AS
WITH active AS (
    SELECT DISTINCT id, version FROM activity
    WHERE version IS NOT NULL AND day BETWEEN date('now', '-29 days') AND date('now')
), affected AS (
    SELECT DISTINCT id, version, event FROM diagnostics
    WHERE day BETWEEN date('now', '-29 days') AND date('now')
)
SELECT a.version, count(DISTINCT a.id) AS active_30d,
    count(DISTINCT CASE WHEN d.event = 'hook_error' THEN a.id END) AS hook_errors,
    count(DISTINCT CASE WHEN d.event = 'store_error' THEN a.id END) AS store_errors,
    count(DISTINCT CASE WHEN d.event = 'mismatch' THEN a.id END) AS mismatches,
    count(DISTINCT CASE WHEN d.event = 'unverified' THEN a.id END) AS unverified_trials,
    count(DISTINCT CASE WHEN d.event = 'undo' THEN a.id END) AS undos
FROM active a LEFT JOIN affected d ON a.id = d.id AND a.version = d.version
GROUP BY a.version;
