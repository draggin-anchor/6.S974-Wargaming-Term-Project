#!/bin/bash
# Submit experiment workers on MIT Engaging.  Run on a login node from the repo's prototype/ folder
# (cluster/ship_to_orcd.ps1 copies the files there and calls this).
#
#   bash cluster/submit.sh [-p PARTITION] [-n WORKERS] [-r ROUNDS] [-t TIME] [-A ACCOUNT] [--check] EXPERIMENT...
#
#   EXPERIMENT  learn (learn_experiments.py), attacks (attack_experiments.py), suite (experiments.py)
#   -p  Slurm partition (default pg_2.155).  mit_preemptable jobs are submitted with --requeue.
#   -n  workers per experiment, one array task each (default 64)
#   -r  rounds per experiment: each round starts when the one before ends (afterany).  Workers skip
#       games already stored, so a round with nothing left ends at once (default 8).
#   -t  time limit per job (default 06:00:00; lowered to the partition's limit if that is shorter)
#   -A  Slurm account, if the partition needs one
#   --check   preflight only: partition limit, environment, sbatch --test-only.  Submits nothing.
#   --dry-run print the sbatch commands without submitting (no Slurm needed)
#
# A worker stopped by the time limit loses only the game it was playing.  Its claim goes stale
# after STALE_HOURS (default 2, in the sbatch files) and the game is played again in a later round.
PART=pg_2.155; N=64; ROUNDS=8; TIME=06:00:00; ACCOUNT=; DRY=; CHECK=
EXPS=()
while [ $# -gt 0 ]; do
    case "$1" in
        -p) PART="$2"; shift 2 ;;
        -n) N="$2"; shift 2 ;;
        -r) ROUNDS="$2"; shift 2 ;;
        -t) TIME="$2"; shift 2 ;;
        -A) ACCOUNT="$2"; shift 2 ;;
        --dry-run) DRY=1; shift ;;
        --check) CHECK=1; shift ;;
        learn|attacks|suite) EXPS+=("$1"); shift ;;
        *) echo "ERROR: unknown argument: $1" >&2; exit 2 ;;
    esac
done
fail() { echo "ERROR: $*" >&2; exit 1; }
[ ${#EXPS[@]} -gt 0 ] || fail "name at least one experiment: learn, attacks, suite"
[ -f wargame_gui.py ] || fail "run from the prototype/ folder"

# time limit as seconds: [D-]HH:MM:SS, HH:MM:SS, MM:SS or MM
secs() {
    local t=$1 d=0 h=0 m=0 s=0
    case "$t" in UNLIMITED|infinite|'') echo 999999999; return ;; esac
    if [[ $t == *-* ]]; then d=${t%%-*}; t=${t#*-}; fi
    IFS=: read -r a b c <<< "$t"
    if [ -n "$c" ]; then h=$a; m=$b; s=$c
    elif [ -n "$b" ]; then
        if [ "$d" != 0 ]; then h=$a; m=$b; else m=$a; s=$b; fi
    elif [ "$d" != 0 ]; then h=$a
    else m=$a; fi
    echo $(( 10#$d * 86400 + 10#$h * 3600 + 10#$m * 60 + 10#$s ))
}

if [ -z "$DRY" ]; then
    command -v sbatch >/dev/null || fail "sbatch not found: run this on an Engaging login node"
    # 1. the partition exists and its time limit
    LIMIT=$(sinfo -h -p "$PART" -o %l 2>/dev/null | head -1)
    [ -n "$LIMIT" ] || fail "partition '$PART' not found (sinfo -s lists the partitions you can see)"
    if [ "$(secs "$TIME")" -gt "$(secs "$LIMIT")" ]; then
        echo "== time $TIME is over $PART's limit $LIMIT: using $LIMIT"
        TIME=$LIMIT
    fi
    echo "== partition $PART: limit $LIMIT, nodes $(sinfo -h -p "$PART" -o %D | head -1); jobs ask for $TIME"
    # 2. Python environment with gurobipy (one time)
    if [ ! -x ~/wargame-env/bin/python ]; then
        echo "== creating ~/wargame-env (one time, a few minutes)"
        bash cluster/setup.sh || fail "environment setup failed (see above)"
    fi
    ~/wargame-env/bin/python -c "import sys, gurobipy; assert sys.version_info >= (3, 10), sys.version" \
        || fail "~/wargame-env needs Python 3.10+ with gurobipy: rm -rf ~/wargame-env and run again"
    # 3. the code imports and lists its games
    for exp in "${EXPS[@]}"; do
        case "$exp" in learn) s=learn_experiments.py ;; attacks) s=attack_experiments.py ;; suite) s=experiments.py ;; esac
        RESULTS=results_w2 ~/wargame-env/bin/python "$s" plan || fail "$s does not run (see above)"
    done
fi
mkdir -p logs

opts=(-p "$PART" --array=0-$((N - 1)) -t "$TIME")
[ "$PART" = mit_preemptable ] && opts+=(--requeue)
[ -n "$ACCOUNT" ] && opts+=(-A "$ACCOUNT")

job_of() { case "$1" in learn) echo cluster/learn.sbatch ;; attacks) echo cluster/attacks.sbatch ;; suite) echo cluster/suite.sbatch ;; esac; }

# 4. Slurm accepts the job (partition, time, account, array size) before anything is submitted
if [ -z "$DRY" ]; then
    for exp in "${EXPS[@]}"; do
        out=$(sbatch --test-only "${opts[@]}" "$(job_of "$exp")" 2>&1) \
            || fail "Slurm rejects the $exp job: $out"
        echo "== $exp: Slurm accepts it ($out)"
    done
fi
[ -n "$CHECK" ] && { echo "== check passed; nothing submitted"; exit 0; }

# 5. submit: ROUNDS chained arrays per experiment
for exp in "${EXPS[@]}"; do
    job=$(job_of "$exp")
    prev=
    for r in $(seq 1 "$ROUNDS"); do
        dep=(); [ -n "$prev" ] && dep=(--dependency=afterany:$prev)
        if [ -n "$DRY" ]; then
            echo "sbatch --parsable ${opts[*]} ${dep[*]} $job"
            prev=DRYRUN_$exp$r
            continue
        fi
        if ! id=$(sbatch --parsable "${opts[@]}" "${dep[@]}" "$job" 2>&1); then
            [ "$r" = 1 ] && fail "submitting $exp failed: $id"
            echo "WARNING: $exp round $r not submitted ($id); rounds 1-$((r - 1)) are queued." \
                 "Run this script again after they finish to continue."
            break
        fi
        prev=${id%%;*}
        echo "$exp round $r: job $prev, $N workers on $PART, $TIME each"
    done
done
[ -n "$DRY" ] || squeue -u "$USER" | head -20
