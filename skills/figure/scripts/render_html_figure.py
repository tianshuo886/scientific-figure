#!/usr/bin/env python3
"""Engine C deterministic publication renderer & geometry QA gate for /figure (scientific-figure).

Renders a standalone HTML+CSS/SVG scientific figure via local headless Google Chrome into:
  1) Tightly cropped vector PDF (<out_stem>.pdf) calibrated to exact journal print width
  2) High-resolution raster PNG (<out_stem>.png, default 600 DPI)
  3) Deterministic pre-Critic QA report:
     - DOM/SVG text bounding-box overlap detection (FAIL)
     - Canvas overflow / clipping detection (FAIL)
     - Print-width real font-size audit in pt (FAIL < 5.5 pt Latin / < 6.5 pt CJK)
     - Embedded raster image effective PPI check (FAIL < 250 ppi, WARN < 300 ppi)
     - Word density smell test (words/cm^2) & Tailwind saturated-palette warning
     - pdffonts embedded-font check + pdftotext codename / raw-ASCII-math / unrendered-LaTeX scan

Usage:
  python3 render_html_figure.py --html fig.html --out-stem out/fig3 --width-mm 183 --theme nature_nmi --dpi 600
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
KATEX_DIR = SKILL_DIR / "assets" / "katex"
TOKENS_CSS = SKILL_DIR / "templates" / "figure_style_tokens.css"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from audit_figure import check_pdf_fonts, scan_text_leaks  # noqa: E402

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chrome") or "",
]

QA_JS_SNIPPET = r"""
<script>
(function() {
  function runFigureQA() {
    try {
      if (window.renderMathInElement) {
        window.renderMathInElement(document.body, {
          delimiters: [
            {left: "$$", right: "$$", display: true},
            {left: "\\[", right: "\\]", display: true},
            {left: "$", right: "$", display: false},
            {left: "\\(", right: "\\)", display: false}
          ],
          output: "html",
          throwOnError: false,
          strict: false
        });
      }
    } catch (e) {
      window.__katexError = String(e);
    }

    const root = document.querySelector('.fig-canvas') || document.body;
    const rootRect = root.getBoundingClientRect();
    const pxToPt = 72.0 / 96.0;
    const pxToMm = 25.4 / 96.0;

    const boxes = [];

    // 1) Atomic KaTeX boxes
    document.querySelectorAll('.katex').forEach(el => {
      if (el.closest('.katex-mathml')) return;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      const cs = getComputedStyle(el);
      const txt = (el.textContent || '').replace(/\s+/g, ' ').trim();
      boxes.push({
        kind: 'katex',
        text: txt.slice(0, 48),
        x: r.left - rootRect.left,
        y: r.top - rootRect.top,
        w: r.width,
        h: r.height,
        fontPt: parseFloat(cs.fontSize || '10') * pxToPt,
        isCjk: /[\u4e00-\u9fff]/.test(txt),
        rotated: false
      });
    });

    // 2) HTML leaf text nodes (skipping inside .katex, svg, script, style)
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const txt = (node.nodeValue || '').replace(/\s+/g, ' ').trim();
      if (!txt) continue;
      const parent = node.parentElement;
      if (!parent) continue;
      if (parent.closest('script, style, noscript, svg, .katex, .katex-mathml')) continue;
      const cs = getComputedStyle(parent);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') === 0) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const r = range.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;
      const isSub = parent.tagName === 'SUB' || parent.tagName === 'SUP' || parent.closest('sub, sup');
      const isPanel = parent.classList.contains('panel-tag') || parent.dataset.role === 'panel';
      const tf = cs.transform || '';
      const rotated = tf && tf !== 'none' && !tf.startsWith('matrix(1, 0, 0, 1');
      boxes.push({
        kind: isSub ? 'sub' : (isPanel ? 'panel' : 'html'),
        text: txt.slice(0, 48),
        x: r.left - rootRect.left,
        y: r.top - rootRect.top,
        w: r.width,
        h: r.height,
        fontPt: parseFloat(cs.fontSize || '10') * pxToPt,
        isCjk: /[\u4e00-\u9fff]/.test(txt),
        rotated: rotated
      });
    }

    // 3) SVG <text> elements (compute effective scaled pt via getScreenCTM)
    document.querySelectorAll('svg text').forEach(el => {
      const txt = (el.textContent || '').replace(/\s+/g, ' ').trim();
      if (!txt) return;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') === 0) return;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      let scaleY = 1.0;
      let rotated = false;
      try {
        const ctm = el.getScreenCTM();
        if (ctm) {
          scaleY = Math.hypot(ctm.c, ctm.d) || 1.0;
          if (Math.abs(ctm.b) > 0.05 || Math.abs(ctm.c) > 0.05) rotated = true;
        }
      } catch (e) {}
      const rawPx = parseFloat(cs.fontSize || el.getAttribute('font-size') || '10');
      const effPt = rawPx * scaleY * pxToPt;
      const isPanel = el.classList.contains('panel-tag') || el.dataset.role === 'panel';
      boxes.push({
        kind: isPanel ? 'panel' : 'svg',
        text: txt.slice(0, 48),
        x: r.left - rootRect.left,
        y: r.top - rootRect.top,
        w: r.width,
        h: r.height,
        fontPt: effPt,
        isCjk: /[\u4e00-\u9fff]/.test(txt),
        rotated: rotated
      });
    });

    // Pairwise text overlaps (ignore sub/sup with its own line sibling)
    const overlaps = [];
    for (let i = 0; i < boxes.length; i++) {
      const a = boxes[i];
      if (a.rotated || a.kind === 'sub') continue;
      for (let j = i + 1; j < boxes.length; j++) {
        const b = boxes[j];
        if (b.rotated || b.kind === 'sub') continue;
        const pad = 1.8;
        const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
        const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
        if (ox > pad && oy > pad) {
          const minW = Math.min(a.w, b.w);
          const minH = Math.min(a.h, b.h);
          if (ox / minW > 0.14 && oy / minH > 0.25) {
            overlaps.push({a: a.text, b: b.text, ox: +ox.toFixed(1), oy: +oy.toFixed(1)});
          }
        }
      }
    }

    // Overflow / off-canvas checks
    const overflows = [];
    const tol = 2.0;
    for (const b of boxes) {
      if (b.x < -tol || b.y < -tol || b.x + b.w > rootRect.width + tol) {
        overflows.push({text: b.text, x: +b.x.toFixed(1), x1: +(b.x + b.w).toFixed(1), canvasW: +rootRect.width.toFixed(1)});
      }
    }

    // Raster image PPI checks (skip vector SVGs which scale infinitely)
    const images = [];
    document.querySelectorAll('img').forEach(im => {
      const src = im.getAttribute('src') || '';
      if (/\.svg(\?|$)/i.test(src) || src.startsWith('data:image/svg')) return;
      const r = im.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      const nw = im.naturalWidth || 0, nh = im.naturalHeight || 0;
      const ppi = nw > 0 ? nw / (r.width / 96.0) : 0;
      images.push({src: src.slice(0, 60), nw, nh, wMm: +(r.width * pxToMm).toFixed(1), ppi: +ppi.toFixed(0)});
    });

    // Detect "Web Alert-Card Triple" anti-pattern: colored fill + chromatic border + chromatic text inside
    // (Does NOT flag clean pb_07-style boxes with whisper washes + neutral grey borders + black text!)
    function parseRgb(str) {
      const m = /rgba?\(\s*(\d+),\s*(\d+),\s*(\d+)(?:,\s*([0-9.]+))?\s*\)/.exec(str || '');
      if (!m) return null;
      const a = m[4] === undefined ? 1.0 : parseFloat(m[4]);
      if (a < 0.08) return null;
      return [parseInt(m[1], 10), parseInt(m[2], 10), parseInt(m[3], 10)];
    }
    function rgbSat(rgb) { return rgb ? (Math.max(...rgb) - Math.min(...rgb)) : 0; }
    const alertCards = [];
    document.querySelectorAll('div, section, article').forEach(el => {
      if (el.classList.contains('fig-canvas')) return;
      const r = el.getBoundingClientRect();
      if (r.width < 45 || r.height < 18) return; // ignore tiny compact tokens/badges
      const cs = getComputedStyle(el);
      const bg = parseRgb(cs.backgroundColor);
      const bd = parseRgb(cs.borderTopColor);
      const bw = parseFloat(cs.borderTopWidth || '0');
      if (!bg || !bd || bw < 0.8) return;
      if (rgbSat(bg) < 12 || rgbSat(bd) < 28) return;
      // Check if container itself or its first title/strong child also uses chromatic text
      const titleEl = el.querySelector('h1,h2,h3,h4,strong,.card-title,[class*="title"]') || el;
      const tc = parseRgb(getComputedStyle(titleEl).color);
      if (tc && rgbSat(tc) >= 28) {
        alertCards.push((titleEl.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 28));
      }
    });

    // Word / CJK count & density
    let wordCount = 0;
    for (const b of boxes) {
      if (b.kind === 'panel') continue;
      const en = (b.text.match(/[A-Za-z]{2,}|\d+(?:\.\d+)?/g) || []).length;
      const cjk = (b.text.match(/[\u4e00-\u9fff]/g) || []).length;
      wordCount += en + Math.round(cjk * 0.5);
    }

    const report = {
      canvas: {
        widthPx: +rootRect.width.toFixed(1),
        heightPx: +rootRect.height.toFixed(1),
        widthMm: +(rootRect.width * pxToMm).toFixed(2),
        heightMm: +(rootRect.height * pxToMm).toFixed(2)
      },
      textCount: boxes.length,
      wordCount: wordCount,
      wordsPerCm2: +((wordCount) / Math.max(1.0, (rootRect.width * pxToMm * rootRect.height * pxToMm) / 100.0)).toFixed(3),
      texts: boxes.map(b => ({kind: b.kind, text: b.text, fontPt: +b.fontPt.toFixed(2), isCjk: b.isCjk})),
      overlaps: overlaps.slice(0, 20),
      overflows: overflows.slice(0, 20),
      images: images,
      alertCards: alertCards.slice(0, 12),
      katexError: window.__katexError || null
    };

    let tag = document.getElementById('__fig_qa_report__');
    if (!tag) {
      tag = document.createElement('script');
      tag.id = '__fig_qa_report__';
      tag.type = 'application/json';
      document.body.appendChild(tag);
    }
    tag.textContent = JSON.stringify(report);
  }
  if (document.readyState === 'complete') {
    runFigureQA();
  } else {
    window.addEventListener('load', runFigureQA);
  }
})();
</script>
"""

BANNED_TAILWIND_HEX = {
    "#2563eb": "Tailwind blue-600",
    "#3b82f6": "Tailwind blue-500",
    "#10b981": "Tailwind emerald-500",
    "#059669": "Tailwind emerald-600",
    "#f59e0b": "Tailwind amber-500",
    "#ef4444": "Tailwind red-500",
    "#ec4899": "Tailwind pink-500",
    "#8b5cf6": "Tailwind violet-500",
    "#06b6d4": "Tailwind cyan-500",
}


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and os.path.exists(c):
            return c
    raise RuntimeError("Headless Chrome/Chromium/Edge not found. Install Chrome or pass --chrome.")


def instrument_html(
    html_text: str,
    html_dir: Path,
    width_mm: Optional[float],
    theme: Optional[str],
    katex_mode: str,
) -> str:
    """Inject <base>, optional theme tokens, width-mm @page lock, offline KaTeX, and QA probe."""
    out = html_text

    # Add data-venue attribute on <html> if theme requested
    if theme:
        if re.search(r"<html\b[^>]*data-venue=", out, flags=re.I):
            pass
        elif re.search(r"<html\b", out, flags=re.I):
            out = re.sub(r"<html\b", f'<html data-venue="{theme}"', out, count=1, flags=re.I)

    head_inject: List[str] = []
    if not re.search(r"<base\b", out, flags=re.I):
        head_inject.append(f'<base href="{html_dir.resolve().as_uri()}/">')

    # Inline venue Design Tokens CSS (avoids file:// cross-dir restrictions in headless Chrome)
    if theme and TOKENS_CSS.exists() and "figure_style_tokens.css" not in out:
        tokens_css_text = TOKENS_CSS.read_text(encoding="utf-8")
        head_inject.append(f"<style id='__venue_tokens__'>\n{tokens_css_text}\n</style>")

    # Inline offline KaTeX CSS (with absolute file:// woff2 font URLs) + JS synchronously
    needs_katex = False
    if katex_mode == "on":
        needs_katex = True
    elif katex_mode == "auto":
        if any(tok in out for tok in ("$", "\\(", "\\[", "katex")) and "katex.min.js" not in out:
            needs_katex = True

    if needs_katex and (KATEX_DIR / "katex.min.css").exists():
        fonts_uri = (KATEX_DIR / "fonts").resolve().as_uri()
        katex_css = (KATEX_DIR / "katex.min.css").read_text(encoding="utf-8")
        katex_css = katex_css.replace("url(fonts/", f"url({fonts_uri}/")
        katex_js = (KATEX_DIR / "katex.min.js").read_text(encoding="utf-8")
        autorender_js = (KATEX_DIR / "contrib" / "auto-render.min.js").read_text(encoding="utf-8")
        head_inject.append(f"<style id='__katex_css__'>\n{katex_css}\n</style>")
        head_inject.append(f"<script id='__katex_js__'>\n{katex_js}\n</script>")
        head_inject.append(f"<script id='__katex_autorender__'>\n{autorender_js}\n</script>")

    # Inject exact target print width & generous vertical page size for tight vector cropping
    if width_mm is not None:
        page_w = width_mm + 12.0  # 6mm safety bleed each side before tight crop
        width_css = f"""<style id="__fig_width_lock__">
