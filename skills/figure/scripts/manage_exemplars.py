#!/usr/bin/env python3
"""Manage the Universal Archetype-First Visual Exemplar Library (`references/venue_examples/`).

High-craft visual grammar transcends venue names; venue-specific formatting
(column width 89/152/183 mm, panel tag format, palette theme) lives in Design Tokens (`--theme` /
`--width-mm`). Exemplars are organized by Figure Archetype:
  - architecture/      : Neural/system/algorithm/physics-informed model architectures
  - roadmap_workflow/  : Technical roadmaps, multi-stage pipelines, controlled paradigm comparisons
  - concept_panorama/  : Mechanism overviews, radial/survey panoramas
  - data_multipanel/   : Multi-panel quantitative plots, distributions, spatiotemporal matrices

Optional secondary pool (project-specific PDF snapshots):
  - extracted/         : Fig. 1-4 snapshots extracted via `extract-pdf`

Usage:
  python3 manage_exemplars.py index
  python3 manage_exemplars.py search --figtype architecture --query "dual stream spectral" --top-k 3
  python3 manage_exemplars.py search --figtype roadmap --query "physics multi-stage" --top-k 3
  python3 manage_exemplars.py extract-pdf --ref-dir /path/to/pdfs --venue rse
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import numpy as np
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
EXEMPLAR_ROOT = SCRIPT_DIR.parent / "references" / "venue_examples"

ARCHETYPES = ("architecture", "roadmap_workflow", "concept_panorama", "data_multipanel")
EXTRACTED_ROOT = EXEMPLAR_ROOT / "extracted"

ARCHETYPE_ALIASES: Dict[str, str] = {
    "arch": "architecture",
    "architecture": "architecture",
    "model": "architecture",
    "network": "architecture",
    "system": "architecture",
    "roadmap": "roadmap_workflow",
    "workflow": "roadmap_workflow",
    "pipeline": "roadmap_workflow",
    "roadmap_workflow": "roadmap_workflow",
    "comparison": "roadmap_workflow",
    "concept": "concept_panorama",
    "panorama": "concept_panorama",
    "mechanism": "concept_panorama",
    "concept_panorama": "concept_panorama",
    "survey": "concept_panorama",
    "data": "data_multipanel",
    "plot": "data_multipanel",
    "multipanel": "data_multipanel",
    "data_multipanel": "data_multipanel",
}

FIG_CAPTION_RE = re.compile(r"\b(?:Fig\.|Figure)\s*([1-4])\b", flags=re.I)


def resolve_archetype(figtype: Optional[str]) -> Optional[str]:
    if not figtype:
        return None
    ft = figtype.strip().lower()
    if ft in ARCHETYPE_ALIASES:
        return ARCHETYPE_ALIASES[ft]
    for k, v in ARCHETYPE_ALIASES.items():
        if k in ft:
            return v
    return None


def extract_palette(img_path: Path, n_colors: int = 5) -> List[str]:
    im = Image.open(img_path).convert("RGB")
    im.thumbnail((240, 240))
    arr = np.array(im).reshape(-1, 3)
    lum = 0.299 * arr[:, 0] + 0.587 * arr[:, 1] + 0.114 * arr[:, 2]
    sat = arr.max(axis=1) - arr.min(axis=1)
    mask = (lum < 245) & (lum > 35) & (sat > 18)
    fg = arr[mask]
    if len(fg) < 20:
        return []
    q = (fg // 24) * 24 + 12
    counts = Counter(map(tuple, q.tolist()))
    hexes: List[str] = []
    for rgb, _ in counts.most_common(n_colors * 3):
        hx = "#{:02X}{:02X}{:02X}".format(*[min(255, int(c)) for c in rgb])
        if all(sum(abs(int(hx[i : i + 2], 16) - int(prev[i : i + 2], 16)) for i in (1, 3, 5)) > 65 for prev in hexes):
            hexes.append(hx)
        if len(hexes) >= n_colors:
            break
    return hexes


def cmd_extract_pdf(
    ref_dir_str: str,
    venue: str,
    out_dir_str: Optional[str] = None,
    max_per_pdf: int = 2,
    max_total: int = 10,
    dpi: int = 160,
) -> int:
    ref_dir = Path(ref_dir_str).resolve()
    if not ref_dir.is_dir():
        print(f"Reference directory not found: {ref_dir}", file=sys.stderr)
        return 1

    venue_slug = re.sub(r"[^a-z0-9_]+", "_", venue.lower()).strip("_")
    out_dir = Path(out_dir_str).resolve() if out_dir_str else (EXTRACTED_ROOT / venue_slug)
    out_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(ref_dir.glob("*.pdf"))
    all_records: List[Dict[str, Any]] = []
    for pdf_path in pdfs:
        if len(all_records) >= max_total:
            break
        try:
            doc = fitz.open(pdf_path)
            seen_figs = set()
            slug = re.sub(r"[^A-Za-z0-9]+", "_", pdf_path.stem).strip("_")[:40]
            per_pdf = 0
            for pno in range(min(len(doc), 12)):
                if per_pdf >= max_per_pdf or len(all_records) >= max_total:
                    break
                page = doc[pno]
                text = page.get_text("text")
                m = FIG_CAPTION_RE.search(text)
                if not m:
                    continue
                fig_num = m.group(1)
                if fig_num in seen_figs:
                    continue
                if len(page.get_images(full=True)) == 0 and len(page.get_drawings()) < 35:
                    continue
                caption_snip = ""
                for line in text.splitlines():
                    if re.match(rf"^\s*(?:Fig\.|Figure)\s*{fig_num}\b", line, flags=re.I):
                        caption_snip = line.strip()[:180]
                        break
                if not caption_snip:
                    continue

                seen_figs.add(fig_num)
                out_png = out_dir / f"{venue_slug}_fig{fig_num}_{slug}_p{pno+1}.png"
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                pix.save(str(out_png))
                low_cap = caption_snip.lower()
                arch_guess = (
                    "roadmap_workflow"
                    if any(k in low_cap for k in ("workflow", "pipeline", "roadmap", "framework", "overview"))
                    else ("architecture" if any(k in low_cap for k in ("architecture", "network", "model")) else "data_multipanel")
                )
                all_records.append({
                    "id": out_png.stem,
                    "archetype": arch_guess,
                    "layer": "extracted",
                    "venue": venue_slug,
                    "source_pdf": pdf_path.name,
                    "page": pno + 1,
                    "caption": caption_snip,
                    "file": str(out_png.resolve()),
                    "width_px": pix.width,
                    "height_px": pix.height,
                    "aspect": round(pix.width / pix.height, 2) if pix.height else 0,
                })
                per_pdf += 1
            doc.close()
        except Exception as e:
            print(f"  [WARN] Skipped {pdf_path.name}: {e}")

    idx_path = out_dir / "extracted_index.json"
    idx_path.write_text(json.dumps(all_records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(all_records)} exemplar(s) -> {idx_path}")
    for r in all_records:
        print(f"  - [{r['archetype']}] {r['file']} | {r['caption'][:85]}")
    return 0


def cmd_index_all() -> int:
    total = 0
    for archetype in ARCHETYPES:
        adir = EXEMPLAR_ROOT / archetype
        adir.mkdir(parents=True, exist_ok=True)
        imgs = sorted(
            p for p in adir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        )
        records: List[Dict[str, Any]] = []
        for p in imgs:
            parts = p.stem.split("_")
            venue = parts[0].lower() if len(parts) >= 1 else "general"
            w, h = Image.open(p).size
            palette = extract_palette(p)
            md_sidecar = p.with_suffix(".md")
            notes = md_sidecar.read_text(encoding="utf-8")[:320].strip() if md_sidecar.exists() else ""

            records.append({
                "id": p.stem,
                "archetype": archetype,
                "layer": "curated",
                "venue": venue,
                "file": str(p.relative_to(EXEMPLAR_ROOT)),
                "width_px": w,
                "height_px": h,
                "aspect": round(w / h, 2) if h else 0,
                "palette": palette,
                "notes": notes,
            })

        idx_path = adir / f"{archetype}_index.json"
        if records:
            idx_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        elif idx_path.exists():
            idx_path.unlink()
        total += len(records)
        print(f"  [{archetype}] {len(records)} curated exemplar(s)")

    print(f"Indexed {total} curated exemplar(s) across 4 universal archetypes.")
    return 0


def cmd_search(
    query: str,
    figtype: Optional[str],
    venue: Optional[str],
    top_k: int,
) -> int:
    target_arch = resolve_archetype(figtype)
    search_archs = [target_arch] if target_arch else list(ARCHETYPES)

    pool: List[Dict[str, Any]] = []
    for a in search_archs:
        idx_file = EXEMPLAR_ROOT / a / f"{a}_index.json"
        if idx_file.exists():
            pool.extend(json.loads(idx_file.read_text(encoding="utf-8")))

    if EXTRACTED_ROOT.exists():
        for e_idx in sorted(EXTRACTED_ROOT.glob("**/extracted_index.json")):
            for r in json.loads(e_idx.read_text(encoding="utf-8")):
                if not target_arch or r.get("archetype") == target_arch:
                    pool.append(r)

    if not pool:
        print(f"No exemplars found for archetype(s) {search_archs}. Drop images in venue_examples/<archetype>/ and run `index`.")
        return 0

    q_tokens = set(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", (query or "").lower()))

    scored: List[Tuple[float, Dict[str, Any]]] = []
    for rec in pool:
        score = 0.0
        if rec.get("layer") == "curated":
            score += 4.0
        elif rec.get("layer") == "extracted":
            score += 2.5
        if target_arch and rec.get("archetype") == target_arch:
            score += 3.0
        if venue and venue.lower() in str(rec.get("venue", "")).lower():
            score += 1.0  # soft tie-breaker only, never excludes great cross-venue craft

        blob = " ".join(
            str(rec.get(k, "")) for k in ("id", "archetype", "venue", "category", "caption", "notes", "file")
        ).lower()
        for tok in q_tokens:
            if tok in blob:
                score += 1.5
        scored.append((score, rec))

    scored.sort(key=lambda x: x[0], reverse=True)
    print(f"Top {min(top_k, len(scored))} Retriever exemplars (archetype={target_arch or 'all'}; inspect via read_file):")
    for rank, (sc, rec) in enumerate(scored[:top_k], 1):
        abs_path = (EXEMPLAR_ROOT / rec["file"]).resolve() if not Path(rec["file"]).is_absolute() else Path(rec["file"])
        print(f"  {rank}. [{rec.get('archetype','?')}/{rec.get('venue','?')}] score={sc:.1f} -> {abs_path}")
        if rec.get("palette"):
            print(f"     palette: {', '.join(rec['palette'])} | aspect={rec.get('aspect')}")
        if rec.get("caption"):
            print(f"     intent: {rec['caption'][:140]}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Manage Archetype-First universal visual exemplar library.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("index", help="Index curated exemplars across all 4 archetype folders")

    p_search = sub.add_parser("search", help="Retrieve top-K matching exemplars by figure archetype & keywords")
    p_search.add_argument("--figtype", default=None, help="Archetype: architecture | roadmap | concept | data")
    p_search.add_argument("--query", default="", help="Keywords describing figure structure/domain")
    p_search.add_argument("--venue", default=None, help="Optional soft venue tie-breaker (e.g. nature, rse, tgrs)")
    p_search.add_argument("--top-k", type=int, default=3, help="Number of exemplars to return (default: 3)")

    p_ext = sub.add_parser("extract-pdf", help="Extract Fig. 1-4 visual exemplar pages from local reference PDFs")
    p_ext.add_argument("--ref-dir", required=True, help="Directory containing published reference PDFs")
    p_ext.add_argument("--venue", required=True, help="Venue slug (e.g. rse, tgrs, nature)")
    p_ext.add_argument("--out-dir", default=None, help="Optional explicit output directory")
    p_ext.add_argument("--max-per-pdf", type=int, default=2)
    p_ext.add_argument("--max-total", type=int, default=10)
    p_ext.add_argument("--dpi", type=int, default=160)

    args = ap.parse_args()
    if args.cmd == "index":
        return cmd_index_all()
    if args.cmd == "search":
        return cmd_search(args.query, args.figtype, args.venue, args.top_k)
    if args.cmd == "extract-pdf":
        return cmd_extract_pdf(args.ref_dir, args.venue, args.out_dir, args.max_per_pdf, args.max_total, args.dpi)
    return 0


if __name__ == "__main__":
    sys.exit(main())
