# Iteration playbook (versioned editing, diffs, rollback)

Slides get revised: advisor wants it shorter, panel wants it higher-level,
a number needs correcting. The skill's answer: edits happen in the PLAN,
each build is a version, every version is diffable and rebuildable.

## Version model

- Every `pp_build.py` run with `--version-tag vN --change-note "..."`
  snapshots into `/app/work/versions/vN/`:
  `slide-plan.json`, `slide-text.json` (per-page title/body/notes),
  `deck.pptx`, `change.json` (tag, note, sha, slide count, route).
- `result.json.changes` carries the ordered version log so a reviewer can
  reconstruct history without the work dir.
- Deck identity: `deck_sha256_16` in slide-text.json/change.json lets you
  prove which artifact a review referred to.

## Standard edit cycle

1. Load the case's starting point (for adapt tasks, Phase 0 already
   snapshotted the input deck as the baseline; else your last version).
2. Express the requested change in `slide-plan.json`:
   - compress → shorten bullets (keep evidence quotes intact);
   - expand → new bullets with fresh evidence;
   - audience switch (advisor→panel) → re-register terminology, adjust
     claim altitude; symbols and numbers stay identical;
   - language switch → rewrite `title`/`bullets`/`notes`; evidence
     `quote` stays in the source language, `loc` unchanged;
   - reorder → reorder `slides[]`; notes transitions updated.
3. Re-run the gate (`pp_evidence.py verify`). Number/quote/figure
   integrity must hold after every edit, not just at first build.
4. Rebuild with a new tag; export with a page diff:
   ```bash
   python3 scripts/pp_export.py --deck /app/output/deck.pptx \
     --work /app/work \
     --diff-a /app/work/versions/v1/slide-text.json \
     --diff-b /app/work/versions/v2/slide-text.json
   ```
   The diff lists per-page added/removed/edited fields with before/after
   excerpts — this is the auditable "what changed and why" record.
5. Update `result.json.changes` with the diff summary.

## Rollback

To revert to vN: rebuild from the snapshot:
```bash
python3 scripts/pp_build.py --plan /app/work/versions/v2/slide-plan.json \
  --ingest /app/work/ingest.json --out /app/output/deck.pptx \
  --work /app/work --version-tag v4 --change-note "rollback to v2"
```
The rebuilt deck is the same content as v2 (verifiable via slide-text
diff ≈ empty). Never hand-edit XML to "patch" a deck.

## Regression watchlist after each edit

- gate still passes (numbers/quotes/figures);
- slide count still ≤ limit;
- export page count matches deck (a classic symptom of a broken add or
  delete);
- unchanged pages stayed unchanged (page diff shows edits only on the
  pages you touched — if it shows more, something overreached; roll back
  and redo narrowly);
- notes got updated where page content changed (stale notes lie to the
  speaker).

## Change-note quality

Write change notes a reviewer can act on: "merged p4+p5 ablations into
one table page to fit 12-page limit; dropped Fig.6 (minor), kept numbers
verbatim" — not "updated slides".
