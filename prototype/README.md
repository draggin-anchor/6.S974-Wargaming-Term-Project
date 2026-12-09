# Prototype: gray-zone maritime control wargame

This is the prototype for the final report, "Gray-Zone Maritime Control in the First Island Chain: A Networked
Escalation Game". Blue (United States, Japan, Philippines) and Red (China, North Korea) station ships on a network of
eight contested zones every two days and choose to patrol or assert. One game is one year (180 periods).
`wargame_gui.py` holds the game engine, every policy and the solvers. It runs as a GUI, as batch runs, or as a
period-by-period trace.

## Requirements

Python 3.9 or later (the simulator was run on 3.9, everything on 3.14). The simulator uses only the standard
library. Three things need extra packages:

| Needs | For |
|---|---|
| `gurobipy` (`pip install gurobipy`; the free size-limited license is enough) | the exact best-response MIP (`mip_br`), the `maximin` policy, and the LP parts of `--equilibrium` |
| `matplotlib` | figures (`experiments.py`, `belief_sweep.py`, `w2_results.py`) |
| `tkinter` | the GUI only (python.org Python on macOS includes it; Homebrew needs `brew install python-tk`) |

## Quick start

Run these from this folder.

```
python3 wargame_gui.py                                   # GUI
python3 wargame_gui.py --batch --blue greedy_br --red moderate --weather nominal --seeds 20
python3 wargame_gui.py --trace --blue greedy_br --red moderate --weather nominal --seed 6 --T 10
python3 wargame_gui.py --batch --blue moderate --red moderate --weather nominal --hidden --seeds 20
python3 wargame_gui.py --batch --blue greedy_br --red moderate --weather nominal --design D3 --attacks deception --seeds 20
python3 wargame_gui.py --batch --blue mip_br --red mip_br --weather nominal --seeds 2 --T 10
python3 wargame_gui.py --equilibrium                     # template game: dominance, pure NE, maximin LP, CE LP
```

The batch and trace commands without `mip_br` need no Gurobi and take under a minute each. `mip_br` solves a
mixed-integer program for each side every period. The `mip_br` command above plays 10 periods and takes about a
minute. A full one-year game with `mip_br` on both sides takes 30 to 39 minutes on one core. The largest program
has under 400 variables, so the size-limited Gurobi license is enough.

## Options

| Option | Values |
|---|---|
| `--blue`, `--red` | `random` (benchmark), `conservative` / `moderate` / `aggressive` (rule-based), `greedy_br` (heuristic for the MIP), `mip_br` (exact MIP best response), `equilibrium` (pure Nash equilibrium of the template game), `maximin` (maximin mixed strategy of the template game). Default `moderate` |
| `--epsB`, `--epsR` | escalation-risk budget of `greedy_br` / `mip_br` (expected incidents per period; default 0.15). Conservative / moderate / aggressive = 0.05 / 0.15 / 0.40 |
| `--weather` | `calm`, `nominal`, `typhoon`, `extreme` (scenario omega: storm and rough-sea frequencies). Default `calm`. The report uses `nominal` unless it says otherwise |
| `--design` | `D0` baseline, `D1` dispersed basing (U.S. ships may also refuel and do maintenance at Subic Bay and Sasebo), `D2` redundant sensing (Blue detects in every zone with probability at least 0.6), `D3` de-escalation measures (once the level is 3 or more, quiet periods lower it faster and assert hazards are halved) |
| `--attacks` | comma-separated Red attacks: `jamming` (halves Blue's detection in one region for periods 20 to 40), `blockade` (a Red coast guard detachment asserts at Scarborough Shoal and blocks Blue transits there and at Second Thomas Shoal), `deception` (two false Red contacts in Blue's picture each period) |
| `--hidden` | hide the escalation level from both sides. Each side sees only where incidents happen and keeps a belief over the level (`EscalationBelief`). Policies average incident probabilities and the risk budget over the belief, and rule-based tests `ell >= k` become Pr(ell >= k) >= 0.25. The engine keeps the true level. Off by default |
| `--filter` | belief filter with `--hidden`: `F0` (incident counts and "no war yet" only, the default), `F1` (also where incidents did and did not happen, so the two sides' beliefs differ), `F1x` (F1 with the true opponent positions, a diagnostic upper bound) |
| `--seed`, `--seeds` | first seed, and number of seeds for `--batch` (default 100). Games on the same seed share the same weather and maintenance draws |
| `--T` | horizon in periods (1 period = 2 days). Default 180 for `--batch` and the GUI, 10 for `--trace` |

## Reading the output

**Batch** (`--batch`) prints one summary of the games played:

```
Blue greedy_br vs Red moderate | design D0 | attacks none | n=20
  Blue payoff  mean  -230.90  (std   92.05, s.e. 20.58)
  Red  payoff  mean   177.83  (std  173.19, s.e. 38.73)
  control share -0.034 | war rate 0.30 (mean war t 99.7) | max ell 3.85 | mean ell 1.02
  incidents 20.05 | moves B 1005.0 R 2044.2
```

- Payoffs are the discounted totals u_B and u_R of the report: value of control, minus fuel, minus tension, minus 200
  for both sides if the game ends in war. Higher is better for that side. The s.e. is std / sqrt(n).
- Control share is Blue's value-weighted control averaged over the game, from -1 (Red holds everything) to +1 (Blue
  holds everything).
