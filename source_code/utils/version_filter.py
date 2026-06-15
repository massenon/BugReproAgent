"""
Version Consistency Filter (Section 4.2.3).
Excludes reviews with temporal gap > 180 days from APK version date.
Motivated by Case Study B (UI Version Mismatch, 23.5% of failures).
"""
from datetime import datetime, timedelta
import pandas as pd


def apply_temporal_filter(reviews_df: pd.DataFrame,
                          apk_version_date: str,
                          filter_days: int = 180) -> pd.DataFrame:
    """
    Retain only reviews posted within [apk_date - filter_days, apk_date].

    Parameters
    ----------
    reviews_df       : DataFrame with a 'date' column (YYYY-MM-DD)
    apk_version_date : str  APK release date (YYYY-MM-DD)
    filter_days      : int  Window width in days (default: 180)

    Returns
    -------
    Filtered DataFrame

    Paper reference: Table 11 — Version consistency analysis statistics.
    """
    if not apk_version_date:
        return reviews_df
    try:
        apk_date = datetime.strptime(apk_version_date[:10], "%Y-%m-%d")
        cutoff   = apk_date - timedelta(days=filter_days)
    except ValueError:
        return reviews_df

    def in_window(date_str):
        try:
            rd = datetime.strptime(str(date_str)[:10], "%Y-%m-%d")
            return cutoff <= rd <= apk_date
        except Exception:
            return True   # keep if date unparseable

    original_n = len(reviews_df)
    filtered   = reviews_df[reviews_df["date"].apply(in_window)].copy()
    excluded   = original_n - len(filtered)
    pct        = excluded / original_n * 100 if original_n > 0 else 0
    print(f"[VersionFilter] Excluded {excluded}/{original_n} reviews "
          f"({pct:.1f}%) | cutoff={cutoff.date()} | apk={apk_date.date()}")
    return filtered


def analyse_corpus_coverage(reviews_df: pd.DataFrame,
                            apk_version_date: str) -> dict:
    """
    Compute temporal gap statistics for Table 11 in the paper.
    Returns category counts: <30, 30-180, >180 days.
    """
    if not apk_version_date:
        return {}
    try:
        apk_date = datetime.strptime(apk_version_date[:10], "%Y-%m-%d")
    except ValueError:
        return {}

    gaps = []
    for d in reviews_df.get("date", []):
        try:
            rd  = datetime.strptime(str(d)[:10], "%Y-%m-%d")
            gaps.append(abs((apk_date - rd).days))
        except Exception:
            gaps.append(None)

    valid  = [g for g in gaps if g is not None]
    n      = len(valid)
    lt30   = sum(1 for g in valid if g < 30)
    r30180 = sum(1 for g in valid if 30 <= g <= 180)
    gt180  = sum(1 for g in valid if g > 180)

    return {
        "total_reviews":       n,
        "gap_lt_30_days":      lt30,
        "gap_30_to_180_days":  r30180,
        "gap_gt_180_days":     gt180,
        "pct_excluded":        round(gt180 / n * 100, 1) if n > 0 else 0,
        "apk_version_date":    apk_version_date
    }
