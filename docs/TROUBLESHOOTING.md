# Troubleshooting — BugReproAgent

## Common Issues

### 1. `adb: command not found`
Install Android SDK platform-tools and add to PATH:
```bash
export PATH=$PATH:/path/to/android-sdk/platform-tools
```

### 2. Tesseract not found / wrong version
```bash
# Ubuntu
sudo apt-get install tesseract-ocr
# Check version (needs >= 5.0)
tesseract --version
```

### 3. OpenAI API key not set
```bash
export OPENAI_API_KEY=sk-your-key-here
# Or add to .env file
```

### 4. GroundingDINO import error
GroundingDINO is optional. The agent uses OCR as primary grounding.
To install:
```bash
pip install groundingdino-py
```

### 5. Out of memory on GPU
The agent runs on CPU by default. To use GPU:
```bash
export CUDA_VISIBLE_DEVICES=0
```

### 6. Emulator fails to start
```bash
# Check KVM availability (Linux)
ls -la /dev/kvm

# Use software rendering if KVM unavailable
emulator -avd Pixel_4_API_31 -accel off
```

### 7. APK installation fails
```bash
# Enable developer mode on emulator
adb shell settings put global development_settings_enabled 1
adb install -r -t your_app.apk
```

## Getting Help

Open an issue at: https://github.com/YOUR_USERNAME/BugReproAgent/issues
