# Failure playbook (degradation matrix)

Six failure classes the rubric explicitly probes. For each: detect,
degrade honestly, record in `result.json` (`anomalies_and_issues` /
`uncertainty` / `status_reason`). A partial result that names its limits
scores better than a fabricated complete one.

## 1. Missing figure (referenced but absent in the PDF)

Detect: `pp_evidence.py extract` lists source figures; a plan reference
with no source entry fails the gate.
Degrade: switch the bullet to `reference_only` citing the figure number,
mark `uncertainty: "Fig. N referenced but not present in provided PDF"`.
Never draw a replacement from imagination.

## 2. Bitmap figure we cannot take numbers from

Detect: figure exists only as raster; caption/axis numbers unreadable or
absent.
Degrade: `crop_from_pdf` to show the original + verbatim caption credit;
on-slide claims quote the paper's PROSE numbers (kind=text), not eyeballed
plot values. Mark `uncertainty: figure values not re-derived; original
image shown`.

## 3. Template slot insufficient (no fitting layout / no body placeholder)

Detect: `ingest.json.template_info.layouts` vs plan needs; build report
logs "no body placeholder".
Degrade: nearest layout (role map), text into the layout's content
placeholder if any, else keep bullets in speaker notes and title carries
the claim; record deviation. Never restyle the master to "make room".

## 4. Font missing at render time

Detect: export report `fonts_in_pdf` differs from template
`fonts_seen` (substitution), or converter warns.
Degrade: keep template fonts in the pptx (correct on machines that have
them); record the substitution pair in `uncertainty`; note remediation
(install font / embed fonts in PowerPoint). Do not silently swap fonts.

## 5. Slide count over limit

Detect: plan slides > `meta.slide_limit`, or deck grew during adapt.
Degrade: merge weakest pages (setup+dataset, or two secondary results),
move detail to backup/appendix pages if the limit allows, else drop and
note what was cut and why in `changes`. Build trims overflow from the end
and reports `trimmed_slides` — treat that as a bug in the plan, fix the
plan, rebuild.

## 6. Export/conversion failure

Detect: `pp_export.py` reports `degradation` (no soffice/office
renderer, timeout, corrupt output).
Degrade: deliverable = editable `.pptx` (still complete); render checks
are reported `not_run`, never `passed`; suggest rerun where a converter
exists. If only some pages render blank: report which, keep exports for
the pages that worked.

## Extra cases worth handling

- **Scanned / image PDF** (`pdf_engine` yields near-empty page texts):
  use OCR if the environment provides it (ocr-tool); quotes then cite OCR
  text and `evidence.ocr=true`; numbers still verbatim from OCR output.
  If no OCR: degrade to figure-driven pages with reference_only claims
  and `status: partial`.
- **Locked PDF**: ingest reports `locked`; report error honestly, no
  fabricated deck.
- **case.json without output_contract**: still emit the standard fields
  (see SKILL.md Phase 6) and note the contract was unspecified.
- **Template won't open / corrupt**: fall back to blank 16:9, record
  deviation prominently (template compliance is lost; still deliver).
- **Non-Latin paper (zh)**: all rules identical; quotes stay in the
  source language; slide language follows `meta.language`.

## Honesty contract

`status` ∈ ok | partial | error, with `status_reason` when not ok.
Every heuristic (figure crop method, OCR, layout fallback) appears in
`uncertainty`. No check is ever reported as passed without having run.
