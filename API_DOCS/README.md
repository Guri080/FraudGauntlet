# API_DOCS

Single source of truth for the interfaces **between** the three services.

If you're editing code, this folder should answer: *"What does my neighbor expect from me, and what will they send?"* If it doesn't, update the doc in the same commit.

## Index

- **[00-overview.md](./00-overview.md)** — how the three services connect, request flow, ports, env wiring.
- **[01-backend-endpoints.md](./01-backend-endpoints.md)** — every `/api/v1/*` endpoint the frontend can call. Inputs, outputs, purpose.
- **[02-vision-endpoints.md](./02-vision-endpoints.md)** — every endpoint the backend calls on the vision service.
- **[03-schemas.md](./03-schemas.md)** — canonical Pydantic schemas. These are the types the frontend consumes (via auto-generated TS) and the shape the vision service must return.
- **[04-flag-codes.md](./04-flag-codes.md)** — every `Flag.code` the backend can emit, with severity and rule citation.
- **[05-changelog.md](./05-changelog.md)** — running log of contract changes. Bump on every schema/endpoint change.

## Rules

1. **Backend owns these docs.** If a change is needed in a schema or endpoint, backend updates the doc **in the same commit** as the code.
2. **Vision and frontend read-only.** If either side needs a change, file an issue tagged `contract-change` and wait for backend to update docs first.
3. **The generated TS file is derived.** `frontend/src/types/api.ts` is regenerated from backend Pydantic models via `backend/scripts/export_ts_types.py`. Don't edit it by hand.
4. **CLAUDE.md references PMD.** The Notion PMD is the external source of truth; these files are the in-repo mirror, kept in sync.
