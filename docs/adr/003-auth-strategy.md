# ADR 003 — Authentication Strategy

* Status: Accepted
* Date: 2026-06-23
* Deciders: Platform engineering, Security

## Context

FinLedger serves a browser frontend, mobile/third-party API clients, and
internal service-to-service traffic. Each has different threat models and
ergonomics (Req §9 Session Strategy). Token-in-localStorage is vulnerable to XSS
theft; long-lived tokens increase blast radius on compromise.

## Decision

* **Web frontend:** HTTP-only, `Secure`, `SameSite=Strict` session cookies
  managed by Django. CSRF protection via Django's built-in middleware. Cookies
  are not readable by JavaScript, mitigating XSS token theft.
* **Mobile / third-party API clients:** short-lived JWTs — 15-minute access
  token, 7-day refresh token stored securely on device.
* **Service-to-service:** internal JWTs signed with a shared HMAC secret
  (HS256), 60-second TTL, carrying calling-service name and user context. The
  GraphQL gateway mints these after validating the user credential. Upgrade path
  to mTLS via service mesh in Phase 3+.
* **MFA:** TOTP. **Federation:** OAuth2 / OpenID Connect.
* Password hashing uses **Argon2id** (Req §7.6).

## Consequences

* **Positive:** strong web XSS posture; small blast radius via short TTLs;
  standards-based federation; clear separation of session mechanisms.
* **Negative:** two auth mechanisms to maintain; refresh-token rotation and
  device tracking add complexity; HS256 shared secret needs 30-day rotation with
  a 5-minute overlap window (Req §9 Secrets Rotation).
* **Implementation:** auth flows land in Phase 1 (Checkpoint 1.1); Phase 0 wires
  the `User` model, Argon2id hashing, and DRF baseline.
