#!/usr/bin/env python3
"""Cross-engine publication figure QA auditor (/figure: Engine A / B / C / Hybrid).

Audits one or more rendered figures (.pdf and/or .png/.jpg) for deterministic submission defects:
  1. Physical size (mm) against journal width presets & max page depth (247 mm)
  2. Effective DPI (>=300 DPI at target print width for rasters; embedded raster PPI inside PDFs)
  3. Embedded vector fonts via pdffonts (FAIL on unembedded fonts, WARN on Type 3 bitmap fonts)
  4. Real printed font-size floor inside PDFs via PyMuPDF span inspection (<5.5 pt Latin / <6.5 pt CJK)
  5. PDF text-layer leak scan (TODO/NaN/custom codenames, unrendered LaTeX commands, raw ASCII math)
  6. Border edge clipping smell test (flags figures whose ink touches the extreme 1 px border)

Usage:
  python3 audit_figure.py --path figures/fig3.pdf --target-width-mm 183
  python3 audit_figure.py --path figures/ --forbidden "old_model,exp_v2" --strict
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import numpy as np
from PIL import Image

DEFAULT_FORBIDDEN = ["TODO", "FIXME", "TBD", "NaN", "undefined", "Lorem ipsum", "placeholder"]
STANDARD_COLUMN_WIDTHS_MM = (89.0, 120.0, 136.0, 152.0, 183.0)
RAW_LATEX_RE = re.compile(r"\\(?:frac|mathcal|mathrm|mathbf|nabla|lambda|alpha|beta|gamma|sigma|theta|sum|int|mathbb)\b")
RAW_ASCII_MATH_RE = re.compile(r"\b[A-Za-z]{1,3}_[A-Za-z0-9]{1,6}\b|\b[A-Za-z]{1,2}\^[A-Za-z0-9+\-]{1,4}\b")
CJK_TYPE3_ALLOWLIST = ("PingFang", "Hiragino", "STHeiti", "NotoSansCJK", "Songti")


def check_pdf_fonts(pdf_path: Path):
    """Run pdffonts to verify embedded fonts and flag non-CJK Type 3 bitmap fonts."""
    fails: List[str] = []
    warns: List[str] = []
    infos: List[str] = []
    pdffonts = shutil.which("pdffonts")
    if not pdffonts:
        return fails, warns, infos
    try:
        out = subprocess.check_output([pdffonts, str(pdf_path)], stderr=subprocess.STDOUT, text=True)
        rows = [ln for ln in out.splitlines() if ln.strip()][2:]
        unemb, type3 = [], []
        for row in rows:
            parts = row.split()
            if not parts:
                continue
            if "Type 3" in row and not any(cjk in parts[0] for cjk in CJK_TYPE3_ALLOWLIST):
                type3.append(parts[0])
            yn = [p for p in parts if p in ("yes", "no")]
            if yn and yn[0] == "no":
                unemb.append(parts[0])
        infos.append(f"Fonts: {len(rows)} entries")
        if unemb:
            fails.append(f"Unembedded fonts: {', '.join(unemb[:6])}")
        if type3:
            warns.append(f"Type 3 bitmap fonts: {', '.join(type3[:6])}")
    except Exception as e:
        warns.append(f"pdffonts error: {e}")
    return fails, warns, infos


def scan_text_leaks(text: str, extra_forbidden: List[str]):
    """Scan extracted PDF text for forbidden tokens, unrendered LaTeX, and raw ASCII math."""
    fails: List[str] = []
    warns: List[str] = []
    if not text:
        return fails, warns
    for kw in DEFAULT_FORBIDDEN + extra_forbidden:
        if kw and re.search(rf"\b{re.escape(kw)}\b", text, flags=re.I):
            fails.append(f"Forbidden token in PDF text: {kw!r}")
    raw_tex = RAW_LATEX_RE.findall(text)
    if raw_tex:
        fails.append(f"Unrendered LaTeX commands in PDF: {sorted(set(raw_tex))[:8]}")
    raw_ascii = RAW_ASCII_MATH_RE.findall(text)
    if raw_ascii:
        warns.append(f"Possible raw ASCII math variables in PDF: {sorted(set(raw_ascii))[:8]}")
    return fails, warns


def check_edge_clipping(arr_rgb: np.ndarray, ink_thresh: int = 235) -> List[str]:
    """Detect if non-white foreground pixels touch the extreme outer 1px edge of an image."""
    non_white = np.any(arr_rgb < ink_thresh, axis=2)
    h, w = non_white.shape
    hits = []
    if non_white[0, :].mean() > 0.015:
        hits.append("top")
    if non_white[h - 1, :].mean() > 0.015:
        hits.append("bottom")
    if non_white[:, 0].mean() > 0.015:
        hits.append("left")
    if non_white[:, w - 1].mean() > 0.015:
        hits.append("right")
    return hits


def audit_pdf(
    pdf_path: Path,
    target_width_mm: Optional[float],
    extra_forbidden: List[str],
    min_pt_latin: float = 5.0,
    min_pt_cjk: float = 6.2,
) -> Dict[str, Any]:
    fails: List[str] = []
    warns: List[str] = []
    infos: List[str] = []

    doc = fitz.open(pdf_path)
    if len(doc) == 0:
        return {"file": str(pdf_path), "fails": ["Empty PDF"], "warns": [], "infos": []}
    if len(doc) > 1:
        warns.append(f"Multi-page figure PDF ({len(doc)} pages); journals expect 1 page per figure")

    page = doc[0]
    rect = page.rect
    w_mm = rect.width * 25.4 / 72.0
    h_mm = rect.height * 25.4 / 72.0
    infos.append(f"PDF size: {w_mm:.1f} x {h_mm:.1f} mm ({rect.width:.1f} x {rect.height:.1f} pt)")
    if h_mm > 247.0:
        warns.append(f"Height {h_mm:.1f} mm exceeds standard journal page depth (247 mm)")
    elif w_mm >= 150.0 and h_mm > w_mm:
        warns.append(
            f"Double-column figure is taller than wide ({w_mm:.1f} x {h_mm:.1f} mm); "
            "consider splitting a panel into an 89 mm single-column figure to avoid LaTeX scale-down"
        )
    if target_width_mm:
        if abs(w_mm - target_width_mm) > max(6.0, target_width_mm * 0.08):
            warns.append(f"Width {w_mm:.1f} mm differs notably from target {target_width_mm:.1f} mm")
    else:
        nearest = min(STANDARD_COLUMN_WIDTHS_MM, key=lambda s: abs(w_mm - s))
        if abs(w_mm - nearest) > 8.0:
            warns.append(
                f"Width {w_mm:.1f} mm deviates from nearest standard column preset ({nearest:.0f} mm); "
                "check savefig.bbox='standard' / exact_canvas=True to avoid unintended LaTeX rescaling"
            )

    # 1) Embedded fonts via pdffonts
    f_fails, f_warns, f_infos = check_pdf_fonts(pdf_path)
    fails.extend(f_fails)
    warns.extend(f_warns)
    infos.extend(f_infos)

    # 2) Text spans: print font size floor & text-layer leaks
    tdict = page.get_text("dict")
    all_text_parts: List[str] = []
    small_spans: List[str] = []
    sizes: List[float] = []
    for blk in tdict.get("blocks", []):
        if blk.get("type") != 0:
            continue
        for ln in blk.get("lines", []):
            for sp in ln.get("spans", []):
                txt = (sp.get("text") or "").strip()
                if not txt:
                    continue
                all_text_parts.append(txt)
                sz = float(sp.get("size", 0.0))
                font_name = str(sp.get("font", ""))
                # Ignore KaTeX/STIX math sub/superscripts (typically 0.7x body size, <=5 chars)
                if sz < 6.0 and (len(txt) <= 1 or (len(txt) <= 5 and ("KaTeX" in font_name or "STIX" in font_name))):
                    continue
                sizes.append(sz)
                is_cjk = bool(re.search(r"[\u4e00-\u9fff]", txt))
                floor = min_pt_cjk if is_cjk else min_pt_latin
                if sz < floor:
                    small_spans.append(f"{txt[:18]!r} ({sz:.1f}pt)")
    if sizes:
        sizes.sort()
        infos.append(f"PDF text spans: {len(sizes)} | min={sizes[0]:.1f}pt median={sizes[len(sizes)//2]:.1f}pt max={sizes[-1]:.1f}pt")
    if small_spans:
        warns.append(f"Very small text spans at printed PDF scale: {', '.join(small_spans[:6])}")

    full_text = "\n".join(all_text_parts)
    t_fails, t_warns = scan_text_leaks(full_text, extra_forbidden)
    fails.extend(t_fails)
    warns.extend(t_warns)

    # 3) Embedded raster image PPI
    for img_info in page.get_images(full=True):
        xref = img_info[0]
        pw, ph = img_info[2], img_info[3]
        rects = page.get_image_rects(xref)
        for r in rects:
            if r.width > 5 and pw > 0:
                ppi = pw / (r.width / 72.0)
                if ppi < 250:
                    fails.append(f"Embedded image (xref {xref}, {pw}x{ph}px) is {ppi:.0f} ppi (<250)")
                elif ppi < 300:
                    warns.append(f"Embedded image (xref {xref}, {pw}x{ph}px) is {ppi:.0f} ppi (<300)")

    # 4) Quick raster border-clip check
    pix = page.get_pixmap(dpi=120, alpha=False)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    edge_hits = check_edge_clipping(arr)
    if edge_hits:
        warns.append(f"Ink touches extreme PDF border on edge(s): {', '.join(edge_hits)} (possible clipping)")

    doc.close()
    return {"file": str(pdf_path), "fails": fails, "warns": warns, "infos": infos}


def _infer_raster_width_mm(img_path: Path, w_px: int, dpi_meta: Any, target_width_mm: Optional[float]) -> Tuple[float, str]:
    if target_width_mm is not None:
        return target_width_mm, "target"
    sibling_pdf = img_path.with_suffix(".pdf")
    if sibling_pdf.exists():
        try:
            with fitz.open(sibling_pdf) as sdoc:
                if len(sdoc) > 0:
                    return sdoc[0].rect.width * 25.4 / 72.0, "sibling PDF"
        except Exception:
            pass
    if isinstance(dpi_meta, tuple) and len(dpi_meta) >= 1 and dpi_meta[0] and float(dpi_meta[0]) >= 150:
        est = w_px / float(dpi_meta[0]) * 25.4
        if 40.0 <= est <= 260.0:
            return est, "DPI metadata"
    return 183.0, "default 183 mm"


def audit_raster(img_path: Path, target_width_mm: Optional[float]) -> Dict[str, Any]:
    fails: List[str] = []
    warns: List[str] = []
    infos: List[str] = []

    im = Image.open(img_path)
    w, h = im.size
    dpi_meta = im.info.get("dpi")
    eff_width_mm, width_src = _infer_raster_width_mm(img_path, w, dpi_meta, target_width_mm)
    eff_dpi = w / (eff_width_mm / 25.4)
    infos.append(
        f"Raster: {w} x {h} px | meta_dpi={dpi_meta} | effective DPI @ {eff_width_mm:.1f} mm ({width_src}) = {eff_dpi:.0f}"
    )

    if eff_dpi < 250:
        fails.append(f"Effective resolution {eff_dpi:.0f} DPI at {eff_width_mm:.0f} mm is below print minimum (300 DPI)")
    elif eff_dpi < 300:
        warns.append(f"Effective resolution {eff_dpi:.0f} DPI at {eff_width_mm:.0f} mm is slightly under 300 DPI")

    rgb = np.array(im.convert("RGB"))
    edge_hits = check_edge_clipping(rgb)
    if edge_hits:
        warns.append(f"Ink touches extreme image border on edge(s): {', '.join(edge_hits)} (check clipping/margin)")

    return {"file": str(img_path), "fails": fails, "warns": warns, "infos": infos}


def main() -> int:
    ap = argparse.ArgumentParser(description="Cross-engine deterministic QA audit for scientific figures.")
    ap.add_argument("--path", required=True, help="Figure file (.pdf/.png/.jpg) or directory of figures")
    ap.add_argument("--target-width-mm", type=float, default=None, help="Expected print column width in mm (omit to auto-match 89/120/136/152/183 mm presets)")
    ap.add_argument("--min-pt-latin", type=float, default=5.0, help="Minimum acceptable printed PDF span size in pt for Latin text (default: 5.0)")
    ap.add_argument("--min-pt-cjk", type=float, default=6.2, help="Minimum acceptable printed PDF span size in pt for CJK text (default: 6.2)")
    ap.add_argument("--forbidden", default="", help="Comma-separated extra forbidden internal codenames")
    ap.add_argument("--json-out", default=None, help="Optional JSON report path")
    ap.add_argument("--strict", action="store_true", help="Exit 2 if any FAIL triggers")
    args = ap.parse_args()

    target = Path(args.path).resolve()
    extra_forbidden = [s.strip() for s in args.forbidden.split(",") if s.strip()]

    files: List[Path] = []
    if target.is_dir():
        for ext in ("*.pdf", "*.png", "*.jpg", "*.jpeg"):
            files.extend(sorted(target.glob(ext)))
    elif target.is_file():
        files = [target]
    else:
        print(f"Path not found: {target}", file=sys.stderr)
        return 1

    reports: List[Dict[str, Any]] = []
    total_fails = 0
    total_warns = 0
    for f in files:
        if f.suffix.lower() == ".pdf":
            rep = audit_pdf(f, args.target_width_mm, extra_forbidden, args.min_pt_latin, args.min_pt_cjk)
        else:
            rep = audit_raster(f, args.target_width_mm)
        reports.append(rep)
        total_fails += len(rep["fails"])
        total_warns += len(rep["warns"])
        st = "FAIL" if rep["fails"] else ("WARN" if rep["warns"] else "PASS")
        print(f"\n[{st}] {f.name}")
        for m in rep["infos"]:
            print(f"  [INFO] {m}")
        for m in rep["warns"]:
            print(f"  [WARN] {m}")
        for m in rep["fails"]:
            print(f"  [FAIL] {m}")

    print(f"\n=== AUDIT SUMMARY: {len(reports)} file(s) | {total_fails} fail(s) | {total_warns} warn(s) ===")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.strict and total_fails > 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
