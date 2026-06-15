"""
OCR-based Action Grounding using Tesseract (Section 4.4, Visual Perception Module).
Primary grounding path: detects textual UI elements via Tesseract 5.3.1.
"""
import subprocess, re, os
import numpy as np


class OCRGrounder:
    """
    Tesseract OCR grounding strategy.
    Priority 1 in the hybrid grounding pipeline (OCR -> DINO+CLIP fallback).
    """

    def __init__(self, cfg: dict):
        self.version = cfg["grounding"]["tesseract_version"]
        self.lang    = cfg["grounding"]["tesseract_lang"]
        self.psm     = cfg["grounding"]["tesseract_psm"]

    def ground(self, action: dict, screenshot_path: str):
        """
        Locate a textual UI element on the screenshot.

        Returns [cx, cy] pixel coordinates if found, else None.
        """
        if not os.path.exists(screenshot_path):
            return None
        element = str(action.get("element", action.get("text", "")))
        if not element:
            return None
        try:
            import pytesseract
            from PIL import Image
            img  = Image.open(screenshot_path)
            data = pytesseract.image_to_data(
                img, lang=self.lang,
                config=f"--psm {self.psm}",
                output_type=pytesseract.Output.DICT)
            return self._find_text(data, element, img.size)
        except Exception:
            return None

    def _find_text(self, data: dict, query: str, img_size: tuple):
        """Find best-matching text box and return its centre coordinates."""
        query_lower = query.lower().strip()
        best_score  = 0
        best_coords = None

        for i, word in enumerate(data.get("text", [])):
            word_clean = str(word).lower().strip()
            if not word_clean:
                continue
            conf = int(data["conf"][i]) if str(data["conf"][i]).lstrip("-").isdigit() else 0
            if conf < 30:
                continue

            # Exact or substring match
            if query_lower in word_clean or word_clean in query_lower:
                score = conf + (100 if query_lower == word_clean else 50)
                if score > best_score:
                    x = data["left"][i] + data["width"][i]  // 2
                    y = data["top"][i]  + data["height"][i] // 2
                    best_score  = score
                    best_coords = [x, y]

        return best_coords
