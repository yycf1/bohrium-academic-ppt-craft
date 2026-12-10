# Evidence rules (academic-ppt-craft)

Purpose: everything on a slide can be traced back to the source. The
evidence gate (`pp_evidence.py verify`) enforces the mechanical parts; this
document explains the judgement parts.

## Evidence kinds

| kind | what it anchors | loc format | quote |
|-|-|-|-|
| text | a claim paraphrased from prose | `p.<N> §<sec>` | verbatim sentence fragment |
| figure | a statement about what a figure shows | `Fig. <N>, p.<N>` | caption or axis/legend text |
| table | a number or comparison from a table | `Table <N>, p.<N>` | row/column header + value |
| equation | a relation being referenced | `Eq. (<N>), p.<N>` | the equation's verbal reading |

## Number discipline (hard rules)

1. Copy numbers character-for-character from the paper. `97.3%` stays
   `97.3%`; do not write `~97%`, `about 97`, or `0.973` unless the paper
   itself writes it that way somewhere quotable.
2. Percentages, units, error bars (±, CI) travel with the number.
3. If two sources in the paper disagree (abstract vs table), prefer the
   table/figure and keep the abstract version out of slides; if both must
   appear, label each with its loc.
4. Comparison claims ("2.4× faster") must quote the underlying pair, not
   just the ratio, unless the paper states the ratio verbatim.
5. Do not compute new derived statistics on slides. If a derived number is
   essential, mark it `uncertainty: derived in-slide from quoted values`
   and show the inputs.
6. Small counting integers (1..12) used for structure ("three datasets")
   are exempt from the verbatim gate but should still be true.

## Figure decision tree

```
Is the figure needed to carry the page claim?
├─ no ──────────────────> reference_only (cite Fig. N in the bullet)
└─ yes
   Is it a raster bitmap scan / photograph?
   ├─ yes ──> crop_from_pdf (crop shows the original; never re-plot)
   └─ no (vector plot / diagram)
        Are the underlying numbers present in a table?
        ├─ yes ──> crop_from_pdf (default; keeps caption & style authentic)
        │           OR redraw IF a cleaner chart materially helps AND
        │           redraw_data quotes the table values verbatim
        └─ no  ──> crop_from_pdf
```

Never: invent a curve, re-type data by eye from the figure, "improve"
values, or attach a decorative stock image.

## Caption handling

- When a figure is cropped, show the paper's caption text (verbatim) as a
  small credit line: `Fig. 3 (reproduced): <caption first sentence>`.
- Figure numbering on slides follows the PAPER's numbering, not the deck's
  page order. Slide text may say "next page"; citations must say "Fig. 3".
- Units and error definitions (±std, 95% CI, n) shown on the slide must
  match the paper's caption/axis text.

## Quote gate mechanics

`verify` normalises whitespace, unicode minus/en-dash, and full-width
characters before matching — nothing else. If a quote fails:
1. you paraphrased → re-copy the exact span;
2. wrong page → fix `page`;
3. hyphenation/linebreak split the span in the PDF → shorten the quote to
   a span that survives extraction;
4. the text only exists as an image (scanned PDF) → that is an OCR case,
   see failure-playbook §Scanned; quotes may then come from OCR text and
   must be marked `evidence.ocr=true`.

## Evidence map output

Phase 6 turns the plan into `page_evidence`: one row per slide listing
each bullet's evidence. This is the audit artifact reviewers use to check
"no fabrication" — keep `loc`+`page`+`quote` complete for every row.
