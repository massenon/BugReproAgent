# BugReproAgent — Replication Package

**Paper:** BugReproAgent: An Autonomous Multimodal Agent for User-Feedback-Driven  
Bug Reproduction and Augmented Reporting  
**Venue:** Empirical Software Engineering (EMSE) — Springer  
**Zenodo DOI:** 10.5281/zenodo.XXXXXXX  
**GitHub:** https://github.com/YOUR_USERNAME/BugReproAgent

---

## Package Contents

```
BugReproAgent-Replication/
├── README.md                          ← This file
├── LICENSE.txt                        ← MIT License
├── CITATION.bib                       ← BibTeX citation
├── requirements.txt                   ← Python dependencies
├── environment.yml                    ← Conda environment spec
├── docker/
│   └── Dockerfile                     ← One-command reproducibility
│
├── source_code/                       ← Full BugReproAgent implementation
│   ├── agent/
│   │   ├── bugreproagent.py           ← Main agent pipeline
│   │   ├── planner.py                 ← Reproduction Planner module
│   │   ├── executor.py                ← Multimodal Execution module
│   │   └── verifier.py                ← Visual Bug Localization module
│   ├── grounding/
│   │   ├── ocr_grounding.py           ← Tesseract OCR grounding
│   │   ├── dino_clip_grounding.py     ← GroundingDINO + CLIP grounding
│   │   └── action_space.py            ← ADB action space definitions
│   ├── utils/
│   │   ├── review_linker.py           ← Algorithm 1 implementation
│   │   ├── sentiment_scorer.py        ← VADER sentiment scoring (ASS, PS)
│   │   ├── report_generator.py        ← Augmented report generation
│   │   └── version_filter.py          ← 180-day temporal filter
│   └── config/
│       └── params.json                ← All hyperparameters (Table 9)
│
├── prompts/                           ← Appendix A — GPT-4o Prompts (Verbatim)
│   ├── system_prompt_planner.txt      ← Reproduction Planner system prompt
│   ├── visual_query_template.txt      ← Visual Query Formulation template
│   └── gpt4o_api_params.json          ← API parameters (model, temp, etc.)
│
├── data/
│   ├── augmented_benchmark/
│   │   ├── andror2_augmented.csv      ← 90 ANDROR2 reports + linked reviews
│   │   ├── andror2_augmented.json     ← Same data in JSON format
│   │   └── README_benchmark.md        ← Dataset documentation
│   ├── annotation_gold_set/
│   │   ├── algorithm1_gold_100.csv    ← 100-pair human-annotated gold set
│   │   ├── annotator_A_labels.csv     ← Annotator A raw labels
│   │   ├── annotator_B_labels.csv     ← Annotator B raw labels
│   │   └── consensus_labels.csv       ← Consensus labels after adjudication
│   └── user_reviews_sample/
│       └── reviews_sample_10apps.csv  ← Sample reviews (10 apps, ~5k reviews)
│
├── augmented_reports/
│   └── successfully_reproduced/       ← 56 augmented reports (JSON + HTML)
│       ├── report_001_QuickShop.json
│       ├── report_001_QuickShop.html
│       └── [... 54 additional reports ...]
│
├── survey/
│   ├── instrument/
│   │   ├── survey_questionnaire.pdf   ← Appendix B — Full survey instrument
│   │   └── consent_form.pdf           ← Participant consent form
│   ├── responses/
│   │   └── survey_responses_anon.csv  ← Anonymized raw responses (N=25)
│   └── consent/
│       └── consent_procedure.md       ← De-briefing and consent procedure
│
├── annotation/
│   ├── algorithm1_guidelines/
│   │   ├── annotation_guidelines.pdf  ← Appendix C — Full annotation guide
│   │   ├── calibration_examples.csv   ← 5 calibration examples
│   │   └── annotation_schema.json     ← Label schema (Relevant/Partial/Irrel.)
│   └── bounding_box_guidelines/
│       ├── iou_annotation_protocol.md ← IoU bounding box protocol
│       └── iou_ground_truth.csv       ← 35 annotated bounding boxes
│
├── scripts/
│   ├── run_evaluation.sh              ← Full evaluation pipeline
│   ├── run_single_bug.sh              ← Reproduce a single bug
│   ├── figures/
│   │   ├── fig15_nlp_quality.py       ← Figure 15: NLP quality metrics
│   │   ├── fig16_violin_survey.py     ← Figure 16: Developer survey violins
│   │   └── fig17_failure_taxonomy.py  ← Figure 17: Failure taxonomy
│   └── statistics/
│       ├── mcnemar_tests.py           ← McNemar tests for Table 4
│       ├── wilcoxon_tests.py          ← Wilcoxon tests for Tables 6, 8
│       ├── friedman_test.py           ← Friedman test for Table 9
│       └── wilson_ci.py               ← Wilson CIs for all success rates
│
└── docs/
    ├── SETUP.md                       ← Step-by-step setup guide
    ├── REPRODUCTION.md                ← How to reproduce all results
    └── TROUBLESHOOTING.md             ← Common issues and fixes
```

