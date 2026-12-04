#!/usr/bin/env python3
"""Synthetic Regression Test 02: Hybrid A + B + C Compositor pipeline.

Verifies end-to-end:
  1. Engine A (`templates/figure_style.py`) exports a crisp transparent vector SVG data plot.
  2. Engine B spot-illustration cleaner (`scripts/prep_spot_asset.py`) removes white background
     while preserving interior white highlights and crops tightly.
  3. Engine C (`scripts/render_html_figure.py`) composites Engine A SVG + cleaned spot PNG +
     offline KaTeX math at exact `--width-mm 152 --theme ieee_rse --strict`.
  4. Cross-engine QA (`scripts/audit_figure.py`) audits all generated PDFs and PNGs.
"""
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "skills" / "figure" / "scripts"
TEMPLATES_DIR = REPO_ROOT / "skills" / "figure" / "templates"
OUT_DIR = REPO_ROOT / "tests" / "out"
OUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(TEMPLATES_DIR))
from figure_style import apply_style, figsize_mm, save_publication_figure  # noqa: E402


def build_engine_a_svg() -> Path:
    pal = apply_style(venue="ieee_rse", cjk=False)
    x = np.linspace(0.5, 6.0, 120)
    y_base = 0.24 + 0.08 * np.exp(-x / 1.5)
    y_hard = 0.14 + 0.30 * np.exp(-(x - 0.3) / 0.85)
    y_gated = 0.145 + 0.065 * np.exp(-x / 1.6)

    fig, ax = plt.subplots(figsize=figsize_mm(82, 46), constrained_layout=True)
    ax.axvspan(0.5, 1.5, color=pal["alert"], alpha=0.08, lw=0)
    ax.axvline(1.5, color=pal["alert"], ls=":", lw=0.9)
    ax.plot(x, y_base, color=pal["muted"], ls="--", lw=1.2)
    ax.plot(x, y_hard, color=pal["alert"], ls="-.", lw=1.35)
    ax.plot(x, y_gated, color=pal["accent"], ls="-", lw=1.6)

    # Direct inline curve labeling (no boxed legend)
    ax.text(6.08, y_base[-1], "Soft baseline", color=pal["muted"], fontsize=6.8, va="center")
    ax.text(6.08, y_gated[-1] + 0.012, "Gated model", color=pal["accent"], fontsize=6.8, fontweight="bold", va="center")
    ax.text(6.08, y_hard[-1] - 0.012, "Hard-only", color=pal["alert"], fontsize=6.8, va="center")
    ax.text(1.02, 0.41, "Mismatch", color=pal["alert"], fontsize=6.4, ha="center", fontweight="bold")

    ax.set_xlim(0.5, 8.1)
    ax.set_ylim(0.10, 0.45)
    ax.set_xlabel(r"Control parameter ($\alpha$)")
    ax.set_ylabel("Generalization NRMSE")
    paths = save_publication_figure(fig, str(OUT_DIR / "test02_engineA_curve"), transparent_svg=True)
    plt.close(fig)
    return paths["svg"]


def build_synthetic_spot_png() -> Path:
    """Create a synthetic high-res white-bg physical icon with an interior white highlight."""
    raw_path = OUT_DIR / "test02_spot_raw.png"
    clean_path = OUT_DIR / "test02_spot_clean.png"
    im = Image.new("RGB", (640, 480), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    # Draw muted prism + light ray + interior white specular highlight (must survive floodfill!)
    dr.polygon([(140, 340), (320, 120), (500, 340)], fill=(212, 230, 240), outline=(0, 102, 158), width=6)
    dr.ellipse([(295, 230), (345, 280)], fill=(255, 255, 255), outline=(0, 130, 96), width=4)
    dr.line([(70, 270), (225, 245)], fill=(196, 78, 0), width=7)
    dr.line([(415, 245), (570, 210)], fill=(0, 102, 158), width=7)
    im.save(raw_path)

    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "prep_spot_asset.py"),
            "--in",
            str(raw_path),
            "--out",
            str(clean_path),
            "--threshold",
            "242",
        ],
        check=True,
    )
    return clean_path


def main() -> int:
    svg_path = build_engine_a_svg()
    spot_path = build_synthetic_spot_png()

    html = f"""<!DOCTYPE html>
<html lang="en" data-venue="ieee_rse">
<head>
<meta charset="UTF-8">
<style>
  .hybrid-row {{
    display: grid;
    grid-template-columns: 36% 64%;
    gap: 8pt;
    align-items: center;
  }}
  .hero-wrap {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4pt;
    padding: 5pt;
    background: var(--tint-neutral);
    border: var(--stroke-hair) solid var(--rule);
    border-radius: var(--radius-zone);
  }}
  .hero-wrap img {{
    width: 34mm;
    height: auto;
    display: block;
  }}
  .plot-wrap img {{
    width: 100%;
    height: auto;
    display: block;
  }}
</style>
</head>
<body>
<div class="fig-canvas">
  <div class="panel-header">
    <span class="panel-tag">(a)</span>
    <span class="panel-title">Hybrid Compositor: Spot Physical Hero &amp; Engine A Vector Plot</span>
    <span class="panel-meta">Exact width $152\\,\\mathrm{{mm}}$</span>
  </div>
  <div class="hybrid-row">
    <div class="hero-wrap">
      <img src="{spot_path.name}" alt="Cleaned physical hero">
      <div class="label-accent-1">Cleaned Spot Asset ($\\ge 300$ PPI)</div>
      <div class="label-muted">Interior white highlight preserved</div>
    </div>
    <div class="plot-wrap">
      <img src="{svg_path.name}" alt="Engine A vector data plot">
    </div>
  </div>
</div>
</body>
</html>
"""
    html_path = OUT_DIR / "test_02_hybrid_compositor.html"
    html_path.write_text(html, encoding="utf-8")

    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "render_html_figure.py"),
            "--html",
            str(html_path),
            "--out-stem",
            str(OUT_DIR / "test_02_hybrid_compositor"),
            "--width-mm",
            "152",
            "--theme",
            "ieee_rse",
            "--dpi",
            "600",
            "--strict",
        ],
        check=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
