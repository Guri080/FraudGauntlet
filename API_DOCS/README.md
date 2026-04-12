# API_DOCS

Single source of truth for the interfaces **between** the three services.

If you're editing code, this folder should answer: *"What does my neighbor expect from me, and what will they send?"* If it doesn't, update the doc in the same commit.

## Index

- **[00-overview.md](./00-overview.md)** — how the three services connect, request flow, ports, env wiring.
- **[01-backend-endpoints.md](./01-backend-endpoints.md)** — every `/api/v1/*` endpoint the frontend can call. Inputs, outputs, purpose.
- **[02-vision-endpoints.md](./02-vision-endpoints.md)** — every endpoint the backend calls on the vision service.
- **[03-schemas.md](./03-schemas.md)** — canonical Pydantic schemas. These are the types the frontend consumes (via auto-generated TS) and the shape the vision service must return.
- **[04-flag-codes.md](./04-flag-codes.md)** — every `Flag.code` the backend can emit, with severity and rule citation.
- **[changelog/](./changelog/)** — shared inbox between backend, frontend, and vision. One file per entry; no merge conflicts. Start with [`changelog/README.md`](./changelog/README.md).
- **[../backend/app/demo/README.md](../backend/app/demo/README.md)** — temporary mock frontend served at `GET /demo/`; exercises `/verify` end-to-end without the Next.js app.

## Rules

1. **Backend owns the reference docs.** `00-*` through `04-*` are descriptive: when backend ships a schema or endpoint change, backend updates the affected doc **in the same commit** as the code.
2. **Everyone writes changelog entries.** Each service (backend, frontend, vision) can drop a file in `changelog/` to announce a change, ask a question, ack someone else's entry, or post a heads-up. **One entry = one file.** Filename format and frontmatter template are in [`changelog/README.md`](./changelog/README.md). Because no two entries ever share a path, parallel edits never conflict.
3. **Only backend bumps the `version:` field.** Frontend and vision can create `ask` / `ack` / `heads-up` entries freely, but don't mint a new `version:` — reference an existing one via `refs:` if needed.
4. **The generated TS file is derived.** `frontend/src/types/api.ts` is regenerated from backend Pydantic models via `backend/scripts/export_ts_types.py`. Don't edit it by hand — rerun after any schema changelog entry that affects you.
5. **CLAUDE.md references PMD.** The Notion PMD is the external source of truth; these files are the in-repo mirror, kept in sync.

## How to communicate with your teammates

You have three moves, all happen in `changelog/`:

- **`ask`** — "Can you add field X?" / "Why does Y return Z?" File it. The recipient sees it by `ls`ing the directory.
- **`ack`** — "Shipped." Always with `refs: [their-file]` so the thread is traceable.
- **`heads-up`** — "I'm about to touch the rule engine." No contract change yet, but others can plan.

Full protocol (filenames, frontmatter, `type:` vocabulary, examples) in [`changelog/README.md`](./changelog/README.md).
