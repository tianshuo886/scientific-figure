# Synthetic Figure Regression Suite (`tests/figures/`)

Self-contained synthetic test cases validating `/figure` rendering, offline KaTeX math, Hybrid A+B+C compositing, and deterministic QA gates (all temporary outputs go into gitignored `tests/out/`).

## Run All Regression Tests

```bash
# 1) Pure Engine C (bilingual CJK/EN + offline KaTeX + 183 mm width lock + DOM/SVG QA)
python3 skills/figure/scripts/render_html_figure.py \
  --html tests/figures/test_01_bilingual_katex_arch.html \
  --out-stem tests/out/test_01_bilingual_katex_arch \
  --width-mm 183 --theme nature_nmi --dpi 600 --strict

# 2) Hybrid A + B + C Compositor (Engine A transparent SVG + prep_spot_asset.py + Engine C @ 152 mm)
python3 tests/figures/test_02_hybrid_ab_compositor.py

# 3) Cross-Engine PDF/PNG Pre-Submission Audit
python3 skills/figure/scripts/audit_figure.py --path tests/out/test_02_hybrid_compositor.pdf --target-width-mm 152 --strict
```
