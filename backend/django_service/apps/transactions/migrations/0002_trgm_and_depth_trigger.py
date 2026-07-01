"""pg_trgm search indexes + DB-enforced category depth (Req §3.3, §7.6)."""

from __future__ import annotations

from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations

CREATE_TRGM_INDEXES = """
CREATE INDEX IF NOT EXISTS txn_merchant_trgm_idx
    ON transactions_transaction USING gin (merchant_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS txn_desc_trgm_idx
    ON transactions_transaction USING gin (description gin_trgm_ops);
"""

DROP_TRGM_INDEXES = """
DROP INDEX IF EXISTS txn_merchant_trgm_idx;
DROP INDEX IF EXISTS txn_desc_trgm_idx;
"""

CREATE_DEPTH_TRIGGER = """
CREATE OR REPLACE FUNCTION enforce_category_depth() RETURNS trigger AS $$
DECLARE parent_depth int;
BEGIN
    IF NEW.parent_id IS NULL THEN
        NEW.depth := 0;
    ELSE
        SELECT depth INTO parent_depth
        FROM transactions_category WHERE id = NEW.parent_id;
        NEW.depth := parent_depth + 1;
    END IF;
    IF NEW.depth > 1 THEN
        RAISE EXCEPTION 'Category nesting cannot exceed 2 levels (depth %)', NEW.depth;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_category_depth ON transactions_category;
CREATE TRIGGER trg_category_depth
    BEFORE INSERT OR UPDATE ON transactions_category
    FOR EACH ROW EXECUTE FUNCTION enforce_category_depth();
"""

DROP_DEPTH_TRIGGER = """
DROP TRIGGER IF EXISTS trg_category_depth ON transactions_category;
DROP FUNCTION IF EXISTS enforce_category_depth();
"""


class Migration(migrations.Migration):
    dependencies = [("transactions", "0001_initial")]

    operations = [
        TrigramExtension(),
        migrations.RunSQL(CREATE_TRGM_INDEXES, reverse_sql=DROP_TRGM_INDEXES),
        migrations.RunSQL(CREATE_DEPTH_TRIGGER, reverse_sql=DROP_DEPTH_TRIGGER),
    ]
