# Docker verification evidence

Executed at 2026-12-08T12:17:48+00:00.

Image: `finance-tracker-capstone:local`, built from the supplied Dockerfile.
Local-only verification on 127.0.0.1:18765; this is not a public deployment.

Before the volume check, `python scripts/smoke_demo.py http://127.0.0.1:18765` passed all 16 HTTP operations: health, registration, login, current user, category creation, transaction CRUD, filters, exact report updates and logout.

```text
PASS: image starts as a non-root user with a writable named /data volume
uid=1000, SQLite=3.46.1, FastAPI=0.165.2
PASS: account, session, category and 42.10 transaction survive container removal/recreation on the same volume
PASS: persisted report balance is exact
PASS: fictional records deleted and session revoked
```
