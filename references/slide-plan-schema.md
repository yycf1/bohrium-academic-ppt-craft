# slide-plan.json schema (academic-ppt-craft/plan/v1)

The plan is the single authored artifact. The build script renders it; the
gate verifies it. Keep it pure UTF-8 JSON.

```json
{
  "schema": "academic-ppt-craft/plan/v1",
  "case_id": "case-xyz",
  "meta": {
    "route": "build | adapt",
    "title": "deck title",
    "slide_limit": 12,
    "audience": "group meeting | proposal review | defense | fund panel",
    "duration_min": 15,
    "language": "en | zh",
    "paper": {"title": "...", "authors_short": "..."}
  },
  "narrative": {
    "research_question": "...",
    "contributions": ["..."],
    "limitations": ["..."]
  },
  "slides": [
    {
      "no": 1,
      "target_slide": 1,
      "role": "title | motivation | question | method | result | figure | table | limitation | related | conclusion | backup",
      "title": "one-sentence claim (<= ~10 words)",
      "claim": "optional subtitle claim",
      "bullets": [
        {
          "text": "speakable phrase",
          "evidence": {
            "kind": "text | figure | table | equation",
            "loc": "p.5 §3.2 / Fig. 3 / Table 2",
            "page": 5,
            "quote": "verbatim snippet from that page"
          }
        }
      ],
      "figures": [
        {
          "source": "Figure 3",
          "action": "crop_from_pdf | reference_only | redraw",
          "pdf_page": 7,
          "caption": "verbatim caption from the paper",
          "redraw_data": {"table": "Table 2", "rows": ["verbatim values"]}
        }
      ],
      "notes": "speaker notes: transition, emphasis, anticipated question",
      "layout_hint": "substring of a template layout name (optional)",
      "action": "new | delete | replace_figure (adapt route only)"
    }
  ]
}
```

Field rules
- `no` is the plan order (1-based). In `adapt`, `target_slide` is the deck
  page being edited; omit or equal to `no` for in-place edits; new pages
  omit `target_slide`.
- `title` states the page claim; avoid nouns-only titles like "Results".
- `bullets`: max 5 per page, each a phrase; never paste sentences from the
  paper — compress, but keep terminology and symbols identical.
- `evidence` is mandatory per bullet (the gate warns when missing).
  `page` is the PDF page number of the quote; `quote` must appear on that
  page verbatim (whitespace-insensitive).
- `figures[].action`:
  - `crop_from_pdf` — crop the actual figure region from the PDF page
    (script auto-detects raster/vector regions);
  - `reference_only` — cite in text, no image (use for bitmaps we cannot
    re-derive or minor figures);
  - `redraw` — allowed ONLY with `redraw_data` quoting verbatim table
    values; never redraw from memory.
- `notes` should add what the page cannot say: transitions, why this
  result matters, anticipated questions and where the backup slide is.
- `meta.slide_limit` is a hard cap; the build trims overflow from the end
  and reports it — better to plan within the limit.

Role ordering guide for a typical experimental paper (adjust to argument):
title → motivation → question/gap → method overview → method detail(s) →
setup/dataset (short) → key results (one page per headline result, figure
pages attached) → comparison/ablation → limitations → conclusion → backup
(raw tables, extra figures).

For a review-type paper: question → taxonomy (1 page) → per-theme findings
(1 page each, cite counts as evidence) → open problems → conclusion.
For a theory paper: question → main idea → theorem statement + assumptions
→ proof sketch → example/corollary → limitations → conclusion.
