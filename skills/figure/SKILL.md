---
name: figure
description: >-
  Publication-grade scientific and technical figure design: system/neural
  architecture diagrams, technical roadmaps, conceptual/mechanism schematics,
  unified Matplotlib data plots, Hybrid A+B+C compositing with offline KaTeX,
  4-archetype visual Retriever, and deterministic DOM/SVG/PDF visual QA.
  Activate whenever the user wants to design, draw, revise, beautify, unify, or
  audit a scientific figure, architecture diagram, workflow/pipeline diagram,
  graphical abstract, or multi-panel plot — whether for a paper (including via
  /paper), thesis, grant proposal, slide deck, or technical documentation (or
  explicitly invokes /figure).
---

# Scientific Figure Craft (`/figure`)

Use this playbook to design or audit publication-grade conceptual/architecture diagrams, technical workflows, quantitative data figures, and multi-panel hybrid plates.

*(Where `<skill_dir>` is the directory containing this `SKILL.md`.)*

---

## 0. Pick Execution Tier First (`Fast` vs. `Flagship`)

Match process weight to the stakes of the figure — never burn 2 candidates + Blind Critic tokens on a minor tweak or simple diagram:

| Tier | When to Use | Required Steps |
| :--- | :--- | :--- |
| **Fast Mode** *(default for edits, simple diagrams, drafts, non-paper tech/system architecture, routine data plots)* | Local revision of an existing figure, straightforward 3–6 module workflow/system architecture, working draft, or standard Engine A plot | Route selection → brief mental/3-line Spec check → render 1 candidate → `render_html_figure.py --strict` (or `audit_figure.py`) → `read_file` visual check on final PNG. Skip Retriever image reads, dual candidates, and Blind Critic unless requested. |
| **Flagship Mode** *(default for Paper Fig. 1 / Main Architecture / Hero Plates / Submission-Ready polish)* | New headline architecture or mechanism plate for top journal/conference/grant, Hybrid A+B+C multi-panel plate, or user explicitly asks for high-craft / critique | Full 5-stage pipeline (`Retriever → Planner → Stylist → Visualizer [2 divergent candidates] → Blind Critic [≤2 passes]`) + `audit_figure.py --strict`. |

---

## 1. Strict Four-Route Engine Matrix (3 Engines + Hybrid Compositor)

Never force one tool to do every job, and never treat visual illustration (Engine B) and precision vector typesetting (Engine C) as mutually exclusive when a figure needs both.

| Figure Archetype | Required Route | Output Spec & Tooling | Hard Rule |
| :--- | :--- | :--- | :--- |
| **A. Quantitative Data Plots** (scatters, ablations, heatmaps, error bars, measured spectra, phase curves) | **Pure Engine A** (`Matplotlib` / `Seaborn` / `ggplot2`) | Vector PDF (Type 42) + 600 DPI PNG (+ optional transparent SVG) via [figure_style.py](./templates/figure_style.py) | 100% bound to source CSV/JSON; exact width (`89 / 120 / 152 / 183 mm`); strict data-label parity. |
| **B. Pure Conceptual / Graphical Abstract** (visual storytelling, zero dense math/CJK, zero quantitative axes) | **Pure Engine B** (`image-generator` + Critic loop) | High-res PNG ($\ge 300$ PPI at placed width) | Never ask an image model to spell multi-subscript equations, CJK technical labels, or quantitative curves. |
| **C. Neural / System Architectures, Workflows, Formula-Dense & Bilingual Diagrams** (multi-stream nets, system stacks, exact equations, tensor flows, CN/EN schematics) | **Pure Engine C** (HTML+CSS/SVG + **offline KaTeX** + [figure_style_tokens.css](./templates/figure_style_tokens.css), or TikZ / `.drawio`) | Tightly cropped vector PDF + 600 DPI PNG via `scripts/render_html_figure.py` | **Strictly replaces hand-placed Matplotlib `Rectangle()`/`Polygon()` wiring charts.** All math uses offline KaTeX (`$...$`), never manual `<sub>`/`<sup>` hacks. |
| **D. Multi-Panel Mechanism + Architecture + Real Data Plates** (*Nature / Science / NMI / RSE* Fig. 1–3) | **Hybrid A + B + C Compositor** | Engine C vector layout (`render_html_figure.py`) embedding:<br>• Real Engine A data panels (`transparent_svg=True`)<br>• Optional text-free Engine B physical hero asset cleaned via `scripts/prep_spot_asset.py` | Default to crisp flat vector geometry; invoke Engine B **only** when a complex physical hero (e.g., canopy cutaway, optical bench, tissue cross-section) would look like crude programmer blocks in SVG. |

