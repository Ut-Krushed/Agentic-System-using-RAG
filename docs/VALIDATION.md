# Final validation and known limitations

## Automated coverage

The backend test suite covers chunk boundaries, text extraction, duplicate document detection, tenant propagation to retrieval, graph retry termination, Tavily result normalization, web evidence evaluation, and provenance rejection of fabricated citations. External providers are mocked in unit tests; no CI secret is needed.

```powershell
$env:PYTHONPATH = (Get-Location).Path + "\\backend"
pytest backend\tests -q
npm run build --prefix frontend
docker compose up --build
```

## Manual user journeys

1. Sign in as the bootstrap administrator; upload a TXT/PDF; check it appears under Documents.
2. Ask a document-grounded question; ensure every internal citation identifies the uploaded document and page when known.
3. Ask a current public question; ensure each external citation opens the URL returned by Tavily.
4. Ask an unsupported question; ensure the response says evidence is insufficient rather than making a claim.
5. Create users for two tenants in a non-production test database; verify one tenant cannot list, retrieve, or mutate the other tenant's documents.
6. Repeat a no-result internal question; verify it performs no more than `MAX_RETRIEVAL_RETRIES` rewrites and returns a safe outcome.
7. Confirm an employee JWT receives `403` on upload/delete/re-index and `/api/v1/admin/metrics`.

## Current limitations before enterprise rollout

- SQLite and local file storage are suitable only for development/single-instance deployments. Move metadata to managed Postgres and originals to object storage.
- The in-memory rate limiter is per process; replace it with Redis or an API gateway policy before horizontal scaling.
- Bootstrap credentials are a setup mechanism, not enterprise SSO. Integrate OIDC/SAML and lifecycle provisioning.
- Citation validation ensures source identity comes from returned evidence, but does not prove every sentence is claim-level grounded. Add groundedness evaluations and human review for high-impact use cases.
- Add immutable audit trails, retention/deletion workflows, backups, disaster-recovery testing, SIEM integration, vulnerability scanning, and load testing before claiming compliance.
