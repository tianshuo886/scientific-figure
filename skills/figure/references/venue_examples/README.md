# Universal Archetype-First Visual Exemplar Library (`venue_examples/`)

Local **Retriever** visual reference pool for `/figure` ([SKILL.md](../../SKILL.md)).

**Design Principle**: High-craft layout rhythm, neutral scaffolding, and information density are universal across top venues and technical domains. Venue-specific formatting (column width `89 / 152 / 183 mm`, panel tag style, color theme) is controlled independently via Design Tokens (`--theme`, `--width-mm`). Exemplars are organized by **Figure Archetype**:

| Archetype Directory | What Goes Here |
| :--- | :--- |
| **`architecture/`** | Neural networks, system/software stacks, physics-informed models, encoder-decoder & unrolling architectures |
| **`roadmap_workflow/`** | End-to-end technical roadmaps, multi-stage pipelines, controlled paradigm comparisons |
| **`concept_panorama/`** | Physical mechanism panoramas, radial/concentric survey & overview figures |
| **`data_multipanel/`** | Multi-panel quantitative plots, distributions, spatiotemporal matrices |

*(Third-party figure binaries and generated indexes are gitignored locally. Optional hand-written `<image_stem>.md` sidecars are automatically read by `index` when present.)*

## Commands (`scripts/manage_exemplars.py`)

```bash
# 1) Drop any favorite figure screenshot into the matching archetype folder and index:
python3 ../../scripts/manage_exemplars.py index

# 2) Retrieve top-K exemplars by archetype & keywords before drafting:
python3 ../../scripts/manage_exemplars.py search --figtype architecture --query "dual stream spectral" --top-k 3
python3 ../../scripts/manage_exemplars.py search --figtype roadmap --query "physics multi-stage" --top-k 3

# 3) Optionally extract Fig. 1-4 snapshots from a project's local reference PDFs (--ref-dir):
python3 ../../scripts/manage_exemplars.py extract-pdf --ref-dir <journal_pdfs_dir> --venue rse --max-per-pdf 2
```
