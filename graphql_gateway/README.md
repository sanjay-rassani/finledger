# GraphQL Gateway (BFF)

Strawberry-based GraphQL aggregation layer (Req §5, §8.8, §10.3). Built in
Phase 2. Aggregates reads from the Django core and FastAPI services, mints
internal service-to-service JWTs, and enforces field-level authorization.

Layout (Req §10.3):

```
app/
  schema/
  resolvers/
  loaders/        # DataLoader batching to avoid N+1
  auth/
  client/
  subscriptions/
tests/
  contract/       # Pact provider verification
```
