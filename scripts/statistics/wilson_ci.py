"""
Wilson confidence intervals for all reported success rates.
"""
from statsmodels.stats.proportion import proportion_confint


def wilson_ci(k: int, n: int, alpha: float = 0.05) -> tuple:
    lo, hi = proportion_confint(k, n, alpha=alpha, method="wilson")
    return round(lo*100, 1), round(hi*100, 1)


def reproduce_all_cis():
    """Reproduce all 95% Wilson CIs reported in the paper."""
    sr_data = [
        ("ReCDroid",      31, 90),
        ("AdbGPT",        44, 90),
        ("ReBL",          48, 90),
        ("Mobile-Agent",  50, 90),
        ("BugReproAgent", 56, 90),
        ("BRA (No feedback, N=90)",  39, 90),
        ("BRA (Full, N=90)",         56, 90),
        ("BRA (No feedback, N=41)",  14, 41),
        ("BRA (Full, N=41)",         32, 41),
        ("BRA crashing bugs",        29, 34),
        ("BRA non-crashing UI",      13, 20),
        ("BRA non-crashing func.",   14, 20),
        ("BRA supplementary set",    17, 30),
    ]
    print(f"{'Approach':<35} {'k':>4} {'N':>4} {'SR%':>7} {'95% Wilson CI':>18}")
    print("-" * 72)
    for name, k, n in sr_data:
        sr     = k/n*100
        lo, hi = wilson_ci(k, n)
        print(f"{name:<35} {k:>4} {n:>4} {sr:>6.1f}%  [{lo:>5.1f}–{hi:.1f}%]")


if __name__ == "__main__":
    reproduce_all_cis()
