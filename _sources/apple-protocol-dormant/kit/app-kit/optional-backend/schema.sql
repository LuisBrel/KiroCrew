-- Design scaffold only. NOT executed here; NO production identity/RLS policy supplied.
-- Application clients MUST NOT connect as owner/superuser/BYPASSRLS.
BEGIN;
CREATE TABLE tenants (
    id uuid PRIMARY KEY,
    display_name text NOT NULL CHECK (length(display_name) BETWEEN 1 AND 200)
);
CREATE TABLE memberships (
    tenant_id uuid NOT NULL REFERENCES tenants(id),
    user_subject text NOT NULL CHECK (length(user_subject) BETWEEN 1 AND 512),
    role text NOT NULL CHECK (role IN ('owner','editor','viewer')),
    PRIMARY KEY (tenant_id, user_subject)
);
CREATE TABLE jobs (
    id uuid PRIMARY KEY,
    tenant_id uuid NOT NULL REFERENCES tenants(id),
    title text NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    body jsonb NOT NULL DEFAULT '{}'::jsonb,
    version bigint NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz,
    UNIQUE (id, tenant_id)
);
CREATE TABLE assets (
    id uuid PRIMARY KEY,
    tenant_id uuid NOT NULL,
    job_id uuid NOT NULL,
    object_key text NOT NULL UNIQUE,
    sha256 text NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
    byte_length bigint NOT NULL CHECK (byte_length > 0 AND byte_length <= 25000000),
    FOREIGN KEY (job_id, tenant_id) REFERENCES jobs(id, tenant_id)
);
CREATE INDEX jobs_tenant_changed ON jobs(tenant_id, updated_at, id);
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenants FORCE ROW LEVEL SECURITY;
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships FORCE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs FORCE ROW LEVEL SECURITY;
ALTER TABLE assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE assets FORCE ROW LEVEL SECURITY;
-- No policies: default deny for ordinary roles, intentionally nonfunctional until reviewed.
-- Add provider-specific authenticated policies and separate scoped roles ONLY after tests.
COMMIT;
