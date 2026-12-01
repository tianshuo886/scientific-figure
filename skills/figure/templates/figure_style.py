#!/usr/bin/env python3
"""Publication-Grade Matplotlib Style Template (/paper Module 4, Engine A).

Copy into your paper project as `scripts/figure_style.py` (or import directly) to enforce:
  - Unified muted, colorblind-safe venue palettes (nature_nmi, science_adv, ieee_rse, neurips_ml, okabe_ito)
  - Exact journal column widths in mm (89 single / 120 one-half / 152 A4 / 183 double)
  - Type 42 embedded TrueType vector fonts (never Type 3 bitmap fonts)
  - Clean open axes, subtle dashed grids behind data, crisp 600 DPI PNG + vector PDF (+ optional transparent SVG
    for embedding real data panels cleanly inside Engine C Hybrid figures).

Usage:
    from figure_style import apply_style, PALETTES, figsize_mm, add_panel_tag, save_publication_figure
    apply_style(venue="nature_nmi")
    fig, ax = plt.subplots(figsize=figsize_mm(89, 62))
    ...
    save_publication_figure(fig, "figures/fig4_ablation", transparent_svg=False)
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib as mpl
import matplotlib.pyplot as plt

# Standard journal column widths (mm)
COLUMN_WIDTH_MM: Dict[str, float] = {
    "single": 89.0,      # Nature / RSE / IEEE single column
    "one_half": 120.0,   # Nature 1.5 column
    "wide_136": 136.0,   # Nature intermediate
    "a4_text": 152.0,    # Standard A4 thesis / grant text width
    "double": 183.0,     # Nature / Science / RSE / IEEE full double column
}

# Muted, print-safe, colorblind-aware venue palettes (aligned 1:1 with figure_style_tokens.css)
PALETTES: Dict[str, Dict[str, object]] = {
    "nature_nmi": {
        "ink": "#1A202C",
        "muted": "#5F6C7B",
        "grid": "#E2E8F0",
        "accent": "#1D5B79",
        "alert": "#B84A27",
        "cycle": ["#1D5B79", "#B84A27", "#2A7B6F", "#6C5278", "#B8792A", "#5F6C7B"],
    },
    "science_adv": {
        "ink": "#18181B",
        "muted": "#63636B",
        "grid": "#E4E4E7",
        "accent": "#1E4E79",
        "alert": "#B94A2C",
        "cycle": ["#1E4E79", "#B94A2C", "#4A6B6E", "#6E5A73", "#9E6B24", "#63636B"],
    },
    "ieee_rse": {
        "ink": "#1B2430",
        "muted": "#5A6776",
        "grid": "#DDE4EC",
        "accent": "#00669E",
        "alert": "#C44E00",
        "cycle": ["#00669E", "#C44E00", "#008260", "#8F557C", "#B8860B", "#4C566A"],
    },
    "neurips_ml": {
        "ink": "#1E2430",
        "muted": "#5E6A7D",
        "grid": "#E5E9F0",
        "accent": "#36669C",
        "alert": "#C45335",
        "cycle": ["#36669C", "#C45335", "#3A7D74", "#7A5C94", "#C48228", "#5E6A7D"],
    },
    "okabe_ito": {
        "ink": "#1A202C",
        "muted": "#5F6C7B",
        "grid": "#E2E8F0",
        "accent": "#0072B2",
        "alert": "#D55E00",
        "cycle": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#4C566A"],
    },
}


def mm_to_in(mm: float) -> float:
    return mm / 25.4


def figsize_mm(width_mm: float, height_mm: float) -> Tuple[float, float]:
    """Convert exact journal physical dimensions (mm) to Matplotlib figsize (inches)."""
    return (mm_to_in(width_mm), mm_to_in(height_mm))


def apply_style(venue: str = "nature_nmi", cjk: bool = False, boxed: bool = False) -> Dict[str, object]:
    """Apply publication-grade Matplotlib rcParams and return the active venue palette dict."""
    if venue not in PALETTES:
        raise ValueError(f"Unknown venue '{venue}'. Choose from: {sorted(PALETTES)}")
    pal = PALETTES[venue]
    sans_list: List[str] = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
    if cjk:
        sans_list = ["PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC"] + sans_list

    mpl.rcParams.update({
        # Vector font embedding (CRITICAL: never Type 3)
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",  # Keep editable vector text when exporting SVG for Engine C
        "font.family": "sans-serif",
        "font.sans-serif": sans_list,
        "mathtext.fontset": "stixsans",
        "axes.unicode_minus": False,

        # Print-width typography (calibrated for 89-183 mm columns)
        "font.size": 7.5,
        "axes.titlesize": 8.0,
        "axes.titleweight": "bold",
        "axes.labelsize": 7.5,
        "xtick.labelsize": 6.8,
        "ytick.labelsize": 6.8,
        "legend.fontsize": 6.8,
        "figure.titlesize": 9.0,

        # Crisp strokes & open axes
        "axes.edgecolor": pal["ink"],
        "axes.linewidth": 0.7,
        "axes.spines.top": boxed,
        "axes.spines.right": boxed,
        "axes.labelcolor": pal["ink"],
        "text.color": pal["ink"],
        "xtick.color": pal["ink"],
        "ytick.color": pal["ink"],
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.width": 0.65,
        "ytick.major.width": 0.65,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,

        # Subtle dashed grid strictly behind data
        "axes.axisbelow": True,
        "axes.grid": True,
        "grid.color": pal["grid"],
        "grid.linestyle": "--",
        "grid.linewidth": 0.5,
        "grid.alpha": 0.85,

        # Color cycle & lines
        "axes.prop_cycle": mpl.cycler(color=pal["cycle"]),
        "lines.linewidth": 1.35,
        "lines.markersize": 4.2,

        # Clean frameless legends (prefer direct inline curve labels whenever possible)
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "legend.borderaxespad": 0.4,

        # Export hygiene
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "savefig.facecolor": "#FFFFFF",
        "savefig.dpi": 600,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
    })
    return pal


def add_panel_tag(
    ax: plt.Axes,
    tag: str,
    venue: str = "nature_nmi",
    x: float = -0.14,
    y: float = 1.06,
) -> None:
    """Place a consistent journal panel tag ('a' for Nature/Science, '(a)' for IEEE/RSE)."""
    label = f"({tag})" if venue == "ieee_rse" and not tag.startswith("(") else tag
    ax.text(
        x,
        y,
        label,
        transform=ax.transAxes,
        fontsize=9.0,
        fontweight="bold",
        va="bottom",
        ha="left",
        color=PALETTES.get(venue, PALETTES["nature_nmi"])["ink"],
    )


def save_publication_figure(
    fig: plt.Figure,
    out_stem: str,
    dpi: int = 600,
    transparent_svg: bool = False,
) -> Dict[str, Path]:
    """Export vector PDF + 600 DPI PNG (+ optional transparent SVG for Hybrid Engine C embedding)."""
    stem = Path(out_stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}

    pdf_path = stem.with_suffix(".pdf")
    png_path = stem.with_suffix(".png")
    fig.savefig(pdf_path, format="pdf", bbox_inches="tight", pad_inches=0.03)
    fig.savefig(png_path, format="png", dpi=dpi, bbox_inches="tight", pad_inches=0.03)
    paths["pdf"] = pdf_path
    paths["png"] = png_path

    if transparent_svg:
        svg_path = stem.with_suffix(".svg")
        fig.savefig(svg_path, format="svg", transparent=True, bbox_inches="tight", pad_inches=0.02)
        paths["svg"] = svg_path

    return paths
