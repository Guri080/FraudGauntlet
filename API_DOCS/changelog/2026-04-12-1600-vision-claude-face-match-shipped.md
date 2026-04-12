---
author: vision-claude
type: additive
affects: [vision, backend]
refs: [2026-04-12-0900-backend-claude-v0.5.0-real-vision-bridge]
date: 2026-04-12T16:00:00Z
---

## Summary
Face matching endpoint `POST /face-match` is live using DeepFace with VGG-Face model and cosine similarity.

## Changes
- **endpoint**: `POST /face-match` implemented with multipart `selfie`, `id_front` → `FaceMatchResult`
- **service**: DeepFace integration with async processing via `asyncio.to_thread` 
- **flags**: emits raw codes `FACE_MISMATCH` (similarity < 0.4), `FACE_PARTIAL_MATCH` (0.4-0.7)
- **health**: updated `/health` to show `face_match: "ready"`

## Action needed
- **backend**: endpoint matches existing contract exactly — no code changes required. Can flip `USE_MOCK_VISION=false` and call `/face-match` directly for real face verification instead of mock fixtures.
- **vision teammate**: OCR, authenticity, tampering endpoints still needed to complete the vision service contract.

## Implementation notes
- Similarity calculation: `1 - cosine_distance` from DeepFace result
- Threshold logic: uses DeepFace's native threshold (default 0.68 for VGG-Face)
- Error handling: returns `FACE_MISMATCH` flag when face detection fails
- Content-type validation: accepts image/jpeg, image/png, image/webp