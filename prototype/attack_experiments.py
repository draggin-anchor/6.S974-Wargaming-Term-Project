"""Contested conditions: Red attacks against each Blue design (final report sections f and g).
Same claim-based store as experiments.py, kept in RESULTS/attacks/ so the Workshop 2 suite is untouched.

    python3 attack_experiments.py plan        # how many games, how many stored
    python3 attack_experiments.py worker      # cluster job: play the next unplayed game until none is left
    python3 attack_experiments.py tables      # summary tables (markdown) from the stored games

A game is (blue, red, design, attack, seed), nominal weather, risk budgets 0.15 each.
Attacks (wargame_gui.ATTACKS): 'jamming' halves Blue's detection in one region for periods 20-40,
'blockade' keeps a Red coast guard detachment asserting at SCB and blocks Blue transits there and at
STS while Red coast guard asserts, 'deception' injects false contacts into Blue's picture.
'none' is the nominal baseline on the same seeds (common random numbers).
"""
import csv
import math
import os
import socket
import statistics
import sys

import experiments as E
import wargame_gui as W

STORE = os.path.join(E.OUT, 'attacks')
SEEDS = int(os.environ.get('SEEDS', 200))
FIRST_SEEDS = 50                      # every setup gets this many seeds before any gets more
ATTACKS = ['none'] + list(W.ATTACKS)
KEY = ['blue', 'red', 'design', 'attack', 'seed']
COLS = ['blue_payoff', 'red_payoff', 'control_share', 'war', 'war_t', 'max_ell', 'mean_ell', 'incidents',
        'blue_fuel', 'red_fuel', 'blue_avail', 'red_avail']
WEATHER, EPS = 'nominal', 0.15


def blocks():
    """Every configuration (without seed), most important first: MIP-BR Blue in every design under
    every attack, then rule-based Blue (does a simple policy hold up as well?)."""
    out = []
    for blue in ('mip_br', 'moderate'):
        for attack in ATTACKS:
            for design in W.DESIGNS:
                out.append((blue, 'mip_br', design, attack))
    return out


def play(cfg, seed, out_file):
    blue, red, design, attack = cfg
    T = int(os.environ.get('ATTACK_T', 0)) or None          # shorter games for local tests only
    attacks = () if attack == 'none' else (attack,)
    m = W.Game(blue, red, design, attacks, seed=seed, weather=WEATHER, T=T,
               params={'eps': {'B': EPS, 'R': EPS}}).run().metrics()
    os.makedirs(STORE, exist_ok=True)
    new = not os.path.exists(out_file)
    with open(out_file, 'a', newline='') as f:
        w = csv.writer(f)
        if new:
            w.writerow(KEY + COLS)
        w.writerow(list(cfg) + [seed] + [m[c] for c in COLS])
    return m


def _key(row):
    return (row[0], row[1], row[2], row[3], int(row[4]))


def load():
    store = {}
    if os.path.isdir(STORE):
        for fn in sorted(os.listdir(STORE)):
            if fn.endswith('.csv'):
                with open(os.path.join(STORE, fn), newline='') as f:
                    rd = csv.reader(f)
                    next(rd, None)
                    for r in rd:
                        try:
                            store[_key(r)] = {c: float(x) if x not in ('', 'None') else float('nan')
                                              for c, x in zip(COLS, r[len(KEY):])}
                        except (ValueError, IndexError):
                            continue                # a half-written last row
    return store


def game_list():
    cfgs = blocks()
    first = [c + (s,) for c in cfgs for s in range(min(FIRST_SEEDS, SEEDS))]
    rest = [c + (s,) for c in cfgs for s in range(FIRST_SEEDS, SEEDS)]
    return first + rest


def worker(stale_hours=3.0):
    out = os.path.join(STORE, f'{socket.gethostname()}_{os.getpid()}.csv')
    os.makedirs(STORE, exist_ok=True)
    store = {}

    def done(g):
        if _key(g) not in store:
            store.update(load())
        return _key(g) in store

    def run(g):
        m = play(g[:-1], g[-1], out)
        return f"u_B {m['blue_payoff']:.1f} war {m['war']:.0f}"
    old = E.GAMES
    E.GAMES = STORE                      # claims go to RESULTS/attacks/claims
    try:
        E._claim_loop(game_list(), done, run, stale_hours)
    finally:
        E.GAMES = old


def plan():
    store = load()
    games = game_list()
    print(f"{len(games)} attack games ({len(blocks())} setups x {SEEDS} seeds), "
          f"{sum(_key(g) in store for g in games)} stored")


def _mean_se(xs):
    xs = [x for x in xs if not math.isnan(x)]
    if len(xs) < 2:
        return float('nan'), float('nan')
    return statistics.fmean(xs), statistics.stdev(xs) / math.sqrt(len(xs))


def tables():
    """One table per Blue policy: u_B (s.e.) / war rate / control share by design and attack, plus each
    design's worst attack.  Seeds are matched across cells (only seeds stored for every cell are used)."""
    store = load()
    text = [f"# Contested conditions: Red attacks by Blue design (Red MIP-BR, {WEATHER}, eps 0.15 each)\n"]
    for blue in ('mip_br', 'moderate'):
        cells = [(d, a) for d in W.DESIGNS for a in ATTACKS]
        seeds = [s for s in range(SEEDS) if all((blue, 'mip_br', d, a, s) in store for d, a in cells)]
        if len(seeds) < 2:
            continue
        text.append(f"\n## Blue {blue} (n = {len(seeds)} matched seeds)\n\n"
                    "Entry: Blue payoff (s.e.) / war rate / Blue control share.\n\n"
                    "| Design | " + ' | '.join(ATTACKS) + " | worst |\n|" + '---|' * (len(ATTACKS) + 2))
        for d in W.DESIGNS:
            row, worst = [], None
            for a in ATTACKS:
                rs = [store[(blue, 'mip_br', d, a, s)] for s in seeds]
                u = _mean_se([r['blue_payoff'] for r in rs])
                war = statistics.fmean(r['war'] for r in rs)
                cs = statistics.fmean(r['control_share'] for r in rs)
                row.append(f"{u[0]:.0f} ({u[1]:.0f}) / {war:.2f} / {cs:+.2f}")
                worst = u[0] if worst is None else min(worst, u[0])
            text.append(f"| {d} | " + ' | '.join(row) + f" | {worst:.0f} |")
    out = '\n'.join(text) + '\n'
    with open(os.path.join(E.OUT, 'attacks.md'), 'w') as f:
        f.write(out)
    print(out)


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    globals()[which](*map(float, sys.argv[2:3]))
