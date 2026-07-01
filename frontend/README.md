# FinLedger Frontend

Next.js 14 (App Router) + TypeScript + Tailwind dashboard (Req §6, §13).
Bootstrapped in Phase 1 (Checkpoint 1.13).

## Stack

- **Next.js 14 / React 18** — App Router, all data views are client components.
- **TanStack React Query** — REST-backed data fetching/caching (auth, accounts,
  transactions, goals, exchange rates).
- **Tailwind CSS** — utility styling with an AA-contrast brand palette.
- **@axe-core/react** — accessibility auditing in development (logs to console).

## Pages

| Route            | Purpose                                                            |
| ---------------- | ------------------------------------------------------------------ |
| `/login`         | Session login (handles the MFA challenge step)                     |
| `/register`      | Account creation, then auto-login                                  |
| `/dashboard`     | Net worth (rate-converted to display currency), cash balances, goals, recent activity |
| `/transactions`  | Transaction list with type/status/search filters                  |

## Auth model

Session cookies (HTTP-only) per ADR 003. The API client (`lib/api.ts`):

- sends `credentials: "include"` on every request,
- fetches `/api/v1/auth/csrf` and attaches `X-CSRFToken` on unsafe methods.

The backend must allow the frontend origin via `FRONTEND_ORIGINS`
(`CORS_ALLOWED_ORIGINS` + `CSRF_TRUSTED_ORIGINS`), default `http://localhost:3000`.

## Accessibility (WCAG 2.1 AA)

- Skip-to-content link, semantic landmarks (`header`, `nav`, `main`).
- Labeled form controls, `aria-current` nav state, `role="alert"` errors.
- Visible `:focus-visible` outlines, `role="progressbar"` goal meters.
- `axe-core` runs in dev and reports violations in the console.

## Security headers

Set in `next.config.mjs`: `Content-Security-Policy`, `X-Frame-Options: DENY`,
`X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `Permissions-Policy`.

## Develop

```bash
cp .env.local.example .env.local   # point NEXT_PUBLIC_API_BASE at the API
npm install
npm run dev        # http://localhost:3000
npm run build      # production build (also type-checks + lints)
npm run typecheck  # tsc --noEmit
```
