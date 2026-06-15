#!/usr/bin/env bash
# run_evaluation.sh — Full ANDROR2 evaluation pipeline (RQ1)
# Usage: bash scripts/run_evaluation.sh [OPTIONS]
set -e

DATASET="data/augmented_benchmark/andror2_augmented.csv"
OUTPUT_DIR="results"
CONFIG="source_code/config/params.json"
BASELINES="recdroid,adbgpt,rebl,mobile_agent"

# Parse arguments
while [[ $# -gt 0 ]]; do
  case $1 in
    --dataset)   DATASET="$2";   shift 2 ;;
    --output)    OUTPUT_DIR="$2";shift 2 ;;
    --config)    CONFIG="$2";    shift 2 ;;
    --baselines) BASELINES="$2"; shift 2 ;;
    *) echo "Unknown arg: $1"; exit 1 ;;
  esac
done

mkdir -p "$OUTPUT_DIR"
echo "========================================"
echo "  BugReproAgent — Full Evaluation"
echo "  Dataset : $DATASET"
echo "  Output  : $OUTPUT_DIR"
echo "========================================"

# Step 1 — BugReproAgent (full pipeline)
echo ""
echo "[1/5] Running BugReproAgent (full pipeline)..."
python3 source_code/agent/bugreproagent.py \
  --mode full \
  --dataset "$DATASET" \
  --config  "$CONFIG" \
  --output  "$OUTPUT_DIR/bugreproagent_results.json"

# Step 2 — BugReproAgent ablation (no user reviews)
echo ""
echo "[2/5] Running BugReproAgent ablation (no user feedback)..."
python3 source_code/agent/bugreproagent.py \
  --mode full \
  --no_reviews \
  --dataset "$DATASET" \
  --config  "$CONFIG" \
  --output  "$OUTPUT_DIR/bugreproagent_ablation_results.json"

# Step 3 — Algorithm 1 validation (RQ2b)
echo ""
echo "[3/5] Validating Algorithm 1 linking quality (RQ2b)..."
python3 source_code/utils/review_linker.py \
  --validate \
  --gold_set data/annotation_gold_set/consensus_labels.csv \
  --tau_range 0.50,0.55,0.60,0.65,0.70,0.75 \
  > "$OUTPUT_DIR/algorithm1_validation.txt"

# Step 4 — Statistical tests
echo ""
echo "[4/5] Running statistical tests..."
python3 scripts/statistics/mcnemar_tests.py   > "$OUTPUT_DIR/table4_mcnemar.txt"
python3 scripts/statistics/wilcoxon_tests.py  > "$OUTPUT_DIR/tables6_8_wilcoxon.txt"
python3 scripts/statistics/friedman_test.py   > "$OUTPUT_DIR/table9_friedman.txt"
python3 scripts/statistics/wilson_ci.py       > "$OUTPUT_DIR/all_wilson_cis.txt"

# Step 5 — Figures
echo ""
echo "[5/5] Generating figures..."
python3 scripts/figures/fig15_nlp_quality.py
python3 scripts/figures/fig16_violin_survey.py
python3 scripts/figures/fig17_failure_taxonomy.py

echo ""
echo "========================================"
echo "  Evaluation complete. Results in: $OUTPUT_DIR/"
echo "========================================"
