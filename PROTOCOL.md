# Protocol

Hard protocol set by Heywood Geblomi for this repo.

## Phase 1: build (swap loop as-is)
- `fbs_gyro/fbs.py` implements arXiv:2611.22352 Algorithm 1 as written. Any acceleration primitive may only be a read-only layer. Nothing may mutate the swap loop.
- Phase 1 commit: recorded here in the commit that follows Phase 1 (a commit cannot contain its own hash).