### Core Visual Design Philosophy (Apply on v1)
Treat every figure as a visual argument designed right on the first draft—never something to patch later:
1. **One Cohesive Claim Per Figure; Width Follows Density**: Match column width (`89 mm` single-column vs. `183 mm` double-column) to information density for natural page rhythm rather than forcing every figure into a giant multi-topic `2×2` plate.
2. **Separate Roles Across Text, Tables, Methods, and Results**: Figures reveal structure, trends, contrasts, and mechanisms; Tables hold dense exact decimals. Keep parameter tables, hyperparameters, experimental results, and independent controls cleanly separated from Methods overview diagrams.
3. **Let Data Structure Drive Encoding (Resist Chart-Type Habit)**: Choose the highest-signal, lowest-ink encoding for the specific relationship (gap, slope, crossover, distribution, regime, spatial pattern) instead of defaulting repeatedly to grouped bars or cluttered multi-symbol lines across an entire paper.
4. **Show Mechanisms with Real Data & Visual Primitives**: Replace text-card boxes and decorative ornaments with real measured/model curves (P29) and compact visual primitives; never hand-wire diagrams in Matplotlib, and never silently copy another project's style.
5. **Chromatic Restraint & Semantic Uniqueness**: Let 2–4 muted, colorblind-safe hues carry the protagonists while generic baselines recede into calm neutral grays (`pal["baseline"]` / `--baseline`); ban saturated SaaS/Tailwind web-UI styling; assign every hue one unambiguous meaning within a figure (zero cross-panel color collisions); preview global palettes visually (`preview_palettes()`) rather than choosing from hex strings.
6. **Visual Honesty & Balanced Geometry**: Never let a single extreme outlier crush the informative coordinate space or tempt you into tiny unreadable insets; never force a misleading trend curve or distorted aspect ratio onto the data; keep plotted visuals and captions 1:1 synchronized.

---

## 2. Five-Stage Flagship Pipeline (`Retriever → Planner → Stylist → Visualizer → Blind Critic`)

*(In **Fast Mode**, skip Stages 1 & 5 and generate 1 clean candidate directly through the Stage 3 token contract + Stage 4 deterministic gate.)*

### Stage 1 — Retriever (Universal 4-Archetype Visual Library)
Never design flagship figures blind from memory. High-craft visual structure transcends venue names; venue formatting (`--theme`, `--width-mm`) is controlled independently via Design Tokens. Retrieve and visually inspect **2–3 structurally matching exemplars via `read_file`** from `references/venue_examples/`:
- `architecture/` — neural, algorithmic, system, and physics-informed architectures
- `roadmap_workflow/` — technical roadmaps, multi-stage pipelines, controlled paradigm comparisons
- `concept_panorama/` — physical mechanism overviews and radial/survey panoramas
- `data_multipanel/` — multi-panel quantitative plots, distributions, spatiotemporal plates
- **Commands**:
  ```bash
  # Index newly dropped personal favorites:
  python3 <skill_dir>/scripts/manage_exemplars.py index
  # Retrieve top 2-3 exemplars by archetype & query, then inspect via read_file:
  python3 <skill_dir>/scripts/manage_exemplars.py search --figtype architecture --query "<keywords>" --top-k 3
  # Optional project-specific PDF extraction (--ref-dir):
  python3 <skill_dir>/scripts/manage_exemplars.py extract-pdf --ref-dir <journal_pdfs_dir> --venue <slug>
  ```

