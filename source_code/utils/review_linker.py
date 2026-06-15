"""
Algorithm 1: Heuristic-Based Matching and Linking of User Reviews to Bug Reports.
Dual-channel TF-IDF + Sentence-BERT pipeline.  tau* = 0.65 (Table 10 in paper).
"""
import re, json
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from datetime import datetime, timedelta


class ReviewLinker:
    """
    Algorithm 1 implementation (Section 4.2.4).

    Validation: P=0.83, R=0.79, F1=0.81, AUC-PR=0.85 at tau*=0.65
    Inter-rater kappa=0.76 on 100-pair human-annotated gold set.
    """

    def __init__(self, cfg: dict):
        self.tau          = cfg["algorithm1"]["tau"]
        self.filter_days  = cfg["algorithm1"]["temporal_filter_days"]
        self.max_reviews  = cfg["algorithm1"]["max_reviews_per_bug"]
        self.tfidf        = TfidfVectorizer(
                                max_features=cfg["algorithm1"]["tfidf_max_features"],
                                stop_words="english", ngram_range=(1, 2))
        self.sbert        = SentenceTransformer(cfg["algorithm1"]["sbert_model"])
        self._fitted      = False

    # ── Public API ────────────────────────────────────────────────────────

    def link(self, bug: dict, reviews_df: pd.DataFrame = None) -> list:
        """
        Link reviews to a formal bug report.

        Parameters
        ----------
        bug         : dict  {bug_id, title, description, s2rs, apk_version_date}
        reviews_df  : DataFrame with columns [text, rating, date]
                      If None, loads from data/user_reviews_sample/

        Returns
        -------
        list of dicts  [{text, rating, date, sim_score}, ...]
        """
        if reviews_df is None:
            import os
            sample = "data/user_reviews_sample/reviews_sample_10apps.csv"
            if os.path.exists(sample):
                reviews_df = pd.read_csv(sample)
            else:
                return []

        # Step 0: Temporal filter (version consistency, Section 4.2.3)
        reviews_df = self._temporal_filter(reviews_df, bug)

        # Build report text
        t_report = self._build_report_text(bug)

        # Step 1: Lexical matching via TF-IDF keyword extraction
        keywords = self._extract_keywords(t_report)

        # Step 2: Semantic matching via Sentence-BERT
        e_report = self.sbert.encode([t_report])[0]

        linked = []
        for _, row in reviews_df.iterrows():
            text = str(row.get("text", ""))
            if len(text) < 20:
                continue

            # Keyword overlap check
            has_keyword = any(kw.lower() in text.lower() for kw in keywords)

            # Cosine similarity
            e_review  = self.sbert.encode([text])[0]
            sim_score = float(cosine_similarity([e_report], [e_review])[0][0])

            if has_keyword or sim_score > self.tau:
                linked.append({
                    "text":      text,
                    "rating":    row.get("rating", None),
                    "date":      str(row.get("date", "")),
                    "sim_score": round(sim_score, 4)
                })

        # Sort by similarity, cap at max_reviews
        linked.sort(key=lambda x: x["sim_score"], reverse=True)
        return linked[:self.max_reviews]

    def validate(self, gold_csv: str, tau_range: list = None) -> dict:
        """
        Evaluate Algorithm 1 against the human-annotated gold set.
        Reproduces Table 10 in the paper.

        Parameters
        ----------
        gold_csv   : Path to data/annotation_gold_set/consensus_labels.csv
        tau_range  : List of tau values to evaluate (default: paper range)

        Returns
        -------
        dict  {tau -> {P, R, F1, AUC-PR}}
        """
        from sklearn.metrics import precision_score, recall_score, f1_score
        from sklearn.metrics import precision_recall_curve, auc

        if tau_range is None:
            tau_range = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75]

        gold = pd.read_csv(gold_csv)
        results = {}

        for tau in tau_range:
            self.tau = tau
            preds, labels = [], []
            scores = []

            for _, row in gold.iterrows():
                bug     = {"title": row["bug_title"],
                           "description": row["bug_description"], "s2rs": ""}
                text    = row["review_text"]
                e_bug   = self.sbert.encode([self._build_report_text(bug)])[0]
                e_rev   = self.sbert.encode([text])[0]
                sim     = float(cosine_similarity([e_bug], [e_rev])[0][0])
                kw      = self._extract_keywords(self._build_report_text(bug))
                has_kw  = any(k.lower() in text.lower() for k in kw)
                pred    = 1 if (has_kw or sim > tau) else 0
                label   = 1 if row["consensus_label"] == "Relevant" else 0
                preds.append(pred); labels.append(label); scores.append(sim)

            p = precision_score(labels, preds, zero_division=0)
            r = recall_score(labels, preds, zero_division=0)
            f = f1_score(labels, preds, zero_division=0)
            prec_c, rec_c, _ = precision_recall_curve(labels, scores)
            auc_pr = auc(rec_c, prec_c)
            results[tau] = {"Precision": round(p,3), "Recall": round(r,3),
                            "F1": round(f,3), "AUC-PR": round(auc_pr,3)}
            print(f"tau={tau:.2f} | P={p:.3f} R={r:.3f} F1={f:.3f} AUC-PR={auc_pr:.3f}")

        self.tau = 0.65  # reset to optimal
        return results

    # ── Private helpers ───────────────────────────────────────────────────

    def _build_report_text(self, bug):
        return " ".join([
            str(bug.get("title","")),
            str(bug.get("description","")),
            str(bug.get("s2rs",""))
        ]).strip()

    def _extract_keywords(self, text, top_n=10):
        try:
            mat = self.tfidf.fit_transform([text])
            names  = self.tfidf.get_feature_names_out()
            scores = mat.toarray()[0]
            idx    = scores.argsort()[::-1][:top_n]
            return [names[i] for i in idx if scores[i] > 0]
        except Exception:
            return re.findall(r"\b[a-zA-Z]{3,}\b", text)[:10]

    def _temporal_filter(self, reviews_df, bug):
        """Exclude reviews with temporal gap > temporal_filter_days (Section 4.2.3)."""
        apk_date_str = bug.get("apk_version_date","")
        if not apk_date_str:
            return reviews_df
        try:
            apk_date = datetime.strptime(apk_date_str[:10], "%Y-%m-%d")
            cutoff   = apk_date - timedelta(days=self.filter_days)
            if "date" in reviews_df.columns:
                def in_window(d):
                    try:
                        rd = datetime.strptime(str(d)[:10], "%Y-%m-%d")
                        return cutoff <= rd <= apk_date
                    except Exception:
                        return True
                return reviews_df[reviews_df["date"].apply(in_window)]
        except Exception:
            pass
        return reviews_df


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--gold_set", default="data/annotation_gold_set/consensus_labels.csv")
    ap.add_argument("--tau_range", default="0.50,0.55,0.60,0.65,0.70,0.75")
    args = ap.parse_args()

    import json
    with open("source_code/config/params.json") as f:
        cfg = json.load(f)
    linker = ReviewLinker(cfg)

    if args.validate:
        tau_range = [float(x) for x in args.tau_range.split(",")]
        results   = linker.validate(args.gold_set, tau_range)
        print("\nValidation results (Table 10):")
        for tau, m in results.items():
            print(f"  tau={tau:.2f}: {m}")
