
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


def main() -> None:
    df = pd.read_csv(
        DATA_PATH,
        usecols=["source", "label"],
    )

    df["label"] = pd.to_numeric(
        df["label"],
        errors="coerce",
    )

    df = df[df["label"].isin([0, 1])].copy()
    df["source"] = df["source"].fillna("<MISSING>")

    counts = pd.crosstab(
        df["source"],
        df["label"],
    ).rename(
        columns={
            0: "benign",
            1: "phishing",
        }
    )

    percentages = pd.crosstab(
        df["source"],
        df["label"],
        normalize="index",
    ).rename(
        columns={
            0: "benign_fraction",
            1: "phishing_fraction",
        }
    )

    print("\nEMAIL COUNTS BY SOURCE")
    print(counts.to_string())

    print("\nCLASS PROPORTIONS WITHIN EACH SOURCE")
    print(percentages.round(3).to_string())

    print("\nSOURCE COUNTS")
    print(df["source"].value_counts().to_string())


if __name__ == "__main__":
    main()

