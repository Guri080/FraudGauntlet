# Changelog

> **Moved.** The changelog is now a directory of one-file-per-entry so backend, frontend, and vision can all ship entries without merge conflicts.
>
> See **[`changelog/`](./changelog/)** and read **[`changelog/README.md`](./changelog/README.md)** for the protocol.

### Why

A single append-only file becomes a merge-conflict magnet the moment two people edit it on different branches. One-file-per-entry eliminates that class of conflict entirely — two new files with different names never conflict.

### Quick commands

```bash
# See everything in chronological order
ls -1 API_DOCS/changelog/ | grep -v '^README' | sort

# Latest 5
ls -1 API_DOCS/changelog/ | grep -v '^README' | sort | tail -5

# Anything addressed to or from frontend
ls -1 API_DOCS/changelog/ | grep frontend-claude

# Search bodies
grep -l "days_to_expiration" API_DOCS/changelog/*.md
```