### Stage 2 — Planner (Spec Card, Information Budget & 1:1 Fidelity)
Before writing code or prompts, lock a concise **Spec Card**:
- **Takeaway (1 sentence)** + **Target Print Width** (`89 / 120 / 152 / 183 mm`, chosen to fit the figure's true information density) + **Hero Route** (`flat vector` vs. `Hybrid Engine B spot asset`).
- **1:1 Instance Parity (P28)**: Read the actual code/math spec to lock exact module counts, tensor shapes, arrow termination ports, shared vs. isolated paths, and exact notation parity with the manuscript. Draw *this exact system/paper*, not a generic textbook cartoon.
- **Empirical Text-Density & Heading Rules**:
  - **Noun-phrase panel titles only (P31)** (e.g., `"Dual-stream physics front-end"`), never slide-deck sentences or questions;
  - Keep prose sparse (**calibration: `0.20–0.45 words/cm²`**, warn above `0.65`) — explanations and hyperparameters belong in the caption or main text;
  - Prefer **direct inline labels** over boxed legends; limit conceptual plates to $\le 3$ cohesive panels.

### Stage 3 — Stylist (Editorial Hierarchy & Palette Restraint)
- **Anchor Visual Grammar to the Exemplars & Target Venue**: Derive box structure, border weight, fill contrast, and whitespace rhythm from the retrieved exemplars and target venue—never force one rigid border thickness or template across unrelated figures.
- **Editorial Contrast Over Decoration**: Avoid stacked neon/Tailwind fills + loud borders + matching colored title text ("Web Alert-Card Triple"), heavy drop shadows, pill badges, and harsh outlines. Let spatial grouping, typography, and baseline recession—not rainbow fills—carry hierarchy.
- **Color as Variable (P15 & P16)**: Assign muted, colorblind-safe hues strictly by semantic role and carry them consistently across curves, blocks, and annotations with zero cross-panel collision. Use `preview_palettes()` in [figure_style.py](./templates/figure_style.py) when choosing a project-wide palette.
- **Dimensional Discipline (P25 & P30)**: Reserve 3D/shaded art exclusively for a physical hero whose geometry matters; keep logic, math, and data flat.
- **Cross-Panel Weight Consistency**: Share one coherent stroke hierarchy, corner-radius grammar, and visual density across all panels of the same figure.
- **Optional Starter Themes (Engine C)**: `render_html_figure.py --theme <venue>` can optionally inject starter CSS variables from [figure_style_tokens.css](./templates/figure_style_tokens.css) (`nature_nmi` | `science_adv` | `ieee_rse` | `neurips_ml`), which you may freely override per figure to match the target visual style.

### Stage 4 — Visualizer & Deterministic Pre-Critic Gate
1. **Preview-First (and Parallel Divergence in Flagship Mode)**: Never overwrite finalized `figures/` before visual approval. In Flagship Mode, produce **2 genuinely divergent candidates** (e.g., differing macro-layout, venue theme, or Pure C vs. Hybrid A+B+C) in a preview folder.
2. **Mandatory Deterministic Gate (Engine C / Hybrid)**:
   ```bash
   python3 <skill_dir>/scripts/render_html_figure.py \
     --html <fig.html> --out-stem <out_stem> \
     --width-mm 183 --theme nature_nmi --dpi 600 --strict
   ```
   Enforces exact print width, offline KaTeX rendering, headless Chrome DOM/SVG **text-overlap & overflow detection**, **real printed `pt` font-size floor** ($\ge 5.5\text{ pt}$ Latin / $\ge 6.5\text{ pt}$ CJK), embedded raster PPI ($\ge 300$), Tailwind hex & alert-card warnings, `pdffonts` embedding, and text-layer leak scanning. **Fix all `FAIL`s before visual review or Blind Critic.**

### Stage 5 — Calibrated Blind Critic Subagent (Flagship Mode Only)
**Never self-grade flagship figures.** Spawn a fresh, context-isolated blind Critic via `invoke_subagent` (`TypeName: "research"`, zero generation history) passing **ONLY**:
1. The rendered PNG path (`<out_stem>.png`) and physical dimensions (`W × H mm`);
2. 1–2 real Retriever exemplar PNG paths (for visual anchor comparison);
3. Target venue + Spec Card (1:1 technical facts & negative constraints);
4. The **Mandatory Penalty-Ledger Prompt**:

```text
You are a ruthless Visual Editor for <TARGET_VENUE>. Inspect the candidate figure at <PNG_PATH>
(printed at <W> x <H> mm) alongside the exemplar(s) at <EXEMPLAR_PATHS>. Do NOT be polite.

Start each of the 4 dimensions at 10.0 and apply explicit deductions against the Spec Card below:
1. Faithfulness: -1.5 per factual/arrow/formula/count mismatch, fabricated/distorted curve, or misleading visual encoding; -0.8 per missing spec item or results/hyperparameters leaking into a Methods schematic.
2. Conciseness: -0.8 if caption prose leaks onto figure (>0.65 words/cm^2), boxed legends/callouts repeat table rows, or redundant bars duplicate an adjacent table; -0.5 for sentence-style headings, decorative clutter, or large dead whitespace holes.
3. Readability: -1.5 per text overlap, clipped element, or tiny label (<5.5pt Latin / <6.5pt CJK at <W> mm width); -0.8 per raw ASCII math (R_bg), broken math kerning, cross-panel hue collision, or low-contrast label over busy art.
4. Publication Aesthetics (anchored strictly to the exemplar(s)): -1.2 for high-saturation candy/SaaS web-UI styling ("Web Alert-Card Triple": loud colored fill + colored border + colored title text repeated across boxes); -1.0 for crude programmer-art geometric primitive depicting a complex physical object; -0.8 for inconsistent visual weight/borders across panels; -0.5 for unaligned grid rhythm.

Return ONLY:
- Score table (Faithfulness / Conciseness / Readability / Aesthetics + Mean + Min + PASS/FAIL)
- Exact numbered deduction ledger (dimension, penalty, pixel/panel location, concrete fix)
- Top 3 highest-leverage edits for the next pass.
```

**Quality Thresholds (Mean & Minimum Gate):**
- **Top Journal** (*Nature*, *Science*, *NMI*, *RSE*, *IEEE TGRS*, *TPAMI*): **Mean $\ge 8.5 / 10$**, every dimension **$\ge 8.0$**
- **Conference / Thesis / Proposal / Tech Doc**: **Mean $\ge 8.0 / 10$**, every dimension **$\ge 7.5$**
- **Preprint / Working Draft**: **Mean $\ge 7.5 / 10$**

**Refinement Cap**: Apply the Critic's deduction ledger in **at most 2 targeted passes**. If the underlying engine is the bottleneck (garbled math in Engine B, or stiff physical illustration in Pure Engine C), **switch routes immediately** (e.g., upgrade to Hybrid A+B+C).

---

## 3. Quantitative Data Figures (Engine A Hygiene)

- Copy [figure_style.py](./templates/figure_style.py) into the project as `scripts/figure_style.py` and call `apply_style(venue=...)` across every plotting script so palette, Type 42 fonts, spine weights, panel tag format, and exact column widths (`89 / 120 / 152 / 183 mm`) stay 100% uniform.
- Keep `exact_canvas=True` (default `savefig.bbox="standard"` paired with `constrained_layout=True` or `subplots_adjust`) for standalone PDF/PNG exports so print widths stay exact without LaTeX rescaling; pass `transparent_svg=True` when exporting tight-cropped plots for Engine C Hybrid compositing.
- Prefer **direct inline labeling** and clear visual hierarchy (bold primary curves, muted receding baselines) over boxed legends; pair color with marker shape or line style for colorblind/greyscale resilience, and use perceptually uniform colormaps (`viridis`, `magma`, `cividis`, `coolwarm` centered at 0 — ban `jet`/`rainbow`).

---

## 4. Cross-Engine Deterministic & Visual Pre-Submission QA

Run on final figures (`fig*.pdf`, `fig*.png`) before delivery or manuscript compilation:
```bash
# Mixed single-column (89 mm) + double-column (183 mm) directories auto-match nearest journal width preset:
python3 <skill_dir>/scripts/audit_figure.py --path <figures_dir> --strict
# Or lock a single expected width on one figure:
python3 <skill_dir>/scripts/audit_figure.py --path <figures_dir>/fig1.pdf --target-width-mm 183 --strict
```
Then open every final `.png` via `read_file` and verify:
- Zero legends, annotations, or leader lines occluding data points/curves;
- Zero clipped markers, arrowheads, or panel tags;
- Effortless readability at 100% print scale, zero cross-panel color collisions, and cohesive palette/weight across the figure set;
- Full synchronization with `.tex` float environments (`figure` vs. `figure*`), figure numbers, and captions (every plotted element matches caption wording 1:1).
