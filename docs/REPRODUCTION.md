# Reproducibility Guide — BugReproAgent

## Reproducing Paper Results Without an Android Emulator

The following results can be reproduced WITHOUT a live Android emulator,
using only the pre-computed data in this package:

| Paper Table/Figure | Script                                    | Emulator needed? |
|--------------------|-------------------------------------------|-----------------|
| Table 4 (RQ1 McNemar) | scripts/statistics/mcnemar_tests.py   | No              |
| Table 5 (RQ2a ablation) | scripts/statistics/mcnemar_tests.py | No              |
| Table 6 (NLP metrics) | scripts/statistics/wilcoxon_tests.py  | No              |
| Table 9 (Friedman) | scripts/statistics/friedman_test.py       | No              |
| All Wilson CIs    | scripts/statistics/wilson_ci.py            | No              |
| Figure 15 (NLP quality) | scripts/figures/fig15_nlp_quality.py | No              |
| Figure 16 (Survey violin) | scripts/figures/fig16_violin_survey.py | No          |
| Figure 17 (Failure taxonomy) | scripts/figures/fig17_failure_taxonomy.py | No   |
| Algorithm 1 validation | source_code/utils/review_linker.py --validate | No    |

## Reproducing Live Reproduction Experiments (Emulator Required)

```bash
# 1. Start emulator
emulator -avd Pixel_4_API_31 -no-audio &
adb wait-for-device

# 2. Set API key
export OPENAI_API_KEY=sk-your-key-here

# 3. Run full evaluation (estimates: ~4h, ~$40 API cost for all 90 bugs)
bash scripts/run_evaluation.sh \
  --dataset data/augmented_benchmark/andror2_augmented.csv \
  --output  results/

# 4. Quick smoke test (1 bug, ~5 min)
bash scripts/run_single_bug.sh \
  --bug_id   ANDROR2-001 \
  --apk_path /path/to/QuickShop.apk
```

## Expected Outputs

After running `bash scripts/run_evaluation.sh`:

```
results/
  bugreproagent_results.json          # 56 successful reproductions
  bugreproagent_ablation_results.json # No-feedback ablation
  algorithm1_validation.txt           # P=0.83, R=0.79, F1=0.81
  table4_mcnemar.txt                  # RQ1 statistics
  tables6_8_wilcoxon.txt              # RQ3/RQ4 NLP statistics
  table9_friedman.txt                 # RQ5 survey statistics
  all_wilson_cis.txt                  # All confidence intervals
  figures/
    fig15_nlp_quality.png             # 300 DPI
    fig16_violin_survey.png           # 300 DPI
    fig17_failure_taxonomy.png        # 300 DPI
```
