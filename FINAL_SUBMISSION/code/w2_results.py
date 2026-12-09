"""Summary tables and figures for the Workshop 2 learning and attack games (learn_experiments.py,
attack_experiments.py), as used in report-updates/results_learning.tex and results_attacks.tex.

    RESULTS=path/to/results python w2_results.py

Reads RESULTS/learning and RESULTS/attacks (the stores the cluster workers write) and writes
results_w2/learning.md, results_w2/attacks.md and results_w2/figures/{learning,attacks}.png.
Attack effects are paired: each seed is compared with the same seed without the attack
(common random numbers), and each design with D0 on the same seed.
"""
import math
import os
import statistics as st

import attack_experiments as A
import learn_experiments as X
import learning as LR
import wargame_gui as W

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'results_w2')
FIG = os.path.join(OUT, 'figures')
RULES = ['myopic', 'committed', 'thompson', 'optimistic', 'oracle']


def ms(xs):
    xs = [x for x in xs if not math.isnan(x)]
    if not xs:
        return float("nan"), float("nan")
    return st.fmean(xs), (st.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else float('nan'))


def rows(store, cfg, seeds=200):
    return [store[cfg + (s,)] for s in range(seeds) if cfg + (s,) in store]


# ------------------------------------------------------------------ learning
def learning():
    S = X.load()
    south = ('SCB', 'STS', 'PAR')
    lines = ['# Learning games: Bayesian beliefs about Red\'s assertion rates', '',
             'Red MIP movements, typed postures unless noted, nominal weather, T = 180. '
             'Entries: mean (s.e.). Belief error: mean |posterior mean - true rate| over SCB, STS, PAR.', '',
             '| Blue rule | Red rule | prior | Red type | posture | design | n | u_B | u_R | war | '
             'Blue control | regret B / period | belief error South | sightings |',
             '|' + '---|' * 14]
    for cfg in X.blocks():
        rs = rows(S, cfg)
        if not rs:
            continue
        b, r, H, prior, rtype, mode, design = cfg
        uB, uR = ms([x['blue_payoff'] for x in rs]), ms([x['red_payoff'] for x in rs])
        war = st.fmean(x['war'] for x in rs)
        ctrl = st.fmean(x['control_share'] for x in rs)
        reg = ms([x['regret_B'] / 180 for x in rs])
        if mode == 'typed':
            T = LR.TYPES[rtype]
            err = f"{st.fmean(st.fmean(abs(x[f'mB_{v}'] - T[v]) for v in south) for x in rs):.3f}"
            regs = f"{reg[0]:.2f}"
        else:
            err, regs = '-', '-'
        nobs = st.fmean(sum(x[f'nB_{v}'] for v in X.ZONES) for x in rs)
        lines.append(f"| {b} | {r} | {prior} | {rtype} | {mode} | {design} | {len(rs)} | {uB[0]:.0f} ({uB[1]:.0f}) | "
                     f"{uR[0]:.0f} ({uR[1]:.0f}) | {war:.2f} | {ctrl:+.3f} | {regs} | {err} | {nobs:.0f} |")
    with open(os.path.join(OUT, 'learning.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')

    # figure: flat prior, both Red types pooled (400 games per bar)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    series = [('Red: same rule', lambda b: b), ('Red: Thompson', lambda b: 'thompson')]
    x = range(len(RULES))
    for k, (label, red_of) in enumerate(series):
        uB, uR, war = [], [], []
        for b in RULES:
            red = red_of(b)
            if b == 'oracle' and red != 'oracle':
                uB.append((float('nan'),) * 2); uR.append((float('nan'),) * 2); war.append((float('nan'),) * 2)
                continue
            rs = [y for rt in ('R_south', 'R_north') for y in rows(S, (b, red, 1, 'flat', rt, 'typed', 'D0'))]
            uB.append(ms([y['blue_payoff'] for y in rs]))
            uR.append(ms([y['red_payoff'] for y in rs]))
            w = st.fmean(y['war'] for y in rs)
            war.append((w, math.sqrt(w * (1 - w) / len(rs))))
        off = -0.2 if k == 0 else 0.2
        color = ['#4a6fa5', '#c8803a'][k]
        for ax, vals in zip(axes, (uB, uR, war)):
            ax.bar([i + off for i in x], [v[0] for v in vals], 0.38, yerr=[v[1] for v in vals],
                   color=color, label=label, capsize=2)
    for ax, title in zip(axes, ('Blue payoff', 'Red payoff', 'War rate')):
        ax.set_xticks(list(x))
        ax.set_xticklabels(RULES, rotation=20)
        ax.set_title(title)
        ax.axhline(0, color='gray', lw=0.6)
        ax.set_xlabel('Blue choice rule')
    axes[2].legend(frameon=False, fontsize=8, loc='upper left')
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, 'learning.png'), dpi=150)
    plt.close(fig)


