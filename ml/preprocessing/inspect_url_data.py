
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "raw"
    / "meajor_cleaned_preprocessed.csv"
)

URL_FEATURES = [
    "url_count",
    "url_length_max",
    "url_length_avg",
    "url_subdom_max",
    "url_subdom_avg",
]


def main() -> None:
    df = pd.read_csv(
        DATA_PATH,
        usecols=["urls", "label", "source", *URL_FEATURES],
        low_memory=False,
    )

    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype(int)

    print(f"Valid labelled emails: {len(df):,}")

    print("\n1. Missing values")
    print(
        df[["urls", *URL_FEATURES]]
        .isna()
        .sum()
        .to_string()
    )

    print("\n2. URL availability by class")
    for label, name in [(0, "benign"), (1, "phishing")]:
        subset = df[df["label"] == label]

        print(f"\n{name}: {len(subset):,} emails")
        print(
            "Non-missing URLs: "
            f"{subset['urls'].notna().mean():.1%}"
        )
        print(
            "Emails with url_count > 0: "
            f"{(subset['url_count'] > 0).mean():.1%}"
        )
        print(
            "Median URL count: "
            f"{subset['url_count'].median():.2f}"
        )

    print("\n3. Numeric feature distributions by class")
    for column in URL_FEATURES:
        print(f"\n{column}")
        print(
            df.groupby("label")[column]
            .agg(["count", "mean", "median", "min", "max"])
            .rename(index={0: "benign", 1: "phishing"})
            .to_string()
        )

    print("\n4. URL field examples (truncated)")
    examples = df.loc[df["urls"].notna(), "urls"].head(5)

    for index, value in enumerate(examples, start=1):
        value = str(value)
        print(f"{index}. {value[:250]!r}")

    print("\n5. Source and class distribution")
    print(
        pd.crosstab(df["source"], df["label"])
        .rename(columns={0: "benign", 1: "phishing"})
        .to_string()
    )


if __name__ == "__main__":
    main()

