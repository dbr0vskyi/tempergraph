#!/usr/bin/env bash
# label-ir.sh <reviewer> [--only <case-id> ...] [--dry-run]
#
# Writes the gold labels of the 50 `independent_review` calibration cases of the workflow `temperspec`:
# 250 commands (50 cases, 5 criteria each), one per line of label-ir.tsv beside this script:
#
#   tempergraph evals label temperspec/independent_review/<case> --criterion <id> --expected <status> \
#     --reason '<reason>' --reviewer <reviewer>
#
# WHO RUNS IT: the owner himself, in his own terminal. A person writes gold labels (engine rule, JCL-B18):
# a label written by an agent stays a `candidate` and does not count, so no agent runs this without --dry-run.
#
# WHEN: only after (1) the cases are on trunk and (2) the installed and registered `temperspec` package
# points at them (`evals label` takes the registered workflow name and writes into that package), and
# after the owner has confirmed the rows of judge-calibration-ir-confirm.md. Run it from the repository root.
#
# TO CHANGE A LABEL: edit its line in label-ir.tsv (case, criterion, expected, reason; tab-separated) before
# running. To drop a case, delete its five lines. A case is `reviewed` only when all five labels are written.
#
# OPTIONS: --only <case-id> ...  label only these cases; --dry-run  print the commands and run none.
# The script stops at the first command that fails and names the case and criterion.
#
# NEXT: `tempergraph evals bar temperspec` (no model call), then the operator runs
# `tempergraph evals score temperspec independent_review --cap 12` (spends, cap 12 USD).
set -u

usage() { echo "usage: label-ir.sh <reviewer> [--only <case-id> ...] [--dry-run]" >&2; }

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
data="${LABEL_IR_TSV:-$here/label-ir.tsv}"
bin="${TEMPERGRAPH_BIN:-tempergraph}"
reviewer=""; have_reviewer=0; dry=0; only=(); in_only=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) dry=1; in_only=0 ;;
    --only) in_only=1 ;;
    -h|--help) usage; exit 0 ;;
    --*) echo "label-ir.sh: unknown option $arg" >&2; usage; exit 2 ;;
    *)
      if [ "$in_only" -eq 1 ]; then only+=("$arg")
      elif [ "$have_reviewer" -eq 0 ]; then reviewer="$arg"; have_reviewer=1
      else echo "label-ir.sh: unexpected argument $arg" >&2; usage; exit 2
      fi ;;
  esac
done

if [ -z "${reviewer//[[:space:]]/}" ]; then
  echo "label-ir.sh: the reviewer is empty; give your handle as the first argument" >&2; usage; exit 2
fi
if [ "$in_only" -eq 1 ] && [ "${#only[@]}" -eq 0 ]; then
  echo "label-ir.sh: --only needs at least one case id" >&2; exit 2
fi
if [ ! -r "$data" ]; then echo "label-ir.sh: cannot read $data" >&2; exit 2; fi

wanted() {
  [ "${#only[@]}" -eq 0 ] && return 0
  local c
  for c in "${only[@]}"; do [ "$c" = "$1" ] && return 0; done
  return 1
}

# every --only id must exist in the data file
if [ "${#only[@]}" -gt 0 ]; then
  for c in "${only[@]}"; do
    if ! cut -f1 "$data" | grep -qxF -- "$c"; then
      echo "label-ir.sh: case $c is not in $data" >&2; exit 2
    fi
  done
fi

count=0; lineno=0
while IFS=$'\t' read -r case_id criterion expected reason extra || [ -n "${case_id:-}" ]; do
  lineno=$((lineno + 1))
  case "$case_id" in ''|'#'*) continue ;; esac
  if [ -z "${criterion:-}" ] || [ -z "${expected:-}" ] || [ -z "${reason:-}" ] || [ -n "${extra:-}" ]; then
    echo "label-ir.sh: $data line $lineno: expected 4 tab-separated fields (case, criterion, expected, reason)" >&2
    echo "stopped after $count command(s)" >&2; exit 2
  fi
  wanted "$case_id" || continue
  cmd=("$bin" evals label "temperspec/independent_review/$case_id" --criterion "$criterion"
       --expected "$expected" --reason "$reason" --reviewer "$reviewer")
  if [ "$dry" -eq 1 ]; then
    printf '%q evals label %q --criterion %q --expected %q --reason %s --reviewer %q\n' \
      "$bin" "temperspec/independent_review/$case_id" "$criterion" "$expected" \
      "'${reason//\'/\'\\\'\'}'" "$reviewer"
  else
    if ! "${cmd[@]}" </dev/null; then
      echo "label-ir.sh: FAILED at case $case_id, criterion $criterion ($data line $lineno)" >&2
      echo "stopped after $count label(s) written; fix the cause and run again (a written label is confirmed, not doubled)" >&2
      exit 1
    fi
  fi
  count=$((count + 1))
done < "$data"

if [ "$dry" -eq 1 ]; then
  echo "dry run: $count command(s) printed, none run" >&2
else
  echo "$count label(s) written by reviewer $reviewer" >&2
  echo "next: tempergraph evals bar temperspec; then the operator runs: tempergraph evals score temperspec independent_review --cap 12" >&2
fi
