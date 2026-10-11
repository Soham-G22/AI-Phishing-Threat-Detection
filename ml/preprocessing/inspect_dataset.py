from pathlib import Path

import pandas as pd


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "raw"
    / "meajor_cleaned_preprocessed.csv"
)


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    print("Loading dataset...")
    df = pd.read_csv(DATA_PATH, low_memory=False)

    print(f"\nRows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    print("\nColumn names:")
    for column in df.columns:
        print(f"  - {column}")

    print("\nData types:")
    print(df.dtypes.to_string())

    print("\nMissing values (highest first):")
    missing = df.isna().sum().sort_values(ascending=False)
    print(missing.head(15).to_string())

    if "label" in df.columns:
        print("\nLabel distribution:")
        print(df["label"].value_counts(dropna=False).to_string())
    else:
        print("\nWARNING: No column named 'label' was found.")

    if "source" in df.columns:
        print("\nSamples per source:")
        print(df["source"].value_counts(dropna=False).to_string())

    print("\nSample rows (truncated):")
    print(df.head(3).to_string(max_cols=8, max_colwidth=80))


if __name__ == "__main__":
    main()
