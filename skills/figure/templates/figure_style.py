#!/usr/bin/env python3
"""Publication-Grade Matplotlib Style Template (/figure, Engine A).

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

# Muted, print-safe, colorblind-aware venue palettes (aligned 1:1 with figure_style_tokens.css).
# Each palette includes a calm `baseline` gray so reference baselines recede behind 2-4 chromatic roles.
PALETTES: Dict[str, Dict[str, object]] = {
    "nature_nmi": {
        "ink": "#1A202C",
        "muted": "#5F6C7B",
        "baseline": "#9AA5B1",
        "grid": "#E2E8F0",
        "accent": "#1D5B79",
        "alert": "#B84A27",
        "cycle": ["#1D5B79", "#B84A27", "#2A7B6F", "#6C5278", "#B8792A", "#9AA5B1"],
    },
    "science_adv": {
        "ink": "#18181B",
        "muted": "#63636B",
        "baseline": "#9CA3AF",
        "grid": "#E4E4E7",
        "accent": "#1E4E79",
        "alert": "#B94A2C",
        "cycle": ["#1E4E79", "#B94A2C", "#4A6B6E", "#6E5A73", "#9E6B24", "#9CA3AF"],
    },
    "ieee_rse": {
        "ink": "#1E293B",
        "muted": "#526071",
        "baseline": "#9BA5B1",
        "grid": "#E5EAEF",
        "accent": "#1F5A7A",
        "alert": "#C86446",
        "cycle": ["#1F5A7A", "#C86446", "#2B7A6D", "#8F7CA0", "#CE9C4A", "#9BA5B1"],
    },
    "neurips_ml": {
        "ink": "#1E2430",
        "muted": "#5E6A7D",
        "baseline": "#9BA5B4",
        "grid": "#E5E9F0",
        "accent": "#36669C",
        "alert": "#C45335",
        "cycle": ["#36669C", "#C45335", "#3A7D74", "#7A5C94", "#C48228", "#9BA5B4"],
    },
    "okabe_ito": {
        "ink": "#1A202C",
        "muted": "#5F6C7B",
        "baseline": "#9AA5B1",
        "grid": "#E2E8F0",
        "accent": "#0072B2",
        "alert": "#D55E00",
        "cycle": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#9AA5B1"],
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

        # Export hygiene: keep "standard" so exact figsize_mm(89/183, H) is preserved
        # (setting "tight" globally causes bbox_inches=None to silently shrink canvas width!)
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "savefig.facecolor": "#FFFFFF",
        "savefig.dpi": 600,
        "savefig.bbox": "standard",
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
    exact_canvas: bool = True,
) -> Dict[str, Path]:
    """Export vector PDF + 600 DPI PNG (+ optional transparent SVG for Hybrid Engine C embedding).

    When `exact_canvas=True` (default), saves with `bbox_inches=None` and `savefig.bbox='standard'`
    so the exported PDF/PNG strictly preserves `figsize_mm(W, H)` (pair with `constrained_layout=True`
    or explicit `fig.subplots_adjust(...)` to avoid clipped labels). Set `exact_canvas=False` to
    opt into tight-cropping; `transparent_svg=True` always tight-crops for clean Engine C embedding.
    """
    stem = Path(out_stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}

    pdf_path = stem.with_suffix(".pdf")
    png_path = stem.with_suffix(".png")
    bbox = None if exact_canvas else "tight"
    pad = 0.0 if exact_canvas else 0.03
    with mpl.rc_context({"savefig.bbox": "standard" if exact_canvas else "tight"}):
        fig.savefig(pdf_path, format="pdf", bbox_inches=bbox, pad_inches=pad)
        fig.savefig(png_path, format="png", dpi=dpi, bbox_inches=bbox, pad_inches=pad)
    paths["pdf"] = pdf_path
    paths["png"] = png_path

    if transparent_svg:
        svg_path = stem.with_suffix(".svg")
        fig.savefig(svg_path, format="svg", transparent=True, bbox_inches="tight", pad_inches=0.02)
        paths["svg"] = svg_path

    return paths


def preview_palettes(
    out_path: str,
    venues: Optional[List[str]] = None,
    custom_palettes: Optional[Dict[str, List[str]]] = None,
    dpi: int = 220,
) -> Path:
    """Render a side-by-side visual swatch (bars + curves) so authors pick palettes by eye, not hex codes."""
    import numpy as np

    apply_style(venue="nature_nmi")
    entries: List[Tuple[str, List[str]]] = []
    for v in (venues or ["ieee_rse", "nature_nmi", "science_adv", "neurips_ml", "okabe_ito"]):
        cols = list(PALETTES[v]["cycle"][:5]) + [str(PALETTES[v]["baseline"])]
        entries.append((v, cols))
    if custom_palettes:
        for name, cols in custom_palettes.items():
            entries.append((name, list(cols)))

    n_rows = len(entries)
    fig, axes = plt.subplots(
        n_rows,
        2,
        figsize=figsize_mm(170.0, 26.0 * n_rows + 8.0),
        constrained_layout=True,
    )
    if n_rows == 1:
        axes = np.array([axes])

    x_curve = np.linspace(0.0, 1.0, 50)
    role_labels = ["Protagonist", "Contrast", "Secondary", "Tertiary", "Warm", "Baseline"]
    bar_vals = [0.88, 0.72, 0.81, 0.65, 0.76, 0.54]

    for r, (name, cols) in enumerate(entries):
        ax_bar, ax_line = axes[r, 0], axes[r, 1]
        k = min(len(cols), len(role_labels))
        xs = np.arange(k)
        ax_bar.bar(xs, bar_vals[:k], width=0.66, color=cols[:k], edgecolor="none", zorder=3)
        ax_bar.set_xticks(xs)
        ax_bar.set_xticklabels(role_labels[:k], fontsize=6.0)
        ax_bar.set_ylim(0.0, 1.05)
        ax_bar.set_yticks([])
        ax_bar.set_ylabel(name, fontsize=7.0, fontweight="bold", rotation=0, ha="right", va="center", labelpad=8)
        ax_bar.grid(False)

        for idx in range(k):
            is_base = idx == k - 1
            y = 0.22 + 0.11 * (k - 1 - idx) + 0.16 * np.sin(np.pi * x_curve + 0.35 * idx)
            ax_line.plot(
                x_curve,
                y,
                color=cols[idx],
                lw=1.7 if idx == 0 else (1.05 if is_base else 1.25),
                ls="--" if is_base else "-",
                zorder=6 if idx == 0 else (2 if is_base else 4),
            )
        ax_line.set_xticks([])
        ax_line.set_yticks([])
        ax_line.set_ylim(0.0, 1.08)
        ax_line.grid(True, axis="y", linestyle="--", linewidth=0.4, alpha=0.6)

    axes[0, 0].set_title("Grouped Bars (No Heavy Black Edges)", fontsize=7.5, fontweight="bold")
    axes[0, 1].set_title("Multi-Curve Hierarchy (Baseline Receded)", fontsize=7.5, fontweight="bold")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="png", dpi=dpi, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out
