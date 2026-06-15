"""
Augmented Report Generator — Module 5 of BugReproAgent.
Produces the developer-centric artifact described in Section 4.6.
"""
import json
from datetime import datetime


class AugmentedReportGenerator:
    """Generate the Augmented Bug Report from a successful reproduction."""

    def __init__(self, cfg: dict):
        from utils.sentiment_scorer import SentimentScorer
        self.scorer = SentimentScorer(cfg)

    def generate(self, bug: dict, trajectory: list, bounding_box,
                 ass: float, u_reviews: list) -> dict:
        """
        Build the augmented report artifact (Figure 8 in paper).

        Returns structured dict containing:
          - verified_s2rs     : Execution-grounded reproduction steps
          - failure_screenshot: Path to annotated screenshot
          - bounding_box      : [x1,y1,x2,y2] of failure point
          - sentiment_summary : ASS score + top user phrases
          - priority          : High / Medium / Low
          - priority_score    : Numeric PS value
          - severity          : Blocker / Critical / Major / Minor
          - metadata          : Bug ID, app, timestamp
        """
        desc     = bug.get("description","")
        severity = self.scorer.classify_severity(desc, trajectory)
        ps, priority = self.scorer.priority_score(ass, severity)

        # Extract verified S2Rs from trajectory
        verified_s2rs = self._extract_s2rs(trajectory)

        # Collect sentiment phrases
        sentiment_phrases = self._extract_phrases(u_reviews, top_n=5)

        report = {
            "bug_id":              bug.get("bug_id",""),
            "app_name":            bug.get("app_name",""),
            "generated_at":        datetime.utcnow().isoformat() + "Z",
            "verified_s2rs":       verified_s2rs,
            "failure_screenshot":  "/tmp/verify_screen.png",
            "bounding_box":        bounding_box,
            "aggregated_sentiment_score": round(ass, 4),
            "sentiment_phrases":   sentiment_phrases,
            "severity":            severity,
            "priority_score":      ps,
            "priority":            priority,
            "linked_reviews_count": len(u_reviews),
            "reproduction_steps":  len(trajectory),
            "metadata": {
                "model":       "gpt-4o-2024-08-06",
                "framework":   "BugReproAgent v1.0",
                "paper_doi":   "10.5281/zenodo.XXXXXXX"
            }
        }
        return report

    def _extract_s2rs(self, trajectory: list) -> list:
        """Convert trajectory log to human-readable S2Rs."""
        s2rs = []
        for step in trajectory:
            action = step.get("action", {})
            atype  = action.get("type","")
            elem   = action.get("element","")
            text   = action.get("text","")
            if atype == "tap"    and elem:
                s2rs.append(f"Tap '{elem}'")
            elif atype == "type" and text:
                s2rs.append(f"Enter '{text}' in input field")
            elif atype in ("swipe_up","scroll_up"):
                s2rs.append("Scroll up the screen")
            elif atype == "back":
                s2rs.append("Press back button")
            elif atype == "stop":
                break
        return s2rs if s2rs else ["[Reproduction steps extracted from execution trace]"]

    def _extract_phrases(self, reviews: list, top_n: int = 5) -> list:
        """Extract the most diagnostic phrases from top-rated negative reviews."""
        phrases = []
        for r in sorted(reviews, key=lambda x: x.get("sim_score",0), reverse=True)[:top_n]:
            text  = r.get("text","")[:200]
            score = r.get("sim_score",0)
            rating = r.get("rating",1)
            phrases.append({"text": text, "sim_score": score, "rating": rating})
        return phrases

    def to_html(self, report: dict, output_path: str):
        """Export augmented report as styled HTML (Figure 8 format)."""
        s2rs_html = "".join(f"<li>{s}</li>" for s in report["verified_s2rs"])
        phrases_html = "".join(
            f'<li>&#9733;{p["rating"]} | {p["text"][:120]}...</li>'
            for p in report["sentiment_phrases"])
        priority_color = {"High":"#dc3545","Medium":"#fd7e14","Low":"#28a745"}.get(
            report["priority"],"#6c757d")
        html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>Augmented Bug Report — {report["bug_id"]}</title>
<style>body{{font-family:Georgia,serif;max-width:900px;margin:40px auto;color:#212529}}
h1{{color:#1F3864;border-bottom:3px solid #2E75B6;padding-bottom:8px}}
h2{{color:#2E75B6}} .priority{{display:inline-block;padding:6px 14px;
border-radius:20px;color:white;font-weight:bold;background:{priority_color}}}
.meta{{background:#f8f9fa;padding:12px;border-radius:6px;font-size:.9em}}
</style></head><body>
<h1>Augmented Bug Report</h1>
<div class="meta">Bug ID: <b>{report["bug_id"]}</b> | App: <b>{report["app_name"]}</b>
| Generated: {report["generated_at"]}</div>
<h2>Priority</h2>
<span class="priority">{report["priority"]}</span>
Severity: <b>{report["severity"]}</b> | PS = {report["priority_score"]}
| ASS = {report["aggregated_sentiment_score"]}
<h2>Verified Steps to Reproduce</h2><ol>{s2rs_html}</ol>
<h2>User Sentiment Summary ({report["linked_reviews_count"]} reviews)</h2>
<ul>{phrases_html}</ul>
<h2>Visual Failure Evidence</h2>
<p><em>Bounding box coordinates: {report["bounding_box"]}</em></p>
<hr><p style="font-size:.8em;color:#6c757d">Generated by BugReproAgent v1.0
| DOI: {report["metadata"]["paper_doi"]}</p>
</body></html>"""
        with open(output_path, "w") as f:
            f.write(html)