@page {{
  size: {page_w:.2f}mm 420mm;
  margin: 6mm;
}}
html, body {{
  margin: 0 !important;
  padding: 0 !important;
  width: {width_mm:.2f}mm !important;
  max-width: {width_mm:.2f}mm !important;
  background: #FFFFFF;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
.fig-canvas {{
  width: {width_mm:.2f}mm !important;
  max-width: {width_mm:.2f}mm !important;
  box-sizing: border-box;
}}
</style>"""
        head_inject.append(width_css)

    inject_str = "\n".join(head_inject) + "\n"
    if re.search(r"</head>", out, flags=re.I):
        out = re.sub(r"</head>", lambda _: inject_str + "</head>", out, count=1, flags=re.I)
    elif re.search(r"<body\b", out, flags=re.I):
        out = re.sub(r"<body\b", lambda m: f"<head>{inject_str}</head>\n{m.group(0)}", out, count=1, flags=re.I)
    else:
        out = f"<!DOCTYPE html><html><head><meta charset='utf-8'>{inject_str}</head><body>{out}</body></html>"

    # Inject QA script before </body>
    if re.search(r"</body>", out, flags=re.I):
        out = re.sub(r"</body>", lambda _: QA_JS_SNIPPET + "\n</body>", out, count=1, flags=re.I)
    else:
        out = out + "\n" + QA_JS_SNIPPET

    return out


def run_dom_qa(chrome: str, staged_html: Path, virtual_budget_ms: int = 2500) -> Optional[Dict[str, Any]]:
    """Run headless Chrome --dump-dom and extract __fig_qa_report__ JSON."""
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--allow-file-access-from-files",
        f"--virtual-time-budget={virtual_budget_ms}",
        "--dump-dom",
        staged_html.as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return None
    m = re.search(
        r'<script[^>]*id="__fig_qa_report__"[^>]*>(.*?)</script>',
        proc.stdout,
        flags=re.S | re.I,
    )
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def crop_pdf_and_render_png(
    raw_pdf: Path,
    out_pdf: Path,
    out_png: Path,
    dpi: int = 600,
    pad_pt: float = 4.0,
    lock_width_mm: Optional[float] = None,
) -> Tuple[float, float, int, int, float]:
    """Find tight non-white ink bounding box on page 1, crop vector PDF cleanly, and rasterize at high DPI."""
    doc = fitz.open(raw_pdf)
    page = doc[0]
    probe_dpi = 150
    pix = page.get_pixmap(dpi=probe_dpi, alpha=False)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    non_white = np.any(arr < 250, axis=2)
    ys, xs = np.where(non_white)
    if len(xs) == 0:
        raise RuntimeError("Rendered HTML produced a completely blank white page.")

    scale = 72.0 / probe_dpi
    x0 = max(0.0, xs.min() * scale - pad_pt)
    y0 = max(0.0, ys.min() * scale - pad_pt)
    x1 = min(page.rect.width, (xs.max() + 1) * scale + pad_pt)
    y1 = min(page.rect.height, (ys.max() + 1) * scale + pad_pt)

    # Compute ink coverage inside cropped bbox
    sub = non_white[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    ink_ratio = float(sub.mean())

    if lock_width_mm is not None:
        target_w_pt = lock_width_mm * 72.0 / 25.4
        ink_w = x1 - x0
        if ink_w < target_w_pt and target_w_pt <= page.rect.width:
            cx = 0.5 * (x0 + x1)
            nx0 = max(0.0, cx - 0.5 * target_w_pt)
            nx1 = nx0 + target_w_pt
            if nx1 > page.rect.width:
                nx1 = page.rect.width
                nx0 = max(0.0, nx1 - target_w_pt)
            x0, x1 = nx0, nx1

    crop_rect = fitz.Rect(x0, y0, x1, y1)
    page.set_cropbox(crop_rect)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_pdf, garbage=4, deflate=True)

    final_pix = page.get_pixmap(dpi=dpi, alpha=False)
    final_pix.save(str(out_png))
    w_mm = crop_rect.width * 25.4 / 72.0
    h_mm = crop_rect.height * 25.4 / 72.0
    doc.close()
    return w_mm, h_mm, final_pix.width, final_pix.height, ink_ratio


def audit_pdf_text_and_fonts(out_pdf: Path, extra_forbidden: List[str]) -> Dict[str, Any]:
    """Run pdffonts and text-layer deterministic checks via shared audit_figure helpers."""
    fails, warns, infos = check_pdf_fonts(out_pdf)

    pdftotext = shutil.which("pdftotext")
    extracted = ""
    if pdftotext:
        try:
            extracted = subprocess.check_output([pdftotext, str(out_pdf), "-"], stderr=subprocess.STDOUT, text=True)
        except Exception as e:
            warns.append(f"pdftotext failed: {e}")
    else:
        doc = fitz.open(out_pdf)
        extracted = "\n".join(p.get_text("text") for p in doc)
        doc.close()

    t_fails, t_warns = scan_text_leaks(extracted, extra_forbidden)
    fails.extend(t_fails)
    warns.extend(t_warns)

    return {"fails": fails, "warns": warns, "infos": infos}


def evaluate_qa(
    html_src: str,
    dom_qa: Optional[Dict[str, Any]],
    pdf_qa: Dict[str, Any],
    w_mm: float,
    h_mm: float,
    width_mm: Optional[float],
    ink_ratio: float,
    min_pt_latin: float = 5.5,
    min_pt_cjk: float = 6.5,
) -> Dict[str, Any]:
    fails = list(pdf_qa["fails"])
    warns = list(pdf_qa["warns"])
    infos = list(pdf_qa["infos"])

    infos.append(f"Physical size: {w_mm:.1f} x {h_mm:.1f} mm | Ink coverage: {ink_ratio * 100:.1f}%")
    if width_mm is not None and abs(w_mm - width_mm) > max(4.0, width_mm * 0.05):
        warns.append(f"Cropped width {w_mm:.1f} mm deviates from target --width-mm {width_mm:.1f} mm")
    if h_mm > 247.0:
        warns.append(f"Height {h_mm:.1f} mm exceeds standard journal page depth (247 mm)")

    # Scan HTML source for raw Tailwind bright defaults
    lower_src = html_src.lower()
    tw_hits = [f"{hx} ({label})" for hx, label in BANNED_TAILWIND_HEX.items() if hx in lower_src]
    if tw_hits:
        warns.append(
            "Default Tailwind web-UI saturated hex detected (prefer muted venue tokens in figure_style_tokens.css): "
            + ", ".join(tw_hits[:5])
        )

    if dom_qa:
        if dom_qa.get("katexError"):
            fails.append(f"KaTeX render error: {dom_qa['katexError']}")
        ov = dom_qa.get("overlaps", [])
        if ov:
            sample = "; ".join(f"{o['a']!r} x {o['b']!r}" for o in ov[:5])
            fails.append(f"Overlapping text boxes ({len(ov)}): {sample}")
        of = dom_qa.get("overflows", [])
        if of:
            sample = ", ".join(f"{o['text']!r} (x1={o['x1']}>{o['canvasW']})" for o in of[:5])
            fails.append(f"Text clipped/overflowing canvas ({len(of)}): {sample}")

        texts = dom_qa.get("texts", [])
        too_small = []
        label_pts = []
        for t in texts:
            if t["kind"] in ("sub", "panel"):
                continue
            pt = float(t["fontPt"])
            label_pts.append(pt)
            thresh = min_pt_cjk if t.get("isCjk") else min_pt_latin
            if pt < thresh - 0.05:
                too_small.append(f"{t['text'][:20]!r} ({pt:.1f}pt)")
        if too_small:
            fails.append(f"Text below print legibility floor: {', '.join(too_small[:6])}")

        if label_pts:
            label_pts.sort()
            med_pt = label_pts[len(label_pts) // 2]
            w_pt = w_mm * 72.0 / 25.4
            rel = med_pt / max(1.0, w_pt)
            infos.append(
                f"Text stats: {dom_qa.get('textCount', 0)} spans, ~{dom_qa.get('wordCount', 0)} words, "
                f"{dom_qa.get('wordsPerCm2', 0):.2f} words/cm^2, median {med_pt:.1f} pt ({rel*100:.2f}% of width)"
            )
            if rel < 0.0145:
                warns.append(
                    f"Median label {med_pt:.1f} pt is small relative to {w_mm:.0f} mm width ({rel*100:.2f}%; "
                    "published Fig. 1s average ~1.7-2.2%). Consider enlarging labels or narrowing column width."
                )

        dens = float(dom_qa.get("wordsPerCm2", 0.0))
        if dens > 0.65:
            warns.append(
                f"High text density ({dens:.2f} words/cm^2; published schematic calibration 0.20-0.45). "
                "Check if caption prose leaked onto the figure."
            )

        for im in dom_qa.get("images", []):
            ppi = im.get("ppi", 0)
            if ppi > 0:
                if ppi < 250:
                    fails.append(f"Embedded raster {im['src']} is only {ppi} ppi at placed width {im['wMm']} mm (need >=300)")
                elif ppi < 300:
                    warns.append(f"Embedded raster {im['src']} is {ppi} ppi at placed width {im['wMm']} mm (target >=300)")

        ac = dom_qa.get("alertCards", [])
        if len(ac) >= 2:
            warns.append(
                f"Web alert-card triple (colored fill + colored border + colored title) on {len(ac)} box(es): "
                f"{', '.join(repr(x) for x in ac[:4])}. Prefer uniform neutral grey hairlines + charcoal titles (--ink)."
            )
    else:
        warns.append("DOM geometry probe did not return report (check JS syntax in HTML)")

    return {"fails": fails, "warns": warns, "infos": infos, "dom_qa": dom_qa}


def main() -> int:
    ap = argparse.ArgumentParser(description="Render HTML+CSS/SVG scientific figure to vector PDF + 600 DPI PNG with QA.")
    ap.add_argument("--html", required=True, help="Path to standalone HTML+CSS/SVG figure file")
    ap.add_argument("--out-stem", required=True, help="Output file stem (writes .pdf and .png)")
    ap.add_argument("--width-mm", type=float, default=None, help="Target print column width in mm (e.g. 89, 120, 152, 183)")
    ap.add_argument("--lock-width", action="store_true", help="Pad crop horizontally to exact --width-mm if ink is narrower")
    ap.add_argument(
        "--theme",
        choices=["nature_nmi", "science_adv", "ieee_rse", "neurips_ml"],
        default=None,
        help="Auto-inject venue Design Tokens CSS and set data-venue theme",
    )
    ap.add_argument("--katex", choices=["auto", "on", "off"], default="auto", help="Offline KaTeX math injection (default: auto)")
    ap.add_argument("--dpi", type=int, default=600, help="Raster PNG DPI (default: 600)")
    ap.add_argument("--pad-pt", type=float, default=4.0, help="Tight white margin in points (default: 4)")
    ap.add_argument("--forbidden", default="", help="Comma-separated extra forbidden strings/codenames for PDF text scan")
    ap.add_argument("--virtual-budget-ms", type=int, default=2500, help="Chrome virtual time budget in ms (default: 2500)")
    ap.add_argument("--json-report", default=None, help="Optional path to save full JSON QA report")
    ap.add_argument("--strict", action="store_true", help="Exit with code 2 if any FAIL check triggers")
    ap.add_argument("--chrome", default=None, help="Optional explicit Chrome binary path")
    args = ap.parse_args()

    chrome = args.chrome or find_chrome()
    html_path = Path(args.html).resolve()
    html_src = html_path.read_text(encoding="utf-8")
    out_pdf = Path(f"{args.out_stem}.pdf").resolve()
    out_png = Path(f"{args.out_stem}.png").resolve()
    extra_forbidden = [s.strip() for s in args.forbidden.split(",") if s.strip()]

    staged_src = instrument_html(html_src, html_path.parent, args.width_mm, args.theme, args.katex)

    with tempfile.TemporaryDirectory() as td:
        staged_html = Path(td) / "staged_figure.html"
        staged_html.write_text(staged_src, encoding="utf-8")
        raw_pdf = Path(td) / "raw.pdf"

        dom_qa = run_dom_qa(chrome, staged_html, virtual_budget_ms=args.virtual_budget_ms)

        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            f"--virtual-time-budget={args.virtual_budget_ms}",
            f"--print-to-pdf={raw_pdf}",
            staged_html.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        w_mm, h_mm, px_w, px_h, ink_ratio = crop_pdf_and_render_png(
            raw_pdf,
            out_pdf,
            out_png,
            dpi=args.dpi,
            pad_pt=args.pad_pt,
            lock_width_mm=args.width_mm if args.lock_width else None,
        )

    pdf_qa = audit_pdf_text_and_fonts(out_pdf, extra_forbidden)
    summary = evaluate_qa(html_src, dom_qa, pdf_qa, w_mm, h_mm, args.width_mm, ink_ratio)

    print(f"Vector PDF: {out_pdf} ({w_mm:.1f} x {h_mm:.1f} mm)")
    print(f"Raster PNG: {out_png} ({px_w} x {px_h} px @ {args.dpi} DPI)")
    print("=== Engine C Deterministic QA ===")
    for msg in summary["infos"]:
        print(f"  [INFO] {msg}")
    for msg in summary["warns"]:
        print(f"  [WARN] {msg}")
    for msg in summary["fails"]:
        print(f"  [FAIL] {msg}")
    status = "FAIL" if summary["fails"] else ("PASS_WITH_WARNINGS" if summary["warns"] else "PASS")
    print(f"QA GATE: {status} ({len(summary['fails'])} fail, {len(summary['warns'])} warn)")

    if args.json_report:
        rp = Path(args.json_report).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps({"status": status, **summary}, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.strict and summary["fails"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
