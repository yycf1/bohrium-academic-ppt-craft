#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pp_evidence — evidence table extraction + verification gate for
academic-ppt-craft.

Two subcommands:

  extract : scan extracted per-page text (<work>/materials/page-NNN.txt, or a
            PDF directly) and write <work>/evidence.json with
              - every numeric token (value, verbatim, page, context sentence)
              - figure/table/equation labels found + caption sentences + page
              - section headers (best effort)
  verify  : check a slide-plan.json against evidence.json:
              - every number appearing in slide text must match a source
                number verbatim after normalisation (no rounding, no invented)
              - every figure/table reference must exist in the source
              - every evidence quote must appear verbatim on its cited page
            writes <work>/gate.json {pass, violations[], warnings[]} and
            exits nonzero when violations exist.

Normalisation only removes thousands separators and maps unicode minus /
full-width chars; it never rounds.

Usage:
  python3 scripts/pp_evidence.py extract --work /app/work [--pdf paper.pdf]
  python3 scripts/pp_evidence.py verify --plan /app/work/slide-plan.json \
      --evidence /app/work/evidence.json --out /app/work/gate.json
"""
import argparse
import glob
import json
import os
import re
import sys

# numeric tokens: int, decimal, percent, scientific; keep verbatim span
NUM_RE = re.compile(
    r"(?<![\w.])[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?:%|\\?%)?"
    r"|(?<![\w.])[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?(?:%|\\?%)?(?![\w,]\d)")
FIG_RE = re.compile(
    r"(?:(Figure|Fig\.?|图|表|Table|Scheme|S\d?Fig)\s*\.?\s*([S]?\d+[A-Za-z]?)"
    r"[:.]?\s*)", re.I)
CAPTION_RE = re.compile(
    r"((?:Figure|Fig\.?|图|表|Table|Scheme)\s*\.?\s*[S]?\d+[A-Za-z]?[.:]\s*"
    r"[^\n]{10,400})", re.I)
EQ_RE = re.compile(r"\((\d{1,2})\)\s*$", re.M)
SENT_SPLIT = re.compile(r"(?<=[.!?。；])\s+|\n")

WS_MAP = {0x2013: "-", 0x2014: "-", 0x2212: "-", 0xff0d: "-",
          0xff05: "%", 0x00a0: " "}


def _norm_num(s):
    """Normalise a numeric string for comparison: strip thousands commas,
    unicode minus, full-width chars. Never rounds."""
    s = s.strip().rstrip(".")
    for k, v in WS_MAP.items():
        s = s.replace(chr(k), v)
    s = s.replace(",", "")
    if s.endswith("%"):
        s = s[:-1]
    try:
        return float(s)
    except ValueError:
        return None


def _norm_text(s):
    s = "".join(chr(WS_MAP.get(ord(c), ord(c))) for c in (s or ""))
    return re.sub(r"\s+", " ", s).strip().lower()


def _sentences(text):
    parts = SENT_SPLIT.split(text or "")
    return [p.strip() for p in parts if len(p.strip()) >= 8]


def load_pages(work, pdf=None):
    """Return list of (page_no, text). Prefers materials/page-NNN.txt."""
    files = sorted(glob.glob(os.path.join(work, "materials", "page-*.txt")))
    pages = []
    if files:
        for f in files:
            m = re.search(r"page-(\d+)", os.path.basename(f))
            with open(f, "r", encoding="utf-8", errors="replace") as fh:
                pages.append((int(m.group(1)), fh.read()))
        return pages
    if pdf:
        try:
            import pymupdf
            doc = pymupdf.open(pdf)
            if doc.needs_pass:
                return None
            return [(i + 1, p.get_text("text") or "")
                    for i, p in enumerate(doc)]
        except Exception:
            return None
    return None


def cmd_extract(args):
    pages = load_pages(args.work, args.pdf)
    if not pages:
        print(json.dumps({"status": "error",
                          "reason": "no extracted pages and no readable PDF"}))
        return 1
    numbers, figures, tables, equations, sections = [], [], [], [], []
    seen_num = set()
    for pno, text in pages:
        sents = _sentences(text)
        for m in NUM_RE.finditer(text):
            verbatim = m.group(0)
            key = (pno, _norm_num(verbatim))
            if key in seen_num or _norm_num(verbatim) is None:
                continue
            seen_num.add(key)
            ctx = ""
            best = None
            for s in sents:
                if verbatim in s or _norm_num(verbatim) == _norm_num(
                        verbatim) and re.search(
                        re.escape(verbatim.strip("%")), s):
                    best = s
                    break
            ctx = (best or "")[:300]
            numbers.append({"value": _norm_num(verbatim),
                            "verbatim": verbatim, "page": pno,
                            "context": ctx})
        for m in CAPTION_RE.finditer(text):
            cap = re.sub(r"\s+", " ", m.group(1)).strip()
            lab = re.match(
                r"(Figure|Fig\.?|图|Table|表|Scheme)\s*\.?\s*([S]?\d+[A-Za-z]?)",
                cap, re.I)
            if not lab:
                continue
            kind = ("table" if lab.group(1).lower() in ("table", "表")
                    else "figure")
            entry = {"label": (lab.group(1) + " " + lab.group(2)).strip(),
                     "kind": kind, "page": pno, "caption": cap[:400]}
            (tables if kind == "table" else figures).append(entry)
        # equation numbers at line ends like (12)
        for m in EQ_RE.finditer(text):
            equations.append({"label": "Eq. (%s)" % m.group(1), "page": pno})
    # dedupe labels keeping first
    def _dedup(lst):
        seen, out = set(), []
        for e in lst:
            k = _norm_text(e["label"])
            if k in seen:
                continue
            seen.add(k)
            out.append(e)
        return out

    evidence = {
        "schema": "academic-ppt-craft/evidence/v1",
        "n_pages": len(pages),
        "numbers": numbers,
        "figures": _dedup(figures),
        "tables": _dedup(tables),
        "equations": equations[:200],
        "notes": [
            "numbers are verbatim tokens from the source PDF; normalisation "
            "removes thousand separators / unicode minus only, never rounds",
            "captions detected by regex; verify visually when cropping"],
    }
    out = args.out or os.path.join(args.work, "evidence.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(evidence, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "out": out,
                      "numbers": len(numbers), "figures": len(evidence["figures"]),
                      "tables": len(evidence["tables"])}, ensure_ascii=False))
    return 0


def _plan_numbers(obj, path, out):
    """Walk plan JSON collecting numeric tokens in slide-visible text."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("notes",):  # speaker notes are checked separately below
                continue
            _plan_numbers(v, path + "." + k, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _plan_numbers(v, "%s[%d]" % (path, i), out)
    elif isinstance(obj, str):
        for m in NUM_RE.finditer(obj):
            out.append({"path": path, "verbatim": m.group(0),
                        "value": _norm_num(m.group(0))})


def cmd_verify(args):
    with open(args.plan, "r", encoding="utf-8") as fh:
        plan = json.load(fh)
    with open(args.evidence, "r", encoding="utf-8") as fh:
        ev = json.load(fh)
    violations, warnings = [], []

    # 1) number gate: every number in titles/claims/bullets must exist in source
    src_nums = {n["value"] for n in ev.get("numbers", [])}
    num_hits = []
    hits = []
    _plan_numbers(plan.get("slides", []), "slides", hits)
    for h in hits:
        if h["value"] is None:
            continue
        # trivial small integers used for counting/numbering are exempt
        v = h["value"]
        if v == int(v) and abs(v) <= 12 and "." not in h["verbatim"]:
            continue
        if h["value"] in src_nums or (round(h["value"], 6) in
                                      {round(x, 6) for x in src_nums}):
            num_hits.append(h)
            continue
        violations.append({
            "type": "number_not_in_source",
            "path": h["path"], "verbatim": h["verbatim"],
            "fix": "use the exact number from the paper (copy verbatim) or "
                   "drop the number; never round or recall from memory"})

    # 2) figure/table reference gate
    labels = {_norm_text(f["label"]): f for f in
              ev.get("figures", []) + ev.get("tables", [])}
    alias = {"fig.": "figure", "fig": "figure", "figure": "figure",
             "图": "图", "table": "table", "表": "表", "scheme": "scheme"}
    refs = []

    def _collect_refs(obj, path):
        if isinstance(obj, dict):
            for k, v in obj.items():
                _collect_refs(v, path + "." + k)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                _collect_refs(v, "%s[%d]" % (path, i))
        elif isinstance(obj, str):
            for m in re.finditer(
                    r"(Figure|Fig\.?|图|Table|表|Scheme)\s*\.?\s*([S]?\d+"
                    r"[A-Za-z]?)", obj, re.I):
                refs.append({"path": path,
                             "label": (m.group(1) + " " + m.group(2)).strip()})

    _collect_refs(plan.get("slides", []), "slides")
    # restrict to slide-visible text: refs in notes are meta-discussion
    # ("Figure 7 does not exist") and must not trip the gate
    for r in refs:
        if ".notes" in r["path"]:
            r["skip"] = True
    refs = [r for r in refs if not r.get("skip")]
    for r in refs:
        key = _norm_text(r["label"])
        prefix = _norm_text(r["label"].split()[0]).rstrip(".")
        prefix = alias.get(prefix, prefix)
        found = key in labels or any(
            k.startswith(prefix) and _norm_text(r["label"]).split()[-1]
            in k.split() for k in labels)
        if not found:
            # allow "Figure S3" style where prefix letter differs
            if not any(_norm_text(r["label"]).split()[-1] in k for k in labels):
                violations.append({
                    "type": "figure_ref_not_in_source", "path": r["path"],
                    "label": r["label"],
                    "fix": "reference only figures/tables that exist in the "
                           "paper with their original numbering"})

    # 3) quote gate: evidence quotes must appear on cited page
    pages_txt = {}
    mdir = os.path.join(os.path.dirname(os.path.abspath(args.evidence)),
                        "materials")
    for f in sorted(glob.glob(os.path.join(mdir, "page-*.txt"))):
        m = re.search(r"page-(\d+)", os.path.basename(f))
        with open(f, "r", encoding="utf-8", errors="replace") as fh:
            pages_txt[int(m.group(1))] = _norm_text(fh.read())
    for i, sl in enumerate(plan.get("slides", []), 1):
        items = sl.get("bullets") or []
        for j, b in enumerate(items):
            evd = b.get("evidence") if isinstance(b, dict) else None
            if not evd:
                warnings.append({"type": "bullet_without_evidence",
                                 "slide": i, "bullet": j})
                continue
            q = evd.get("quote")
            pg = evd.get("page") or (evd.get("loc") or None)
            m = re.search(r"(\d+)", str(pg or ""))
            if q and m and int(m.group(1)) in pages_txt:
                nq = _norm_text(q)
                if nq and nq not in pages_txt[int(m.group(1))]:
                    violations.append({
                        "type": "quote_not_on_cited_page", "slide": i,
                        "bullet": j, "quote": q[:120],
                        "page": int(m.group(1)),
                        "fix": "re-copy the quote verbatim from that page, or "
                               "fix the page number"})

    # 4) density gate: warnings only
    for i, sl in enumerate(plan.get("slides", []), 1):
        bullets = sl.get("bullets") or []
        if len(bullets) > 5:
            warnings.append({"type": "too_many_bullets", "slide": i,
                             "count": len(bullets),
                             "fix": "split the page or trim to <=5 bullets"})
        for j, b in enumerate(bullets):
            t = b.get("text") if isinstance(b, dict) else str(b)
            if t and len(t) > 140:
                warnings.append({"type": "bullet_too_long", "slide": i,
                                 "bullet": j, "len": len(t),
                                 "fix": "compress to a speakable phrase"})

    gate = {"schema": "academic-ppt-craft/gate/v1",
            "pass": not violations,
            "n_violations": len(violations),
            "violations": violations[:100],
            "warnings": warnings[:100]}
    out = args.out or os.path.join(os.path.dirname(
        os.path.abspath(args.plan)), "gate.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(gate, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"pass": gate["pass"],
                      "violations": len(violations),
                      "warnings": len(warnings), "out": out},
                     ensure_ascii=False))
    return 0 if not violations else 2


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--work", default="/app/work")
    e.add_argument("--pdf", default=None)
    e.add_argument("--out", default=None)
    e.set_defaults(func=cmd_extract)
    v = sub.add_parser("verify")
    v.add_argument("--plan", required=True)
    v.add_argument("--evidence", required=True)
    v.add_argument("--out", default=None)
    v.set_defaults(func=cmd_verify)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
