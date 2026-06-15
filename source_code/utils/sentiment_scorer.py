"""
Sentiment Scoring: VADER-based ASS and Priority Score computation.
Implements Equations 6 and 7 from the paper.
"""
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


class SentimentScorer:
    """
    Implements ASS(B) = (1/N) * sum(S(r_i))   [Equation 6]
    and PS(B) = |ASS(B)| * W_impact            [Equation 7]
    """

    def __init__(self, cfg: dict):
        self.analyzer  = SentimentIntensityAnalyzer()
        self.w_impact  = cfg["priority"]["w_impact"]
        self.ps_thresh = cfg["priority"]["ps_thresholds"]

    def score_review(self, text: str) -> float:
        """Return VADER compound score for a single review."""
        return self.analyzer.polarity_scores(str(text))["compound"]

    def aggregate_sentiment(self, reviews: list) -> float:
        """
        Compute Aggregated Sentiment Score (ASS) for a set of reviews.
        Returns mean VADER compound score across all reviews.
        """
        if not reviews:
            return 0.0
        scores = [self.score_review(r.get("text","")) for r in reviews]
        return sum(scores) / len(scores)

    def classify_severity(self, bug_description: str,
                           trajectory_log: list = None) -> str:
        """
        Heuristic severity classification based on critical-path keywords.
        Returns one of: Blocker, Critical, Major, Minor.
        """
        desc   = (bug_description or "").lower()
        log    = " ".join([str(s) for s in (trajectory_log or [])]).lower()
        combined = desc + " " + log

        blocker_kw  = ["register", "login", "sign up", "sign in",
                       "checkout", "payment", "unable to access",
                       "cannot log", "app crash", "force close"]
        critical_kw = ["crash", "freeze", "download", "upload",
                       "data loss", "broken", "not working"]
        major_kw    = ["error", "fail", "wrong", "incorrect",
                       "missing", "doesn't work"]

        if any(kw in combined for kw in blocker_kw):
            return "Blocker"
        if any(kw in combined for kw in critical_kw):
            return "Critical"
        if any(kw in combined for kw in major_kw):
            return "Major"
        return "Minor"

    def priority_score(self, ass: float, severity: str) -> tuple:
        """
        Compute Priority Score (PS) and map to priority label.

        PS(B) = |ASS(B)| x W_impact  [Equation 7]

        Returns (ps_value, priority_label)
        """
        w   = self.w_impact.get(severity, 1.0)
        ps  = abs(ass) * w

        if ps >= self.ps_thresh["High"]:
            label = "High"
        elif ps >= self.ps_thresh["Medium"]:
            label = "Medium"
        else:
            label = "Low"

        return round(ps, 4), label
