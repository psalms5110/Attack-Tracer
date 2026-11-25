-- Review and apply once using the approved migration process and restricted role.
-- Existing nine-table database; do not run against production without backup.
-- No backfill: existing Incidents are not automatically given provenance.
BEGIN;
CREATE TABLE scenario_b_reason_bindings (
    incident_id VARCHAR PRIMARY KEY REFERENCES incident_attack_paths(incident_id),
    policy VARCHAR NOT NULL,
    binding_sha256 VARCHAR(64) NOT NULL,
    binding JSONB NOT NULL,
    CONSTRAINT ck_scenario_b_binding_policy CHECK (policy = 'scenario_b_incident_scoped_reason_v0.1.0'),
    CONSTRAINT ck_scenario_b_binding_digest CHECK (binding_sha256 ~ '^[a-f0-9]{64}$'),
    CONSTRAINT ck_scenario_b_binding_object CHECK (jsonb_typeof(binding) = 'object'),
    CONSTRAINT ck_scenario_b_binding_identity CHECK (
        (binding->>'incident_id') IS NOT DISTINCT FROM incident_id
        AND (binding->>'policy') IS NOT DISTINCT FROM policy
        AND (binding->>'binding_sha256') IS NOT DISTINCT FROM binding_sha256
    )
);
COMMIT;
