"""Insert-only enforcement for the audit log (Req §7.4, §9).

A trigger blocks UPDATE/DELETE at the database layer so the hash chain cannot be
rewritten even by code paths that bypass the model guard. (Full RLS policies with
dedicated roles are added during Phase 3 hardening.)
"""

from __future__ import annotations

from django.db import migrations

CREATE = """
CREATE OR REPLACE FUNCTION audit_block_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_auditlog is insert-only (% not allowed)', TG_OP;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_no_update ON audit_auditlog;
CREATE TRIGGER trg_audit_no_update
    BEFORE UPDATE OR DELETE ON audit_auditlog
    FOR EACH ROW EXECUTE FUNCTION audit_block_mutation();
"""

DROP = """
DROP TRIGGER IF EXISTS trg_audit_no_update ON audit_auditlog;
DROP FUNCTION IF EXISTS audit_block_mutation();
"""


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]

    operations = [migrations.RunSQL(CREATE, reverse_sql=DROP)]
