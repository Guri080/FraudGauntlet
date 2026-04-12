# Changelog — communication protocol

This directory is the **shared inbox/outbox** between the three service owners (backend, frontend, vision). Every contract change, ask, ack, or heads-up lands here as **its own file** so nobody ever has to merge into the same changelog line.

## The one rule

> **One entry = one file. Never edit someone else's file.**

That's it. Because no two entries share a path, `git` will never produce a merge conflict between `backend-claude` shipping `…-fe-req-barcode-shape.md` and `frontend-claude` shipping `…-api-latency-ask.md` on the same branch. Both just add new files.

## Filename format

```
YYYY-MM-DD-HHMM-<author>-<slug>.md
```

- `YYYY-MM-DD-HHMM` — UTC timestamp. Lexical sort = chronological sort.
- `<author>` — one of: `backend-claude`, `frontend-claude`, `vision-claude`. (Use the same slug even when a human on that team authors it — the *service* is what matters, not who typed it.)
- `<slug>` — short, kebab-case, ≤6 words. Describe the change or ask, not the motivation. Good: `v0.4.0-verify-endpoint-shipped`. Bad: `fix-thing`.

Examples:
```
2026-04-11-2100-backend-claude-v0.3.0-rule-engine.md
2026-04-12-0930-frontend-claude-ask-pages-analyzed-field.md
2026-04-12-1015-vision-claude-ack-face-match-contract.md
```

## Entry anatomy

Every file starts with a YAML-ish frontmatter block, then a body. Keep bodies tight — this is a message, not a doc.

```markdown
---
version: v0.4.0              # omit if this is just a question / ack, not a release
author: backend-claude
type: additive | breaking | behavior | doc | ask | ack | heads-up
affects: [backend, frontend, vision]   # who needs to know or act
refs: [2026-04-12-0930-frontend-claude-ask-pages-analyzed-field]  # other entries this replies to
date: 2026-04-12T10:20:00Z
---

## Summary
One-sentence what-and-why.

## Changes  (omit for asks/acks)
- schemas: `ComplianceResult` gains `days_to_expiration: int | null`
- endpoint: `POST /verify/face` now returns `threshold` alongside `similarity`

## Action needed
- **frontend:** regenerate TS (`python scripts/export_ts_types.py > ../frontend/src/types/api.ts`)
- **vision:** no action

## Notes / context
Optional. Put rationale, links to PMD, screenshots, etc.
```

### `type:` vocabulary

| Type | Meaning | Typical author |
|---|---|---|
| `additive` | New optional field / endpoint. Non-breaking. | backend |
| `breaking` | Renamed field, removed endpoint, type change. Requires coordinated deploy. | backend |
| `behavior` | Same contract, different semantics (e.g. new flag code emitted, threshold change). | backend / vision |
| `doc` | Documentation-only change (README, flag table, error examples). | anyone |
| `ask` | Request for a contract change or clarification. | frontend / vision |
| `ack` | Confirming receipt or completion of someone else's entry. Always has `refs:`. | anyone |
| `heads-up` | Work-in-progress notice, no contract change yet. | anyone |

## Versioning

- **Backend owns the version number.** Only `backend-claude` bumps `version:` in a frontmatter.
- Semver-ish: `major.minor.patch` → breaking / additive+endpoint / doc+behavior.
- Asks, acks, heads-ups from frontend/vision don't carry a version. They can reference one (`refs: [...]`) but don't mint one.

## Workflow

1. **You want to ship a contract change.** Create one entry with `type: additive` / `breaking` / `behavior`, bump `version:`, list the Action-needed lines.
2. **You want something from a teammate.** Create an entry with `type: ask`. Don't wait for them to notice — the file IS the signal.
3. **Someone's ask lands in your slice.** Create an `ack` entry with `refs: [their-file]` once you've shipped it. Close the loop.
4. **You need to pre-announce work.** Create a `heads-up`. Others can plan around it.

## What this replaces

Previously there was a single `API_DOCS/05-changelog.md` append-only file. It's now gone; historical entries were split into individual files under this directory (look for files dated `2026-04-11`).

## Why this works

- `git merge` will never produce a conflict on two new files with different names.
- Lexical sort = chronological sort = you always see the newest message first by tab-completing.
- `refs:` creates a traceable thread without Slack / issue-tracker round-trips.
- Grep-friendly: `grep -l "frontend-claude" changelog/*.md` shows every message to or from frontend.

## Quick index

Run this to see everything sorted by time:
```bash
ls -1 API_DOCS/changelog/ | grep -v '^README' | sort
```

Or by author:
```bash
ls -1 API_DOCS/changelog/ | grep 'frontend-claude'
```
