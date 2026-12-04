#!/bin/bash
# Submit experiment workers on MIT Engaging.  Run on a login node from the repo's prototype/ folder
# (cluster/ship_to_orcd.ps1 copies the files there and calls this).
#
#   bash cluster/submit.sh [-p PARTITION] [-n WORKERS] [-r ROUNDS] [-t TIME] [--dry-run] EXPERIMENT...
#
#   EXPERIMENT  learn (learn_experiments.py), attacks (attack_experiments.py), suite (experiments.py)
#   -p  Slurm partition (default mit_normal).  mit_preemptable jobs are submitted with --requeue.
#   -n  workers per experiment, one array task each (default 64)
#   -r  rounds: each round starts when the one before ends (afterany), for partitions with a short
#       time limit (default 1).  Workers skip games already stored, so later rounds pick up the rest.
#   -t  time limit per job, e.g. 12:00:00 (default: the sbatch file's, 12 hours)
#   --dry-run  print the sbatch commands without submitting
set -e
PART=mit_normal; N=64; ROUNDS=1; TIME=; DRY=
EXPS=()
while [ $# -gt 0 ]; do
    case "$1" in
        -p) PART="$2"; shift 2 ;;
        -n) N="$2"; shift 2 ;;
        -r) ROUNDS="$2"; shift 2 ;;
        -t) TIME="$2"; shift 2 ;;
        --dry-run) DRY=1; shift ;;
        learn|attacks|suite) EXPS+=("$1"); shift ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done
[ ${#EXPS[@]} -gt 0 ] || { echo "name at least one experiment: learn, attacks, suite" >&2; exit 2; }
[ -f wargame_gui.py ] || { echo "run from the prototype/ folder" >&2; exit 2; }

# one-time Python environment with gurobipy
if [ ! -x ~/wargame-env/bin/python ]; then
    echo "== creating ~/wargame-env (one time)"
    [ -n "$DRY" ] || bash cluster/setup.sh
fi
mkdir -p logs

opts=(-p "$PART" --array=0-$((N - 1)))
[ "$PART" = mit_preemptable ] && opts+=(--requeue)
[ -n "$TIME" ] && opts+=(-t "$TIME")

for exp in "${EXPS[@]}"; do
    case "$exp" in
        learn)   job=cluster/learn.sbatch;   script=learn_experiments.py ;;
        attacks) job=cluster/attacks.sbatch; script=attack_experiments.py ;;
        suite)   job=cluster/suite.sbatch;   script=experiments.py ;;
    esac
    prev=
    for r in $(seq 1 "$ROUNDS"); do
        dep=(); [ -n "$prev" ] && dep=(--dependency=afterany:$prev)
        if [ -n "$DRY" ]; then
            echo "sbatch --parsable ${opts[*]} ${dep[*]} $job"
            prev=DRYRUN_$exp$r
        else
            prev=$(sbatch --parsable "${opts[@]}" "${dep[@]}" "$job")
            echo "$exp round $r: job $prev on $PART (${N} workers)"
        fi
    done
    [ -n "$DRY" ] || RESULTS=results_w2 ~/wargame-env/bin/python "$script" plan || true
done
[ -n "$DRY" ] || squeue -u "$USER" | head -20
