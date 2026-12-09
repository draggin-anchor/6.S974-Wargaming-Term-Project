# Final submission (Deliverable 3)

**Gray-Zone Maritime Control in the First Island Chain: A Networked Escalation Game**

Sean Bowman, Tate Murphy, Matthew Newell. 6.S974 / 2.S988 / 1.S980 Games, Learning, and Security, Fall 2026.

| Deliverable | Where |
| --- | --- |
| Final report | `report/final-report.pdf` (8 pages, then references and an appendix) |
| Prototype code | `code/`, starting with `code/README.md` (how to run it and how to read its output) |
| Presentation slides | `slides/final-slides.pptx`, with a PDF copy `slides/final-slides.pdf` |

## Folders

| Path | Contents |
| --- | --- |
| `report/final-report.pdf` | The report as submitted |
| `report/source/` | LaTeX source and figures. Build with `latexmk -pdf final.tex` |
| `code/wargame_gui.py` | The wargame: game engine, policies, solvers, GUI, batch runs and trace |
| `code/learning.py` | Learning the opponent's behavior (Beta beliefs, Thompson sampling and the other choice rules) |
| `code/experiments.py`, `belief_sweep.py`, `learn_experiments.py`, `attack_experiments.py`, `w2_results.py` | Scripts that produce the report's tables and figures |
| `code/results_w2/` | The results used in the report: tables, figures and the 12,400 stored games of the main suite |
| `code/cluster/` | Slurm scripts for the runs made on MIT's Engaging cluster |
| `slides/presenter-notes.pdf` | One-page speaker sheet that goes with the slides |
| `slides/SEAN_`, `TATE_` and `MATTHEW_PRESENTATION_CRIB_SHEET.pdf` | One per speaker: a page of talking points for that speaker's slides, then a study appendix |

## Run the prototype

```
cd code
python3 wargame_gui.py                                   # GUI
python3 wargame_gui.py --batch --blue greedy_br --red moderate --weather nominal --seeds 20
python3 wargame_gui.py --equilibrium                     # template game (needs gurobipy)
```

The simulator needs only Python. The exact best response and the template-game LPs need `gurobipy`, and the figures
need `matplotlib`. `code/README.md` lists every option.
