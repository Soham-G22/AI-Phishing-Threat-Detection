from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

RAW_PATH = (
    ROOT / "ml/datasets/raw/meajor_cleaned_preprocessed.csv"
)

FEATURES_PATH = (
    ROOT / "ml/datasets/processed/url_email_features.csv"
)


def main() -> None:
    raw = pd.read_csv(
        RAW_PATH,
        usecols=["urls", "url_count", "label", "source"],
        low_memory=False,
    )

    features = pd.read_csv(FEATURES_PATH)

    raw["label"] = pd.to_numeric(raw["label"], errors="coerce")
    raw["url_count"] = pd.to_numeric(
        raw["url_count"], errors="coerce"
    )

    raw = raw[raw["label"].isin([0, 1])].copy()
    raw["label"] = raw["label"].astype(int)
    raw["source"] = raw["source"].fillna("<MISSING>")

    raw["urls_present"] = (
        raw["urls"].notna()
        & raw["urls"].astype(str).str.strip().ne("")
    )

    # Compare metadata only among emails whose URL field is populated.
    raw_with_urls = raw[raw["urls_present"]].copy()

    original_summary = (
        raw_with_urls.groupby(["source", "label"])
        .agg(
            raw_emails_with_urls=("label", "size"),
            reported_url_count_mean=("url_count", "mean"),
            reported_url_count_median=("url_count", "median"),
            reported_zero_count_rate=(
                "url_count", lambda s: (s <= 0).mean()
            ),
        )
    )

    extracted_summary = (
        features.groupby(["source", "label"])
        .agg(
            emails_parsed=("label", "size"),
            extracted_url_count_mean=("url_count_extracted", "mean"),
            extracted_url_count_median=("url_count_extracted", "median"),
        )
    )

    comparison = original_summary.join(
        extracted_summary,
        how="left",
    )

    comparison["parse_rate"] = (
        comparison["emails_parsed"]
        / comparison["raw_emails_with_urls"]
    )

    print("\nURL EXTRACTION VALIDATION BY SOURCE AND CLASS")
    print(comparison.round(3).to_string())

    print("\nOVERALL PARSING RATE")
    parsed = int(features.shape[0])
    available = int(raw_with_urls.shape[0])

    print(f"Emails with populated URL fields: {available:,}")
    print(f"Emails successfully parsed:       {parsed:,}")
    print(f"Parsing rate:                     {parsed / available:.2%}")


if __name__ == "__main__":
    main()
