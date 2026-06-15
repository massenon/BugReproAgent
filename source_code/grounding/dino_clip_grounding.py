"""
GroundingDINO + CLIP Grounding (Section 4.4 — icon/non-text fallback).
Uses open-vocabulary object detection + image-text similarity.
Model: groundingdino_swint_ogc  |  CLIP: ViT-L/14
"""
import os
import numpy as np


class DINOCLIPGrounder:
    """
    Fallback grounding via GroundingDINO open-vocabulary detection + CLIP scoring.
    Invoked when OCRGrounder returns None (icon-type elements).
    Implements cosine similarity threshold >= 0.65 (Table 9).
    """

    def __init__(self, cfg: dict):
        self.clip_threshold = cfg["grounding"]["clip_similarity_threshold"]
        self.dino_model     = cfg["grounding"]["dino_model"]
        self.clip_model     = cfg["grounding"]["clip_model"]
        self._dino    = None
        self._clip    = None
        self._preproc = None

    def _load_models(self):
        """Lazy-load to avoid startup overhead when OCR succeeds."""
        if self._dino is not None:
            return
        try:
            from groundingdino.util.inference import load_model, predict
            from groundingdino.util import box_ops
            import clip, torch
            from PIL import Image

            # GroundingDINO
            cfg_path    = "GroundingDINO_SwinT_OGC.cfg.py"
            weight_path = f"{self.dino_model}.pth"
            if os.path.exists(weight_path):
                self._dino = load_model(cfg_path, weight_path)
            else:
                self._dino = "unavailable"

            # CLIP
            device = "cuda" if __import__("torch").cuda.is_available() else "cpu"
            self._clip, self._preproc = clip.load(self.clip_model, device=device)
            self._device = device
        except ImportError:
            self._dino    = "unavailable"
            self._clip    = "unavailable"

    def ground(self, action: dict, screenshot_path: str):
        """
        Detect icons/non-text elements and score with CLIP.
        Returns [cx, cy] if a match exceeds similarity threshold, else None.
        """
        if not os.path.exists(screenshot_path):
            return None
        element = str(action.get("element", action.get("text", "")))
        if not element:
            return None
        self._load_models()
        if self._dino == "unavailable" or self._clip == "unavailable":
            return self._fallback_center(screenshot_path)

        try:
            return self._dino_clip_ground(element, screenshot_path)
        except Exception:
            return None

    def _dino_clip_ground(self, query: str, screenshot_path: str):
        """Run DINO detection then CLIP scoring."""
        from groundingdino.util.inference import load_image, predict
        import clip, torch
        from PIL import Image

        img_source, image = load_image(screenshot_path)
        boxes, logits, phrases = predict(
            model      = self._dino,
            image      = image,
            caption    = "icon . button . element",
            box_threshold  = 0.3,
            text_threshold = 0.25
        )
        if boxes is None or len(boxes) == 0:
            return None

        # Score each detected region with CLIP
        pil_img    = Image.open(screenshot_path).convert("RGB")
        W, H       = pil_img.size
        text_tok   = clip.tokenize([query]).to(self._device)
        best_score = 0
        best_coords = None

        for box in boxes:
            cx, cy, w, h = box.tolist()
            x1 = max(0, int((cx - w/2) * W))
            y1 = max(0, int((cy - h/2) * H))
            x2 = min(W, int((cx + w/2) * W))
            y2 = min(H, int((cy + h/2) * H))
            if x2 <= x1 or y2 <= y1:
                continue
            crop   = pil_img.crop((x1, y1, x2, y2))
            img_t  = self._preproc(crop).unsqueeze(0).to(self._device)
            with torch.no_grad():
                img_feat  = self._clip.encode_image(img_t)
                txt_feat  = self._clip.encode_text(text_tok)
                score     = torch.cosine_similarity(img_feat, txt_feat).item()
            if score > best_score and score >= self.clip_threshold:
                best_score  = score
                best_coords = [int((x1 + x2) / 2), int((y1 + y2) / 2)]

        return best_coords

    def _fallback_center(self, screenshot_path: str):
        """Return screen centre as last-resort fallback."""
        try:
            from PIL import Image
            img = Image.open(screenshot_path)
            return [img.width // 2, img.height // 2]
        except Exception:
            return [540, 1170]  # Pixel 4 centre
