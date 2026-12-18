#!/usr/bin/env bash
# State persistence between workflow runs on the `fundarb-state` branch (adapted from Crypto-arb scripts/results_branch.sh).
#   scripts/state_branch.sh pull            restore research/, state/, results/, data/ from the branch (no-op if absent)
#   scripts/state_branch.sh push "message" ["dir dir"]  copy those directories (default: all) onto the branch and push
#                                           (retries on concurrent pushes). Each workflow pushes only the directories it
#                                           owns, so a scanner run can never overwrite records written by a research run.
# research/ records are append-only JSON/Markdown; data/ is gzip CSV. Nothing secret is ever written.
set -euo pipefail
B=fundarb-state
DIRS="research state results data reports"
WT=$(mktemp -d)
case "${1:-}" in
  pull)
    if git fetch -q --depth=1 origin "$B" 2>/dev/null; then
      git worktree add -q --detach "$WT/rb" FETCH_HEAD
      for d in $DIRS; do
        if [ -d "$WT/rb/$d" ]; then mkdir -p "$d"; cp -a "$WT/rb/$d/." "$d/"; fi
      done
      git worktree remove --force "$WT/rb"
      echo "restored state from $B"
    else
      echo "branch $B does not exist yet; starting from the repository's committed state"
    fi ;;
  push)
    msg="${2:-update state}"
    PUSH_DIRS="${3:-$DIRS}"
    for i in 1 2 3 4 5; do
      rm -rf "$WT/rb"; git worktree prune
      if git fetch -q --depth=1 origin "$B" 2>/dev/null; then
        git worktree add -q --detach "$WT/rb" FETCH_HEAD
      else
        git worktree add -q --detach "$WT/rb" HEAD
        (cd "$WT/rb" && git checkout -q --orphan "$B-new" && git rm -rq --cached . && find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +)
      fi
      for d in $PUSH_DIRS; do
        if [ -d "$d" ]; then mkdir -p "$WT/rb/$d"; cp -a "$d/." "$WT/rb/$d/"; fi
      done
      printf '# fundarb-state\n\nMachine-written state from manually started workflows: research records, strategy versions,\npaper-trading state, results, collected public market data. PAPER/RESEARCH ONLY.\n' > "$WT/rb/README.md"
      cd "$WT/rb"
      git add -A
      if ! git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -qm "$msg"; then
        echo "nothing to commit"; cd - >/dev/null; exit 0
      fi
      if git push -q origin "HEAD:refs/heads/$B"; then echo "pushed state to $B"; cd - >/dev/null; git worktree remove --force "$WT/rb"; exit 0; fi
      cd - >/dev/null
      echo "push rejected (concurrent update); retry $i"; sleep $((2 ** i))
    done
    echo "could not push state after retries" >&2; exit 1 ;;
  *) echo "usage: $0 pull|push [message]"; exit 2 ;;
esac
