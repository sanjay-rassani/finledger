# FinLedger — Django Core Service

The system of record (Req §5, §10.1): identity, accounts, ledger, transactions,
payments, budgets/goals, notifications, audit, permissions, and exchange rates.
Exposes REST (DRF) endpoints for auth/uploads/webhooks and the Django Admin, and
hosts user-facing WebSockets via Channels (Phase 2).

## Layout

```
config/           # settings split (base/dev/prod/test), urls, asgi, wsgi
apps/             # bounded contexts (users, accounts, ledger, ...)
infrastructure/   # cache, messaging, storage, security adapters
tests/            # unit, integration, factories, contract
```

## Local development

From the repo root, prefer the Makefile:

```bash
make up        # start Postgres, Redis, PgBouncer, MinIO
make migrate   # apply migrations
make seed      # load demo data
make test      # run the test suite
```

Or directly (with the dev extras installed):

```bash
pip install -e ".[dev]"
python manage.py migrate
python manage.py runserver
```

Settings are selected via `DJANGO_SETTINGS_MODULE`
(`config.settings.dev` | `prod` | `test`). Configuration comes from environment
variables — see `.env.example` at the repo root. No secrets are committed.
