# Minimal calling example (ILLUSTRATIVE — not a formal case result)

This micro-example shows the interface end-to-end on a toy input. The
deck shown is a schematic of the shape of outputs, marked as example.

## Toy input

`/input/case.json`
```json
{
  "case_id": "demo-001",
  "task": "Make a 5-slide group-meeting deck from the paper, use the template.",
  "slide_limit": 5,
  "audience": "group meeting",
  "language": "en",
  "output_contract": {"fields": ["deck", "page_evidence", "export_checks"]}
}
```
`/input/paper.pdf` — a 6-page paper (fictional for this example) whose
abstract says "...improves F1 from 84.1 to 91.7 on three datasets..." and
page 4 carries `Figure 2: accuracy vs. training size` and `Table 1:
dataset statistics (ACE 14.2k, Bench 8.9k)`.
`/input/template.pptx` — an ordinary master/layout template with Title,
Title+Content, Picture layouts.

## Calls

```bash
python3 scripts/pp_ingest.py --case /input/case.json --task /input/task.md \
  --work /app/work --result-out /app/output/result.json
python3 scripts/pp_evidence.py extract --work /app/work
# author /app/work/narrative.json and /app/work/slide-plan.json (see
# references/slide-plan-schema.md), then:
python3 scripts/pp_evidence.py verify --plan /app/work/slide-plan.json \
  --evidence /app/work/evidence.json
python3 scripts/pp_build.py --plan /app/work/slide-plan.json \
  --ingest /app/work/ingest.json --out /app/output/deck.pptx \
  --work /app/work --version-tag v1 --change-note "initial build"
python3 scripts/pp_export.py --deck /app/output/deck.pptx --work /app/work
```

## Example plan fragment (excerpt)

```json
{"no": 3, "role": "result",
 "title": "Our method lifts F1 from 84.1 to 91.7",
 "bullets": [
   {"text": "F1 84.1 → 91.7 across three datasets",
    "evidence": {"kind": "text", "loc": "p.1 abstract", "page": 1,
                 "quote": "improves F1 from 84.1 to 91.7 on three datasets"}}],
 "figures": [{"source": "Figure 2", "action": "crop_from_pdf",
              "pdf_page": 4,
              "caption": "Figure 2: accuracy vs. training size"}],
 "notes": "Emphasize the gain holds at small training sizes; if asked about
   variance, backup slide has per-dataset table."}
```

## Example output shape (schematic)

- `/app/output/deck.pptx` — 5 slides built on the template's layouts,
  Figure 2 cropped onto slide 3, speaker notes on every page.
- `/app/output/result.json` — `status:"ok"`, `page_evidence` rows like
  `{no:3, evidence:[{kind:"text", loc:"p.1 abstract", page:1,
  quote:"improves F1 ..."}], figure_actions:["Figure 2 crop_from_pdf"]}`.
- `/app/work/exports/deck.pdf`, `/app/work/renders/slide-0*.png` —
  render evidence; `export-report.json` shows `page_count_match:true`.

Numbers above are fictional for interface illustration only.
