# 6.S974 Wargaming Term Project

Term project for MIT 6.S974 / 2.S988 / 1.S980, *Games, Learning, and Security* (Fall 2026).

**Team:** Sean Bowman, Tate Murphy, Matthew Newell

## Project

A simulated game of gray-zone maritime control in the East and South China Seas. Blue (US Navy
destroyers) and Red (Chinese Navy and coast guard) move ships between eight contested zones on a
network every two days and choose whether to patrol or assert. Control of a zone follows the local
force ratio; incidents between ships raise an escalation level whose top is war, which costs both
sides. Each side's allocation is solved as a mixed-integer program with an escalation-risk budget,
and weather (Nature) tests how robust each strategy and design is. The Workshop 1 report in
`deliverables/` has the full model, literature and results.

## Layout

| Path | Contents |
| --- | --- |
| `FINAL_SUBMISSION/` | The final deliverable (Deliverable 3): `report/` (final report PDF and LaTeX source), `slides/` (final deck and speaker sheet) and `code/` (the prototype as submitted, with its own `README.md`) |
| `deliverables/` | Submitted deliverables: `01-proposal.pdf`, `02-workshop1-report.pdf`, `02-workshop1-slides.pptx` (Workshop 1 deck; `02-workshop1-slides.pdf` is a PDF copy), `02-workshop1-presenter-notes.md` (talk script with timings, Q&A prep, sources), `02-workshop1-notation-table.pdf` (full notation table) |
| `prototype/` | Simulator and GUI (`wargame_gui.py`), experiment scripts, and all Workshop 1 results (`results/`); see `prototype/README.md` |
| `report/` | LaTeX source of the Workshop 1 report (`pdflatex report.tex`, twice) |
| `slides/` | Script that builds the Workshop 1 slides (`npm install && node build.js`) |
| `planning/` | Planning notes: `workshop2-ideas.md` (ideas and plan for Workshop 2) |
| `course-materials/` | Instructor handouts: wargame scope sheet and deliverable instructions |

## Reproducing the Workshop 1 results

```
cd prototype
python3 wargame_gui.py            # interactive GUI
python3 experiments.py all        # every table and figure in the report (needs gurobipy, matplotlib)
```
