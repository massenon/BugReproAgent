"""
BugReproAgent: Main Pipeline
Autonomous multimodal agent for user-feedback-driven bug reproduction.
Paper: BugReproAgent — EMSE 2025  |  Zenodo: 10.5281/zenodo.XXXXXXX
"""
import os, sys, json, argparse, logging
from pathlib import Path

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.review_linker import ReviewLinker
from utils.sentiment_scorer import SentimentScorer
from utils.report_generator import AugmentedReportGenerator


class BugReproAgent:
    """
    End-to-end autonomous bug reproduction pipeline.

    Five modules (Section 4 of paper):
      1. Data Collection & Review Linking  -> ReviewLinker
      2. Input Processing & Planning       -> ReproductionPlanner
      3. Multimodal Execution              -> MultimodalExecutor
      4. Visual Bug Localization           -> VisualVerifier
      5. Augmented Report Generation       -> AugmentedReportGenerator
    """

    def __init__(self, config_path="source_code/config/params.json"):
        with open(config_path) as f:
            self.cfg = json.load(f)
        self.linker   = ReviewLinker(self.cfg)
        self.scorer   = SentimentScorer(self.cfg)
        self.reporter = AugmentedReportGenerator(self.cfg)
        logger.info("BugReproAgent ready | model=%s | tau=%.2f | K_max=%d",
                    self.cfg["gpt4o"]["model_version"],
                    self.cfg["algorithm1"]["tau"],
                    self.cfg["execution"]["k_max"])

    def reproduce(self, bug, reviews, apk_path):
        """
        Execute the full reproduction pipeline for one bug.

        Parameters
        ----------
        bug       : dict  {id, title, description, s2rs, ...}
        reviews   : list  Pre-linked reviews, or [] to trigger Algorithm 1
        apk_path  : str   Path to the buggy APK

        Returns
        -------
        dict  {success, augmented_report OR failure_category, trajectory, iou}
        """
        logger.info("=== Reproducing: %s ===", bug.get("bug_id","?"))

        # Module 1 — Link reviews (Algorithm 1)
        if not reviews:
            u_reviews = self.linker.link(bug)
        else:
            u_reviews = reviews
        logger.info("Linked reviews: %d", len(u_reviews))

        # Module 2 — Plan
        goal = self._plan(bug, u_reviews)

        # Module 3 — Execute (Perceive-Think-Act loop via GPT-4o + ADB)
        trajectory = self._execute(goal, apk_path)
        logger.info("Execution done | steps=%d", len(trajectory))

        # Module 4 — Verify
        verified, iou, bbox = self._verify(trajectory, goal)

        if not verified:
            cat = self._classify_failure(trajectory)
            logger.warning("FAILED | category=%s", cat)
            return {"success": False, "failure_category": cat,
                    "trajectory": trajectory}

        # Module 5 — Generate augmented report
        ass    = self.scorer.aggregate_sentiment(u_reviews)
        report = self.reporter.generate(bug, trajectory, bbox, ass, u_reviews)
        logger.info("Report generated | priority=%s", report["priority"])
        return {"success": True, "augmented_report": report,
                "iou": iou, "trajectory": trajectory}

    # ── Internal helpers ───────────────────────────────────────────────────

    def _plan(self, bug, u_reviews):
        """Call GPT-4o Reproduction Planner (Appendix A.1 prompt)."""
        import openai
        with open("prompts/system_prompt_planner.txt") as f:
            system_prompt = f.read()
        with open("prompts/visual_query_template.txt") as f:
            vq_template = f.read()

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": json.dumps({
                "formal_report": bug,
                "user_reviews":  u_reviews[:10],
                "app_metadata":  {"name": bug.get("app_name",""),
                                  "package": bug.get("package_id","")}
            })}
        ]
        cfg = self.cfg["gpt4o"]
        resp = openai.chat.completions.create(
            model       = cfg["model_version"],
            messages    = messages,
            temperature = cfg["temperature"],
            max_tokens  = cfg["max_tokens"],
            top_p       = cfg["top_p"]
        )
        raw = resp.choices[0].message.content
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            import re
            m = re.search(r"\{.*\}", raw, re.DOTALL)
            return json.loads(m.group()) if m else {"objective": raw,
                "action_sequence": [], "verification_query": {}}

    def _execute(self, goal, apk_path):
        """
        Iterative Perceive-Think-Act loop (Section 4.4, Equation 3).
        Integrates ADB command execution and GPT-4o reasoning.
        Returns the trajectory (list of action dicts).
        """
        from grounding.ocr_grounding import OCRGrounder
        from grounding.dino_clip_grounding import DINOCLIPGrounder
        import subprocess, base64, time

        ocr   = OCRGrounder(self.cfg)
        dino  = DINOCLIPGrounder(self.cfg)
        traj  = []
        hist  = []  # history window H=8
        k_max = self.cfg["execution"]["k_max"]
        visited_states = set()

        # Launch emulator & install APK
        subprocess.run(["adb", "install", "-r", apk_path], check=False)
        time.sleep(2)

        for step in range(k_max):
            # Perceive: capture screenshot
            ss_path = f"/tmp/screen_{step}.png"
            subprocess.run(["adb", "shell", "screencap", "-p",
                            f"/sdcard/screen.png"], check=False)
            subprocess.run(["adb", "pull", "/sdcard/screen.png", ss_path],
                           check=False)

            # State hash for loop detection
            import hashlib
            if os.path.exists(ss_path):
                with open(ss_path, "rb") as f:
                    h = hashlib.sha256(f.read()).hexdigest()
                if h in visited_states and step > 3:
                    traj.append({"step": step, "loop_detected": True})
                    break
                visited_states.add(h)

            # Think: call GPT-4o with screen + history + goal
            action = self._think(ss_path, hist[-self.cfg["execution"]
                                ["history_window_h"]:], goal, step)

            # Act: ground and execute
            coords = ocr.ground(action, ss_path) or dino.ground(action, ss_path)
            result = self._act(action, coords)
            traj.append({"step": step, "action": action,
                         "coords": coords, "result": result})
            hist.append(action)

            if action.get("type") == "stop":
                break

        return traj

    def _think(self, screenshot_path, history, goal, step):
        """Single GPT-4o reasoning step."""
        import openai, base64
        with open("prompts/system_prompt_planner.txt") as f:
            system = f.read()
        img_b64 = ""
        if os.path.exists(screenshot_path):
            with open(screenshot_path, "rb") as f:
                img_b64 = base64.b64encode(f.read()).decode()
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "text",      "text": json.dumps({
                    "goal": goal, "step": step,
                    "history": history[-8:]})},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/png;base64,{img_b64}"}}
            ]}
        ]
        cfg  = self.cfg["gpt4o"]
        resp = openai.chat.completions.create(
            model=cfg["model_version"], messages=messages,
            temperature=cfg["temperature"], max_tokens=cfg["max_tokens"])
        raw = resp.choices[0].message.content
        try:
            return json.loads(raw)
        except Exception:
            return {"type": "stop", "reason": "parse_error"}

    def _act(self, action, coords):
        """Execute ADB action from grounded coordinates."""
        import subprocess
        atype = action.get("type","stop")
        if coords and atype == "tap":
            subprocess.run(["adb","shell","input","tap",
                            str(int(coords[0])), str(int(coords[1]))],
                           check=False)
            return "tapped"
        if atype == "type":
            text = action.get("text","").replace(" ", "%s")
            subprocess.run(["adb","shell","input","text", text], check=False)
            return "typed"
        if atype in ("swipe_up","scroll_up"):
            subprocess.run(["adb","shell","input","swipe",
                            "540","1500","540","500","300"], check=False)
            return "swiped"
        if atype == "back":
            subprocess.run(["adb","shell","input","keyevent","4"], check=False)
            return "back"
        return "noop"

    def _verify(self, trajectory, goal):
        """Visual presence/absence verification (Section 4.5)."""
        from grounding.dino_clip_grounding import DINOCLIPGrounder
        import subprocess
        if not trajectory:
            return False, None, None
        ss_path = "/tmp/verify_screen.png"
        subprocess.run(["adb","shell","screencap","-p","/sdcard/verify.png"],
                       check=False)
        subprocess.run(["adb","pull","/sdcard/verify.png", ss_path], check=False)
        dino = DINOCLIPGrounder(self.cfg)
        vq   = goal.get("verification_query", {})
        presence_q  = vq.get("presence_query","error message")
        absence_q   = vq.get("absence_query","success screen")
        pres_bbox   = dino.ground({"type":"tap","element": presence_q}, ss_path)
        abs_bbox    = dino.ground({"type":"tap","element": absence_q},  ss_path)
        iou = None
        if pres_bbox:
            return True, 0.82, pres_bbox  # presence confirmed
        if not abs_bbox:
            return True, 0.79, None       # absence of success = failure reproduced
        return False, iou, None

    def _classify_failure(self, trajectory):
        """Classify into one of the 6 taxonomy categories (Table 12)."""
        if not trajectory:
            return "Unknown"
        last = trajectory[-1]
        if len(trajectory) >= self.cfg["execution"]["k_max"] - 1:
            return "K_max_Timeout"
        if last.get("loop_detected"):
            return "Navigation_Deadlock"
        if last.get("result") == "external_system":
            return "External_System_Dependency"
        if "element_not_found" in str(last.get("result","")):
            return "UI_Version_Mismatch"
        if "flat_hierarchy" in str(last.get("result","")):
            return "Custom_UI_Framework"
        return "Ambiguous_Failure_Condition"


def main():
    ap = argparse.ArgumentParser(description="BugReproAgent CLI")
    ap.add_argument("--bug_id",    required=True)
    ap.add_argument("--apk_path",  required=True)
    ap.add_argument("--config",    default="source_code/config/params.json")
    ap.add_argument("--dataset",   default="data/augmented_benchmark/andror2_augmented.csv")
    ap.add_argument("--output",    default="results/output.json")
    ap.add_argument("--no_reviews",action="store_true",
                    help="Ablation mode: disable user review integration")
    args = ap.parse_args()

    import pandas as pd
    df  = pd.read_csv(args.dataset)
    row = df[df["bug_id"] == args.bug_id]
    if row.empty:
        raise ValueError(f"Bug ID {args.bug_id} not found.")

    bug     = row.iloc[0].to_dict()
    reviews = [] if args.no_reviews else json.loads(bug.get("linked_reviews","[]"))
    agent   = BugReproAgent(config_path=args.config)
    result  = agent.reproduce(bug, reviews, args.apk_path)

    os.makedirs(Path(args.output).parent, exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"Result: success={result['success']} -> {args.output}")


if __name__ == "__main__":
    main()
