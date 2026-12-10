#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build local test fixtures: a small synthetic paper PDF (with a vector
figure + a table), a simple template pptx, a starting deck, and three
case.json inputs. Test-only; not part of the submission contract."""
import json
import os
import sys

OUT = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(OUT, "inputs")


def make_paper_pdf(path):
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(path, pagesize=LETTER)
    W, H = LETTER
    # page 1: title + abstract with numbers
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, H - 72, "FusionQA: Retrieval-Augmented Answering with Calibrated Fusion")
    c.setFont("Helvetica", 10)
    text = (
        "Abstract. We present FusionQA, a retrieval-augmented question answering\n"
        "system that calibrates retriever confidence before fusion. Across three\n"
        "benchmarks, FusionQA improves exact match from 62.4 to 71.8 on NaturalQA,\n"
        "from 55.1 to 63.9 on TriviaQA, and from 48.7 to 56.2 on SQuAD-opendra. The\n"
        "calibration loss reduces fusion error by 23.5% relative to uncalibrated\n"
        "concatenation. Code and models are released for reproducibility."
    )
    for i, line in enumerate(text.split("\n")):
        c.drawString(72, H - 100 - 12 * i, line)
    # page 2: intro
    c.showPage()
    c.setFont("Helvetica-Bold", 12)
    c.drawString(72, H - 72, "1 Introduction")
    c.setFont("Helvetica", 10)
    intro = (
        "Open-domain QA systems suffer from noisy retrieval. Prior fusion\n"
        "approaches concatenate passages with equal weight, which we show is\n"
        "suboptimal when retriever confidence varies by an order of magnitude.\n"
        "We ask: can calibration improve fusion without extra inference cost?"
    )
    for i, line in enumerate(intro.split("\n")):
        c.drawString(72, H - 96 - 12 * i, line)
    # page 3: method
    c.showPage()
    c.setFont("Helvetica-Bold", 12)
    c.drawString(72, H - 72, "2 Method")
    c.setFont("Helvetica", 10)
    meth = (
        "FusionQA scores each passage with a temperature-scaled retriever,\n"
        "then fuses top-10 passages weighted by calibrated probability. The\n"
        "calibration loss L = CE(p_cal, y) is applied on a held-out split of\n"
        "8,000 examples (2). Training uses AdamW with lr 3e-5 for 3 epochs."
    )
    for i, line in enumerate(meth.split("\n")):
        c.drawString(72, H - 96 - 12 * i, line)
    # page 4: figure (vector drawing) + caption + table
    c.showPage()
    c.setFont("Helvetica-Bold", 12)
    c.drawString(72, H - 72, "3 Results")
    # vector "figure": two line plots drawn as polygons
    x0, y0, w, h = 90, H - 320, 220, 180
    c.rect(x0, y0, w, h)
    c.setStrokeColorRGB(0.2, 0.2, 0.8)
    c.setLineWidth(2)
    p1 = [(x0 + 10, y0 + 30), (x0 + 60, y0 + 70), (x0 + 110, y0 + 95),
          (x0 + 160, y0 + 120), (x0 + 210, y0 + 150)]
    path = c.beginPath()
    path.moveTo(*p1[0])
    for pt in p1[1:]:
        path.lineTo(*pt)
    c.drawPath(path)
    c.setStrokeColorRGB(0.8, 0.3, 0.2)
    p2 = [(x0 + 10, y0 + 25), (x0 + 60, y0 + 40), (x0 + 110, y0 + 55),
          (x0 + 160, y0 + 62), (x0 + 210, y0 + 70)]
    path = c.beginPath()
    path.moveTo(*p2[0])
    for pt in p2[1:]:
        path.lineTo(*pt)
    c.drawPath(path)
    c.setFont("Helvetica", 9)
    c.drawString(x0, y0 - 14, "Figure 2: Exact match vs. number of fused passages "
                              "(blue: calibrated, red: uncalibrated).")
    # table
    ty = y0 - 60
    c.setFont("Helvetica-Bold", 9)
    c.drawString(72, ty, "Table 1: Exact match (%) on three benchmarks.")
    c.setFont("Helvetica", 9)
    rows = [
        ("System", "NaturalQA", "TriviaQA", "SQuAD-opendra"),
        ("Baseline", "62.4", "55.1", "48.7"),
        ("FusionQA", "71.8", "63.9", "56.2"),
    ]
    for r, row in enumerate(rows):
        c.drawString(72, ty - 14 * (r + 1), "  ".join(row))
    c.setFont("Helvetica", 10)
    para = (
        "Table 1 summarizes exact match. FusionQA gains +9.4 points on\n"
        "NaturalQA, +8.8 on TriviaQA, and +7.5 on SQuAD-opendra. Figure 2\n"
        "shows gains grow with more fused passages up to 10."
    )
    for i, line in enumerate(para.split("\n")):
        c.drawString(72, ty - 70 - 12 * i, line)
    # page 5: limitations
    c.showPage()
    c.setFont("Helvetica-Bold", 12)
    c.drawString(72, H - 72, "4 Limitations")
    c.setFont("Helvetica", 10)
    lim = (
        "Calibration adds 1.2 ms latency per query on our V100 setup.\n"
        "Multilingual transfer is untested; all benchmarks are English.\n"
        "Long-form generative QA is out of scope."
    )
    for i, line in enumerate(lim.split("\n")):
        c.drawString(72, H - 96 - 12 * i, line)
    c.save()


def make_template(path):
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs, path


def make_template_pptx(path):
    """A minimal but real template: title slide layout + content layout
    with title/body placeholders, a footer text on the master."""
    from pptx import Presentation
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    master = prs.slide_masters[0]
    # footer on the content layout (visual contract). python-pptx cannot
    # add textboxes to layouts, so build the XML in a throwaway
    # presentation and graft a copy onto this layout's spTree.
    import copy as _copy
    scratch_prs = Presentation()
    scratch = scratch_prs.slides.add_slide(
        scratch_prs.slide_masters[0].slide_layouts[6])
    footer = scratch.shapes.add_textbox(Inches(0.4), Inches(7.0),
                                        Inches(12.5), Inches(0.3))
    footer.text_frame.text = "FusionQA — group meeting 2026"
    for run in footer.text_frame.paragraphs[0].runs:
        run.font.size = Pt(10)
    for lay in master.slide_layouts:
        lay.shapes._spTree.append(_copy.deepcopy(footer._element))
    # rename existing layouts for hint matching
    try:
        title_lay = master.slide_layouts[5]  # Title Only
        title_lay.name = "Title Only"
        blank = master.slide_layouts[6]
        blank.name = "Blank"
    except Exception:
        pass
    prs.save(path)


def make_starting_deck(path, template_path):
    """Starting deck to adapt: title + 3 content pages with placeholder
    text (old numbers to be corrected)."""
    from pptx import Presentation
    from pptx.util import Inches, Pt
    import shutil

    shutil.copy2(template_path, path)
    prs = Presentation(path)
    lay = prs.slide_masters[0].slide_layouts[1]  # Title and Content
    pages = [
        ("FusionQA: results summary (DRAFT)",
         ["F1 improved from 62 to about 72",
          "TriviaQA improved slightly",
          "figure to add later",
          "ask advisor about calibration"]),
        ("Method sketch",
         ["Retriever + fusion",
          "some calibration thing",
          "details in paper"]),
        ("Limitations",
         ["latency unknown",
          "English only"]),
    ]
    for title, bullets in pages:
        slide = prs.slides.add_slide(lay)
        slide.shapes.title.text = title
        body = slide.placeholders[1]
        tf = body.text_frame
        tf.text = bullets[0]
        for b in bullets[1:]:
            p = tf.add_paragraph()
            p.text = b
    prs.save(path)


def main():
    os.makedirs(INPUTS, exist_ok=True)
    paper = os.path.join(INPUTS, "paper.pdf")
    template = os.path.join(INPUTS, "template.pptx")
    starting = os.path.join(INPUTS, "starting-deck.pptx")
    make_paper_pdf(paper)
    make_template_pptx(template)
    make_starting_deck(starting, template)

    cases = {
        "build": {
            "case_id": "localtest-build",
            "task": "Create a group-meeting presentation deck from the "
                    "paper using the provided template. Max 5 slides.",
            "slide_limit": 5, "audience": "group meeting",
            "language": "en", "paper": "paper.pdf",
            "template": "template.pptx",
            "output_contract": {"fields": ["deck", "page_evidence",
                                           "export_checks"]},
        },
        "adapt": {
            "case_id": "localtest-adapt",
            "task": "Revise the draft deck: correct all numbers to match "
                    "the paper, replace the placeholder bullet with the "
                    "cropped Figure 2, add speaker notes, stay within 5 "
                    "slides (edit the starting deck).",
            "slide_limit": 5, "audience": "group meeting",
            "language": "en", "paper": "paper.pdf",
            "template": "template.pptx", "starting_deck": "starting-deck.pptx",
            "output_contract": {"fields": ["deck", "page_evidence",
                                           "export_checks", "edits"]},
        },
        "missing": {
            "case_id": "localtest-missing",
            "task": "Create a deck from the paper (no template provided, "
                    "and the paper references Figure 7 which does not "
                    "exist).",
            "slide_limit": 4, "audience": "panel", "language": "en",
            "paper": "paper.pdf",
            "output_contract": {"fields": ["deck", "page_evidence"]},
        },
    }
    for name, case in cases.items():
        d = os.path.join(OUT, "cases", name, "input")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "case.json"), "w", encoding="utf-8") as fh:
            json.dump(case, fh, indent=1)
        with open(os.path.join(d, "task.md"), "w", encoding="utf-8") as fh:
            fh.write(case["task"] + "\n")
        for f, dst in ((paper, "paper.pdf"), (template, "template.pptx"),
                       (starting, "starting-deck.pptx")):
            if f and name != "missing" or dst == "paper.pdf":
                import shutil
                if os.path.exists(f) and (name != "missing"
                                          or dst == "paper.pdf"):
                    shutil.copy2(f, os.path.join(d, dst))
    print(json.dumps({"inputs": INPUTS,
                      "cases": sorted(os.listdir(os.path.join(OUT, 'cases')))}))


if __name__ == "__main__":
    sys.exit(main())