---

## Quick Start (< 2 Hours from Clone to Results)

### Option 1: Docker (Recommended)
```bash
git clone https://github.com/YOUR_USERNAME/BugReproAgent.git
cd BugReproAgent
docker build -t bugreproagent -f docker/Dockerfile .
docker run -it --env OPENAI_API_KEY=your_key bugreproagent
```

### Option 2: Conda Environment
```bash
git clone https://github.com/YOUR_USERNAME/BugReproAgent.git
cd BugReproAgent
conda env create -f environment.yml
conda activate bugreproagent
pip install -r requirements.txt
```

### Option 3: pip only
```bash
pip install -r requirements.txt
export OPENAI_API_KEY=your_openai_api_key
```

---

## Reproducing the Main Results

### Step 1 — Reproduce a Single Bug (Smoke Test)
```bash
python source_code/agent/bugreproagent.py \
    --bug_id ANDROR2-QS-123 \
    --apk_path data/apks/QuickShop_v2.3.1.apk \
    --config source_code/config/params.json
```

### Step 2 — Full ANDROR2 Evaluation (RQ1)
```bash
bash scripts/run_evaluation.sh \
    --dataset data/augmented_benchmark/andror2_augmented.csv \
    --output results/rq1_results.csv \
    --baselines all
```

### Step 3 — Ablation Study (RQ2a)
```bash
python source_code/agent/bugreproagent.py \
    --mode ablation \
    --no_reviews \
    --dataset data/augmented_benchmark/andror2_augmented.csv
```

### Step 4 — Algorithm 1 Validation (RQ2b)
```bash
python source_code/utils/review_linker.py \
    --validate \
    --gold_set data/annotation_gold_set/consensus_labels.csv \
    --tau_range 0.50,0.55,0.60,0.65,0.70,0.75
```

### Step 5 — Reproduce All Figures
```bash
python scripts/figures/fig15_nlp_quality.py
python scripts/figures/fig16_violin_survey.py
python scripts/figures/fig17_failure_taxonomy.py
```

---

## System Requirements

| Component        | Requirement                          |
|-----------------|--------------------------------------|
| Python          | 3.10 or higher                       |
| GPU (optional)  | NVIDIA GPU with ≥ 8GB VRAM           |
| CPU-only        | Supported (slower GroundingDINO)     |
| RAM             | ≥ 16 GB                              |
| Disk            | ≥ 20 GB free                         |
| OS              | Ubuntu 20.04/22.04, macOS 12+        |
| Android Emulator| Android SDK 31 (API level 31)        |

---

## API Key Configuration

```bash
# Required
export OPENAI_API_KEY=sk-...

# Verify
python -c "import openai; print('API key valid')"
```

---

## Citation

```bibtex
@article{massenon2025bugreproagent,
  title   = {BugReproAgent: An Autonomous Multimodal Agent for
             User-Feedback-Driven Bug Reproduction and Augmented Reporting},
  author  = {Massenon, R. and Gambo, I. and Khan, J.A.},
  journal = {Empirical Software Engineering},
  year    = {2025},
  doi     = {10.5281/zenodo.XXXXXXX}
}
```

---

## License

MIT License — see LICENSE.txt

---

*Replication package version 1.0 | Generated June 2025*
