#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pp_ingest — case/material ingest for the academic-ppt-craft skill.

Phase 0 of the workflow. Reads /input/case.json (+ /input/task.md), discovers
the paper PDF, any PPTX template / starting deck, extracts per-page text,
probes available tools and writes:
  <work>/ingest.json            material manifest + route decision + tool probe
  <work>/materials/page-NNN.txt per-page extracted text (1-based)
  <result-out>                  skeleton result.json (honest, written early)

Degrades honestly: missing/locked PDF -> status=error + status_reason, never
fabricates content. Stdlib + optional pymupdf / pdftotext.

Usage:
  python3 scripts/pp_ingest.py --case /input/case.json --task /input/task.md \
      --work /app/work --result-out /app/output/result.json
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def _read_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _walk_files(root):
    out = []
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            out.append(os.path.join(dirpath, f))
    return out


def _probe_tools():
    def which(name):
        return shutil.which(name)

    def pyimport(mod):
        try:
            __import__(mod)
            return True
        except Exception:
            return False

    soffice = which("soffice") or which("libreoffice")
    return {
        "pymupdf": pyimport("pymupdf") or pyimport("fitz"),
        "pptx": pyimport("pptx"),
        "soffice": soffice,
        "pdftotext": which("pdftotext"),
        "pdftoppm": which("pdftoppm"),
        "fc_list": which("fc-list"),
    }


def _extract_pdf_text(pdf_path, work):
    """Extract per-page text. Returns (payload, engine); engine in
    {pymupdf, pdftotext, locked, unavailable}."""
    mdir = os.path.join(work, "materials")
    os.makedirs(mdir, exist_ok=True)
    # 1) pymupdf
    try:
        try:
            import pymupdf
        except ImportError:
            import fitz as pymupdf
        doc = pymupdf.open(pdf_path)
        if doc.needs_pass:
            return None, "locked"
        pages = []
        for i, page in enumerate(doc):
            txt = page.get_text("text") or ""
            pages.append(txt)
            with open(os.path.join(mdir, "page-%03d.txt" % (i + 1)), "w",
                      encoding="utf-8") as fh:
                fh.write(txt)
        meta = {"n_pages": len(pages), "engine": "pymupdf",
                "pdf_metadata": {k: v for k, v in (doc.metadata or {}).items()
                                 if k in ("title", "author", "producer")} }
        return {"pages": pages, "meta": meta}, "pymupdf"
    except Exception:
        pass
    # 2) pdftotext per page
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        try:
            pages = []
            i = 1
            while True:
                r = subprocess.run([pdftotext, "-f", str(i), "-l", str(i),
                                    pdf_path, "-"], capture_output=True, timeout=120)
                txt = r.stdout.decode("utf-8", "replace")
                if i > 1 and not txt.strip():
                    break
                pages.append(txt)
                with open(os.path.join(mdir, "page-%03d.txt" % i), "w",
                          encoding="utf-8") as fh:
                    fh.write(txt)
                i += 1
                if i > 500:
                    break
            return {"pages": pages, "meta": {"n_pages": len(pages),
                                             "engine": "pdftotext"}}, "pdftotext"
        except Exception:
            pass
    return None, "unavailable"


def _classify_pptx(path, tools):
    """Inspect a pptx: slide size, masters/layouts, placeholders, slide count,
    fonts actually used. Read-only."""
    info = {"path": path, "exists": os.path.exists(path)}
    if not info["exists"]:
        return info
    if not tools.get("pptx"):
        info["inspect_error"] = "python-pptx unavailable"
        return info
    try:
        from pptx import Presentation
        prs = Presentation(path)
        info["slide_count"] = len(prs.slides)
        info["slide_width_emu"] = prs.slide_width
        info["slide_height_emu"] = prs.slide_height
        layouts = []
        for master in prs.slide_masters:
            for lay in master.slide_layouts:
                phs = []
                for ph in lay.placeholders:
                    phs.append({"idx": ph.placeholder_format.idx,
                                "type": str(ph.placeholder_format.type),
                                "name": ph.name})
                layouts.append({"master": master.name, "name": lay.name,
                                "placeholders": phs})
        info["layouts"] = layouts
        # fonts referenced anywhere (theme-level fonts + run-level)
        fonts = set()
        try:
            from pptx.oxml.ns import qn
            theme_part = prs.slide_masters[0].element.getroottree().getroot()
            for el in theme_part.iter(qn('a:latin')):
                t = el.get('typeface')
                if t:
                    fonts.add(t)
        except Exception:
            pass
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            if run.font.name:
                                fonts.add(run.font.name)
        info["fonts_seen"] = sorted(fonts)
        return info
    except Exception as exc:
        info["inspect_error"] = "%s: %s" % (type(exc).__name__, exc)
        return info


