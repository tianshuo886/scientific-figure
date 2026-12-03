# Scientific Figure Craft (`scientific-figure`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)](skills/figure/scripts/)
[![Companion Plugin: academic-paper](https://img.shields.io/badge/Companion-academic--paper-6f42c1.svg)](https://github.com/tianshuo886/academic-paper)

Standalone **Agent Skill & Antigravity Plugin** (`/figure`) for publication-grade scientific figures, neural/system architecture diagrams, technical roadmaps, unified Matplotlib data plots, Hybrid A+B+C compositing with **offline KaTeX**, and deterministic DOM/SVG/PDF visual QA.

Works both **standalone** (for papers, theses, grant proposals, slide decks, and engineering architecture docs—without loading manuscript guardrails) and **seamlessly routed from [`academic-paper`](https://github.com/tianshuo886/academic-paper) (`/paper` Module 4)**.

---

## Core Design

1. **Fast vs. Flagship Execution Tiers**:
   - **Fast Mode**: Lightweight single-pass path for quick system/architecture diagrams, local figure edits, and standard data plots.
   - **Flagship Mode**: Full 5-stage `Retriever → Planner → Stylist → Visualizer (2 divergent candidates) → Blind Critic` pipeline for Paper Fig. 1 / hero plates.
2. **4-Route Engine Matrix** *(never draw box-and-arrow wiring charts in Matplotlib)*:
   - **Engine A (`Matplotlib`)**: Quantitative data plots bound 100% to source CSV/JSON, styled via `templates/figure_style.py` with transparent SVG export.
   - **Engine B (`image-generator`)**: Pure conceptual / physical hero illustrations, cleaned via `scripts/prep_spot_asset.py`.
   - **Engine C (`HTML+CSS/SVG + offline KaTeX`)**: Neural/system architectures, workflows, bilingual & equation-dense schematics rendered via `scripts/render_html_figure.py` to tightly cropped vector PDF + 600-DPI PNG.
   - **Hybrid A+B+C Compositor**: Vector Engine C layout embedding real Engine A SVG data panels and optional cleaned Engine B physical spot assets.
3. **Deterministic Visual & Geometry QA**:
   - Headless Chrome DOM/SVG checks catch text overlap, bounding-box overflow, font-size floor violations, and unrendered KaTeX before a human ever opens the PDF.
   - `audit_figure.py` verifies physical print width, DPI/PPI, embedded fonts, and edge clipping across all engines.

---

## Repository Structure

```text
scientific-figure/
├── plugin.json                              # Antigravity plugin manifest (v1.0.0)
├── skills/figure/
│   ├── SKILL.md                             # Unified /figure skill (Agent Skills compatible)
│   ├── assets/katex/                        # Bundled offline KaTeX JS/CSS/WOFF2 fonts (MIT)
│   ├── references/venue_examples/           # 4-archetype local visual Retriever pool (gitignored images)
│   ├── scripts/
│   │   ├── render_html_figure.py            # Offline KaTeX + Chrome PDF/600-DPI PNG + DOM/SVG QA
│   │   ├── audit_figure.py                  # Cross-engine PDF/PNG pre-submission QA
│   │   ├── manage_exemplars.py              # 4-archetype Retriever (`index`, `search`, `extract-pdf`)
│   │   └── prep_spot_asset.py               # Border-connected white-bg removal & tight crop
│   └── templates/
│       ├── figure_style_tokens.css          # 4 venue themes (nature_nmi, science_adv, ieee_rse, neurips_ml)
│       └── figure_style.py                  # Matching Matplotlib styling & transparent SVG export
└── tests/figures/                           # Regression tests (bilingual KaTeX arch & Hybrid A+B+C)
```

---

## Installation

### Option 1: Antigravity Plugin (Recommended)

```bash
git clone https://github.com/tianshuo886/scientific-figure.git
ln -s "$(pwd)/scientific-figure" ~/.gemini/config/plugins/scientific-figure
agy plugin validate ~/.gemini/config/plugins/scientific-figure
```

Invoke `/figure` directly, or pair it with [`academic-paper`](https://github.com/tianshuo886/academic-paper) so `/paper` automatically delegates figure tasks here.

### Option 2: Claude Code / Codex / Cursor / Any Agent Skills Client

`skills/figure/` follows the open **Agent Skills (`SKILL.md`)** layout:

```bash
git clone https://github.com/tianshuo886/scientific-figure.git
ln -s "$(pwd)/scientific-figure/skills/figure" ~/.agents/skills/figure
```

### Option 3: Standalone CLI Scripts

Install Python dependencies first:

```bash
pip install -r requirements.txt
```

Then run the rendering, auditing, or exemplar-management scripts directly:

```bash
# Render an HTML/SVG + offline KaTeX figure to tightly cropped vector PDF & 600-DPI PNG with strict DOM QA
python3 skills/figure/scripts/render_html_figure.py \
  --html tests/figures/test_01_bilingual_katex_arch.html \
  --out-stem tests/out/test_01_bilingual_katex_arch \
  --width-mm 183 --theme nature_nmi --dpi 600 --strict

# Audit rendered PDF/PNG figures for physical dimensions, DPI, fonts & clipping
python3 skills/figure/scripts/audit_figure.py --path figures/ --target-width-mm 183 --strict

# Build & query your own local 4-archetype visual exemplar library
python3 skills/figure/scripts/manage_exemplars.py index
python3 skills/figure/scripts/manage_exemplars.py search --figtype architecture --query "dual stream" --top-k 3
```

*(System prerequisites for Engine C rendering & PDF font checks: Google Chrome/Chromium/Edge for headless PDF export, and Poppler `pdffonts`.)*

---

## Third-Party Assets & License

- This repository is licensed under the **MIT License** — see [LICENSE](LICENSE).
- Bundled offline KaTeX assets in `skills/figure/assets/katex/` are licensed under the **MIT License** — see [skills/figure/assets/katex/LICENSE](skills/figure/assets/katex/LICENSE).
- Third-party figure screenshots in `skills/figure/references/venue_examples/` are intentionally gitignored so each user can curate their own local reference pool without redistributing copyrighted figures.
