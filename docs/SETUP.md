# Setup Guide — BugReproAgent

## Prerequisites

### 1. Python 3.10+
```bash
python --version   # must be >= 3.10
```

### 2. Android SDK & Emulator
```bash
# Download Android Studio: https://developer.android.com/studio
# Or install command-line tools only:
sdkmanager "platform-tools" "emulator" "system-images;android-31;google_apis;x86_64"

# Create AVD
avdmanager create avd -n Pixel_4_API_31 \
  -k "system-images;android-31;google_apis;x86_64" \
  --device pixel_4

# Start emulator
emulator -avd Pixel_4_API_31 -no-audio -no-window &
adb wait-for-device
```

### 3. Tesseract OCR 5.x
```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr tesseract-ocr-eng

# macOS
brew install tesseract

# Verify
tesseract --version   # must be >= 5.0
```

### 4. Python Dependencies
```bash
pip install -r requirements.txt --break-system-packages
```

### 5. GroundingDINO (optional — used as DINO+CLIP fallback grounding)
```bash
pip install groundingdino-py
# Download weights:
wget -q https://github.com/IDEA-Research/GroundingDINO/releases/download/v0.1.0-alpha/groundingdino_swint_ogc.pth
```

### 6. CLIP
```bash
pip install git+https://github.com/openai/CLIP.git
```

### 7. API Key
```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY=sk-...
```

## Verify Installation
```bash
python -c "
import openai, vaderSentiment, pytesseract
from sentence_transformers import SentenceTransformer
print('All core dependencies OK')
print('Tesseract:', pytesseract.get_tesseract_version())
"
```

## Quick Test (no APK needed)
```bash
# Run Algorithm 1 validation (no emulator required)
python source_code/utils/review_linker.py \
  --validate \
  --gold_set data/annotation_gold_set/consensus_labels.csv

# Run statistics reproduction (no emulator required)
python scripts/statistics/mcnemar_tests.py
python scripts/statistics/wilson_ci.py

# Generate figures (no emulator required)
python scripts/figures/fig17_failure_taxonomy.py
```