- War rate is the share of games in which the escalation level reached 5. Mean war t is the average period at which
  war broke out in those games.
- Max ell and mean ell are the highest and the average escalation level in a game, averaged over games.
- Incidents and moves are averages per game. Moves are ship moves, which cost fuel.

**Trace** (`--trace`) prints one block per period:

```
t=1  ell=2 inc=LUZ      gB=  -2.03 gR=  -2.28  sea N:rough S:storm
     Blue: YOK:2U/3J SAS:3J/4J PHL:1P/1P SEN:2J/1J(A) MIY:2U/1J(A) TWN:3J(A) ...
     Red : NBO:1C/1C/3C/8C SAN:2C/2C/3C/10C QDO:1C/1C/2C/6C/1K NAM:4K SEN:2C/1C(A) ...
     c   : SEN+0.14 MIY+0.49 TWN-0.11 EOT+0.39 LUZ+0.00 SCB-0.20 STS+0.00 PAR-0.40
     * Storm closes region S (SCB, STS, PAR) for 3 periods
```

- First line: the period, the escalation level after it, the zones where an incident happened, each side's stage
  payoff, and the sea state of every region that is not calm. With `--hidden` it also shows Blue's belief over
  levels 0 to 4 (`b_B=[...]`).
- `Blue:` and `Red :` list each node with ships. There is one entry per ship type present, in the order of the fleet
  table in the report, and the letter is the nation (U, J, P for Blue. C, K for Red). `(A)` means the side is
  asserting there.
- `c` is the control index of each zone, from -1 (Red) to +1 (Blue).
- Lines with `*` are events: storms, forced returns, maintenance, engineering casualties, and the level easing.
- The last line of the trace gives both payoffs, whether war broke out, the incident count, the highest level and the
  control share.

**Template game** (`--equilibrium`) prints the two 14 x 14 payoff matrices, the templates that survive iterated
elimination of strictly dominated strategies, the pure Nash equilibria, the maximin strategies and the
welfare-maximizing correlated equilibrium. A template is named by its split and posture: `N34C33S33-P` puts 34 / 33 /
33 percent of the deployable fleet in the North / Center / South and patrols.

## GUI

`python3 wargame_gui.py` opens the game. Press **Help** for a one-screen explanation.

1. On the right, pick a plan for each side, Blue's design, the weather, each side's risk budget and any Red attacks
   (plain-language names; the command-line names are in brackets below). Tick **Hidden** to hide the escalation
   level from both sides. Then press **New game**.
2. **Step** plays one turn (2 days). **Play** animates the game. **Run many games** plays the same settings
   over many random seeds and reports average scores and how often the game ends in war.
3. Map: circle color and number = who controls each contested zone (-1 fully Red, +1 fully Blue).
   B = Blue navy, G = Blue coast guard, P = Red navy, C = Red coast guard. Thick outline = that side is asserting.
   Orange ring = incident. Grey box = storm, light box = rough sea. **Blue view** and **Red view** show what each
   side believes about the other's ships (`~n[a]` = n ships last seen a turns ago).
4. Bottom left: the escalation ladder (0 peace to 5 war) and the history of Blue's control share and of escalation.

Plan names: Random moves (`random`), Rule of thumb: cautious / balanced / bold (`conservative` / `moderate` /
`aggressive`), Quick best response (`greedy_br`), Best response (MIP) (`mip_br`), Nash equilibrium plan
(`equilibrium`), Safety-first plan (`maximin`). Designs: D0 Baseline, D1 Allied ports open to U.S. ships (dispersed
basing), D2 Extra surveillance (redundant sensing), D3 De-escalation measures. Weather:
Calm seas, Nominal weather, Typhoon weather, Extreme weather (`calm`, `nominal`, `typhoon`, `extreme`).

