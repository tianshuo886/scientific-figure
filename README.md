# Scientific Figure Craft (`scientific-figure`)

Standalone Antigravity plugin for publication-grade scientific figures, neural/system architecture diagrams, technical roadmaps, unified Matplotlib data plots, and deterministic visual/geometry QA.

Works both **standalone** (`/figure`, usable for engineering architecture diagrams, proposals, slides, tech docs, and papers without loading paper-writing guardrails) and **seamlessly routed from `academic-paper` (`/paper`)**.

## Components

- **Skill (`skills/figure/SKILL.md`, `/figure`)**:
  - **Fast vs. Flagship Mode**: Lightweight single-pass path for quick architecture diagrams, edits, and data plots; full 5-stage `Retriever → Planner → Stylist → Visualizer → Blind Critic` pipeline for flagship Fig. 1 / main architecture plates.
  - **4-Route Engine Matrix**: Engine A (Matplotlib), Engine B (`image-generator`), Engine C (HTML+CSS/SVG + offline KaTeX), and Hybrid A+B+C Compositor.
- **Deterministic Scripts (`skills/figure/scripts/`)**:
  - `render_html_figure.py` — Offline KaTeX + headless Chrome PDF/600-DPI PNG renderer + DOM/SVG overlap/overflow/pt-floor QA gate.
  - `audit_figure.py` — Cross-engine PDF/PNG pre-submission QA (physical size, DPI/PPI, embedded fonts, text leaks, edge clipping).
  - `manage_exemplars.py` — Universal 4-archetype visual Retriever (`index`, `search`, `extract-pdf`).
  - `prep_spot_asset.py` — Border-connected white-background removal & tight crop for Hybrid Engine B spot illustrations.
- **Design Tokens & Templates (`skills/figure/templates/`)**:
  - `figure_style_tokens.css` — 4 venue themes (`nature_nmi`, `science_adv`, `ieee_rse`, `neurips_ml`) with monochrome-scaffold grammar.
  - `figure_style.py` — Matching Matplotlib styling & transparent SVG export.
- **Offline Assets (`skills/figure/assets/katex/`)**: Local KaTeX JS/CSS/WOFF2 fonts for zero-network equation rendering.
