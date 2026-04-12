# `backend/samples/` — local images for `scripts/scan.py`

Drop real ID / selfie photos here to exercise the full backend + vision
pipeline end-to-end. See `scripts/scan.py`.

## ⚠️ PII

**The images you put here are real PII and MUST NEVER be committed.**

This directory is already in `.gitignore` with an allowlist: only
`README.md` and `.gitkeep` are tracked. Everything else (every JPEG,
PNG, PDF you drop in) is ignored automatically. Verify with:

```bash
cd <repo-root> && git check-ignore -v backend/samples/id_front.jpg
# should print a matching .gitignore rule
```

If you do accidentally `git add` an image, remove it before committing:

```bash
git reset HEAD backend/samples/id_front.jpg
```

## Required filenames

The script looks for these stems (any of `.jpg` / `.jpeg` / `.png` /
`.webp`):

| Role | Stem | Required? |
|---|---|---|
| Selfie (user's face) | `selfie` | ✅ |
| ID front | `id_front` | ✅ |
| ID back | `id_back` | ✅ |
| Secondary doc (Form 1003, deed, etc.) | `secondary_doc` | ❌ |

Example:

```
backend/samples/
├── README.md
├── .gitkeep
├── selfie.jpg       ← your face
├── id_front.jpeg    ← front of your ID
└── id_back.jpeg     ← back of your ID (should have the PDF417)
```

## Running a scan

```bash
# From backend/ — boot vision first in a separate terminal:
cd ../vision && uv run uvicorn app.main:app --port 9000 --reload

# Then back in backend/:
uv run python scripts/scan.py

# Useful flags:
uv run python scripts/scan.py --transaction-state TX     # compliance context
uv run python scripts/scan.py --mock-vision              # skip the vision req
uv run python scripts/scan.py --persist                  # write to Supabase
uv run python scripts/scan.py --json                     # raw JSON for jq
```