# ------------------------------------------------------------------ attacks
def attacks():
    S = A.load()
    attacks = [a for a in A.ATTACKS if a != 'none']
    lines = ['# Contested conditions: paired effects (Red MIP-BR, nominal, eps 0.15 each, 200 seeds per cell)', '',
             'Change against the same seed without the attack (Blue / Red payoff, s.e.), and Blue\'s payoff '
             'against D0 under the same attack and seed.', '']
    effects = {}
    for blue in ('mip_br', 'moderate'):
        lines += [f'## Blue {blue}', '',
                  '| Design | attack | u_B | u_R | war | Blue change | Red change | Blue vs D0 |', '|' + '---|' * 8]
        for d in W.DESIGNS:
            base = rows(S, (blue, 'mip_br', d, 'none'))
            for a in A.ATTACKS:
                rs = rows(S, (blue, 'mip_br', d, a))
                d0 = rows(S, (blue, 'mip_br', 'D0', a))
                dB = ms([r['blue_payoff'] - b['blue_payoff'] for r, b in zip(rs, base)])
                dR = ms([r['red_payoff'] - b['red_payoff'] for r, b in zip(rs, base)])
                vD0 = ms([r['blue_payoff'] - b['blue_payoff'] for r, b in zip(rs, d0)])
                effects[(blue, d, a)] = dB
                fmt = lambda m: '-' if m[1] == 0 or math.isnan(m[1]) else f"{m[0]:+.0f} ({m[1]:.0f})"
                lines.append(f"| {d} | {a} | {st.fmean(r['blue_payoff'] for r in rs):.0f} | "
                             f"{st.fmean(r['red_payoff'] for r in rs):.0f} | {st.fmean(r['war'] for r in rs):.2f} | "
                             f"{fmt(dB)} | {fmt(dR)} | {fmt(vD0)} |")
        lines.append('')
    with open(os.path.join(OUT, 'attacks.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    colors = {'jamming': '#7a9cc6', 'blockade': '#6aa36f', 'deception': '#c0504d'}
    for ax, blue in zip(axes, ('mip_br', 'moderate')):
        for k, a in enumerate(attacks):
            xs = [i + (k - 1) * 0.26 for i in range(len(W.DESIGNS))]
            vals = [effects[(blue, d, a)] for d in W.DESIGNS]
            ax.bar(xs, [v[0] for v in vals], 0.25, yerr=[v[1] for v in vals], color=colors[a], label=a, capsize=2)
        ax.axhline(0, color='gray', lw=0.6)
        ax.set_xticks(range(len(W.DESIGNS)))
        ax.set_xticklabels(W.DESIGNS)
        ax.set_title(f"Blue {'MIP-BR' if blue == 'mip_br' else 'moderate rule'}")
        ax.set_xlabel('Blue design')
    axes[0].set_ylabel('Change in Blue payoff from the attack')
    axes[0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, 'attacks.png'), dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    learning()
    attacks()
    print('wrote', os.path.join(OUT, 'learning.md'), os.path.join(OUT, 'attacks.md'), FIG)