def _find_materials(case, input_root):
    """Locate paper PDF / template pptx / starting deck under input root."""
    files = _walk_files(input_root)
    pdfs, pptxs, others = [], [], []
    for f in files:
        low = f.lower()
        if low.endswith(".pdf"):
            pdfs.append(f)
        elif low.endswith((".pptx", ".potx")):
            pptxs.append(f)
        elif not low.endswith((".json", ".md")):
            others.append(f)
    paper, template, starting = None, None, None
    # explicit hints anywhere in the case json (string values)
    hints = {}
    if isinstance(case, dict):
        for key in ("paper", "paper_path", "pdf", "document", "material",
                    "template", "template_path", "starting_deck", "deck",
                    "source_deck", "input_deck"):
            if key in case:
                hints[key] = case[key]

    def _match(val):
        if not isinstance(val, str):
            return None
        for f in pdfs + pptxs + others:
            if val in f or os.path.basename(val) == os.path.basename(f):
                return f
        return None

    for key, val in hints.items():
        m = _match(val)
        if m:
            if key in ("template", "template_path"):
                template = template or m
            elif key in ("starting_deck", "deck", "source_deck", "input_deck"):
                starting = starting or m
            else:
                paper = paper or m

    def find_by(words, pool):
        for f in pool:
            base = os.path.basename(f).lower()
            if any(w in base for w in words):
                return f
        return None

    if not paper:
        paper = find_by(["paper", "article", "manuscript", "main"], pdfs) \
            or (pdfs[0] if pdfs else None)
    if not template:
        template = find_by(["template", "master", "theme"], pptxs)
    if not starting:
        starting = find_by(["starting", "start", "draft", "deck", "base",
                            "original"], pptxs)
    if template and starting and \
            os.path.abspath(template) == os.path.abspath(starting):
        starting = None
    if not template and starting:
        template = starting  # a starting deck doubles as template source
    if not starting and template and pptxs and len(pptxs) > 1:
        for f in pptxs:
            if os.path.abspath(f) != os.path.abspath(template):
                starting = f
                break
    return {"paper_pdf": paper, "template_pptx": template,
            "starting_deck": starting, "all_pdfs": pdfs, "all_pptxs": pptxs,
            "others": others}


EDIT_WORDS = ("编辑", "修改", "改编", "adapt", "edit", "modify", "revise",
              "替换", "填充", "fill", "compress", "压缩", "扩写", "expand",
              "rewrit", "改写")


def _routes(task_text, mats):
    t = (task_text or "").lower()
    verbs = [v for v in EDIT_WORDS if v in t]
    route = "build"
    reason = "no starting deck -> build from template"
    if mats.get("starting_deck") and verbs:
        route = "adapt"
        reason = "starting deck present + edit verbs in task"
    elif mats.get("starting_deck"):
        reason = "starting deck present but no edit verb; treat as build"
    return {"route": route, "task_verbs": verbs, "reason": reason}


