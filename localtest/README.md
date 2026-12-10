# localtest — end-to-end fixtures for academic-ppt-craft

Three synthetic cases (toy 5-page paper PDF + real pptx template/starting
deck, all fabricated content) that exercise the full pipeline. These are
development fixtures, NOT the platform's official cases.

- `make_fixtures.py` regenerates everything (reportlab + python-pptx).
- `cases/build/input/` — create a 5-slide deck from the paper with a
  template.
- `cases/adapt/input/` — revise a draft deck: correct numbers to verbatim,
  insert cropped Figure 2, add notes (starting deck included).
- `cases/missing/input/` — no template + a reference to a nonexistent
  figure: exercises degradation paths.

## Reproduce

```bash
python make_fixtures.py
S=../submission/scripts
# build case
python $S/pp_ingest.py --case cases/build/input/case.json --task cases/build/input/task.md --work runs/build/work --result-out runs/build/output/result.json
python $S/pp_evidence.py extract --work runs/build/work
# author runs/build/work/slide-plan.json (schema: references/slide-plan-schema.md)
python $S/pp_evidence.py verify --plan runs/build/work/slide-plan.json --evidence runs/build/work/evidence.json
python $S/pp_build.py --plan runs/build/work/slide-plan.json --ingest runs/build/work/ingest.json --out runs/build/output/deck.pptx --work runs/build/work --version-tag v1 --change-note initial
python $S/pp_export.py --deck runs/build/output/deck.pptx --work runs/build/work
# adapt / missing analogous (see repository history for the plans used)
```

Gate probes used during development: a fabricated number (72.3) and
references to a nonexistent Figure 7 were inserted into the plan on
purpose; the gate rejected both (exit 2). Overflow/overlap visual checks
caught two real render bugs (xfrm collapse, figure-text overlap) that
were then fixed in pp_build.py.
