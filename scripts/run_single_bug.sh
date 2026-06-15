#!/usr/bin/env bash
# run_single_bug.sh — Reproduce a single ANDROR2 bug (smoke test)
# Usage: bash scripts/run_single_bug.sh --bug_id ANDROR2-001 --apk_path /path/to/app.apk
set -e

BUG_ID="ANDROR2-001"
APK_PATH=""
CONFIG="source_code/config/params.json"
OUTPUT="results/single_bug_output.json"

while [[ $# -gt 0 ]]; do
  case $1 in
    --bug_id)   BUG_ID="$2";   shift 2 ;;
    --apk_path) APK_PATH="$2"; shift 2 ;;
    --config)   CONFIG="$2";   shift 2 ;;
    --output)   OUTPUT="$2";   shift 2 ;;
    *) echo "Unknown: $1"; exit 1 ;;
  esac
done

if [ -z "$APK_PATH" ]; then
  echo "ERROR: --apk_path is required"
  echo "Usage: bash scripts/run_single_bug.sh --bug_id ANDROR2-001 --apk_path app.apk"
  exit 1
fi

echo "Reproducing bug: $BUG_ID"
echo "APK:             $APK_PATH"

# Check emulator is running
if ! adb devices | grep -q "emulator"; then
  echo "WARNING: No emulator detected. Start AVD first:"
  echo "  emulator -avd Pixel_4_API_31 &"
  echo "  adb wait-for-device"
fi

python3 source_code/agent/bugreproagent.py \
  --bug_id   "$BUG_ID" \
  --apk_path "$APK_PATH" \
  --config   "$CONFIG" \
  --output   "$OUTPUT"

echo ""
echo "Result saved to: $OUTPUT"
cat "$OUTPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); \
  print(f\"Success: {d.get('success')}\"); \
  r=d.get('augmented_report',{}); \
  print(f\"Priority: {r.get('priority','N/A')}\") if d.get('success') \
  else print(f\"Failure: {d.get('failure_category','Unknown')}\") "