def _result_skeleton(case, case_path, mats, pages_info, engine, tools,
                     ingest_path):
    contract = {}
    if isinstance(case, dict):
        contract = case.get("output_contract") or {}
    skel = {
        "schema": "academic-ppt-craft/result/v1",
        "case_id": (case or {}).get("case_id") or (case or {}).get("id"),
        "status": "pending",
        "status_reason": "",
        "input": {"case_json": case_path,
                  "paper_pdf": mats.get("paper_pdf"),
                  "template_pptx": mats.get("template_pptx"),
                  "starting_deck": mats.get("starting_deck")},
        "deck": {"route": None, "slide_count": None, "template_used": None,
                 "slide_limit": (case or {}).get("slide_limit")
                 if isinstance(case, dict) else None},
        "main_results": [],
        "page_evidence": [],
        "narrative": None,
        "sources": [],
        "export_checks": {},
        "checks": {},
        "uncertainty": [],
        "anomalies_and_issues": [],
        "changes": [{"step": "ingest",
                     "note": "skeleton written by pp_ingest.py",
                     "ingest": os.path.basename(ingest_path)}],
        "runtime": {"tools": tools, "pdf_engine": engine,
                    "n_pdf_pages": (pages_info or {}).get(
                        "meta", {}).get("n_pages")},
        "output_contract_fields": contract if contract
        else "not specified in case.json",
    }
    return skel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="/input/case.json")
    ap.add_argument("--task", default="/input/task.md")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--result-out", default="/app/output/result.json")
    args = ap.parse_args()

    os.makedirs(args.work, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.result_out)),
                exist_ok=True)

    case = {}
    if os.path.exists(args.case):
        try:
            case = _read_json(args.case)
        except Exception as exc:
            case = {"_parse_error": str(exc)}
    else:
        case = {"_missing": args.case}

    task_text = ""
    if os.path.exists(args.task):
        with open(args.task, "r", encoding="utf-8", errors="replace") as fh:
            task_text = fh.read()

    tools = _probe_tools()
    input_root = os.path.dirname(os.path.abspath(args.case)) or "/input"
    mats = _find_materials(case, input_root)

    pages_info, engine = None, "unavailable"
    status, reason = "pending", ""
    if mats["paper_pdf"] and os.path.exists(mats["paper_pdf"]):
        pages_info, engine = _extract_pdf_text(mats["paper_pdf"], args.work)
        if engine == "locked":
            status = "error"
            reason = ("paper PDF is password-protected; cannot extract text. "
                      "Degrade: report honestly, no fabricated slides.")
        elif pages_info is None:
            status = "error"
            reason = ("no PDF text engine available (pymupdf & pdftotext "
                      "both missing/failed) for %s" % mats["paper_pdf"])
    else:
        status = "error"
        reason = "no paper PDF found under %s" % input_root

    template_info = (_classify_pptx(mats["template_pptx"], tools)
                     if mats["template_pptx"] else None)
    starting_info = (_classify_pptx(mats["starting_deck"], tools)
                     if mats["starting_deck"] else None)
    routes = _routes(task_text, mats)

    hints = {}
    if isinstance(case, dict):
        for k, v in case.items():
            if any(s in k.lower() for s in ("slide", "page", "audience",
                                            "duration", "time", "minute",
                                            "template", "language", "limit")):
                hints[k] = v

    ingest = {
        "schema": "academic-ppt-craft/ingest/v1",
        "case_id": (case or {}).get("case_id") or (case or {}).get("id"),
        "case_json": case,
        "task_md_excerpt": (task_text or "")[:4000],
        "materials": mats,
        "template_info": template_info,
        "starting_deck_info": starting_info,
        "pdf": {"engine": engine,
                "n_pages": (pages_info or {}).get("meta", {}).get("n_pages"),
                "text_files": os.path.join(args.work, "materials")},
        "tools": tools,
        "routes": routes,
        "case_hints": hints,
        "status": status,
        "status_reason": reason,
    }
    ingest_path = os.path.join(args.work, "ingest.json")
    with open(ingest_path, "w", encoding="utf-8") as fh:
        json.dump(ingest, fh, ensure_ascii=False, indent=1)

    skel = _result_skeleton(case, args.case, mats, pages_info, engine, tools,
                            ingest_path)
    if status == "error":
        skel["status"] = "error"
        skel["status_reason"] = reason
    with open(args.result_out, "w", encoding="utf-8") as fh:
        json.dump(skel, fh, ensure_ascii=False, indent=1)

    print(json.dumps({"ingest": ingest_path, "result": args.result_out,
                      "status": status, "engine": engine,
                      "route": routes["route"],
                      "n_pages": ingest["pdf"]["n_pages"],
                      "paper": mats["paper_pdf"],
                      "template": mats["template_pptx"],
                      "starting": mats["starting_deck"]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
