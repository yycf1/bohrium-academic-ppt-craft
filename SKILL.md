---
name: academic-ppt-craft
description: Turn a research paper or scientific material into an evidence-traceable, template-compliant, editable academic slide deck (group meeting / proposal / defense / review style), or edit/re-compress/re-target an existing deck. Covers page-level claim planning, verbatim number sourcing from the paper PDF, figure cropping vs reference-only decisions, master-preserving build/adapt of .pptx, PDF/PNG render checks, and versioned iteration with page-level diffs. Use when the task asks to make slides/a presentation/PPT/演示稿/汇报幻灯片 from a paper or to edit one under template constraints.
---

# academic-ppt-craft — academic slides with evidence mapping

You are building or editing an academic presentation from real research
material. The non-negotiables: every number on a slide is copied verbatim
from the source; every page maps to its evidence (figure / table / section /
page); the deck stays editable inside the given template (masters are never
modified); the result renders without collapsed layout; every iteration is
diffable and reversible.

## Inputs

- `/input/case.json` — the case: task instructions, constraints (audience,
  duration, slide limit, language), `output_contract`.
- `/input/task.md` — the task statement. Read it; do not assume from labels.
- Materials discovered by `pp_ingest.py`: paper PDF, template `.pptx`
  (master/layout based), and for edit tasks a starting deck `.pptx`.

Work under `/app/work`; final artifacts go under `/app/output` (editable
deck, exports, evidence map, `result.json`).

## Workflow (7 phases, run in order)

### Phase 0 — ingest (scripted, no model judgement)

```bash
python3 scripts/pp_ingest.py --case /input/case.json --task /input/task.md \
  --work /app/work --result-out /app/output/result.json
```

Read `/app/work/ingest.json`. It tells you: which files exist, the route
(`build` = create from template; `adapt` = edit a starting deck), template
layouts/placeholders/fonts, per-page paper text under
`/app/work/materials/page-NNN.txt`. If `status=error` (no PDF / locked),
follow `references/failure-playbook.md` and degrade honestly.

### Phase 1 — narrative extraction (model, from the page texts)

Read the page texts (skip boilerplate). Extract, as short strings:
- research question; contributions chain (ordered); key results with their
  evidence anchors (figure/table/page); limitations; related-work position.

Write `/app/work/narrative.json`:
`{research_question, contributions[], results[{claim, evidence}], limitations[], audience_notes}`.

### Phase 2 — slide plan (model; this is the ONLY place content is authored)

Write `/app/work/slide-plan.json` following
`references/slide-plan-schema.md`. Core rules:
- one claim per page; the page title states the claim, bullets are
  speakable phrases (≤ 5 per page, each ≤ ~12 words), not pasted sentences;
- page order follows the argument, not the paper's section order;
- every bullet carries `evidence: {kind, loc, page, quote}` with a verbatim
  quote from that page; numbers are copied character-for-character;
- figures: decide `crop_from_pdf` (raster/vector figure worth showing),
  `reference_only` (bitmap we cannot re-derive, or minor figure), or
  `redraw` only when the underlying numbers are in a table AND the table
  numbers are quoted in the plan — never redraw from memory;
- speaker `notes` = what to say (transitions, emphasis, anticipated
  questions), never a re-read of the page text;
- respect `slide_limit`, `audience`, `language` from the case.

### Phase 3 — evidence gate (scripted; must pass before rendering)

```bash
python3 scripts/pp_evidence.py extract --work /app/work
python3 scripts/pp_evidence.py verify --plan /app/work/slide-plan.json \
  --evidence /app/work/evidence.json
```

`verify` fails (exit 2) on: numbers not present verbatim in the source,
figure/table references that do not exist, quotes not found on the cited
page. Fix the PLAN (never edit evidence.json to silence the gate), re-run
until pass. Warnings (density, long bullets) should be fixed when cheap.

### Phase 4 — build/adapt (scripted, master-preserving)

```bash
python3 scripts/pp_build.py --plan /app/work/slide-plan.json \
  --ingest /app/work/ingest.json --out /app/output/deck.pptx \
  --work /app/work --version-tag v1 \
  --change-note "initial build from narrative"
```

`build`: copies the template, adds slides via its layouts, fills only
placeholders, crops figures from the PDF, writes speaker notes.
`adapt`: copies the starting deck, edits only the targeted slides (old→new
logged), appends pages from template layouts when needed, trims over-limit
pages. Read `/app/work/build-report.json`: fix overflow warnings by
shortening text or splitting pages in the plan, then re-run Phases 3–4.

### Phase 5 — export & render checks (scripted)

```bash
python3 scripts/pp_export.py --deck /app/output/deck.pptx --work /app/work
```

Checks page-count match, title text survival in the PDF, blank pages,
records fonts. If no converter exists it degrades honestly (deck stays the
deliverable; render checks are reported as not-run, never as passed).

### Phase 6 — assemble result.json (model)

Fill `/app/output/result.json` (skeleton from Phase 0) with: `status`
(ok/partial/error + reason), `deck` (route, slide count, template used),
`page_evidence` — one entry per slide: `{no, role, title, claim,
evidence:[{kind, loc, page, quote}], figure_actions}` —, `narrative`,
`sources` (file paths + paper identity), `export_checks` (from
export-report), `checks` (gate + build results), `uncertainty` (figure
crop method used, any heuristics, template deviations), `changes`
(version log). Include every `output_contract` field from the case; if a
field cannot be produced, state why honestly.

## Iteration (edit tasks, or reviewer feedback)

1. Edit `slide-plan.json` (never the deck XML by hand).
2. Re-run Phase 3 (gate) → Phase 4 with `--version-tag v2 --change-note
   "what and why"` → Phase 5 with `--diff-a work/versions/v1/slide-text.json
   --diff-b work/versions/v2/slide-text.json`.
3. The page-level diff lands in export-report.json — attach it to
   `result.json.changes`. To roll back: rebuild from
   `work/versions/vN/slide-plan.json`.
4. Audience/language switches = plan-level edits (compress bullets, swap
   terminology register), same gates, new version tag.

## Failure handling (summary)

Missing figure → `reference_only` + note. Bitmap figure we cannot take
numbers from → cite the original, no invented curves. Template lacks a
needed slot → pick nearest layout, record deviation. Font missing → keep
template fonts, never inject exotic fonts. Slide over limit → merge weakest
pages, record the trade-off. Export fails → deliver editable pptx + honest
degradation. Details: `references/failure-playbook.md`.

## Hard rules

1. Never fabricate or round a number; the gate enforces verbatim sourcing.
2. Never modify slide masters/layouts/theme of the template or starting deck.
3. Never claim a render check passed when it was not run.
4. Never paste whole paper paragraphs into body placeholders.
5. Text resources are UTF-8; scripts are stdlib + python-pptx + pymupdf
   only (pdfminer/pdftotext as fallbacks), no network needed.

## References

- `references/slide-plan-schema.md` — the plan JSON contract
- `references/evidence-rules.md` — evidence kinds, quoting, figure
  redraw-vs-crop decision tree
- `references/template-playbook.md` — layout picking, placeholder filling,
  fonts, footer/master preservation
- `references/iteration-playbook.md` — versioning, diffs, rollback recipes
- `references/failure-playbook.md` — degradation matrix for six failure
  classes
- `examples/minimal-example.md` — one worked micro-example (marked as
  illustrative, not a formal case result)
