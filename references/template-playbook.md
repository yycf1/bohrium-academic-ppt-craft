# Template playbook (master-preserving build & edit)

Prime directive: the template's masters, layouts, theme, footers and fonts
are the organiser's visual contract. We add slides THROUGH layouts and
fill ONLY placeholders. We never touch the master, never restyle the theme,
never inject new fonts.

## Build route (no starting deck)

1. The build script copies the template file and adds slides via
   `prs.slides.add_slide(layout)`. Layout choice per slide:
   - explicit `layout_hint` substring match first;
   - then role map: title→"title/封面", figure→"picture/title only",
     content→"title and content", section→"section header", closing→
     "closing/thank you";
   - fallback: second layout of the first master. Every choice is logged
     in `build-report.json.layout_choices`.
2. Placeholder filling:
   - title placeholder gets `title` (keeps the first run's formatting so
     font/size/color come from the theme, not from us);
   - body placeholder gets bullets (existing paragraphs are reused so
     their list style survives; surplus paragraphs removed);
   - subtitle placeholder (if the layout has one) gets `claim`.
3. Figures: a picture placeholder receives `insert_picture`; layouts
   without one get the crop placed in a safe area (right 42%, below the
   title band) — never over the title, never full-bleed.

## Adapt route (starting deck given)

1. The script copies the starting deck. Edits target pages listed in the
   plan (`target_slide`); untouched pages are byte-identical content-wise.
2. Text edits replace run text in-place (formatting preserved), logged as
   `{slide, placeholder, old, new}` in build-report `edits`.
3. Figure replacement swaps the existing picture at its original
   geometry.
4. New pages are appended using the deck's own layouts; over-limit pages
   are trimmed from the END and reported (never silently).
5. Deletion is expressed in the plan as `action: delete` (page-level).

## Fonts

- Detect what the template wants: `ingest.json.template_info.fonts_seen`
  (theme + run-level fonts) and the export report's `fonts_in_pdf`.
- Keep whatever the template uses. Do not set run fonts at all unless a
  placeholder is missing a style — then inherit, don't hardcode.
- If the export PDF shows substituted fonts (font names in PDF differ
  from `fonts_seen`), record it in `uncertainty` with both lists; suggest
  installing the template font as remediation. Never "fix" by switching
  the deck to a universal font silently.

## Footers / page numbers / logos

They live on masters/layouts — by not touching masters we keep them
consistent on every new slide automatically. If a layout's footer is off,
that's the organiser's choice; record, don't repair.

## Overflow control

The build estimates text fit (chars-per-line vs placeholder box) and
warns. Remediation order:
1. shorten the bullet text in the PLAN (preferred);
2. move content to notes;
3. split the page into two (update narrative + plan);
4. last resort: reduce body font one step, never below 14pt, and only if
   the template's own hierarchy allows (some layouts define 18pt min).

## Slide size

Template dictates it (16:9, 4:3, custom). The blank-deck fallback uses
16:9 and records the deviation. Figure crops are scaled to fit safe
areas preserving aspect ratio.

## What "editable deliverable" means here

Anyone can open `deck.pptx` in PowerPoint/Keynote/WPS and move a text box.
That is why: no text baked into images, no full-page screenshots of text,
no grouped-lock art, no content in masters. Crops carry figures only.