Speed. Every plan except Best response (MIP) computes a turn at once. Best response (MIP) solves an
optimization every turn, so a live game takes minutes, and the log says so. **Run many games** reads the games
already stored in `results_w2/games/` (seeds 0 to 199 of the report's setups with no Red attack and 180 turns) and
plays only the missing ones live, in the background. Press **Stop** to end early.

## Reproducing the report

The final results are in `results_w2/` (tables as `.md`, per-setup `.csv`, figures in `results_w2/figures/`). Every
setup is played on the same seeds, and weather and maintenance use their own random streams, so all policies face
the same draws. Uncertainty is the standard error.

| Report section | Command | Output in `results_w2/` |
|---|---|---|
| 4.3 Template game and the 2 x 2 example | `RESULTS=results_w2 python3 experiments.py chicken template` | `chicken.md`, `template_game.md` |
| 4.4 RQ1 frontier and risk-budget game, 4.5 RQ2 policies, 6.1 weather, 7.2 designs | `RESULTS=results_w2 STORED_ONLY=1 python3 experiments.py frontier riskgame policies weather designs` | `frontier.md`, `riskgame.md`, `policies.md`, `weather.md`, `designs.md`, figures |
| 4.5 Greedy against the exact MIP | `RESULTS=results_w2 python3 experiments.py gap` | `gap.md` |
| 5.4 Hidden escalation level | `python3 belief_sweep.py` (or `--replot` to summarize the stored games again) | `belief_sweep.csv`, `belief_sweep.md`, `figures/belief_sweep.png` |
| 5.2 Learning | `learn_experiments.py`, then `w2_results.py` | `learning.md`, `figures/learning.png` |
| 6.2 and 7.3 Red attacks by Blue design | `attack_experiments.py`, then `w2_results.py` | `attacks.md`, `figures/attacks.png` |

- The second row reads the 12,400 stored games in `results_w2/games/all_games.csv` and rebuilds the tables in a few
  seconds. Without `STORED_ONLY=1` any game that is not stored is played live. `RESULTS=results_w2 python3
  experiments.py plan` shows how many games are stored.
- Always set `RESULTS=results_w2` with `experiments.py`. Without it the script writes to `results/`, the Workshop 1
  folder.
- `gap` plays 30 games with `mip_br` on both sides, so it is slow. `belief_sweep.py` plays 1,600 rule-based and greedy
  games and needs no Gurobi.
- The learning and attack games (7,600 and 6,400 one-year games with `mip_br`) were played as jobs on MIT's Engaging
  cluster: `python3 learn_experiments.py worker` and `python3 attack_experiments.py worker` each play the next
  unplayed game until none is left (`plan` shows the count, see `cluster/README.md`). `RESULTS=path/to/store python3
  w2_results.py` then writes the tables and figures. The raw game stores are large and are not in this repository.
  The tables and figures made from them are.

## Files

| File | What it is |
|---|---|
| `wargame_gui.py` | The game. Sections: 1 parameters and weather scenarios, 2 graph, 3 dynamics helpers (strength, hazard, node evaluation), 4 observations and the belief over a hidden level (`EscalationBelief`), 5 game engine (`Game.step` is the sequence of play), 6 policies (rule-based, greedy, `MIPBRPolicy`), 7 template game (`MetaGame`: best responses, dominance, pure NE, maximin LP, CE LP) and template policies, 8 batch runs and reports, 9 command line, 10 GUI |
| `learning.py` | Learning the opponent's behavior: a Beta belief about how often the opponent asserts in each zone, the choice rules (myopic, committed, Thompson, optimistic, oracle) and regret |
| `experiments.py` | The main suite: template game, frontier, risk-budget game, policies, weather, designs |
| `belief_sweep.py` | Hidden escalation level: Blue's payoff against war rate, level seen or hidden |
| `learn_experiments.py`, `attack_experiments.py`, `w2_results.py` | Learning and attack games, and their tables and figures |
| `cluster/` | Slurm scripts and instructions for MIT Engaging |
| `results_w2/` | Final results used in the report |
| `results/`, `snapshot.py`, `network_figure.py` | Workshop 1 results and figure scripts, kept for reference. The two scripts use the Workshop 1 map and do not run on the current one |
